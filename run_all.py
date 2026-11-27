"""Run the whole project with one command:   python3 run_all.py

It reads online_retail_II.xlsx, cleans it, answers the five research gaps and
writes every table and chart into the "outputs" folder.
"""
import importlib
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEEDED = {"pandas": (1, 5), "numpy": (1, 23), "scipy": (1, 9),
          "sklearn": (1, 2), "matplotlib": (3, 6), "openpyxl": (3, 1)}


def _packages_ok():
    for name, minimum in NEEDED.items():
        try:
            module = importlib.import_module(name)
            version = tuple(int(x) for x in module.__version__.split(".")[:2])
        except Exception:  # missing or broken package
            return False
        if version < minimum:
            return False
    return True


def ensure_environment():
    """Install missing packages into a private folder (.venv). Nothing else changes."""
    if sys.version_info < (3, 9):
        sys.exit("Python 3.9 or newer is needed. Download it from python.org and run again.")
    if _packages_ok():
        return
    if os.environ.get("DEMAND_PROJECT_IN_VENV"):
        sys.exit("Packages could not be installed. Check your internet connection, "
                 "delete the .venv folder and run again.")
    venv_dir = HERE / ".venv"
    venv_python = venv_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    print("First run: installing the required packages (needs internet, a few minutes)...", flush=True)
    if not venv_python.exists():
        subprocess.check_call([sys.executable, "-m", "venv", str(venv_dir)])
    subprocess.check_call([str(venv_python), "-m", "pip", "install", "-q", "--upgrade", "pip"])
    subprocess.check_call([str(venv_python), "-m", "pip", "install", "-q", "-r",
                           str(HERE / "requirements.txt")])
    env = dict(os.environ, DEMAND_PROJECT_IN_VENV="1")
    sys.exit(subprocess.call([str(venv_python), str(Path(__file__).resolve())], env=env))


if __name__ == "__main__":
    ensure_environment()
    sys.path.insert(0, str(HERE))
    from src.pipeline import main
    main(HERE)
