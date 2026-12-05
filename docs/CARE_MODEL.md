# Rafiq layer-1 care & intent model: full analysis
*Masar (مسار) · AI Laboratory · trained 2026-12-05 03:27 · code: `core/rafiq_nlu.py`, `core/care.py`, `core/franco.py`, `core/quick.py`, `scripts/build_real_corpus.py` · every number below is read from `static/reports/care_nlu/metrics.json` by `scripts/make_care_doc.py`*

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
**247,447 messages / 4,450,544 words**: 179,375 unique real messages from public datasets + 57,423 spelling variants of real short messages (a typo, a stretched letter, the first two Arabic words glued as in "اناتعبان"; training only, never in validation or test) + 10,649 team-written phrases for the commands that exist only in Masar (plan, quiz, progress, exam date, reminder, message the doctor, concept question). English 171,140 · Arabic 73,948 (of which 2,359 typed in Franco).

Feelings and moods come **only from real datasets**. Each (dataset, label) pair is mapped to a Rafiq class, long posts are cut at 300 characters, and duplicates are removed after normalisation.

| Dataset | Lang | Rows | Test accuracy | Original label → Rafiq class |
|---|---|---|---|---|
| Sentiment Analysis for Mental Health (Kaggle, 7 statuses) | EN | 54,866 | 71.2 % | Normal→smalltalk, Depression/Anxiety→distress, Suicidal→crisis, Stress→negative (Bipolar, Personality disorder dropped; "normal" posts that talk about depression, dying or pills are dropped as label noise) |
| Suicide and Depression Detection (Kaggle, Reddit r/SuicideWatch vs r/teenagers) | EN | 53,823 | 85.6 % | suicide→crisis, non-suicide→smalltalk (same noise filter) |
| GoEmotions (Google Research, ACL 2020) | EN | 48,951 | 70.2 % | joy/gratitude/admiration…→positive, sadness/fear/nervousness…→negative, neutral→smalltalk |
| LABR Arabic book reviews (ACL 2013) | AR | 19,938 | 84.0 % | 4–5 stars→positive, 1–2 stars→negative |
| MASSIVE (Amazon, real assistant commands, ar-SA + en-US) | AR+EN | 19,393 | 86.9 % | calendar/alarm→reminder, send e-mail→message_doctor, definitions/maths→study_question, music/weather/news…→off_topic, greet/joke→smalltalk |
| EmoTone-AR Egyptian tweets (CICLing 2017) | AR | 13,137 | 73.4 % | joy/love→positive, sadness/anger/fear→negative, none→smalltalk |
| ASTD Arabic Sentiment Tweets (EMNLP 2015) | AR | 11,992 | 62.6 % | POS→positive, NEG→negative, OBJ/NEUTRAL→smalltalk |
| CairoDep (Egyptian + MSA posts, 2021) | AR | 8,312 | 77.5 % | depression→distress, normal→smalltalk |
| Mental disorders in Egyptian dialect | AR | 3,242 | 75.9 % | depression/anxiety→distress, suicidal tendency→crisis |
| Arabic suicide detection (translated Reddit) | AR | 2,057 | 50.8 % | suicide→crisis, other→smalltalk |
| Arabic depression tweets | AR | 809 | 58.9 % | depressed→distress, not→smalltalk |
| Egyptian student mental-health statements (team CSV) | AR | 266 | 27.3 % | Happy→positive, Normal→smalltalk, Sad_Anxious→negative, Academic_Stress→exam_stress |
| Arabic suicide detection (translated tweets) | AR | 12 | 50.0 % | suicide→crisis, other→smalltalk |

Kaggle and Hugging Face were blocked from the build machine, so the same datasets were taken from the authors' public GitHub copies (URLs in `SOURCES`). The two Kaggle "arabic-mental-health-mlops" sets and "arabic-depression-tweets (irakozekelly)" could not be downloaded. Save them in `data/care_model/raw/` and add a line to `SOURCES` to include them.

## 4. Model and training
* Features: TF-IDF word 1–2-grams (min_df 2) + character 2–5-grams (word-bounded), up to 320k features; Franco and glued words are normalised inside the same preprocessing at training and prediction time.
* Candidates: logistic regression C = 1 and C = 3 (smaller C = stronger regularisation). C = 8 and a calibrated linear SVM were tried on 63k-96k messages and never won, so they were dropped from the search. Validation macro-F1: logreg_C1 0.781, logreg_C3 0.786. Chosen: **logreg_C1** (the simplest model within 0.01 of the best).
* Split **190,461 train / 22,798 validation / 34,188 test**, by class and by group: a team phrase and all its variants stay on one side, and a spelling variant stays with the message it came from. The test set sees original messages only.
* Weights: team phrases 1.5, the team's Egyptian CSV 3, spelling variants 0.6, the Reddit suicide set 0.7, admin phrases 2, everything else 1. The shipped model is refit on all messages after scoring. "Retrain now" on the page repeats this in the background with the admin's phrases.

## 5. Results (test set, 34,188 unseen messages)
| Metric | Value |
|---|---|
| **Accuracy / macro-F1** | **76.2 % / 0.801** (weighted F1 0.764) |
| Train accuracy / gap | 85.8 % / 0.10 |
| By language | English 76.6 % · Arabic 75.6 % · Franco 68.8 % |
| Layer 1 acting by itself (confident) | **82.2 % correct**, on 47.5 % of messages; the rest go to layer 2 or a safe general answer |
| Blind set (54 messages written before training, never used for tuning) | 88.9 % |

**Learning curve (overfitting check)**: test accuracy keeps rising with more data and the train–test gap stays moderate.

| Training rows | 21,325 | 53,314 | 106,629 | 213,259 |
|---|---|---|---|---|
| Train accuracy | 84.4 % | 84.6 % | 85.5 % | 86.6 % |
| Test accuracy | 68.4 % | 72.5 % | 74.2 % | 76.2 % |

**Per class (F1):** plan_request 0.97 · exam_date 0.97 · message_doctor 0.94 · reminder 0.93 · quiz_request 0.87 · off_topic 0.82 · smalltalk 0.80 · crisis 0.79 · study_question 0.75 · exam_stress 0.74 · progress_request 0.74 · unmotivated 0.74 · distress 0.72 · positive 0.72 · sick_tired 0.69 · negative 0.63.

Figures: `static/reports/care_nlu/confusion_matrix.png` and `learning_curve.png`. Every message with its label, Arabic label, split, prediction and word count is in `data/care_model/dataset.csv`; counts are in `summary.csv`; both can be downloaded from the care-model page.

## 6. Safety
| | |
|---|---|
| Crisis messages that get the urgent alert from the model alone | 65.1 % |
| Crisis messages that get the alert **or** the support reply | **89.4 %** |
| Crisis recall as crisis or distress | 92.8 % |
| False care on everyday neutral messages (GoEmotions, MASSIVE, tweets, reviews, team phrases) | 1.0 % |
| False care on ALL neutral test messages (includes mental-health-forum "normal" posts, whose labels are noisy) | 3.0 % |
| False crisis on all neutral messages | 0.4 % |

The model is the **second** safety net. Clear crisis wording ("انا هنتحر", "عايز اموت", "ana 3ayez amot", "I want to end my life") is caught first by the care rules, which raise the alert every time. Many "false care" cases on forum posts are posts that really do talk about depression but carry a "normal" label in the source dataset, so that number overstates the real false-alarm rate. The crisis threshold (0.6) was kept so the site does not alarm on normal students.

Sample messages and what Rafiq does with each are in `static/reports/care_nlu/sample_phrases.csv` (`python scripts/rafiq_samples.py`) and are tested end to end in `tests/test_agent.py`.

## 7. Limits (honest)
* The weakest source is the team's 160-statement Egyptian CSV (27.3 % on 22 test rows). More student-written Egyptian data, labelled by a counsellor, is worth far more than more rows from Reddit: doubling the training rows from 106,629 to 213,259 added 2.0 points.
* Tweets and Reddit posts are noisy; labels from different datasets do not mean exactly the same thing, so the mapping above is a documented judgement.
* English makes up 69 % of the rows and Arabic the rest; Arabic data is smaller and noisier.

## 8. How to reproduce
```
python scripts/build_real_corpus.py      # downloads the real datasets into data/care_model/raw/ (git-ignored)
python scripts/train_care_nlu.py         # trains, scores, writes the model, metrics, figures and the dataset CSV
python scripts/rafiq_samples.py          # sample phrases -> static/reports/care_nlu/sample_phrases.csv
python scripts/make_care_doc.py          # this document, from metrics.json
```
Without the raw folder, training re-uses the real rows already stored in `data/care_model/dataset.csv`, so the admin's "Retrain now" works on the server too.
