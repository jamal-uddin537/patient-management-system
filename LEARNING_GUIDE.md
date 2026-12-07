# Learn the project step by step

## 1. Environment

Python runs our code. A virtual environment is a private collection of libraries for one project. `pip` installs those libraries. VS Code is the editor; its terminal runs commands. Git tracks versions; GitHub hosts a copy online. A public repository exposes its tracked source files to everyone, but does not run the app.

See the README for commands. The `-m` option tells Python to run a module (an importable collection of Python code). `-r requirements.txt` tells pip to read the package list from a file. A directory beginning with a dot, such as `.venv`, is conventionally used for supporting configuration or tools. `.gitignore` excludes virtual environments, bytecode, test caches and secrets from Git.

## 2. Models: `backend/main.py`

Read the file from top to bottom:

| Statement or construct | Explanation |
|---|---|
| `import json` | Loads functions for converting Python dictionaries to/from JSON text. |
| `import os` | Provides environment variables, which are settings supplied outside code. |
| `Path` | Represents file paths without manually joining separators. |
| `RLock` | A reentrant lock: only one thread enters the protected storage operation at a time. |
| `Annotated` | Attaches validation metadata to a type. |
| `Literal` | Restricts a value to the exact listed choices. |
| `FastAPI` | Creates the web application and registers routes. |
| `HTTPException` | Stops a request with a chosen error status and message. |
| `Response` | Builds an HTTP response, including a deliberately empty 204 response. |
| `BaseModel` | Pydantic's base class for validated data objects. |
| `ConfigDict` | Specifies validation options. |
| `Field` | Adds limits such as minimum height or maximum age. |
| `PatientID` | A reusable string type restricted by a regular expression. |
| `^[A-Za-z0-9_-]{1,40}$` | Allows only 1–40 letters, digits, underscores or hyphens, covering the entire ID. |
| `Text` | A reusable nonempty text type limited to 100 characters. |
| `class PatientDetails(BaseModel)` | Defines the editable patient fields. A class is a template for objects. |
| `extra="forbid"` | Rejects fields the API does not recognize. |
| `str_strip_whitespace=True` | Removes leading/trailing spaces before validation. |
| `allow_inf_nan=False` | Rejects non-finite numbers such as infinity. |
| `name: Text`, `city: Text` | Require validated text. |
| `age: Annotated[int, ...]` | Requires an integer from 0 to 120; strict mode also rejects booleans and strings. |
| `gender: Gender` | Requires one of the four defined choices. |
| `height`, `weight` | Require positive numbers within the documented application limits. |
| `class Patient(PatientDetails)` | Inheritance reuses all detail fields, then adds the ID and calculated values. |
| `@computed_field` | Includes a calculated property in serialized responses. |
| `@property` | Lets a method be read like a field, such as `patient.bmi`. |
| `self` | Refers to the particular patient object. |
| `self.height**2` | Squares the height; `**` is exponentiation. |
| `round(..., 2)` | Rounds display BMI to two decimal places. |
| `if self.age < 20` | Avoids applying adult categories to younger patients. |
| The following `if`/`return` lines | Compare unrounded BMI against category boundaries and return the matching label. |

Pydantic validates incoming data before a route runs. A decorator is a line beginning with `@` that changes or registers the function below it. A type hint describes the intended kind of value; FastAPI also uses it to validate requests and generate documentation.

## 3. Storage and routes

`create_app(data_path=None)` is a factory: it creates an independent app. Tests pass a temporary file path, while normal runs choose an environment setting or the starter JSON location. This keeps tests away from real demo records.

`FastAPI(...)` sets the title, version and description shown in Swagger. `path = ...` chooses storage. `lock = RLock()` protects each read-modify-write operation in this one server process.

The nested `read()` helper returns `{}` if storage does not yet exist. Otherwise `read_text` reads UTF-8 text, `json.loads` parses it, and `Patient.model_validate` checks every record. A dictionary comprehension creates the ID-to-patient mapping. The next check ensures each dictionary key matches its record's ID. `try`/`except` catches malformed or unreadable data and turns it into a clear 500 error. It never silently replaces corrupt data with an empty list.

`save()` constructs a temporary path, ensures the parent directory exists, and calls `model_dump` to convert validated objects into dictionaries. `exclude` leaves out calculated fields; they are recalculated on the next read. `json.dumps(..., indent=2)` produces readable JSON. `write_text` writes the entire new document. `replace` swaps that finished file into place. An `OSError` means a filesystem problem and becomes a 500 response.

`find()` checks membership with `not in`; it raises a 404 for a missing identifier or returns the patient.

Each route has a decorator containing its HTTP method and path. A route is the function that handles a matching web request. `response_model` tells FastAPI how to validate/document the returned data. `with lock:` holds the lock until that block ends, including on an error.

- `welcome()` returns a Python dictionary, which FastAPI serializes to JSON.
- `view_all()` returns a list of all dictionary values.
- `view_patient(patient_id)` receives a **path parameter**, the value substituted into `{patient_id}`.
- `create_patient(patient)` receives a **request body**, JSON sent by the client. It checks for duplicates, adds the model, saves, then returns 201.
- `update_patient(patient_id, details)` validates a full replacement body, confirms the patient exists, creates a fresh model with the same ID, saves and returns it. `**details.model_dump()` expands dictionary keys into named arguments. Rebuilding the model recalculates BMI.
- `delete_patient(patient_id)` validates existence, uses `del` to remove the entry, saves and returns 204 with no response body.
- `sort_patients(sort_by, order)` uses **query parameters**, written after `?` in a URL. Its nested `key()` chooses the value to sort by, using `getattr`. `casefold()` makes text comparison ignore letter case. `sorted(..., reverse=...)` creates the sorted list without changing stored data.
- `return app` returns the configured application. `app = create_app()` supplies the object Uvicorn imports.

An HTTP status is a numeric outcome: 200 success, 201 created, 204 success with no body, 404 not found, 409 conflict, 422 invalid data, 500 server/storage problem. CRUD means Create, Read, Update and Delete. PUT here means full replacement of the editable details; it is not a partial-update endpoint.

## 4. Run and test the backend

`python -m uvicorn backend.main:app` means: run Uvicorn, import `backend/main.py`, and serve its `app` object. `127.0.0.1` means this computer only. A port distinguishes services: this project uses 8000 for the API and 8501 for Streamlit.

Open `/docs`. Expand an endpoint, click **Try it out**, enter parameters/body and click **Execute**. Swagger shows the actual request URL, status and response.

| Exercise | Expected result | Observed in this build |
|---|---|---|
| GET `/` | 200 welcome message | 200 |
| POST `/create`, ID `SWAGGER_TEST`, height 2, weight 80 | 201, BMI 20 | 201, BMI 20 |
| GET `/view` | 200, list contains the new record | Confirmed |
| GET `/view/SWAGGER_TEST` | 200, same record | Confirmed |
| PUT details with height 1.8 and weight 100 | 200, BMI 30.86 | Confirmed |
| GET `/sort` | 200, ascending BMI | Confirmed |
| DELETE `/delete/SWAGGER_TEST` | 204, empty response | Confirmed |

The temporary test record was removed. The two starter records remain. Repeat the exercises with your own fictional ID. To explore failures, send height zero, omit a name, use a duplicate ID or look up a missing ID. Automated tests verified these cases; do not confuse an example response in Swagger's schema section with the actual **Server response**.

## 5. Frontend: `frontend.py`

`requests` is the Python HTTP client. `streamlit as st` gives Streamlit a shorter name. `quote` safely encodes an ID as part of a URL. `API` reads the backend address. `GENDERS` supplies matching form choices. `set_page_config` sets the tab title, icon and layout.

The `request(method, path, **kwargs)` helper joins the API address and path. `timeout=10` prevents an unreachable backend from hanging indefinitely. A `RequestException` displays a connection message. Non-success status codes are decoded into a readable message; Pydantic's list of errors is joined with the field location and message. A successful deletion returns `{}` because there is no JSON body; other successes call `.json()`. `None` consistently means failure.

`patient_form(patient=None)` handles both creation and editing. `current = patient or {}` chooses existing values or defaults. `with st.form` batches input until submission. `st.columns(2)` arranges fields side by side. Text inputs capture strings, number inputs capture numbers and a selectbox chooses gender. `form_submit_button` becomes true on submission. The payload dictionary contains six editable fields. Creation also adds the new ID; editing sends PUT to the selected ID. A successful response shows confirmation, BMI and classification. All authoritative BMI calculation remains in the backend.

The sidebar's radio control selects a screen. Streamlit reruns the script when users interact; the selected widget values are retained. The `if`/`elif` blocks render only the selected screen:

- Dashboard requests the patient list, computes counts and average BMI, and displays a table.
- Add patient uses the shared form.
- View all displays the returned list or an empty-state message.
- Search uses its own form and renders the fetched record and BMI.
- Update fetches current records, builds ID choices and uses the shared form with existing values.
- Delete shows the selected record and requires a checkbox before enabling the delete button.
- Sort passes two query parameters to the backend and displays its returned order.

`st.metric` is a prominent number, `st.dataframe` is an interactive table, `st.json` shows structured data, and `st.success`, `st.error`, `st.info` are notifications. Comprehensions build sets, dictionaries or lists concisely. A lambda is a short unnamed function used to format patient choices.

## 6. Automated tests

`TestClient` calls the FastAPI application in-process without starting Uvicorn. A **fixture** is reusable test setup; pytest's `tmp_path` supplies an isolated temporary directory. `assert` fails if its condition is false. `parametrize` runs the same test for several input values. This suite checks CRUD, duplicate/missing IDs, invalid inputs, every sorting field in both directions, BMI boundaries, persistence, corruption protection and documentation.

Streamlit's `AppTest` renders and interacts with the real Python frontend. `patch("requests.request")` replaces network calls with controlled fake responses so frontend failures can be tested independently. `Mock` supplies response attributes. The tests exercise page navigation, forms, success/error notifications, deletion confirmation, offline behavior and empty records. They are not a substitute for the live Swagger/browser checks, which were also performed.

The first frontend run exceeded the default 3-second cold-start timeout. The test now allows 15 seconds. The final run completed with 49 passing tests. There is one upstream HTTPX deprecation warning; it does not fail the tests. Exact results are in `TEST_RESULTS.md`.

## 7. Local launcher: `run_local.py`

Imports provide paths, file copying, child processes, the current Python executable and a short monitoring delay. `ROOT` locates this project independent of the terminal directory. `main()` chooses a writable user-local runtime directory and creates it. It copies starter data only when the runtime file is absent. The environment dictionary supplies that path to the backend.

Each `Popen` starts a server using `sys.executable`, ensuring both use the same installed libraries. `cwd=ROOT` ensures imports resolve from this project. The printed URLs tell you where to browse. The `while` loop checks whether both processes are alive. Ctrl+C raises `KeyboardInterrupt`. The `finally` block terminates running children and waits for their exit. The `if __name__ == "__main__"` guard runs `main()` only when executing this file directly.

## 8. Next learning exercises

Read the code alongside this guide, then try adding a new sortable field, writing a failing test first, or improving a form label. Keep using fictional data. Authentication, databases, Docker and deployment are intentionally outside this version.
