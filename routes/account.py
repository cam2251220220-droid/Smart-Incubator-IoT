from flask import Blueprint, render_template, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash

import re

from database import get_db
from routes.auth import login_required

account_bp = Blueprint("account", __name__)


def valid_account_email(email):
    pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
    return bool(re.fullmatch(pattern, email))


@account_bp.route("/account")
@login_required
def account_page():
    return render_template("account.html")


# Lấy thông tin tài khoản
@account_bp.route("/api/account/profile", methods=["GET"])
@login_required
def get_profile():

    connection = get_db()

    user = connection.execute(
        """
        SELECT user_id, full_name, email, created_at
        FROM users
        WHERE user_id = ?
        """,
        (session["user_id"],)
    ).fetchone()

    connection.close()

    if not user:
        return jsonify({
            "success": False,
            "message": "Không tìm thấy tài khoản."
        }), 404

    return jsonify({
        "success": True,
        "user": dict(user)
    })


# Cập nhật họ tên và email
@account_bp.route("/api/account/profile", methods=["POST"])
@login_required
def update_profile():

    data = request.get_json(silent=True) or {}

    full_name = data.get("full_name", "").strip()
    email = data.get("email", "").strip().lower()

    if len(full_name) < 2:
        return jsonify({
            "success": False,
            "message": "Họ tên phải có ít nhất 2 ký tự."
        }), 400

    if not email or not valid_account_email(email):
        return jsonify({
            "success": False,
            "message": "Email không đúng định dạng."
        }), 400

    connection = get_db()

    existing_user = connection.execute(
        """
        SELECT user_id
        FROM users
        WHERE email = ? AND user_id != ?
        """,
        (email, session["user_id"])
    ).fetchone()

    if existing_user:
        connection.close()

        return jsonify({
            "success": False,
            "message": "Email này đã được sử dụng bởi tài khoản khác."
        }), 409

    connection.execute(
        """
        UPDATE users
        SET full_name = ?, email = ?
        WHERE user_id = ?
        """,
        (full_name, email, session["user_id"])
    )

    connection.commit()
    connection.close()

    # Cập nhật session sau khi sửa thông tin
    session["full_name"] = full_name
    session["email"] = email

    return jsonify({
        "success": True,
        "message": "Cập nhật thông tin tài khoản thành công.",
        "user": {
            "full_name": full_name,
            "email": email
        }
    })


# Đổi mật khẩu
@account_bp.route("/api/account/password", methods=["POST"])
@login_required
def change_password():

    data = request.get_json(silent=True) or {}

    current_password = data.get("current_password", "")
    new_password = data.get("new_password", "")
    confirm_password = data.get("confirm_password", "")

    if not current_password or not new_password or not confirm_password:
        return jsonify({
            "success": False,
            "message": "Vui lòng nhập đầy đủ thông tin mật khẩu."
        }), 400

    if len(new_password) < 8:
        return jsonify({
            "success": False,
            "message": "Mật khẩu mới phải có ít nhất 8 ký tự."
        }), 400

    if new_password != confirm_password:
        return jsonify({
            "success": False,
            "message": "Mật khẩu xác nhận không khớp."
        }), 400

    connection = get_db()

    user = connection.execute(
        """
        SELECT password_hash
        FROM users
        WHERE user_id = ?
        """,
        (session["user_id"],)
    ).fetchone()

    if not user:
        connection.close()

        return jsonify({
            "success": False,
            "message": "Không tìm thấy tài khoản."
        }), 404

    if not check_password_hash(user["password_hash"], current_password):
        connection.close()

        return jsonify({
            "success": False,
            "message": "Mật khẩu hiện tại không chính xác."
        }), 400

    if check_password_hash(user["password_hash"], new_password):
        connection.close()

        return jsonify({
            "success": False,
            "message": "Mật khẩu mới phải khác mật khẩu hiện tại."
        }), 400

    new_password_hash = generate_password_hash(new_password)

    connection.execute(
        """
        UPDATE users
        SET password_hash = ?
        WHERE user_id = ?
        """,
        (new_password_hash, session["user_id"])
    )

    connection.commit()
    connection.close()

    return jsonify({
        "success": True,
        "message": "Đổi mật khẩu thành công."
    })