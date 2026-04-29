from datetime import datetime, timedelta, timezone
from flask import Blueprint, jsonify, request
from sqlalchemy import or_
from ..models import AuditLog, User
from ..utils import admin_required

audit_logs_bp = Blueprint("audit_logs", __name__)


@audit_logs_bp.get("")
@admin_required
def list_audit_logs():
    keyword = (request.args.get("keyword") or "").strip()
    action = (request.args.get("action") or "").strip()
    days_raw = (request.args.get("days") or "7").strip()
    actor_id_raw = (request.args.get("actor_id") or "").strip()
    target_type = (request.args.get("target_type") or "").strip()

    try:
        days = int(days_raw)
    except ValueError:
        days = 7
    days = max(1, min(days, 90))

    query = AuditLog.query.outerjoin(User, AuditLog.actor_id == User.id)
    start_at = datetime.now(timezone.utc) - timedelta(days=days)
    query = query.filter(AuditLog.created_at >= start_at)
    if action:
        query = query.filter(AuditLog.action == action)
    if target_type:
        query = query.filter(AuditLog.target_type == target_type)
    if actor_id_raw:
        try:
            query = query.filter(AuditLog.actor_id == int(actor_id_raw))
        except ValueError:
            return jsonify({"message": "actor_id 不合法"}), 400
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(
            or_(
                AuditLog.details.ilike(like),
                AuditLog.action.ilike(like),
                User.username.ilike(like),
            )
        )

    rows = (
        query.with_entities(
            AuditLog.id,
            AuditLog.actor_id,
            User.username,
            AuditLog.action,
            AuditLog.target_type,
            AuditLog.target_id,
            AuditLog.details,
            AuditLog.created_at,
        )
        .order_by(AuditLog.created_at.desc())
        .limit(300)
        .all()
    )
    return jsonify(
        [
            {
                "id": row.id,
                "actor_id": row.actor_id,
                "actor_name": row.username or "-",
                "action": row.action,
                "target_type": row.target_type,
                "target_id": row.target_id,
                "details": row.details,
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in rows
        ]
    )
