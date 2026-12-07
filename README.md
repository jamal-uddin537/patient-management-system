# Patient Management System

A beginner-friendly FastAPI and Streamlit learning project inspired by the CampusX FastAPI course. All included people and cities are fictional. No paid APIs are used.

## Features

- JSON-backed create, read, update, delete and sorting operations.
- Pydantic validation, automatically calculated BMI and adult BMI categories.
- Streamlit dashboard, forms, search, sorting and deletion confirmation.
- Swagger UI, isolated pytest tests and a beginner walkthrough in `LEARNING_GUIDE.md`.

## Installation in VS Code

Use Python 3.13 (the tested version). Open this folder using **File → Open Folder**, then **Terminal → New Terminal**.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run_local.py
```

1. `python -m venv .venv` creates an isolated Python environment in `.venv`.
2. `Activate.ps1` makes this terminal use that environment.
3. `python -m pip install -r requirements.txt` installs the listed libraries.
4. `python run_local.py` starts the backend and frontend. Press Ctrl+C to stop both.

If activation is unavailable, use `.\.venv\Scripts\python.exe` instead of `python`; no execution-policy change is necessary.

Open **http://127.0.0.1:8501** for the app and **http://127.0.0.1:8000/docs** for Swagger.

### Prepared Windows environment on the original computer

Direct Python writes under Documents failed during setup. A dedicated environment was prepared at `%LOCALAPPDATA%\PatientManagementSystem\.venv`. From this project's VS Code terminal:

```powershell
& "$env:LOCALAPPDATA\PatientManagementSystem\.venv\Scripts\python.exe" run_local.py
```

This runs the source in this folder, but keeps editable demo data at `%LOCALAPPDATA%\PatientManagementSystem\patients.json`. The included `data/patients.json` remains the fictional starter fixture. The launcher copies it only on first run, preserving subsequent changes. On other operating systems, the launcher uses `~/.local/share/PatientManagementSystem`.

### Run each server separately

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In a second activated terminal:

```powershell
python -m streamlit run frontend.py
```

Uvicorn serves the API; Streamlit serves the interface. This separate-server mode uses `data/patients.json` by default. Set `PATIENT_DATA_FILE` to another writable JSON path if necessary. The frontend reads `PATIENT_API_URL` (default `http://127.0.0.1:8000`). Use a single backend process: the JSON lock does not coordinate separate processes.

## Architecture

```text
Browser → Streamlit frontend → HTTP requests → FastAPI → Pydantic → JSON file
```

```text
backend/main.py       Models, routes and small JSON storage helpers
frontend.py           Streamlit screens and HTTP client
data/patients.json    Fictional starter records
tests/test_api.py     Backend tests using temporary data files
tests/test_frontend.py  Frontend interaction tests
run_local.py          Starts and stops both local servers
requirements.txt     Tested direct library versions
LEARNING_GUIDE.md     Explanations, examples and Swagger exercises
TEST_RESULTS.md       Actual executed checks and limitations
```

## API

| Method | Endpoint | Purpose | Success |
|---|---|---|---|
| GET | `/` | Welcome message | 200 |
| GET | `/view` | All patients as a list | 200 |
| GET | `/view/{patient_id}` | One patient | 200 |
| POST | `/create` | Create a patient | 201 |
| PUT | `/update/{patient_id}` | Replace all editable details | 200 |
| DELETE | `/delete/{patient_id}` | Delete a patient; empty response | 204 |
| GET | `/sort?sort_by=bmi&order=desc` | Sorted patient list | 200 |

Sorting supports `patient_id`, `name`, `city`, `age`, `height`, `weight`, and `bmi`. Order is `asc` or `desc`. Text sorting ignores case.

Create request:

```json
{"patient_id":"P003","name":"Taylor Fiction","city":"Demo City","age":30,"gender":"Other","height":2.0,"weight":80.0}
```

The response includes `bmi: 20.0` and `bmi_classification: "Healthy weight"`. PUT uses the same body **without** `patient_id`; all six editable fields are required. IDs are case-sensitive and cannot change in an update. Do not send calculated fields in a request.

IDs contain 1–40 letters, digits, underscores or hyphens. Names/cities must contain 1–100 nonblank characters. Ages are integer values from 0–120. Height must be greater than 0 and at most 3 meters; weight greater than 0 and at most 700 kilograms. These upper bounds are application input limits, not medical recommendations. Gender options are Female, Male, Other and Prefer not to say.

Errors: `404` missing record, `409` duplicate ID, `422` invalid request, `500` unreadable/unwritable storage. Corrupt storage is not silently replaced. A temporary file and atomic replacement reduce partial-write risk; a lock serializes requests within one server process.

## Tests

```powershell
python -m pytest -q -p no:cacheprovider
```

Pytest discovers functions beginning with `test_`. Backend tests use temporary files and do not touch the demo data. Frontend tests mock HTTP responses and inspect the actual Streamlit app. See `TEST_RESULTS.md` for executed results; the command above is an instruction, not a claim that a future run passed.

## BMI and scope

BMI = weight in kilograms / height in meters squared. Display is rounded to two decimals; classification uses the unrounded value. For adults aged 20 and above: below 18.5 Underweight; 18.5 to below 25 Healthy weight; 25 to below 30 Overweight; 30 and above Obesity. Under-20 records display BMI but no adult classification. BMI is a simplified screening measure, **not a medical diagnosis**. [CDC explanation](https://www.cdc.gov/bmi/adult-calculator/bmi-categories.html).

This is a local learning demo, not a clinical records system. It has no authentication and should contain fictional data only. Publishing the source repository does not deploy the running application. Keep both services bound to localhost.

References: [FastAPI testing](https://fastapi.tiangolo.com/tutorial/testing/), [Pydantic fields](https://pydantic.dev/docs/validation/latest/concepts/fields/).
