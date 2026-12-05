from app.routes.auth_routes import AuthRoutes


def register_routes(app):
    """Register application blueprints."""
    app.register_blueprint(AuthRoutes().register())