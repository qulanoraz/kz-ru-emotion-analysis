"""One-command demo without Docker: ML service (:8001) + backend and UI (:8000) + SQLite.

    python scripts/run_demo.py            # Ctrl+C stops both services
"""
import os
import pathlib
import subprocess
import sys
import time
import urllib.request
import webbrowser

ROOT = pathlib.Path(__file__).resolve().parents[1]


def wait(url: str, seconds: int = 60) -> None:
    for _ in range(seconds * 2):
        try:
            urllib.request.urlopen(url, timeout=2)
            return
        except OSError:
            time.sleep(0.5)
    sys.exit(f"{url} did not start")


def main() -> None:
    env = {**os.environ, "PYTHONUTF8": "1"}
    serve = [sys.executable, "-m", "uvicorn", "--log-level", "warning"]
    procs = [subprocess.Popen([*serve, "app.main:app", "--port", "8001"], cwd=ROOT / "ml-service", env=env),
             subprocess.Popen([*serve, "backend.app.main:app", "--port", "8000"], cwd=ROOT, env=env)]
    try:
        wait("http://127.0.0.1:8001/health")
        wait("http://127.0.0.1:8000/api/v1/health")
        print("\nUI:         http://127.0.0.1:8000\nAPI docs:   http://127.0.0.1:8000/docs"
              "\nML docs:    http://127.0.0.1:8001/docs\nDemo file:  demo/reviews_demo.csv\nStop:       Ctrl+C", flush=True)
        if "--no-browser" not in sys.argv:
            webbrowser.open("http://127.0.0.1:8000")
        while all(p.poll() is None for p in procs):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            p.wait(10)


if __name__ == "__main__":
    main()
