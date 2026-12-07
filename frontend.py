"""Run with: python -m streamlit run frontend.py"""
import os
from urllib.parse import quote

import requests
import streamlit as st

API = os.environ.get("PATIENT_API_URL", "http://127.0.0.1:8000").rstrip("/")
GENDERS = ["Female", "Male", "Other", "Prefer not to say"]
st.set_page_config(page_title="Patient Desk", page_icon="🩺", layout="wide")


def request(method, path, **kwargs):
    """Send an HTTP request; present readable errors instead of a traceback."""
    try:
        response = requests.request(method, API + path, timeout=10, **kwargs)
    except requests.RequestException:
        st.error("Cannot reach the backend. Start FastAPI on port 8000, then retry.")
        return None
    if not response.ok:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        if isinstance(detail, list):
            detail = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in detail)
        st.error(f"Request failed ({response.status_code}): {detail}")
        return None
    return {} if response.status_code == 204 else response.json()


def patient_form(patient=None):
    current = patient or {}
    with st.form("patient_form"):
        if not patient:
            patient_id = st.text_input("Patient ID", placeholder="P003", max_chars=40)
        left, right = st.columns(2)
        with left:
            name = st.text_input("Name", value=current.get("name", ""), max_chars=100)
            city = st.text_input("City", value=current.get("city", ""), max_chars=100)
            age = st.number_input("Age (years)", 0, 120, int(current.get("age", 25)))
        with right:
            gender = st.selectbox("Gender", GENDERS, index=GENDERS.index(current.get("gender", "Prefer not to say")))
            height = st.number_input("Height (meters)", 0.01, 3.0, float(current.get("height", 1.70)), step=0.01)
            weight = st.number_input("Weight (kilograms)", 0.01, 700.0, float(current.get("weight", 65)), step=0.1)
        st.caption("BMI and its classification are calculated by the backend when you save.")
        submitted = st.form_submit_button("Save changes" if patient else "Add patient", type="primary")
    if submitted:
        payload = dict(name=name, city=city, age=age, gender=gender, height=height, weight=weight)
        if patient:
            result = request("PUT", "/update/" + quote(patient["patient_id"], safe=""), json=payload)
        else:
            result = request("POST", "/create", json={"patient_id": patient_id.strip(), **payload})
        if result is not None:
            st.success("Patient updated." if patient else "Patient created.")
            st.metric("BMI", result["bmi"])
            st.caption(result["bmi_classification"])


st.sidebar.title("🩺 Patient Desk")
st.sidebar.caption("A FastAPI learning project")
page = st.sidebar.radio("Navigation", ["Dashboard", "Add patient", "View all", "Search patient", "Update patient", "Delete patient", "Sort records"])
st.sidebar.link_button("Open Swagger API docs", API + "/docs")
st.title(page)
st.caption("Fictional records only · BMI is a simplified screening measure, not a medical diagnosis.")

if page == "Add patient":
    patient_form()
elif page == "Search patient":
    with st.form("search"):
        patient_id = st.text_input("Patient ID")
        search = st.form_submit_button("Search")
    if search and patient_id.strip():
        result = request("GET", "/view/" + quote(patient_id.strip(), safe=""))
        if result is not None:
            st.subheader(result["name"])
            st.metric("BMI", result["bmi"])
            st.caption(result["bmi_classification"])
            st.json(result)
else:
    records = request("GET", "/view")
    if records is not None:
        if page == "Dashboard":
            left, middle, right = st.columns(3)
            left.metric("Patients", len(records))
            middle.metric("Cities", len({p["city"].casefold() for p in records}))
            right.metric("Average BMI", round(sum(p["bmi"] for p in records) / len(records), 2) if records else "—")
            st.subheader("Patient overview")
            st.dataframe(records, hide_index=True, width="stretch")
            st.info("Adult categories are shown only for ages 20 and above. Under-20 records have no adult classification.")
        elif page == "View all":
            if records:
                st.dataframe(records, hide_index=True, width="stretch")
            else:
                st.info("No patients yet. Add a fictional patient to get started.")
        elif page == "Sort records":
            left, right = st.columns(2)
            field = left.selectbox("Sort by", ["bmi", "age", "height", "weight", "name", "city", "patient_id"])
            order = right.selectbox("Order", ["asc", "desc"])
            sorted_records = request("GET", "/sort", params={"sort_by": field, "order": order})
            if sorted_records is not None:
                st.dataframe(sorted_records, hide_index=True, width="stretch")
        elif not records:
            st.info("No patients available.")
        else:
            choices = {p["patient_id"]: p for p in records}
            selected = st.selectbox("Choose patient", list(choices), format_func=lambda key: f"{key} — {choices[key]['name']}")
            patient = choices[selected]
            if page == "Update patient":
                patient_form(patient)
            elif page == "Delete patient":
                st.json(patient)
                confirmed = st.checkbox("I confirm deletion of this fictional patient.", key="confirm_" + selected)
                if st.button("Delete patient", type="primary", disabled=not confirmed):
                    result = request("DELETE", "/delete/" + quote(selected, safe=""))
                    if result is not None:
                        st.success("Patient deleted. Choose another page to refresh the list.")
