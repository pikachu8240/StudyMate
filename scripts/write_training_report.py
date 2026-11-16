"""Write docs/TRAINING_RESULTS.md from static/reports/<CODE>/training_metrics.json (run after build_mechatronics.py)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_mechatronics import COURSES
CODES = [v[0] for v in COURSES.values()]
KN = {"nb": "Naive Bayes", "logreg": "Logistic Regression", "ens": "Ensemble NB + LR"}
pct = lambda x: f"{100 * x:.1f}%"


def main():
    ms = [json.loads((config.REPORTS_DIR / c / "training_metrics.json").read_text(encoding="utf-8")) for c in CODES]
    names = {c: json.loads((config.BASE_DIR / "data" / c / "course.json").read_text(encoding="utf-8")) for c in CODES}
    L = [f"# Training data and results — the {len(CODES)} Mechatronics courses", "",
         "Every number in this file is produced by `scripts/build_mechatronics.py` and read from "
         "`static/reports/<CODE>/training_metrics.json`. Re-running the script rebuilds the courses and this report.", "",
         "## 1. The data", "",
         "| Code | Course | Arabic name | Lectures | Slides | Bank questions (MCQ / T-F) |", "|---|---|---|---|---|---|"]
    for m in ms:
        n = names[m["course"]]
        L.append(f"| **{m['course']}** | {n['name_en']} | {n['name_ar']} | 7 | {m['slides']} | {m['bank']['total']} ({m['bank']['mcq']} / {m['bank']['tf']}) |")
    tot_s, tot_q = sum(m["slides"] for m in ms), sum(m["bank"]["total"] for m in ms)
    L += [f"| | **Total** | | **{7 * len(CODES)}** | **{tot_s}** | **{tot_q}** |", "",
          "**Sources** (all inside the repository):", "",
          "* `data/<CODE>/lectures/` — the 7 lecture PDFs of each course (15 slides each).",
          "* `data/<CODE>/lecture_json/` — the same lectures as structured files (title, bullets, note, equations of every slide).",
          "* `data/<CODE>/question_variants.csv` — the TRAINING questions attached to their best slide (search index expansion; test questions are never added).",
          "* `data/<CODE>/question_bank_source/` — the original question banks: *Questions* (for students) and *Questions and Answers* (with the correct answer and an explanation).",
          "* `data/<CODE>/questions_labeled.csv` — the 420 bank questions, each labelled with its lecture (`lec1` … `lec7`) and marked `train` or `test`.",
          "* `data/<CODE>/passages.csv` — the slide texts the search engine answers from.",
          "* `data/<CODE>/exams/bank.json` — the exam bank (420 questions with their correct answers) used by the Exams page.",
          "* `data/<CODE>/question_bank.csv` — practice questions with two hints each (from the multiple-choice questions).",
          "* `data/<CODE>/offtopic_test.csv` — 40 questions outside every course (English and Arabic) that the site must refuse.", "",
          "## 2. How the models were trained", "",
          "1. **Split** — for each course the 420 labelled questions are split **80 % / 20 %** (336 train / 84 test), stratified by lecture, `random_state = 42`. The test questions are never used for training or tuning.",
          "2. **Topic classifier** — TF-IDF of word 1–2-grams + character 3–5-grams, then **Multinomial Naive Bayes**, **Logistic Regression** and their **soft-vote ensemble**. "
          "Training data = the 336 training questions + the slide texts of the course: one row per slide from the PDF, plus one row per slide and one per bullet from the structured slide files.",
          "3. **Model choice without looking at the test set** — 5-fold cross-validation on the 336 training questions (each fold also gets the slide texts); the model with the best CV accuracy is kept and re-trained on all 420 questions + slides: `models/<CODE>/topic_classifier.joblib`. Test accuracy of all three is reported.",
          "4. **Search index** — TF-IDF / BM25 / LSA over the slide texts. **Index expansion:** every training question is attached to the best slide of its own lecture (`question_variants.csv`), so student wording finds the slide; the 84 test questions are never added.",
          "5. **\"Not found\" gate** — the similarity threshold and word-coverage rule are chosen by grid search on the 336 training questions + 20 off-topic questions. Because the training questions are inside the expanded index, each half of them is scored on an index expanded with the *other* half only (2-fold cross-fitting); results are reported on the 84 test questions + the other 20 off-topic questions.", "",
          "## 3. Topic classifier (84 held-out questions per course)", "",
          "| Course | NB acc. | LR acc. | Ensemble acc. | Kept model | Kept acc. | Kept macro-F1 | Kept CV (train) |", "|---|---|---|---|---|---|---|---|"]
    for m in ms:
        c, b = m["classifier"], m["best_model"]
        L.append(f"| {m['course']} | {pct(c['nb']['accuracy'])} | {pct(c['logreg']['accuracy'])} | {pct(c['ens']['accuracy'])} | {KN[b]} | **{pct(c[b]['accuracy'])}** | {c[b]['macro_f1']:.3f} | {pct(c[b]['cv5_accuracy'])} |")
    avg = lambda k, f: sum(m["classifier"][k][f] for m in ms) / len(ms)
    kept = sum(m["classifier"][m["best_model"]]["accuracy"] for m in ms) / len(ms)
    L += [f"| **Mean** | {pct(avg('nb', 'accuracy'))} | {pct(avg('logreg', 'accuracy'))} | {pct(avg('ens', 'accuracy'))} | | **{pct(kept)}** | | |", "",
          "Chance level with 7 lectures is 14.3 %. Before this round (seven courses, questions + PDF slide text only, model chosen on the test set) the mean was 84.0 % (NB) / 83.2 % (LR). "
          "Most remaining mistakes are between neighbouring lectures that share vocabulary; the confusion matrices show where.", "",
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
        L += ["", f"| Logistic Regression | Naive Bayes | Ensemble |", "|---|---|---|",
              f"| ![lr](../static/reports/{c}/confusion_matrix_logreg.png) | ![nb](../static/reports/{c}/confusion_matrix_nb.png) | ![ens](../static/reports/{c}/confusion_matrix_ens.png) |", "",
              f"![f1](../static/reports/{c}/per_class_f1.png)", ""]
        errs = m["classifier"][m["best_model"]]["errors"][:4]
        if errs:
            L += ["Examples of mistakes of the kept model:", "", "| Question | True | Predicted |", "|---|---|---|"]
            L += [f"| {e['question'][:110].replace('|', '/')} | {e['true']} | {e['pred']} |" for e in errs]
            L.append("")
    im = json.loads((config.REPORTS_DIR / "image_model" / "metrics.json").read_text(encoding="utf-8")) if (config.REPORTS_DIR / "image_model" / "metrics.json").exists() else None
    if im:
        L += ["## 6. Image model (which course / lecture is a slide photo from?)", "",
              f"{im['slides']} slides of {im['courses']} courses ({im['lectures']} lectures) rendered as images; {im['train']} for training, {im['validation']} for choosing the fusion weight, "
              f"**{im['test']} for the test, as phone-like photos** (tilt, crop, light, blur, JPEG). Script: `scripts/train_image_model.py`; Colab: `notebooks/StudyMate_Image_Model_v2.ipynb`.", "",
              "| Model | Course accuracy (20) | Lecture accuracy (140) |", "|---|---|---|"]
        L += [f"| {r['name']}{' — **used**' if r['used'] else ''} | {r['course']} | {r['lecture']} |" for r in im["table"]]
        L += ["", "* **CNN** — MobileNetV2 with ImageNet weights (transfer learning), 224×224, global average pooling → softmax head, trained on the clean slides + 3 augmented photo copies.",
              "* **OCR + text** — Tesseract → TF-IDF (words + letters) → P(course) × P(lecture | course), trained on the training slides' text and the question banks.",
              f"* **Fusion** — log p = log p_text + w · log p_CNN, w = {im['fusion_weight']} chosen on the validation photos.",
              "* Every slide uses the same template, so the CNN alone sees only layout and figures; reading the words is what separates 140 lectures. The site uses the text half after OCR (the free host has no TensorFlow).", "",
              "| Accuracy | Combined model | CNN only |", "|---|---|---|",
              "| ![acc](../static/reports/image_model/accuracy.png) | ![cm](../static/reports/image_model/confusion_course_combined.png) | ![cnn](../static/reports/image_model/confusion_course_cnn.png) |", ""]
    L += ["## 7. Reproduce", "", "```bash", "python scripts/build_mechatronics.py \"<path to Course Material>\"   # build + train + evaluate every course",
          "python scripts/train_image_model.py                           # image model (needs the rendered slides and Tesseract)",
          "python scripts/write_training_report.py                         # rewrite this file", "```", ""]
    (config.BASE_DIR / "docs" / "TRAINING_RESULTS.md").write_text("\n".join(L), encoding="utf-8")
    print("written", len(L), "lines")


if __name__ == "__main__":
    main()
