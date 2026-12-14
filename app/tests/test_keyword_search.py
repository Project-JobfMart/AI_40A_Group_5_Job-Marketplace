import pytest
from flask import Flask

from app.controllers.search_controller import SearchController
from app.routes.search_routes import SearchRoutes


class FakeModel:
    def search(self, keyword, limit, offset):
        jobs = [{"id": 1, "title": "Python Developer", "location": "Kathmandu"}]
        return [j for j in jobs if keyword.lower() in j["title"].lower()]


@pytest.fixture
def client():
    app = Flask(__name__)
    controller = SearchController(FakeModel())
    app.register_blueprint(SearchRoutes(controller).blueprint)
    return app.test_client()


@pytest.mark.parametrize("query,status,count", [
    ("python", 200, 1),
    ("chef", 200, 0),
])
def test_search(client, query, status, count):
    response = client.get(f"/api/jobs/search?q={query}")
    assert response.status_code == status
    assert len(response.get_json()["results"]) == count


@pytest.mark.parametrize("query", ["", "a", "x" * 101])
def test_invalid_keyword(client, query):
    assert client.get(f"/api/jobs/search?q={query}").status_code == 400
