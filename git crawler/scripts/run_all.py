import signal
import subprocess
import sys
import time
from pathlib import Path


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]

    api_cmd = [sys.executable, str(repo_root / "scripts" / "run_api.py")]
    ui_cmd = [sys.executable, str(repo_root / "scripts" / "run_ui.py")]

    api_proc = subprocess.Popen(api_cmd, cwd=repo_root)
    time.sleep(2)
    ui_proc = subprocess.Popen(ui_cmd, cwd=repo_root)

    print("Started FastAPI and Streamlit.")
    print("FastAPI: http://localhost:8000")
    print("Streamlit: http://localhost:8501")
    print("Press Ctrl+C to stop both.")

    def shutdown(*_: object) -> None:
        for proc in (ui_proc, api_proc):
            if proc.poll() is None:
                proc.terminate()
        for proc in (ui_proc, api_proc):
            if proc.poll() is None:
                proc.kill()

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    try:
        while True:
            if api_proc.poll() is not None:
                raise RuntimeError("FastAPI process exited unexpectedly.")
            if ui_proc.poll() is not None:
                raise RuntimeError("Streamlit process exited unexpectedly.")
            time.sleep(1)
    finally:
        shutdown()


if __name__ == "__main__":
    main()
