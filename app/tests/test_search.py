import pytest


@pytest.mark.parametrize("q,count", [
    ("backend developer", 1), ("matching", 1), ("docker", 1), ("zzz", 0), ("%", 0),
])
def test_keyword_search(client, q, count):
    assert len(client.get("/api/jobs", query_string={"q": q}).json) == count
