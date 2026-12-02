"""Train Rafiq's layer-1 understanding model and write the SHIPPED files (models/care, static/reports/care_nlu, data/care_model/dataset.csv).
    python scripts/train_care_nlu.py
The admin's "Retrain now" button writes to data/care_model/runtime/ instead, so a git pull on the server never conflicts."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import rafiq_nlu                                      # noqa: E402

if __name__ == "__main__":
    m = rafiq_nlu.train(ship=True)
    print(f"accuracy {m['accuracy']:.3f} | macro-F1 {m['macro_f1']:.3f} | {m['rows_total']} messages | crisis alert {m['safety']['shipped_crisis_gets_alert']}")
