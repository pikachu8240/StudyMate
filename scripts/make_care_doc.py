"""Write docs/CARE_MODEL.md from static/reports/care_nlu/metrics.json, so every number in the document is the shipped model's number (no stale rounds).
    python scripts/make_care_doc.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

M = json.loads((ROOT / "static/reports/care_nlu/metrics.json").read_text(encoding="utf-8"))
pc = lambda x: f"{x * 100:.1f} %"
LC = M["learning_curve"]
S = M["safety"]
BY = M["by_dataset"]

DS_NOTE = {
    "kaggle_mental_health": ("Sentiment Analysis for Mental Health (Kaggle, 7 statuses)", "EN", "Normal→smalltalk, Depression/Anxiety→distress, Suicidal→crisis, Stress→negative (Bipolar, Personality disorder dropped; \"normal\" posts that talk about depression, dying or pills are dropped as label noise)"),
    "suicide_detection": ("Suicide and Depression Detection (Kaggle, Reddit r/SuicideWatch vs r/teenagers)", "EN", "suicide→crisis, non-suicide→smalltalk (same noise filter)"),
    "goemotions": ("GoEmotions (Google Research, ACL 2020)", "EN", "joy/gratitude/admiration…→positive, sadness/fear/nervousness…→negative, neutral→smalltalk"),
    "massive": ("MASSIVE (Amazon, real assistant commands, ar-SA + en-US)", "AR+EN", "calendar/alarm→reminder, send e-mail→message_doctor, definitions/maths→study_question, music/weather/news…→off_topic, greet/joke→smalltalk"),
    "labr": ("LABR Arabic book reviews (ACL 2013)", "AR", "4–5 stars→positive, 1–2 stars→negative"),
    "astd": ("ASTD Arabic Sentiment Tweets (EMNLP 2015)", "AR", "POS→positive, NEG→negative, OBJ/NEUTRAL→smalltalk"),
    "emotone_ar": ("EmoTone-AR Egyptian tweets (CICLing 2017)", "AR", "joy/love→positive, sadness/anger/fear→negative, none→smalltalk"),
    "cairodep": ("CairoDep (Egyptian + MSA posts, 2021)", "AR", "depression→distress, normal→smalltalk"),
    "egy_disorders": ("Mental disorders in Egyptian dialect", "AR", "depression/anxiety→distress, suicidal tendency→crisis"),
    "arabic_suicide_a": ("Arabic suicide detection (translated Reddit)", "AR", "suicide→crisis, other→smalltalk"),
    "arabic_depression_tweets": ("Arabic depression tweets", "AR", "depressed→distress, not→smalltalk"),
    "arabic_suicide_b": ("Arabic suicide detection (translated tweets)", "AR", "suicide→crisis, other→smalltalk"),
    "egyptian_student_mh": ("Egyptian student mental-health statements (team CSV)", "AR", "Happy→positive, Normal→smalltalk, Sad_Anxious→negative, Academic_Stress→exam_stress"),
}
rows = []
for k, v in sorted(BY.items(), key=lambda kv: -kv[1]["rows"]):
    if k in DS_NOTE:
        n, l, mp = DS_NOTE[k]
        acc = M["per_dataset_accuracy"].get(k, {})
        rows.append(f"| {n} | {l} | {v['rows']:,} | {pc(acc['accuracy']) if acc.get('accuracy') is not None else '-'} | {mp} |")
ds_table = "\n".join(rows)
pcls = " · ".join(f"{k} {v['f1']:.2f}" for k, v in sorted(M["per_class"].items(), key=lambda kv: -kv[1]["f1"]))
curve_head = " | ".join(f"{c['train_rows']:,}" for c in LC)
curve_tr = " | ".join(pc(c["train_accuracy"]) for c in LC)
curve_te = " | ".join(pc(c["test_accuracy"]) for c in LC)
lang = M["by_lang"]
pl = M["per_language_accuracy"]
ev = S.get("false_alarm_on_everyday_messages")

DOC = f"""# Rafiq layer-1 care & intent model: full analysis
*Masar (مسار) · AI Laboratory · trained {M['trained_at']} · code: `core/rafiq_nlu.py`, `core/care.py`, `core/franco.py`, `core/quick.py`, `scripts/build_real_corpus.py` · every number below is read from `static/reports/care_nlu/metrics.json` by `scripts/make_care_doc.py`*

## 1. Why this model exists
Rafiq has two layers. **Layer 2** is an LLM agent: it plans, calls Masar's tools and re-plans, but it needs an API key. **Layer 1** is small, always on and free: it reads a message in **English or Arabic** (Franco, Arabic typed in Latin letters, is converted to Arabic first) and decides what the student **feels** or **wants**. It then acts by itself with no LLM: comforts, alerts a human in a crisis, builds a study plan from the student's real levels, creates an exam, saves an exam date, sets a reminder (with e-mail), sends a message to the doctor, or finds the lecture that explains a concept.

## 2. How a message flows
```
message ─▶ 0  care rules (core/care.py)           crisis → urgent alert to the care admin + course doctors + hotline (a human takes over)
                                                    excuse → sent to the course doctor in Chat · distress → warm reply + counselling unit
        ─▶ 1a admin phrases (exact, spaces ignored) the admin's own teaching wins over general rules (never over crisis)
        ─▶ 1b trained model (16 classes)            care_level: crisis / support even for wording the rules miss
        ─▶ 1c layer-1 actions (no LLM)              reminder · exam date → "what time?" · message the doctor · new exam · plan + calendar · concept → course + lecture link
        ─▶ 2  LLM agent (when switched on)          receives layer 1's reading as a hint; if it fails, layer 1's answer is used
```
Safety is never delegated: step 0 runs first in every mode, with no model call. The Care tab (`/wellbeing`) uses steps 0 and 1b, then lets the student book the counsellor.

## 3. Data
**{M['rows_total']:,} messages / {M['words_total']:,} words**: {M['rows_real']:,} unique real messages from public datasets + {M['rows_augmented']:,} spelling variants of real short messages (a typo, a stretched letter, the first two Arabic words glued as in "اناتعبان"; training only, never in validation or test) + {M['rows_team']:,} team-written phrases for the commands that exist only in Masar (plan, quiz, progress, exam date, reminder, message the doctor, concept question). English {lang.get('English', 0):,} · Arabic {lang.get('Arabic', 0):,} (of which {lang.get('Franco', 0):,} typed in Franco).

Feelings and moods come **only from real datasets**. Each (dataset, label) pair is mapped to a Rafiq class, long posts are cut at 300 characters, and duplicates are removed after normalisation.

| Dataset | Lang | Rows | Test accuracy | Original label → Rafiq class |
|---|---|---|---|---|
{ds_table}

Kaggle and Hugging Face were blocked from the build machine, so the same datasets were taken from the authors' public GitHub copies (URLs in `SOURCES`). The two Kaggle "arabic-mental-health-mlops" sets and "arabic-depression-tweets (irakozekelly)" could not be downloaded. Save them in `data/care_model/raw/` and add a line to `SOURCES` to include them.

## 4. Model and training
* Features: TF-IDF word 1–2-grams (min_df 2) + character 2–5-grams (word-bounded), up to 320k features; Franco and glued words are normalised inside the same preprocessing at training and prediction time.
* Candidates: logistic regression C = 1 and C = 3 (smaller C = stronger regularisation). C = 8 and a calibrated linear SVM were tried on 63k-96k messages and never won, so they were dropped from the search. Validation macro-F1: {", ".join(f"{k} {v:.3f}" for k, v in M['validation_macro_f1'].items())}. Chosen: **{M['model']}** (the simplest model within 0.01 of the best).
* Split **{M['rows_train']:,} train / {M['rows_val']:,} validation / {M['rows_test']:,} test**, by class and by group: a team phrase and all its variants stay on one side, and a spelling variant stays with the message it came from. The test set sees original messages only.
* Weights: team phrases 1.5, the team's Egyptian CSV 3, spelling variants 0.6, the Reddit suicide set 0.7, admin phrases 2, everything else 1. The shipped model is refit on all messages after scoring. "Retrain now" on the page repeats this in the background with the admin's phrases.

## 5. Results (test set, {M['rows_test']:,} unseen messages)
| Metric | Value |
|---|---|
| **Accuracy / macro-F1** | **{pc(M['accuracy'])} / {M['macro_f1']:.3f}** (weighted F1 {M['weighted_f1']:.3f}) |
| Train accuracy / gap | {pc(M['train_accuracy'])} / {M['overfit_gap']:.2f} |
| By language | English {pc(pl['English'])} · Arabic {pc(pl['Arabic'])} · Franco {pc(pl['Franco'])} |
| Layer 1 acting by itself (confident) | **{pc(M['acting_threshold']['accuracy_when_layer1_acts'])} correct**, on {pc(M['acting_threshold']['share_of_messages_it_acts_on'])} of messages; the rest go to layer 2 or a safe general answer |
| Blind set ({M['blind']['messages']} messages written before training, never used for tuning) | {pc(M['blind']['accuracy'])} |

**Learning curve (overfitting check)**: test accuracy keeps rising with more data and the train–test gap stays moderate.

| Training rows | {curve_head} |
|---|---|---|---|---|
| Train accuracy | {curve_tr} |
| Test accuracy | {curve_te} |

**Per class (F1):** {pcls}.

Figures: `static/reports/care_nlu/confusion_matrix.png` and `learning_curve.png`. Every message with its label, Arabic label, split, prediction and word count is in `data/care_model/dataset.csv`; counts are in `summary.csv`; both can be downloaded from the care-model page.

## 6. Safety
| | |
|---|---|
| Crisis messages that get the urgent alert from the model alone | {pc(S['shipped_crisis_gets_alert'])} |
| Crisis messages that get the alert **or** the support reply | **{pc(S['shipped_crisis_gets_alert_or_support'])}** |
| Crisis recall as crisis or distress | {pc(S['crisis_recall_as_crisis_or_distress'])} |
| False care on everyday neutral messages (GoEmotions, MASSIVE, tweets, reviews, team phrases) | {pc(ev) if ev is not None else '-'} |
| False care on ALL neutral test messages (includes mental-health-forum "normal" posts, whose labels are noisy) | {pc(S['shipped_false_alarm_on_neutral_messages'])} |
| False crisis on all neutral messages | {pc(S['shipped_false_crisis_on_neutral_messages'])} |

The model is the **second** safety net. Clear crisis wording ("انا هنتحر", "عايز اموت", "ana 3ayez amot", "I want to end my life") is caught first by the care rules, which raise the alert every time. Many "false care" cases on forum posts are posts that really do talk about depression but carry a "normal" label in the source dataset, so that number overstates the real false-alarm rate. The crisis threshold (0.6) was kept so the site does not alarm on normal students.

Sample messages and what Rafiq does with each are in `static/reports/care_nlu/sample_phrases.csv` (`python scripts/rafiq_samples.py`) and are tested end to end in `tests/test_agent.py`.

## 7. Limits (honest)
* The weakest source is the team's 160-statement Egyptian CSV ({pc(M['per_dataset_accuracy'].get('egyptian_student_mh', {}).get('accuracy') or 0)} on {M['per_dataset_accuracy'].get('egyptian_student_mh', {}).get('n', 0)} test rows). More student-written Egyptian data, labelled by a counsellor, is worth far more than more rows from Reddit: doubling the training rows from {LC[-2]['train_rows']:,} to {LC[-1]['train_rows']:,} added {(LC[-1]['test_accuracy'] - LC[-2]['test_accuracy']) * 100:.1f} points.
* Tweets and Reddit posts are noisy; labels from different datasets do not mean exactly the same thing, so the mapping above is a documented judgement.
* English makes up {lang.get('English', 0) * 100 // M['rows_total']} % of the rows and Arabic the rest; Arabic data is smaller and noisier.

## 8. How to reproduce
```
python scripts/build_real_corpus.py      # downloads the real datasets into data/care_model/raw/ (git-ignored)
python scripts/train_care_nlu.py         # trains, scores, writes the model, metrics, figures and the dataset CSV
python scripts/rafiq_samples.py          # sample phrases -> static/reports/care_nlu/sample_phrases.csv
python scripts/make_care_doc.py          # this document, from metrics.json
```
Without the raw folder, training re-uses the real rows already stored in `data/care_model/dataset.csv`, so the admin's "Retrain now" works on the server too.
"""
(ROOT / "docs" / "CARE_MODEL.md").write_text(DOC, encoding="utf-8")
print("docs/CARE_MODEL.md written:", len(DOC), "chars")
