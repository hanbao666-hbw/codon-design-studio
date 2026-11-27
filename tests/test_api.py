"""REST 接口的集成测试。"""

from __future__ import annotations

import pytest

from server import create_app

PROTEIN = "MKTAYIAKQRQISFVKSHFSRQ"


@pytest.fixture()
def client(tmp_path):
    app = create_app(db_path=tmp_path / "test.db", serve_frontend=False)
    app.config.update(TESTING=True)
    with app.test_client() as test_client:
        yield test_client


def test_health(client) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_hosts(client) -> None:
    payload = client.get("/api/hosts").get_json()
    keys = {item["key"] for item in payload}
    assert {"ecoli_k12", "h_sapiens"} <= keys


def test_design_ok(client) -> None:
    response = client.post("/api/design", json={"protein": PROTEIN, "host": "ecoli_k12"})
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["feasible"] is True
    assert payload["nt"].endswith(("TAA", "TAG", "TGA"))
    assert payload["id"] > 0


def test_design_invalid_protein(client) -> None:
    response = client.post("/api/design", json={"protein": "MKTX"})
    assert response.status_code == 400
    assert response.get_json()["kind"] == "invalid_input"


def test_design_infeasible(client) -> None:
    response = client.post(
        "/api/design", json={"protein": "PP", "max_run": 2, "no_gc": True, "no_window": True}
    )
    assert response.status_code == 409
    assert response.get_json()["kind"] == "infeasible"


def test_history_roundtrip(client) -> None:
    created = client.post("/api/design", json={"protein": PROTEIN}).get_json()
    entries = client.get("/api/history").get_json()
    assert any(item["id"] == created["id"] for item in entries)
    detail = client.get(f"/api/history/{created['id']}").get_json()
    assert detail["nt"] == created["nt"]


def test_history_missing(client) -> None:
    assert client.get("/api/history/9999").status_code == 404


def test_validate_ok(client) -> None:
    created = client.post("/api/design", json={"protein": PROTEIN}).get_json()
    report = client.post(
        "/api/validate", json={"nt": created["nt"], "protein": PROTEIN}
    ).get_json()
    assert report["ok"] is True
    assert report["translation_ok"] is True
