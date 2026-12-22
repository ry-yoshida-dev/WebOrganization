from fastapi.testclient import TestClient
from serve_example import build_app


def test_the_example_serves_the_chosen_account() -> None:
    client = TestClient(build_app())
    assert client.get("/api/organization/me").status_code == 401
    assert client.post("/demo/accounts/alice").status_code == 204
    assert client.get("/api/organization/me").json()["member"]["display_name"] == "Alice"
