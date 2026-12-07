import json
import pytest
from fastapi.testclient import TestClient
from backend.main import Patient, create_app


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(tmp_path / "patients.json"))


@pytest.fixture
def patient():
    return dict(patient_id="TEST1", name="Taylor Fiction", city="Demo City",
                age=30, gender="Other", height=2.0, weight=80.0)


def test_complete_crud(client, patient):
    assert client.get("/").status_code == 200
    assert client.get("/view").json() == []
    created = client.post("/create", json=patient)
    assert created.status_code == 201
    assert created.json()["bmi"] == 20
    assert created.json()["bmi_classification"] == "Healthy weight"
    assert client.get("/view/TEST1").json() == created.json()
    assert len(client.get("/view").json()) == 1
    assert client.post("/create", json=patient).status_code == 409
    details = {k: v for k, v in patient.items() if k != "patient_id"}
    details.update(height=1.8, weight=100)
    updated = client.put("/update/TEST1", json=details)
    assert updated.status_code == 200
    assert updated.json()["bmi"] == 30.86
    assert updated.json()["bmi_classification"] == "Obesity"
    deleted = client.delete("/delete/TEST1")
    assert deleted.status_code == 204 and deleted.content == b""
    assert client.get("/view").json() == []
    assert client.get("/view/TEST1").status_code == 404


@pytest.mark.parametrize("field,value", [
    ("height", 0), ("height", -1), ("height", 4), ("weight", 0),
    ("weight", -1), ("weight", 701), ("age", -1), ("age", 121),
    ("age", 2.5), ("age", True), ("name", "   "), ("city", ""),
    ("gender", "invalid"), ("patient_id", "bad id"), ("patient_id", ""),
    ("height", "NaN"), ("weight", "Infinity"), ("name", None),
])
def test_invalid_input(client, patient, field, value):
    patient[field] = value
    assert client.post("/create", json=patient).status_code == 422
    assert client.get("/view").json() == []


def test_missing_and_extra_fields(client, patient):
    del patient["name"]
    assert client.post("/create", json=patient).status_code == 422
    patient["name"] = "Example"
    patient["bmi"] = 10
    assert client.post("/create", json=patient).status_code == 422
    assert client.post("/create", content="not JSON", headers={"Content-Type": "application/json"}).status_code == 422


def test_missing_records(client, patient):
    details = {k: v for k, v in patient.items() if k != "patient_id"}
    assert client.get("/view/missing").status_code == 404
    assert client.put("/update/missing", json=details).status_code == 404
    assert client.delete("/delete/missing").status_code == 404


def test_invalid_update_does_not_change_data(client, patient):
    original = client.post("/create", json=patient).json()
    details = {k: v for k, v in patient.items() if k != "patient_id"}
    details["weight"] = -5
    assert client.put("/update/TEST1", json=details).status_code == 422
    assert client.put("/update/TEST1", json={"weight": 70}).status_code == 422
    assert client.get("/view/TEST1").json() == original


@pytest.mark.parametrize("field", ["patient_id", "name", "city", "age", "height", "weight", "bmi"])
@pytest.mark.parametrize("order", ["asc", "desc"])
def test_sort(client, patient, field, order):
    client.post("/create", json=patient)
    client.post("/create", json={**patient, "patient_id": "TEST2", "name": "Alex",
                                "city": "Another City", "age": 50, "height": 1.5, "weight": 90})
    response = client.get("/sort", params={"sort_by": field, "order": order})
    assert response.status_code == 200
    values = [p[field] for p in response.json()]
    assert values == sorted(values, key=lambda v: v.casefold() if isinstance(v, str) else v,
                            reverse=order == "desc")


def test_invalid_sort_and_path(client):
    assert client.get("/sort?sort_by=unknown").status_code == 422
    assert client.get("/sort?order=wrong").status_code == 422
    assert client.get("/view/bad%20id").status_code == 422


@pytest.mark.parametrize("bmi,category", [(18.49, "Underweight"), (18.5, "Healthy weight"),
                                         (25, "Overweight"), (30, "Obesity")])
def test_bmi_boundaries(patient, bmi, category):
    assert Patient(**{**patient, "height": 1, "weight": bmi}).bmi_classification == category


def test_child_not_classified(patient):
    assert Patient(**{**patient, "age": 12}).bmi_classification == "Not classified (under 20)"


def test_persistence_and_corruption(tmp_path, patient):
    path = tmp_path / "patients.json"
    first = TestClient(create_app(path))
    assert first.post("/create", json=patient).status_code == 201
    assert "bmi" not in json.loads(path.read_text())["TEST1"]
    second = TestClient(create_app(path))
    assert second.get("/view/TEST1").json()["name"] == patient["name"]
    path.write_text("broken JSON")
    assert second.get("/view").status_code == 500
    assert second.post("/create", json=patient).status_code == 500
    assert path.read_text() == "broken JSON"


def test_documentation(client):
    assert client.get("/docs").status_code == 200
    schema = client.get("/openapi.json").json()
    assert len(schema["paths"]) == 7
