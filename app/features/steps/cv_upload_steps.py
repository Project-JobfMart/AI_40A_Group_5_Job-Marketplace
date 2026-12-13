import tempfile
from io import BytesIO

from behave import given, then, when
from flask import Flask

from app.controllers.cv_controller import CVController
from app.routes.cv_routes import CVRoutes


class FakeModel:
    def save(self, *args):
        return 1


@given("a logged in candidate")
def logged_in(context):
    app = Flask("app")
    app.secret_key = "test"
    controller = CVController(FakeModel(), tempfile.mkdtemp())
    app.register_blueprint(CVRoutes(controller).blueprint)
    context.client = app.test_client()
    with context.client.session_transaction() as s:
        s["user_id"] = 7


@when('they upload "{name}"')
def upload(context, name):
    context.response = context.client.post(
        "/api/cv", data={"cv": (BytesIO(b"%PDF-1.4"), name)}
    )


@then("the response status is {status:d}")
def check(context, status):
    assert context.response.status_code == status
