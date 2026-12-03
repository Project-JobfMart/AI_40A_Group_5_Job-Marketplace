import os

from flask import Flask

from app.authz import current_role, get_role_menu
from app.routes import register_routes


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get(
        "SECRET_KEY",
        "development-only-change-this-secret-key",
    )
 #bbm
    @app.context_processor
    def role_context():
        role = current_role()
        return {
            "current_role": role,
            "role_menu": get_role_menu(role),
        }

    register_routes(app)
    return app
