from flask import Blueprint, jsonify, request
from sqlalchemy import or_
from ..extensions import db
from ..models import LibraryBranch, User
from ..schemas import UserSchema
from ..utils import admin_required, current_user

users_bp = Blueprint("users", __name__)
users_schema = UserSchema(many=True)
user_schema = UserSchema()


@users_bp.get("")
@admin_required
def list_users():
    keyword = (request.args.get("keyword") or "").strip()
    library_id = (request.args.get("library_id") or "").strip()
    query = User.query.filter(User.role == "student")
    if library_id:
        try:
            library_id_val = int(library_id)
        except ValueError:
            return jsonify({"message": "library_id 不合法"}), 400
        query = query.filter(User.library_id == library_id_val)
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(
            or_(
                User.username.ilike(like),
                User.student_id.ilike(like),
                User.full_name.ilike(like),
                User.email.ilike(like),
            )
        )
    items = query.order_by(User.created_at.desc()).all()
    return jsonify(users_schema.dump(items))


@users_bp.post("")
@admin_required
def create_user():
    data = request.get_json() or {}
    required = ["username", "full_name", "email", "password"]
    if any(not (data.get(k) or "").strip() for k in required):
        return jsonify({"message": "缺少必填字段"}), 400
    if User.query.filter(
        (User.username == data["username"].strip()) | (User.email == data["email"].strip())
    ).first():
        return jsonify({"message": "账号或邮箱已存在"}), 400
    role = (data.get("role") or "student").strip() or "student"
    library_id = data.get("library_id")
    if role == "student":
        if not library_id:
            return jsonify({"message": "学生必须选择所属图书馆"}), 400
        try:
            library_id = int(library_id)
        except (TypeError, ValueError):
            return jsonify({"message": "library_id 不合法"}), 400
        if not LibraryBranch.query.get(library_id):
            return jsonify({"message": "图书馆不存在"}), 400
    user = User(
        username=data["username"].strip(),
        student_id=data["username"].strip() if role == "student" else None,
        full_name=data["full_name"].strip(),
        email=data["email"].strip(),
        role=role,
        is_active=bool(data.get("is_active", True)),
        can_borrow=bool(data.get("can_borrow", True)),
        library_id=library_id if role == "student" else None,
    )
    user.set_password(data["password"])
    db.session.add(user)
    db.session.commit()
    return jsonify(user_schema.dump(user)), 201


@users_bp.put("/<int:user_id>")
@admin_required
def update_user(user_id: int):
    user = User.query.get_or_404(user_id)
    data = request.get_json() or {}
    if "full_name" in data:
        user.full_name = (data.get("full_name") or "").strip()
    if "email" in data:
        email = (data.get("email") or "").strip()
        duplicate = User.query.filter(User.email == email, User.id != user_id).first()
        if duplicate:
            return jsonify({"message": "邮箱已存在"}), 400
        user.email = email
    if "role" in data:
        user.role = (data.get("role") or "").strip() or user.role
    if "library_id" in data:
        if user.role == "student":
            raw_library_id = data.get("library_id")
            if not raw_library_id:
                return jsonify({"message": "学生必须选择所属图书馆"}), 400
            try:
                parsed_library_id = int(raw_library_id)
            except (TypeError, ValueError):
                return jsonify({"message": "library_id 不合法"}), 400
            if not LibraryBranch.query.get(parsed_library_id):
                return jsonify({"message": "图书馆不存在"}), 400
            user.library_id = parsed_library_id
        else:
            user.library_id = None
    if "is_active" in data:
        user.is_active = bool(data.get("is_active"))
    if "can_borrow" in data:
        user.can_borrow = bool(data.get("can_borrow"))
    if "password" in data and str(data.get("password")).strip():
        user.set_password(str(data.get("password")).strip())
    if user.role == "student" and not user.library_id:
        return jsonify({"message": "学生必须选择所属图书馆"}), 400
    if user.role != "student":
        user.library_id = None
    db.session.commit()
    return jsonify(user_schema.dump(user))


@users_bp.delete("/<int:user_id>")
@admin_required
def delete_user(user_id: int):
    me = current_user()
    if me and me.id == user_id:
        return jsonify({"message": "不能删除当前登录管理员"}), 400
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    return jsonify({"message": "删除成功"})


@users_bp.post("/batch-update")
@admin_required
def batch_update_users():
    data = request.get_json() or {}
    ids = data.get("ids") or []
    if not isinstance(ids, list) or not ids:
        return jsonify({"message": "ids 不能为空"}), 400
    parsed_ids = []
    for x in ids:
        try:
            parsed_ids.append(int(x))
        except (TypeError, ValueError):
            return jsonify({"message": "ids 包含不合法值"}), 400

    patch = {}
    if "can_borrow" in data:
        patch["can_borrow"] = bool(data.get("can_borrow"))
    if "is_active" in data:
        patch["is_active"] = bool(data.get("is_active"))
    if not patch:
        return jsonify({"message": "至少提供一个更新字段"}), 400

    users = User.query.filter(User.id.in_(parsed_ids)).all()
    if not users:
        return jsonify({"message": "未找到可更新用户"}), 404

    updated = 0
    skipped = 0
    for user in users:
        if user.role != "student":
            skipped += 1
            continue
        if "can_borrow" in patch:
            user.can_borrow = patch["can_borrow"]
        if "is_active" in patch:
            user.is_active = patch["is_active"]
        updated += 1
    db.session.commit()
    return jsonify({"message": "批量更新完成", "updated": updated, "skipped": skipped})
