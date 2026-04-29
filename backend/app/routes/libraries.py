from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy.exc import IntegrityError
from ..extensions import db
from ..models import LibraryBranch
from ..utils import admin_required

libraries_bp = Blueprint("libraries", __name__)


@libraries_bp.get("")
@jwt_required()
def list_libraries():
    items = LibraryBranch.query.order_by(
        LibraryBranch.is_main.desc(), LibraryBranch.created_at.desc()
    ).all()
    return jsonify(
        [
            {
                "id": x.id,
                "name": x.name,
                "location": x.location,
                "contact_phone": x.contact_phone,
                "open_hours": x.open_hours,
                "description": x.description,
                "is_main": x.is_main,
            }
            for x in items
        ]
    )


@libraries_bp.get("/public")
def list_libraries_public():
    items = LibraryBranch.query.order_by(
        LibraryBranch.is_main.desc(), LibraryBranch.created_at.desc()
    ).all()
    return jsonify(
        [
            {
                "id": x.id,
                "name": x.name,
                "is_main": x.is_main,
            }
            for x in items
        ]
    )


@libraries_bp.get("/main")
@jwt_required()
def get_main_library():
    item = LibraryBranch.query.filter_by(is_main=True).first()
    if not item:
        return jsonify({"message": "未设置主图书馆"}), 404
    return jsonify(
        {
            "id": item.id,
            "name": item.name,
            "location": item.location,
            "contact_phone": item.contact_phone,
            "open_hours": item.open_hours,
            "description": item.description,
            "is_main": item.is_main,
        }
    )


@libraries_bp.post("")
@admin_required
def create_library():
    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    location = (data.get("location") or "").strip()
    if not name or not location:
        return jsonify({"message": "馆名和地址必填"}), 400

    item = LibraryBranch(
        name=name,
        location=location,
        contact_phone=(data.get("contact_phone") or "").strip() or None,
        open_hours=(data.get("open_hours") or "").strip() or None,
        description=(data.get("description") or "").strip() or None,
    )
    db.session.add(item)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"message": "图书馆名称已存在，请换一个名称"}), 400
    return jsonify({"id": item.id}), 201


@libraries_bp.post("/<int:library_id>/set-main")
@admin_required
def set_main_library(library_id: int):
    item = LibraryBranch.query.get_or_404(library_id)
    LibraryBranch.query.update({LibraryBranch.is_main: False})
    item.is_main = True
    db.session.commit()
    return jsonify({"message": "已设置为主图书馆"})


@libraries_bp.put("/<int:library_id>")
@admin_required
def update_library(library_id: int):
    item = LibraryBranch.query.get_or_404(library_id)
    data = request.get_json() or {}
    for field in ["name", "location", "contact_phone", "open_hours", "description"]:
        if field in data:
            setattr(item, field, (data.get(field) or "").strip() or None)
    if not item.name or not item.location:
        return jsonify({"message": "馆名和地址必填"}), 400
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"message": "图书馆名称已存在，请换一个名称"}), 400
    return jsonify({"message": "更新成功"})


@libraries_bp.delete("/<int:library_id>")
@admin_required
def delete_library(library_id: int):
    item = LibraryBranch.query.get_or_404(library_id)
    db.session.delete(item)
    db.session.commit()
    return jsonify({"message": "删除成功"})
