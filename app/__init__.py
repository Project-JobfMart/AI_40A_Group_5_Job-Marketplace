
from flask import Flask, redirect, url_for


def create_app():
    app = Flask(__name__)

    app.secret_key = "jobmart_secret_key"

    from app.routes.auth_routes import auth_bp

    app.register_blueprint(auth_bp)

    @app.route("/")
    def home():
        return "Welcome to JobMart!"

    return app
