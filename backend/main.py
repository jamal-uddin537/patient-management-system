"""Local learning API. Use fictional data and one server process only."""
import json
import os
from pathlib import Path
from threading import RLock
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, computed_field

PatientID = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")]
Text = Annotated[str, Field(min_length=1, max_length=100)]
Gender = Literal["Female", "Male", "Other", "Prefer not to say"]


class PatientDetails(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)
    name: Text
    city: Text
    age: Annotated[int, Field(ge=0, le=120, strict=True)]
    gender: Gender
    height: Annotated[float, Field(gt=0, le=3)]
    weight: Annotated[float, Field(gt=0, le=700)]


class Patient(PatientDetails):
    patient_id: PatientID

    @computed_field
    @property
    def bmi(self) -> float:
        return round(self.weight / self.height**2, 2)

    @computed_field
    @property
    def bmi_classification(self) -> str:
        if self.age < 20:
            return "Not classified (under 20)"
        value = self.weight / self.height**2
        if value < 18.5:
            return "Underweight"
        if value < 25:
            return "Healthy weight"
        if value < 30:
            return "Overweight"
        return "Obesity"


def create_app(data_path: Path | None = None) -> FastAPI:
    app = FastAPI(title="Patient Management System", version="1.0.0",
                  description="Fictional data only. BMI is a simplified screening measure, not a medical diagnosis.")
    path = data_path or Path(os.environ.get("PATIENT_DATA_FILE", str(
        Path(__file__).resolve().parents[1] / "data" / "patients.json")))
    lock = RLock()

    def read() -> dict[str, Patient]:
        if not path.exists():
            return {}
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            patients = {key: Patient.model_validate(value) for key, value in raw.items()}
            if any(key != patient.patient_id for key, patient in patients.items()):
                raise ValueError("Mismatched patient ID")
            return patients
        except (OSError, ValueError, AttributeError, TypeError) as error:
            raise HTTPException(500, "Patient storage could not be read. Check the JSON file; it has not been overwritten.") from error

    def save(patients: dict[str, Patient]) -> None:
        # Replace only after the complete JSON document has been written.
        temporary = path.with_suffix(".tmp")
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            raw = {key: value.model_dump(exclude={"bmi", "bmi_classification"})
                   for key, value in patients.items()}
            temporary.write_text(json.dumps(raw, indent=2), encoding="utf-8")
            temporary.replace(path)
        except OSError as error:
            raise HTTPException(500, "Patient storage could not be saved. Check folder permissions.") from error

    def find(patients: dict[str, Patient], patient_id: str) -> Patient:
        if patient_id not in patients:
            raise HTTPException(404, f"Patient '{patient_id}' was not found.")
        return patients[patient_id]

    @app.get("/")
    def welcome():
        return {"message": "Welcome to the Patient Management System", "docs": "/docs"}

    @app.get("/view", response_model=list[Patient])
    def view_all():
        with lock:
            return list(read().values())

    @app.get("/view/{patient_id}", response_model=Patient)
    def view_patient(patient_id: PatientID):
        with lock:
            return find(read(), patient_id)

    @app.post("/create", response_model=Patient, status_code=201)
    def create_patient(patient: Patient):
        with lock:
            patients = read()
            if patient.patient_id in patients:
                raise HTTPException(409, "That patient ID already exists.")
            patients[patient.patient_id] = patient
            save(patients)
            return patient

    @app.put("/update/{patient_id}", response_model=Patient)
    def update_patient(patient_id: PatientID, details: PatientDetails):
        # PUT replaces all editable fields; the identifier stays unchanged.
        with lock:
            patients = read()
            find(patients, patient_id)
            patient = Patient(patient_id=patient_id, **details.model_dump())
            patients[patient_id] = patient
            save(patients)
            return patient

    @app.delete("/delete/{patient_id}", status_code=204)
    def delete_patient(patient_id: PatientID):
        with lock:
            patients = read()
            find(patients, patient_id)
            del patients[patient_id]
            save(patients)
            return Response(status_code=204)

    @app.get("/sort", response_model=list[Patient])
    def sort_patients(
        sort_by: Literal["patient_id", "name", "city", "age", "height", "weight", "bmi"] = "bmi",
        order: Literal["asc", "desc"] = "asc",
    ):
        with lock:
            def key(patient: Patient):
                value = getattr(patient, sort_by)
                return value.casefold() if isinstance(value, str) else value
            return sorted(read().values(), key=key, reverse=order == "desc")

    return app


app = create_app()
