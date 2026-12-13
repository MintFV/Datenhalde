from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..auth.decorators import admin_required
from ..extensions import db
from ..models import Tenant
from ..permissions import can_manage_tenant
from . import bp, service


@bp.route("/tenant/<int:tenant_id>/grafana", methods=["GET", "POST"])
@login_required
def tenant_access(tenant_id: int):
    tenant = db.session.get(Tenant, tenant_id)
    if tenant is None:
        abort(404)
    if not can_manage_tenant(current_user, tenant):
        abort(403)

    password = None
    if request.method == "POST":
        try:
            password = service.reset_tenant_password(tenant.tenant_id)
            flash("Neues Grafana-Passwort erzeugt.", "success")
        except service.GrafanaError as error:
            flash(f"Grafana-Zugang konnte nicht zurückgesetzt werden: {error}", "danger")

    return render_template(
        "grafana/access.html",
        tenant=tenant,
        login=service.tenant_login(tenant.tenant_id),
        password=password,
    )


@bp.route("/admin/grafana/oeffentlich/<dashboard_uid>", methods=["POST"])
@login_required
@admin_required
def publish_public(dashboard_uid: str):
    try:
        path = service.publish_dashboard(dashboard_uid)
    except service.GrafanaError as error:
        flash(f"Dashboard konnte nicht veröffentlicht werden: {error}", "danger")
    else:
        flash(f"Öffentlicher Link: {path}", "success")
    return redirect(url_for("tenant.admin_tenants"))
