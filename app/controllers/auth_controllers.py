import re
from app.models.user import User


class AuthController:
    ROLES = ["jobseeker", "employer", "admin"]



    @staticmethod
    def login(data):
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""
        role = data.get("role") or ""
        remember = bool(data.get("remember", False))

        if not email or not password or not role:
            return {"error": "Email, password and role are required."}, 400
        if role not in AuthController.ROLES:
            return {"error": "Invalid role."}, 400

        user = User.get_by_email(email)
        if (
            not user
            or not User.verify_password(password, user["password_hash"])
            or user["role"] != role
        ):
            return {
                "error": "Invalid email, password, or account type."
            }, 401

        return {
            "message": "Login successful.",
            "user_id": user["id"],
            "role": user["role"],
            "remember": remember,
            "redirect": "/dashboard"
        }, 200

    @staticmethod
    def current_user(user_id):
        user = User.get_by_id(user_id)
        if not user:
            return {"error": "User not found."}, 401
        return {"user": user}, 200