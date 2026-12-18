import secrets
from typing import Any, cast

from flask import (
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required

from ..auth.decorators import admin_required
from ..auth.email import (
    send_tenant_invitation_email,
    send_tenant_query_email,
    send_tenant_request_email,
)
from ..consent import (
    OPENDATA_CONSENT_TEXT,
    OPENDATA_CONSENT_VERSION,
    consent_now,
)
from ..extensions import db
from ..grafana import service as grafana_service
from ..models import Device, MqttAccount, Tenant, TenantMembership, User
from ..mqtt import service as mqtt_service
from ..mqtt.connection import ConnectionDetails, connection_details
from ..mqtt.tasmota import backlog_for
from ..permissions import can_manage_devices, can_manage_tenant, can_view_tenant
from . import bp
from .forms import (
    DeviceForm,
    DeviceLinkForm,
    InviteMemberForm,
    PrivateTenantForm,
    TenantRequestForm,
    TenantSettingsForm,
)
from .service import (
    ensure_membership,
    generate_tenant_id,
    invite_member,
    is_valid_handle,
    request_membership,
)


def _user() -> Any:
    return cast(Any, current_user)


def _own_tenant(tenant_id: int) -> Tenant:
    tenant = db.session.get(Tenant, tenant_id)
    if tenant is None:
        abort(404)
    if not can_view_tenant(_user(), tenant):
        abort(403)
    return tenant


def _manage_tenant(tenant_id: int) -> Tenant:
    tenant = _own_tenant(tenant_id)
    if not can_manage_devices(_user(), tenant):
        abort(403)
    return tenant


def _admin_tenant(tenant_id: int) -> Tenant:
    tenant = _own_tenant(tenant_id)
    if not can_manage_tenant(_user(), tenant):
        abort(403)
    return tenant


def _sync_grafana(tenant: Tenant) -> None:
    if not grafana_service.is_configured():
        return
    try:
        grafana_service.sync_tenant(tenant)
    except grafana_service.GrafanaError as error:
        flash(f"Grafana-Synchronisierung fehlgeschlagen: {error}", "warning")


def _device(device_id: int) -> Device:
    device = db.session.get(Device, device_id)
    if device is None:
        abort(404)
    _own_tenant(device.tenant_id)
    return device


def _device_connection(device: Device) -> ConnectionDetails:
    account = device.mqtt_account
    return connection_details(
        cast(Any, device).tenant,
        account=account,
        device=device,
        change_password_url=(
            url_for("mqtt.change_password", account_id=account.id) if account else None
        ),
    )


@bp.route("/tenant/beantragen", methods=["GET", "POST"])
@login_required
def request_tenant():
    form = TenantRequestForm()
    if form.validate_on_submit():
        existing = [value for (value,) in db.session.query(Tenant.tenant_id).all()]
        tenant_id = generate_tenant_id(
            form.name.data.strip(),
            form.bundesland.data,
            form.school_type.data,
            existing,
            city=(form.city.data or "").strip(),
        )
        tenant = cast(Any, Tenant)(
            tenant_id=tenant_id,
            name=form.name.data.strip(),
            school_type=form.school_type.data,
            bundesland=form.bundesland.data,
            city=(form.city.data or "").strip() or None,
            contact_email=(form.contact_email.data or "").strip() or None,
            lat=form.lat.data,
            lon=form.lon.data,
            status="pending",
        )
        db.session.add(tenant)
        db.session.flush()
        _user().tenant_id = tenant.id
        ensure_membership(_user(), tenant, "tenant-admin")
        db.session.commit()
        admin_email = current_app.config.get("PLATFORM_ADMIN_EMAIL", "")
        if admin_email:
            send_tenant_request_email(
                admin_email,
                tenant.name,
                tenant.tenant_id,
                _user().display_name,
                _user().email,
            )
        flash(
            f'Tenant "{tenant_id}" beantragt. Ein Administrator muss ihn freigeben.',
            "success",
        )
        return redirect(url_for("tenant.overview"))

    return render_template("tenant/request.html", form=form)


@bp.route("/tenant/uebersicht")
@login_required
def overview():
    tenant = _user().tenant
    return render_template("tenant/overview.html", tenant=tenant)


@bp.route("/tenant/privat", methods=["GET", "POST"])
@login_required
def request_private_tenant():
    user = _user()
    form = PrivateTenantForm()
    account_handle = user.handle or (
        user.display_name if is_valid_handle(user.display_name or "") else None
    )
    if request.method == "GET":
        form.handle.data = account_handle
    handle_locked = account_handle is not None
    preview_id = None
    if form.validate_on_submit():
        if form.identifier_choice.data == "email":
            identifier = user.email
        else:
            identifier = account_handle or (form.handle.data or "").strip()
            if len(identifier) < 3:
                flash(
                    "Bitte einen Username mit mindestens 3 Zeichen angeben.",
                    "warning",
                )
                return render_template(
                    "tenant/private_request.html",
                    form=form,
                    preview_id=None,
                    handle_locked=handle_locked,
                )
            if account_handle is None:
                conflict = User.query.filter(
                    db.func.lower(User.handle_normalized) == identifier.lower(),
                    User.id != user.id,
                ).first()
                if conflict is not None:
                    flash("Dieser Username ist bereits vergeben.", "danger")
                    return render_template(
                        "tenant/private_request.html",
                        form=form,
                        preview_id=None,
                        handle_locked=handle_locked,
                    )

        existing = [value for (value,) in db.session.query(Tenant.tenant_id).all()]
        preview_id = generate_tenant_id(
            identifier,
            form.bundesland.data,
            "privat",
            existing,
            city=(form.city.data or "").strip(),
        )
        if form.submit_create.data:
            if not form.confirm_public.data:
                flash(
                    "Bitte bestätige, dass die Tenant-ID öffentlich sichtbar ist.",
                    "warning",
                )
            else:
                tenant = cast(Any, Tenant)(
                    tenant_id=preview_id,
                    name=((form.name.data or "").strip() or identifier),
                    school_type="privat",
                    bundesland=form.bundesland.data,
                    city=(form.city.data or "").strip() or None,
                    contact_email=user.email,
                    status="active",
                )
                db.session.add(tenant)
                db.session.flush()
                user.tenant_id = tenant.id
                if form.identifier_choice.data == "handle" and user.handle is None:
                    user.handle = identifier
                    user.handle_normalized = identifier.lower()
                ensure_membership(user, tenant, "tenant-admin")
                db.session.commit()
                _sync_grafana(tenant)
                flash(
                    f'Privater Tenant "{tenant.tenant_id}" angelegt.',
                    "success",
                )
                return redirect(url_for("tenant.overview"))
    return render_template(
        "tenant/private_request.html",
        form=form,
        preview_id=preview_id,
        handle_locked=handle_locked,
    )


@bp.route("/tenant/<int:tenant_id>/einstellungen", methods=["GET", "POST"])
@login_required
def tenant_settings(tenant_id: int):
    tenant = _admin_tenant(tenant_id)
    form = TenantSettingsForm()
    if request.method == "GET":
        form.name.data = tenant.name
        form.city.data = tenant.city
        form.contact_email.data = tenant.contact_email
        form.members_can_manage_devices.data = tenant.members_can_manage_devices
    if form.validate_on_submit():
        tenant.name = (form.name.data or "").strip()
        tenant.city = (form.city.data or "").strip() or None
        tenant.contact_email = (form.contact_email.data or "").strip() or None
        tenant.members_can_manage_devices = bool(form.members_can_manage_devices.data)
        db.session.commit()
        flash("Tenant-Einstellungen gespeichert.", "success")
        return redirect(url_for("tenant.overview"))
    return render_template("tenant/settings.html", tenant=tenant, form=form)


@bp.route("/tenants")
@login_required
def tenant_list():
    tenants = Tenant.query.filter_by(status="active").order_by(Tenant.name).all()
    memberships = {membership.tenant_id: membership for membership in _user().memberships}
    return render_template(
        "tenant/list.html",
        tenants=tenants,
        memberships=memberships,
    )


@bp.route("/tenant/<int:tenant_id>/beitritt", methods=["POST"])
@login_required
def request_join(tenant_id: int):
    tenant = db.session.get(Tenant, tenant_id)
    if tenant is None:
        abort(404)
    outcome = request_membership(tenant, _user())
    messages = {
        "requested": ("Beitritt angefragt. Ein Tenant-Admin muss ihn freigeben.", "success"),
        "already_pending": ("Deine Anfrage ist bereits offen.", "info"),
        "already_member": ("Du bist bereits Mitglied dieses Tenants.", "info"),
    }
    message, category = messages[outcome]
    flash(message, category)
    return redirect(url_for("tenant.tenant_list"))


@bp.route(
    "/tenant/<int:tenant_id>/mitglieder/<int:membership_id>/status",
    methods=["POST"],
)
@login_required
def membership_status(tenant_id: int, membership_id: int):
    tenant = _admin_tenant(tenant_id)
    membership = db.session.get(TenantMembership, membership_id)
    if membership is None or membership.tenant_id != tenant.id:
        abort(404)
    new_status = request.form.get("status", "")
    if new_status not in ("pending", "approved", "rejected"):
        abort(400)
    membership.status = new_status
    db.session.commit()
    flash(f"Status von {membership.user.email} auf {new_status} gesetzt.", "success")
    return redirect(url_for("tenant.members", tenant_id=tenant.id))


@bp.route("/tenant/<int:tenant_id>/mitglieder", methods=["GET", "POST"])
@login_required
def members(tenant_id: int):
    tenant = _admin_tenant(tenant_id)
    form = InviteMemberForm()
    if form.validate_on_submit():
        membership, outcome = invite_member(
            tenant,
            form.email.data or "",
            form.role.data or "",
        )
        if outcome == "no_account":
            flash("Zu dieser E-Mail-Adresse existiert kein Konto.", "danger")
        elif outcome == "already_member":
            flash("Diese Person ist bereits Mitglied des Tenants.", "info")
        elif membership is not None:
            invited_user = cast(Any, membership.user)
            send_tenant_invitation_email(
                invited_user,
                tenant.name,
                tenant.tenant_id,
                membership.role,
                _user().display_name,
            )
            flash(f'Einladung an "{invited_user.email}" gesendet.', "success")
            return redirect(url_for("tenant.members", tenant_id=tenant.id))
    return render_template("tenant/members.html", tenant=tenant, form=form)


@bp.route("/tenant/<int:tenant_id>/geraete/neu", methods=["GET", "POST"])
@login_required
def device_create(tenant_id: int):
    tenant = _manage_tenant(tenant_id)
    form = DeviceForm()

    if form.validate_on_submit():
        if not form.opendata_consent.data:
            flash(
                "Bitte bestätige die Open-Data-Veröffentlichung der Messdaten.",
                "warning",
            )
            return render_template(
                "tenant/device_form.html",
                form=form,
                tenant=tenant,
                opendata_text=OPENDATA_CONSENT_TEXT,
            )
        device_id = (form.device_id.data or "").strip()
        existing = Device.query.filter_by(
            tenant_id=tenant.id,
            device_id=device_id,
        ).first()
        if existing is not None:
            flash(
                f'Gerät "{device_id}" existiert in diesem Tenant bereits.',
                "danger",
            )
        else:
            password = secrets.token_urlsafe(18)
            username = ""
            try:
                username = mqtt_service.provision_mqtt_account(
                    password=password,
                    tenant_id=tenant.tenant_id,
                    role="sensor",
                    device_id=device_id,
                )
                account = cast(Any, MqttAccount)(
                    tenant_id=tenant.id,
                    username=username,
                    username_normalized=mqtt_service.normalize_identifier(username),
                    role="sensor",
                )
                db.session.add(account)
                db.session.flush()
                device = cast(Any, Device)(
                    tenant_id=tenant.id,
                    device_id=device_id,
                    device_type=form.device_type.data,
                    description=(form.description.data or "").strip() or None,
                    mqtt_account_id=account.id,
                    opendata_consent_at=consent_now(),
                    opendata_consent_version=OPENDATA_CONSENT_VERSION,
                )
                db.session.add(device)
                db.session.commit()
            except (OSError, ValueError, RuntimeError):
                db.session.rollback()
                if username:
                    mqtt_service.deprovision_mqtt_account(username)
                flash("Gerät oder MQTT-Zugang konnte nicht angelegt werden.", "danger")
                return render_template(
                    "tenant/device_form.html",
                    form=form,
                    tenant=tenant,
                    opendata_text=OPENDATA_CONSENT_TEXT,
                )

            flash(
                f'Gerät "{device_id}" mit MQTT-Zugang "{username}" angelegt.',
                "success",
            )
            return render_template(
                "mqtt/credentials.html",
                connection=connection_details(
                    tenant,
                    account=account,
                    device=device,
                    topic=mqtt_service.topic_for(
                        tenant.tenant_id,
                        "sensor",
                        device_id,
                    ),
                    password=password,
                    console_commands=backlog_for(tenant, username, password, device),
                    console_id="tasmota-backlog",
                ),
            )

    return render_template(
        "tenant/device_form.html",
        form=form,
        tenant=tenant,
        opendata_text=OPENDATA_CONSENT_TEXT,
    )


@bp.route("/tenant/geraete/<int:device_id>")
@login_required
def device_detail(device_id: int):
    device = _device(device_id)
    return render_template(
        "tenant/device_detail.html",
        device=device,
        connection=_device_connection(device),
    )


@bp.route("/tenant/geraete/<int:device_id>/bearbeiten", methods=["GET", "POST"])
@login_required
def device_edit(device_id: int):
    device = _device(device_id)
    tenant = _manage_tenant(device.tenant_id)
    form = DeviceLinkForm()
    if request.method == "GET":
        form.device_id.data = device.device_id
        form.device_type.data = device.device_type
        form.description.data = device.description
    form.mqtt_account_id.choices = [("", "— keiner —")] + [
        (str(account.id), account.username)
        for account in MqttAccount.query.filter_by(tenant_id=tenant.id).all()
    ]
    form.mqtt_account_id.data = str(device.mqtt_account_id) if device.mqtt_account_id else ""

    if form.validate_on_submit():
        selected = form.mqtt_account_id.data
        account = db.session.get(MqttAccount, int(selected)) if selected else None
        if account is not None and account.tenant_id != tenant.id:
            abort(403)
        if account is not None:
            linked = Device.query.filter_by(mqtt_account_id=account.id).first()
            if linked is not None and linked.id != device.id:
                flash(
                    "Dieser MQTT-Account ist bereits mit einem anderen Gerät verknüpft.",
                    "warning",
                )
                return render_template(
                    "tenant/device_form.html",
                    form=form,
                    tenant=tenant,
                    device=device,
                    connection=_device_connection(device),
                    opendata_text=OPENDATA_CONSENT_TEXT,
                )
        device.device_id = (form.device_id.data or "").strip()
        device.device_type = form.device_type.data
        device.description = (form.description.data or "").strip() or None
        device.mqtt_account_id = account.id if account else None
        db.session.commit()
        flash(f'Gerät "{device.device_id}" aktualisiert.', "success")
        return redirect(url_for("tenant.overview"))

    return render_template(
        "tenant/device_form.html",
        form=form,
        tenant=tenant,
        device=device,
        connection=_device_connection(device),
        opendata_text=OPENDATA_CONSENT_TEXT,
    )


@bp.route("/tenant/geraete/<int:device_id>/loeschen", methods=["GET", "POST"])
@login_required
def device_delete(device_id: int):
    device = _device(device_id)
    _manage_tenant(device.tenant_id)
    if device.mqtt_account_id is not None:
        flash(
            "Gerät ist noch mit einem MQTT-Account verknüpft. "
            "Bitte zuerst die Verknüpfung entfernen.",
            "warning",
        )
        return redirect(url_for("tenant.overview"))

    if request.method == "POST":
        db.session.delete(device)
        db.session.commit()
        flash(f'Gerät "{device.device_id}" gelöscht.', "success")
        return redirect(url_for("tenant.overview"))

    return render_template("tenant/device_delete.html", device=device)


@bp.route("/admin/tenants")
@login_required
@admin_required
def admin_tenants():
    tenants = Tenant.query.order_by(Tenant.created_at.desc()).all()
    return render_template("admin/tenants.html", tenants=tenants)


@bp.route("/admin/tenants/<int:tenant_id>/rueckfrage", methods=["POST"])
@login_required
@admin_required
def admin_query(tenant_id: int):
    tenant = db.session.get(Tenant, tenant_id)
    if tenant is None:
        abort(404)
    message = (request.form.get("message") or "").strip()
    if not message:
        flash("Bitte eine Nachricht eingeben.", "warning")
        return redirect(url_for("tenant.admin_tenants"))
    admin_membership = next(
        (
            membership
            for membership in cast(Any, tenant).memberships
            if membership.role == "tenant-admin"
        ),
        None,
    )
    recipient = tenant.contact_email or (admin_membership.user.email if admin_membership else None)
    if not recipient:
        flash("Es ist keine Kontaktadresse für diesen Tenant hinterlegt.", "warning")
        return redirect(url_for("tenant.admin_tenants"))
    send_tenant_query_email(recipient, tenant.name, tenant.tenant_id, message)
    flash(f'Rückfrage an "{recipient}" gesendet.', "success")
    return redirect(url_for("tenant.admin_tenants"))


@bp.route("/admin/tenants/<int:tenant_id>/freigeben", methods=["POST"])
@login_required
@admin_required
def admin_approve(tenant_id: int):
    tenant = db.session.get(Tenant, tenant_id)
    if tenant is None:
        abort(404)
    tenant.status = "active"
    db.session.commit()
    _sync_grafana(tenant)
    flash(f'Tenant "{tenant.tenant_id}" freigegeben.', "success")
    return redirect(url_for("tenant.admin_tenants"))


@bp.route("/admin/tenants/<int:tenant_id>/suspendieren", methods=["POST"])
@login_required
@admin_required
def admin_suspend(tenant_id: int):
    tenant = db.session.get(Tenant, tenant_id)
    if tenant is None:
        abort(404)
    tenant.status = "suspended"
    db.session.commit()
    flash(f'Tenant "{tenant.tenant_id}" suspendiert.', "warning")
    return redirect(url_for("tenant.admin_tenants"))
