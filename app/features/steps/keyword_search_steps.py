from behave import given, then, when
from flask import Flask

from app.controllers.search_controller import SearchController
from app.routes.search_routes import SearchRoutes


@given('a job titled "{title}"')
def job(context, title):
    class FakeModel:
        def search(self, keyword, limit, offset):
            return [{"title": title}] if keyword.lower() in title.lower() else []

    app = Flask("app")
    app.register_blueprint(SearchRoutes(SearchController(FakeModel())).blueprint)
    context.client = app.test_client()


@when('the user searches for "{keyword}"')
def search(context, keyword):
    context.response = context.client.get("/api/jobs/search", query_string={"q": keyword})


@then("{count:d} job is returned")
def check(context, count):
    assert len(context.response.get_json()["results"]) == count
