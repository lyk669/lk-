from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from ..extensions import db
from ..models import Announcement
from ..utils import admin_required, current_user

announcements_bp = Blueprint("announcements", __name__)


@announcements_bp.get("")
@jwt_required()
def list_announcements():
    keyword = request.args.get("keyword", "").strip()
    library_id = (request.args.get("library_id") or "").strip()
    query = Announcement.query
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(
            (Announcement.title.ilike(like)) | (Announcement.content.ilike(like))
        )
    if library_id:
        try:
            query = query.filter(Announcement.library_id == int(library_id))
        except ValueError:
            return jsonify({"message": "library_id 不合法"}), 400
    items = query.order_by(Announcement.created_at.desc()).all()
    return jsonify(
        [
            {
                "id": x.id,
                "title": x.title,
                "content": x.content,
                "is_published": x.is_published,
                "created_at": x.created_at.isoformat() if x.created_at else None,
                "library_id": x.library_id,
            }
            for x in items
        ]
    )


@announcements_bp.post("")
@admin_required
def create_announcement():
    data = request.get_json() or {}
    title = (data.get("title") or "").strip()
    content = (data.get("content") or "").strip()
    if not title or not content:
        return jsonify({"message": "标题和内容必填"}), 400

    user = current_user()
    library_id_raw = data.get("library_id")
    try:
        library_id = int(library_id_raw) if library_id_raw is not None else None
    except (TypeError, ValueError):
        return jsonify({"message": "library_id 不合法"}), 400
    item = Announcement(
        title=title,
        content=content,
        is_published=bool(data.get("is_published", True)),
        author_id=user.id if user else None,
        library_id=library_id,
    )
    db.session.add(item)
    db.session.commit()
    return jsonify({"id": item.id}), 201


@announcements_bp.put("/<int:announcement_id>")
@admin_required
def update_announcement(announcement_id: int):
    item = Announcement.query.get_or_404(announcement_id)
    data = request.get_json() or {}
    for field in ["title", "content", "is_published"]:
        if field in data:
            setattr(item, field, data[field])
    if "library_id" in data:
        try:
            item.library_id = int(data["library_id"]) if data["library_id"] is not None else None
        except (TypeError, ValueError):
            return jsonify({"message": "library_id 不合法"}), 400
    db.session.commit()
    return jsonify({"message": "更新成功"})


@announcements_bp.delete("/<int:announcement_id>")
@admin_required
def delete_announcement(announcement_id: int):
    item = Announcement.query.get_or_404(announcement_id)
    db.session.delete(item)
    db.session.commit()
    return jsonify({"message": "删除成功"})
