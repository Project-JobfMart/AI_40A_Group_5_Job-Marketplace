from app import create_app
from app.routes.filter_routes import register_filter_routes

app = create_app()
register_filter_routes(app)

if __name__ == "__main__":
    app.run(debug=True)
    