from pathlib import Path
from unittest.mock import Mock, patch

import requests
from streamlit.testing.v1 import AppTest

FRONTEND = str(Path(__file__).resolve().parents[1] / "frontend.py")
PATIENT = dict(patient_id="P001", name="Alex Example", city="Demo City", age=28,
               gender="Other", height=1.75, weight=70.0, bmi=22.86,
               bmi_classification="Healthy weight")


def response(data, status=200):
    return Mock(ok=status < 400, status_code=status, json=lambda: data)


def test_dashboard_and_pages():
    with patch("requests.request", return_value=response([PATIENT])) as http:
        app = AppTest.from_file(FRONTEND, default_timeout=15).run()
        assert not app.exception
        assert app.metric[0].value == "1"
        for page in ["View all", "Sort records", "Update patient", "Delete patient"]:
            app.sidebar.radio[0].set_value(page).run()
            assert not app.exception
        assert app.button[0].disabled


def test_add_patient():
    with patch("requests.request", return_value=response([PATIENT])) as http:
        app = AppTest.from_file(FRONTEND, default_timeout=15).run()
        app.sidebar.radio[0].set_value("Add patient").run()
        app.text_input[0].set_value("P003")
        app.text_input[1].set_value("Taylor Fiction")
        app.text_input[2].set_value("Demo City")
        http.return_value = response({**PATIENT, "patient_id": "P003"}, 201)
        app.button[0].click().run()
        assert not app.exception
        assert app.success[0].value == "Patient created."
        assert http.call_args.args[0] == "POST"
        assert http.call_args.kwargs["json"]["patient_id"] == "P003"


def test_search_and_errors():
    with patch("requests.request", return_value=response([PATIENT])) as http:
        app = AppTest.from_file(FRONTEND, default_timeout=15).run()
        app.sidebar.radio[0].set_value("Search patient").run()
        app.text_input[0].set_value("P001")
        http.return_value = response(PATIENT)
        app.button[0].click().run()
        assert not app.exception
        assert app.metric[0].value == "22.86"
        http.return_value = response({"detail": "Patient not found"}, 404)
        app.button[0].click().run()
        assert "404" in app.error[0].value


def test_update_and_delete():
    def fake_request(method, url, **kwargs):
        if method == "PUT":
            return response({**PATIENT, **kwargs["json"]})
        if method == "DELETE":
            return response(None, 204)
        return response([PATIENT])

    with patch("requests.request", side_effect=fake_request) as http:
        app = AppTest.from_file(FRONTEND, default_timeout=15).run()
        app.sidebar.radio[0].set_value("Update patient").run()
        app.text_input[0].set_value("Updated Fiction")
        app.button[0].click().run()
        assert not app.exception
        assert app.success[0].value == "Patient updated."
        app.sidebar.radio[0].set_value("Delete patient").run()
        app.checkbox[0].check().run()
        app.button[0].click().run()
        assert not app.exception
        assert app.success
        assert any(call.args[0] == "DELETE" for call in http.call_args_list)


def test_offline_and_empty():
    with patch("requests.request", side_effect=requests.ConnectionError):
        app = AppTest.from_file(FRONTEND, default_timeout=15).run()
        assert not app.exception
        assert "Cannot reach" in app.error[0].value
    with patch("requests.request", return_value=response([])):
        app = AppTest.from_file(FRONTEND, default_timeout=15).run()
        assert app.metric[0].value == "0"
        app.sidebar.radio[0].set_value("Delete patient").run()
        assert app.info
