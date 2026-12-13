from typing import Any, cast

from flask import render_template
from flask_login import current_user, login_required

from ..permissions import can_view_tenant
from . import bp


@bp.route("/dashboard")
@login_required
def overview():
    tenant = getattr(current_user, "tenant", None)
    if tenant is not None and not can_view_tenant(cast(Any, current_user), tenant):
        tenant = None
    account = tenant.mqtt_accounts[0] if tenant and tenant.mqtt_accounts else None

    if account:
        username = account.username
        client = f"{username}_%06X"
        topic = account.device.device_id if account.device else username
    else:
        username = ""
        client = "DVES_%06X"
        topic = tenant.tenant_id if tenant else ""
    full_topic = f"umweltbox/{tenant.tenant_id}/%topic%/%prefix%/" if tenant else ""

    return render_template(
        "dashboard/overview.html",
        user=current_user,
        mqtt_username=username,
        mqtt_client=client,
        mqtt_topic=topic,
        mqtt_full_topic=full_topic,
    )
