import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


if __name__ == "__main__":
    repo_root = REPO_ROOT
    cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(repo_root / "ui" / "streamlit_app.py"),
    ]
    subprocess.run(cmd, cwd=repo_root, check=True)
