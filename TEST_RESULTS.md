# Executed verification

Date: 2026-12-07. Platform: Windows, Python 3.13.11.

## Automated tests

Command: `python -m pytest -q -p no:cacheprovider`

Actual final output: `49 passed, 1 warning in 3.05s`.

The 44 backend cases passed before frontend implementation. The first combined run produced 48 passes and one Streamlit cold-start timeout at the default three-second limit. After increasing the frontend test timeout to 15 seconds, all 49 passed. The warning comes from Starlette deprecating its HTTPX-based TestClient integration; it does not indicate a failed test.

## Live Swagger UI

Every requested endpoint was executed using Try it out and Execute against the running Uvicorn service:

| Endpoint | Actual result |
|---|---|
| GET `/` | 200, welcome message |
| POST `/create` | 201, temporary fictional patient, BMI 20 |
| GET `/view` | 200, starter patients plus test patient |
| GET `/view/{patient_id}` | 200, matching test patient |
| PUT `/update/{patient_id}` | 200, BMI recalculated to 30.86 |
| GET `/sort` | 200, ascending BMI order |
| DELETE `/delete/{patient_id}` | 204, empty body |

The test patient was deleted. Invalid-input and error cases were exercised by pytest rather than manually repeated in Swagger.

## Frontend

The running frontend was inspected in a browser. It displayed two fictional starter patients, two cities, average BMI 23.15, a populated table, sidebar navigation and the BMI screening notice. Streamlit AppTest separately exercised all screens and create/search/update/delete interactions using mocked HTTP responses. These mocked tests are not claimed as live end-to-end form submissions.

## Environment

Python and pip ran successfully in the dedicated LocalAppData virtual environment. Both servers started successfully through `run_local.py` and served localhost. Direct Python writes under Documents failed, so runtime data is stored under the application's LocalAppData directory. No Windows security settings were changed.

## Limits

The JSON storage design supports one backend process. No clinical use, authentication, multi-process storage coordination, cloud deployment, or load testing is claimed. A public GitHub repository publishes source, not a hosted running service.
