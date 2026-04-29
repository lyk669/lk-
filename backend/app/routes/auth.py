from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, jwt_required
from ..extensions import db
from ..models import LibraryBranch, User
from ..schemas import UserSchema
from ..utils import current_user

auth_bp = Blueprint("auth", __name__)
user_schema = UserSchema()


@auth_bp.post("/register")
def register():
    data = request.get_json() or {}
    role = (data.get("role", "student") or "student").strip() or "student"
    required_fields = ["username", "full_name", "password"]
    if role != "student":
        required_fields.append("email")
    if any(field not in data for field in required_fields):
        return jsonify({"message": "缺少必填字段"}), 400

    username = (data.get("username") or "").strip()
    if not username:
        return jsonify({"message": "账号不能为空"}), 400
    email = (data.get("email") or "").strip()
    if role == "student" and not email:
        # 学生注册场景不再让用户输入邮箱，使用系统生成占位邮箱
        email = f"{username}@student.local"
    if not email:
        return jsonify({"message": "邮箱不能为空"}), 400
    if User.query.filter((User.username == username) | (User.email == email)).first():
        return jsonify({"message": "账号或邮箱已存在"}), 400

    library_id = data.get("library_id")
    if role == "student":
        try:
            library_id = int(library_id)
        except (TypeError, ValueError):
            return jsonify({"message": "请选择所属图书馆"}), 400
        if not LibraryBranch.query.get(library_id):
            return jsonify({"message": "图书馆不存在"}), 400

    user = User(
        username=username,
        student_id=username if role == "student" else None,
        full_name=data["full_name"],
        email=email,
        role=role,
        library_id=library_id if role == "student" else None,
    )
    user.set_password(data["password"])
    db.session.add(user)
    db.session.commit()
    return jsonify({"message": "注册成功"}), 201


@auth_bp.post("/login")
def login():
    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    password = data.get("password")
    if not username or not password:
        return jsonify({"message": "账号和密码不能为空"}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({"message": "账号或密码错误"}), 401
    if not user.is_active:
        return jsonify({"message": "账号已被禁用，请联系管理员"}), 403

    # JWT 的 sub(身份标识) 建议用字符串/数字，避免解码 422
    access_token = create_access_token(
        identity=str(user.id),
        additional_claims={"username": user.username, "role": user.role},
    )
    return jsonify({"token": access_token, "user": user_schema.dump(user)})


@auth_bp.get("/me")
@jwt_required()
def me():
    user = current_user()
    if not user:
        return jsonify({"message": "用户不存在"}), 404
    return jsonify(user_schema.dump(user))


@auth_bp.put("/profile")
@jwt_required()
def update_profile():
    user = current_user()
    if not user:
        return jsonify({"message": "用户不存在"}), 404
    data = request.get_json() or {}

    if "full_name" in data:
        full_name = (data.get("full_name") or "").strip()
        if not full_name:
            return jsonify({"message": "姓名不能为空"}), 400
        user.full_name = full_name
    if "email" in data:
        email = (data.get("email") or "").strip()
        if not email:
            return jsonify({"message": "邮箱不能为空"}), 400
        duplicate = User.query.filter(User.email == email, User.id != user.id).first()
        if duplicate:
            return jsonify({"message": "邮箱已存在"}), 400
        user.email = email
    if "phone" in data:
        user.phone = (data.get("phone") or "").strip() or None
    if "password" in data:
        password = (data.get("password") or "").strip()
        if password:
            user.set_password(password)

    db.session.commit()
    return jsonify(user_schema.dump(user))
