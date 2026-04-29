from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from ..extensions import db
from ..models import SystemSetting
from ..utils import admin_required

settings_bp = Blueprint("settings", __name__)

DEFAULT_SETTINGS = {
    "borrow_days": {"value": "10", "description": "借书期限（天）"},
    "fine_points_per_day": {"value": "2", "description": "逾期每日扣分"},
    "max_borrow_count": {"value": "5", "description": "每人同时最多可借（本）"},
}


def _parse_library_id(value: str):
    raw = (value or "").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return -1


def _scoped_key(key: str, library_id: int | None) -> str:
    if library_id is None:
        return key
    return f"{key}@library:{library_id}"


def ensure_defaults(library_id: int | None = None):
    changed = False
    for key, item in DEFAULT_SETTINGS.items():
        scoped = _scoped_key(key, library_id)
        existing = SystemSetting.query.filter_by(key=scoped).first()
        if not existing:
            db.session.add(
                SystemSetting(
                    key=scoped,
                    value=item["value"],
                    description=(
                        item["description"]
                        if library_id is None
                        else f"{item['description']}（馆区 {library_id}）"
                    ),
                )
            )
            changed = True
    if changed:
        db.session.commit()


@settings_bp.get("")
@jwt_required()
def get_settings():
    library_id = _parse_library_id(request.args.get("library_id", ""))
    if library_id == -1:
        return jsonify({"message": "library_id 不合法"}), 400
    ensure_defaults()
    if library_id is not None:
        ensure_defaults(library_id)

    items = []
    for key, item in DEFAULT_SETTINGS.items():
        scoped = _scoped_key(key, library_id)
        setting = SystemSetting.query.filter_by(key=scoped).first()
        if not setting:
            setting = SystemSetting.query.filter_by(key=key).first()
        items.append(
            {
                "key": key,
                "value": setting.value if setting else item["value"],
                "description": item["description"],
            }
        )
    return jsonify(
        items
    )


@settings_bp.put("")
@admin_required
def update_settings():
    library_id = _parse_library_id(request.args.get("library_id", ""))
    if library_id == -1:
        return jsonify({"message": "library_id 不合法"}), 400
    ensure_defaults()
    if library_id is not None:
        ensure_defaults(library_id)
    data = request.get_json() or {}
    if not isinstance(data, dict):
        return jsonify({"message": "参数格式错误"}), 400

    for key, value in data.items():
        scoped = _scoped_key(key, library_id)
        setting = SystemSetting.query.filter_by(key=scoped).first()
        if not setting:
            continue
        setting.value = str(value).strip()
    db.session.commit()
    return jsonify({"message": "系统设置已保存"})
