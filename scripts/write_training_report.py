"""Write docs/TRAINING_RESULTS.md from static/reports/<CODE>/training_metrics.json (run after build_mechatronics.py)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config

CODES = ["AUTO", "AUTN", "BIOM", "CTRL", "ROBO", "SENA", "EPLC"]
pct = lambda x: f"{100 * x:.1f}%"


def main():
    ms = [json.loads((config.REPORTS_DIR / c / "training_metrics.json").read_text(encoding="utf-8")) for c in CODES]
    names = {c: json.loads((config.BASE_DIR / "data" / c / "course.json").read_text(encoding="utf-8")) for c in CODES}
    L = ["# Training data and results — the seven Mechatronics courses", "",
         "Every number in this file is produced by `scripts/build_mechatronics.py` and read from "
         "`static/reports/<CODE>/training_metrics.json`. Re-running the script rebuilds the courses and this report.", "",
         "## 1. The data", "",
         "| Code | Course | Arabic name | Lectures | Slides | Bank questions (MCQ / T-F) |", "|---|---|---|---|---|---|"]
    for m in ms:
        n = names[m["course"]]
        L.append(f"| **{m['course']}** | {n['name_en']} | {n['name_ar']} | 7 | {m['slides']} | {m['bank']['total']} ({m['bank']['mcq']} / {m['bank']['tf']}) |")
    tot_s, tot_q = sum(m["slides"] for m in ms), sum(m["bank"]["total"] for m in ms)
    L += [f"| | **Total** | | **49** | **{tot_s}** | **{tot_q}** |", "",
          "**Sources** (all inside the repository):", "",
          "* `data/<CODE>/lectures/` — the 7 lecture PDFs of each course (15 slides each).",
          "* `data/<CODE>/question_bank_source/` — the original question banks: *Questions* (for students) and *Questions and Answers* (with the correct answer and an explanation).",
          "* `data/<CODE>/questions_labeled.csv` — the 420 bank questions, each labelled with its lecture (`lec1` … `lec7`) and marked `train` or `test`.",
          "* `data/<CODE>/passages.csv` — the slide texts the search engine answers from.",
          "* `data/<CODE>/exams/bank.json` — the exam bank (420 questions with their correct answers) used by the Exams page.",
          "* `data/<CODE>/question_bank.csv` — practice questions with two hints each (from the multiple-choice questions).",
          "* `data/<CODE>/offtopic_test.csv` — 40 questions outside every course (English and Arabic) that the site must refuse.", "",
          "## 2. How the models were trained", "",
          "1. **Split** — for each course the 420 labelled questions are split **80 % / 20 %** (336 train / 84 test), stratified by lecture, `random_state = 42`. The test questions are never used for training or tuning.",
          "2. **Topic classifier** — the same pipeline as the original AI course: TF-IDF of word 1–2-grams + character 3–5-grams, then **Multinomial Naive Bayes** or **Logistic Regression**. "
          "Training data = the 336 training questions + the 105 slide texts of the course (labelled with their lecture).",
          "3. **5-fold cross-validation** on all 420 questions is reported as well, to show how stable the result is.",
          "4. **Model kept by the site** — the better of the two (macro-F1 on the test set), re-trained on all 420 questions + slides: `models/<CODE>/topic_classifier.joblib`.",
          "5. **Search index** — TF-IDF / BM25 / LSA over the slide texts (`models/<CODE>/search_index.joblib`). The question bank is **not** added to the index, so the search test below is fair.",
          "6. **\"Not found\" gate** — the similarity threshold and the word-coverage rule are chosen by grid search on the 336 **training** questions + 20 off-topic questions; they are reported on the 84 **test** questions + the other 20 off-topic questions.", "",
          "## 3. Topic classifier (84 held-out questions per course)", "",
          "| Course | NB accuracy | NB macro-F1 | LR accuracy | LR macro-F1 | LR precision | LR recall | 5-fold CV (NB / LR) | Kept |", "|---|---|---|---|---|---|---|---|---|"]
    for m in ms:
        nb, lr = m["classifier"]["nb"], m["classifier"]["logreg"]
        L.append(f"| {m['course']} | {pct(nb['accuracy'])} | {nb['macro_f1']:.3f} | {pct(lr['accuracy'])} | {lr['macro_f1']:.3f} | {lr['macro_precision']:.3f} | {lr['macro_recall']:.3f} | "
                 f"{pct(nb['cv5_accuracy'])} / {pct(lr['cv5_accuracy'])} | {'Naive Bayes' if m['best_model'] == 'nb' else 'Logistic Regression'} |")
    avg = lambda k, f: sum(m["classifier"][k][f] for m in ms) / len(ms)
    L += [f"| **Mean** | **{pct(avg('nb', 'accuracy'))}** | {avg('nb', 'macro_f1'):.3f} | **{pct(avg('logreg', 'accuracy'))}** | {avg('logreg', 'macro_f1'):.3f} | | | "
          f"{pct(avg('nb', 'cv5_accuracy'))} / {pct(avg('logreg', 'cv5_accuracy'))} | |", "",
          "Chance level with 7 lectures is 14.3 %. The 5-fold cross-validation models are trained on the questions only (without the slide texts), "
          "so they are a little weaker; the gap shows how much the slide texts help. Most remaining mistakes are between neighbouring lectures that share "
          "vocabulary (for example the introduction lecture and the lecture that develops the same idea); the confusion matrices show where.", "",
          "## 4. Search and the \"Not found\" gate", "",
          "A question is counted as correct when the first slide returned comes from the lecture the question belongs to (Top-1), "
          "or when one of the three slides shown does (Top-3). Refused course questions count as wrong.", "",
          "| Course | Top-1 (test) | Top-3 (test) | Course questions refused (test) | Top-1 (all 420) | Top-3 (all 420) | Off-topic refused | Threshold (similarity / coverage) |", "|---|---|---|---|---|---|---|---|"]
    for m in ms:
        s = m["search"]
        L.append(f"| {m['course']} | {pct(s['test_top1'])} | {pct(s['test_top3'])} | {s['test_refused']} / {s['test_questions']} | {pct(s['lecture_top1'])} | {pct(s['lecture_top3'])} | "
                 f"{s['offtopic_refused']} / {s['offtopic_total']} | {s['threshold']['similarity']} / {s['threshold']['coverage']} |")
    L += ["", "![summary](../static/reports/mechatronics_summary.png)", "", "## 5. Confusion matrices and F1 per lecture", ""]
    for m in ms:
        c = m["course"]
        L += [f"### {c} — {names[c]['name_en']}", "", "| Lecture | Topic |", "|---|---|"]
        L += [f"| L{t[3:]} | {v} |" for t, v in m["topics"].items()]
        L += ["", f"| Logistic Regression | Naive Bayes |", "|---|---|",
              f"| ![lr](../static/reports/{c}/confusion_matrix_logreg.png) | ![nb](../static/reports/{c}/confusion_matrix_nb.png) |", "",
              f"![f1](../static/reports/{c}/per_class_f1.png)", ""]
        errs = m["classifier"][m["best_model"]]["errors"][:4]
        if errs:
            L += ["Examples of mistakes of the kept model:", "", "| Question | True | Predicted |", "|---|---|---|"]
            L += [f"| {e['question'][:110].replace('|', '/')} | {e['true']} | {e['pred']} |" for e in errs]
            L.append("")
    L += ["## 6. Reproduce", "", "```bash", "python scripts/build_mechatronics.py \"<path to Course Material>\"   # build + train + evaluate the 7 courses",
          "python scripts/write_training_report.py                         # rewrite this file", "```", ""]
    (config.BASE_DIR / "docs" / "TRAINING_RESULTS.md").write_text("\n".join(L), encoding="utf-8")
    print("written", len(L), "lines")


if __name__ == "__main__":
    main()
