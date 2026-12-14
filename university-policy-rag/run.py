import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    api = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1"],
        cwd=root,
    )
    try:
        api.wait(timeout=3)
        sys.exit("API exited during startup. Check port 8000 and dependencies.")
    except subprocess.TimeoutExpired:
        try:
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "streamlit",
                    "run",
                    "frontend/streamlit_app.py",
                    "--server.address=127.0.0.1",
                    "--browser.gatherUsageStats=false",
                ],
                cwd=root,
                check=True,
            )
        finally:
            api.terminate()
            api.wait()
