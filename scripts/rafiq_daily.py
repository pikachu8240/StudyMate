"""Run Rafiq's daily loop from a PythonAnywhere scheduled task (Tasks tab, once a day):

    cd ~/StudyMate && python3 scripts/rafiq_daily.py

It does exactly what the first visit of the day does (agent/autopilot.py) and prints a one-line summary."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app as A  # noqa: E402

if __name__ == "__main__":
    print(A._autopilot_job(force="--force" in sys.argv))
