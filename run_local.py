"""Start both servers, keeping writable demo data in a user-local directory."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent


def main():
    runtime = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".local" / "share"))) / "PatientManagementSystem"
    runtime.mkdir(parents=True, exist_ok=True)
    data = runtime / "patients.json"
    if not data.exists():
        shutil.copyfile(ROOT / "data" / "patients.json", data)
    env = {**os.environ, "PATIENT_DATA_FILE": str(data), "PYTHONDONTWRITEBYTECODE": "1"}
    processes = []
    try:
        processes.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app",
                                           "--host", "127.0.0.1", "--port", "8000"], cwd=ROOT, env=env))
        processes.append(subprocess.Popen([sys.executable, "-m", "streamlit", "run", "frontend.py",
                                           "--server.port", "8501"], cwd=ROOT, env=env))
        print("Frontend: http://127.0.0.1:8501 | Swagger: http://127.0.0.1:8000/docs", flush=True)
        print(f"Data: {data}\nPress Ctrl+C to stop both servers.", flush=True)
        while all(process.poll() is None for process in processes):
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopping servers...")
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
        for process in processes:
            process.wait(timeout=10)


if __name__ == "__main__":
    main()
