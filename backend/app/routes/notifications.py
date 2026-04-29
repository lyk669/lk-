from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required
from ..extensions import db
from ..models import UserMessage
from ..utils import current_user

notifications_bp = Blueprint("notifications", __name__)


@notifications_bp.get("")
@jwt_required()
def list_notifications():
    user = current_user()
    items = (
        UserMessage.query.filter_by(user_id=user.id)
        .order_by(UserMessage.created_at.desc())
        .limit(50)
        .all()
    )
    return jsonify(
        [
            {
                "id": x.id,
                "title": x.title,
                "content": x.content,
                "is_read": bool(x.is_read),
                "created_at": x.created_at.isoformat() if x.created_at else None,
            }
            for x in items
        ]
    )


@notifications_bp.get("/unread-count")
@jwt_required()
def unread_count():
    user = current_user()
    count = UserMessage.query.filter_by(user_id=user.id, is_read=False).count()
    return jsonify({"unread_count": count})


@notifications_bp.post("/read-all")
@jwt_required()
def read_all():
    user = current_user()
    UserMessage.query.filter_by(user_id=user.id, is_read=False).update(
        {UserMessage.is_read: True}
    )
    db.session.commit()
    return jsonify({"message": "已全部标记已读"})
