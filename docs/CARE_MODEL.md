# Rafiq layer-1 care & intent model: full analysis (round 4, 96k messages)
*Masar (مسار) · AI Laboratory · 4 December 2026 (night) · code: `core/rafiq_nlu.py`, `core/care.py`, `core/franco.py`, `core/quick.py`, `scripts/build_real_corpus.py` · notebook: `notebooks/Rafiq_Care_Model.ipynb`*

## 00. Round 5 (5 Dec 2026, after midnight): 247,972 messages: current numbers
Training was raised to about 250,000 messages. Real unique messages went from 85,513 to **179,903** by removing the per-dataset caps and adding two more public datasets: *Suicide and Depression Detection* (Kaggle, Reddit, 232k posts, 44,000 used) and *LABR* (Arabic book reviews, 12,000 used as positive / negative mood). Another **57,420** rows are spelling variants of real short messages (typo, stretched letter, first two Arabic words glued, as in "اناتعبان"). They are used for training only and never in validation or test. Team phrases: 10,649.

| | |
|---|---|
| Messages / words | **247,972** / 4,460,921: real 179,903 + variants 57,420 + team 10,649 (English 171,637 · Arabic 73,976 · Franco 2,359) |
| Split | train 190,821 · validation 22,865 · test 34,286 (original messages only) |
| **Test accuracy / macro-F1** | **75.6 % / 0.792** (96k round: 74.8 % / 0.796) |
| Train accuracy / gap | 86.5 % / 0.11 (96k round: 93.2 % / 0.18): the model memorises much less |
| Learning curve (test) | 68.1 % → 71.6 % → 73.9 % → 75.7 % at 21,368 / 53,421 / 106,843 / 213,686 rows |
| By language | English 75.9 % · Arabic 75.2 % · Franco 69.3 % |
| Layer 1 acting alone | 81.4 % correct on 48.2 % of messages |
| Crisis: alert / alert or support | 65.3 % / 89.6 % |
| False care / false crisis on neutral messages | 3.3 % / 0.6 % (96k round: 1.4 % / 0.2 %) |

Honest reading: more data did **not** raise accuracy (75.6 % vs 74.8 % on a bigger, noisier test set), it lowered the train-test gap and brought the model to Reddit-style text. The cost is more false care on neutral messages (3.3 %), because the Reddit "non-suicide" posts are not everyday student chat. The care rules still catch clear crisis wording first. Rows per dataset:

| Dataset | Rows |
|---|---|
| kaggle_mental_health | 55,389 |
| goemotions | 48,951 |
| emotone_ar | 13,137 |
| astd | 11,992 |
| cairodep | 8,312 |
| egy_disorders | 3,242 |
| arabic_depression_tweets | 814 |
| arabic_suicide_a | 2,069 |
| massive | 19,390 |
| suicide_detection | 53,823 |
| labr | 19,938 |
| egyptian_student_mh | 266 |
| masar_team | 9,701 |
| masar_lexicon | 948 |

Per-dataset test accuracy: arabic_depression_tweets 52.8% · arabic_suicide_a 44.2% · astd 61.5% · cairodep 77.3% · egy_disorders 75.9% · egyptian_student_mh 32.0% · emotone_ar 73.6% · goemotions 69.5% · kaggle_mental_health 69.8% · labr 84.4% · masar_lexicon 84.5% · masar_team 72.4% · massive 86.8% · suicide_detection 85.8%.
Per-class F1: exam_date 0.97 · plan_request 0.97 · reminder 0.94 · message_doctor 0.93 · quiz_request 0.85 · off_topic 0.82 · smalltalk 0.79 · crisis 0.79 · study_question 0.77 · progress_request 0.74 · exam_stress 0.73 · distress 0.72 · sick_tired 0.71 · positive 0.71 · negative 0.63 · unmotivated 0.63.

Sections below describe earlier rounds; the method is unchanged except: C=8 and the calibrated SVM were dropped from the search (they never won), and variants carry weight 0.6.

## 0. Round 4 (4 Dec 2026, night): 96,162 messages, Arabic + English — current numbers
The admin asked to raise training to about 100,000 messages in Arabic and English. Caps per dataset were raised, and 8 variants per team phrase (was 5) plus a new batch of Egyptian command phrases (`core/nlu_seeds4.py`: plan, quiz, progress, exam date, reminder, message the doctor, concept question) were added. Feelings and sentiment still come only from real datasets; the commands that exist only in Masar are team-written.

| | |
|---|---|
| Messages / words | **96,162** / 1,671,683: real 85,513 (English 56,372 · Arabic 29,141) + team 10,649 |
| Split | train 67,345 · validation 11,509 · test 17,308 |
| **Test accuracy / macro-F1** | **74.8 % / 0.796** (round 3 on 63k: 76.8 % / 0.814; the test set is now bigger and harder: more noisy Reddit and tweets) |
| Train accuracy / gap | 93.2 % / 0.18 |
| Learning curve (test) | 65.6 % → 70.3 % → 73.1 % → 74.8 % at 7,885 / 19,713 / 39,427 / 78,854 rows: still rising, gap shrinking |
| By language | English 74.0 % · Arabic 76.3 % · Franco 74.4 % |
| Layer 1 acting alone | 82.2 % correct on 54.9 % of messages |
| Crisis: alert / alert or support | 68.1 % / 90.7 % (the care rules catch clear wording first) |
| False crisis on neutral messages | 0.2 % |

Rows per dataset:

| Dataset | Rows |
|---|---|
| kaggle_mental_health | 27,283 |
| goemotions | 25,057 |
| emotone_ar | 7,856 |
| astd | 6,473 |
| cairodep | 6,485 |
| egy_disorders | 1,797 |
| arabic_depression_tweets | 588 |
| arabic_suicide_a | 1,521 |
| massive | 8,293 |
| egyptian_student_mh | 160 |
| masar_team | 9,701 |
| masar_lexicon | 948 |

Per-dataset test accuracy: arabic_depression_tweets 58.9% · arabic_suicide_a 73.5% · astd 65.9% · cairodep 84.9% · egy_disorders 83.4% · egyptian_student_mh 41.7% · emotone_ar 70.6% · goemotions 74.3% · kaggle_mental_health 71.8% · masar_lexicon 82.8% · masar_team 72.1% · massive 91.8%.
Per-class F1: message_doctor 0.97 · reminder 0.95 · quiz_request 0.91 · study_question 0.89 · off_topic 0.89 · plan_request 0.86 · exam_date 0.80 · positive 0.76 · progress_request 0.76 · smalltalk 0.75 · crisis 0.74 · distress 0.73 · unmotivated 0.72 · exam_stress 0.70 · sick_tired 0.66 · negative 0.66.

The sections below describe round 3 (63k messages) and keep the method, which is unchanged.

## 1. Why this model exists
Rafiq has two layers. **Layer 2** is an LLM agent: it plans, calls Masar's tools and re-plans, but it needs an API key. **Layer 1** is small, always on and free: it reads a message in **English, Egyptian Arabic or Franco** and decides what the student **feels** or **wants**. It then acts by itself with no LLM. It comforts, alerts a human in a crisis, builds a study plan, creates an exam, saves an exam date, sets a reminder, sends a message to the doctor, or finds the lecture that explains a concept.

## 2. How a message flows
```
message ─▶ 0  care rules (core/care.py)           crisis → urgent alert to admin + course doctors + hotline (human takes over)
                                                    excuse → sent to the course doctor in Chat · distress → warm reply + counselling unit
        ─▶ 1a admin phrases (exact, spaces ignored) the admin's own teaching wins over general rules (never over crisis)
        ─▶ 1b trained model (16 classes)            care_level: crisis / support even for wording the rules miss
        ─▶ 1c layer-1 actions (no LLM)              reminder · exam date → "what time?" · message the doctor · new exam · plan + calendar · concept → course + lecture link
        ─▶ 2  LLM agent (when switched on)          receives layer 1's reading as a hint; if it fails, layer 1's answer is used
```
Safety is never delegated: step 0 runs first in every mode, with no model call.

## 3. Data: real datasets only (plus the team's phrases)
The admin asked for training on **real public datasets**, not invented messages. `scripts/build_real_corpus.py` downloads them, maps each original label to a Rafiq class, caps each (dataset, label) pair so no source dominates, cuts long posts at 300 characters and removes duplicates after normalisation.

| Dataset (source) | Language | Rows used | Original label → Rafiq class |
|---|---|---|---|
| Sentiment Analysis for Mental Health (Kaggle, 7 statuses) | EN | 15,783 | Normal→smalltalk, Depression/Anxiety→distress, Suicidal→crisis, Stress→negative (Bipolar, Personality disorder dropped) |
| GoEmotions (Google Research, ACL 2020) | EN | 12,000 | joy/gratitude/admiration…→positive, sadness/fear/nervousness…→negative, neutral→smalltalk |
| EmoTone-AR (Egyptian tweets, CICLing 2017; on Hugging Face) | AR | 7,856 | joy/love→positive, sadness/anger/fear→negative, none→smalltalk |
| CairoDep (Egyptian + MSA posts, 2021) | AR | 6,485 | depression→distress, normal→smalltalk |
| MASSIVE (Amazon, real assistant commands, ar-SA + en-US) | AR + EN | 6,293 | calendar_set/alarm_set→reminder, email_sendemail→message_doctor, qa_definition→study_question, greet→smalltalk, music/weather…→off_topic |
| ASTD Arabic Sentiment Tweets (EMNLP 2015) | AR | 3,973 | POS→positive, NEG→negative, OBJ/NEUTRAL→smalltalk |
| Mental disorders in Egyptian dialect | AR | 1,797 | depression/anxiety→distress, suicidal tendency→crisis |
| Arabic suicide detection (translated Reddit) | AR | 1,521 | suicide→crisis, other→smalltalk |
| Arabic depression tweets | AR | 588 | depressed→distress, not→smalltalk |
| Egyptian student mental-health statements (team CSV) | AR | 160 | Happy→positive, Normal→smalltalk, Sad_Anxious→negative, Academic_Stress→exam_stress |
| **Real total** | | **56,456** | English 30,736 · Arabic 25,720 |
| Masar team phrases + feeling lexicon (study-specific classes: plan, quiz, progress, exam date, sick/tired…) | EN/AR/Franco | 6,773 | written by the team |
| **All** | | **63,229 messages · 985,674 words** | English 33,230 · Arabic 28,357 · Franco 1,642 |

Kaggle and Hugging Face were blocked from the build machine, so the same datasets were taken from the authors' public GitHub copies (URLs and citations are in `SOURCES` in the script). The two Kaggle "arabic-mental-health-mlops" sets and "arabic-depression-tweets (irakozekelly)" could not be downloaded there. They can be added on a machine with Kaggle access by saving them in `data/care_model/raw/` and adding a line to `SOURCES`.

**Spelling variants.** Every message passes through the same preprocessing at training and prediction time. It removes diacritics, unifies hamza/alef/ya/ta-marbuta, and transliterates Franco to Arabic (`core/franco.py`, so "ana ta3ban" is read as "انا تعبان"). It also splits glued words such as "اناتعبان" → "انا تعبان" and "مشعارف" → "مش عارف". Character 2–5-grams make the model tolerant of typos.

## 4. Model and training
* Features: TF-IDF word 1–2-grams (min_df 2) + character 2–5-grams (word-bounded), up to 320k features.
* Candidates: logistic regression C = 1, 3, 8 and a calibrated linear SVM.
* Split **70 % train / 12 % validation / 18 % test**, by class. A team phrase and all its variants stay on one side, so the test set never sees a sentence the model was trained on.
* Model selection on **validation only**. The rule is "the simplest model within 0.01 macro-F1 of the best", which keeps regularisation strong against overfitting. Validation macro-F1: C1 0.818 · **C3 0.828 (chosen)** · C8 0.833 · SVM 0.812.
* Team and admin phrases get sample weight 2, because they are the site's own domain.
* The shipped model is refit on all 63,229 messages after scoring. "Retrain now" on the page repeats this (with the admin's phrases) in the background.

## 5. Results (test set, 11,384 unseen messages)
| Metric | Value |
|---|---|
| **Accuracy** | **76.8 %** |
| **Macro-F1** | **0.814** (weighted 0.768) |
| Train accuracy / gap | 94.9 % / 0.18 |
| By language | English 76.2 % · Arabic 77.4 % · Franco 78.9 % |
| Real datasets only / team phrases only | 76.8 % / 76.8 % |
| Layer 1 acting by itself (confident) | **86.1 % correct**, on 56.5 % of messages; the rest go to layer 2 or a safe general answer |
| Blind set (54 messages written before training, never used for tuning) | 88.9 % |

**Learning curve (overfitting check).** Test accuracy keeps rising with more data, and the train–test gap keeps shrinking. This is the sign that more real data, not a bigger model, is the remedy:

| Training rows | 5,184 | 12,961 | 25,922 | 51,845 |
|---|---|---|---|---|
| Train accuracy | 97.6 % | 96.5 % | 94.9 % | 94.4 % |
| Test accuracy | 66.8 % | 71.6 % | 74.4 % | 76.8 % |

**Per class (F1):** message_doctor 0.97 · reminder 0.94 · exam_date 0.92 · study_question 0.92 · plan_request 0.90 · off_topic 0.83 · exam_stress 0.80 · progress_request 0.78 · sick_tired 0.77 · distress 0.76 · negative 0.75 · smalltalk 0.75 · quiz_request 0.75 · crisis 0.74 · positive 0.73 · unmotivated 0.71.

**Per dataset (accuracy):** MASSIVE 91.5 % · CairoDep 85.4 % · Egyptian disorders 84.0 % · GoEmotions 76.7 % · Kaggle mental health 73.2 % · EmoTone-AR 72.3 % · Arabic suicide 71.4 % · ASTD 68.0 % · Arabic depression tweets 53.7 % · team CSV 28 % (only 25 test messages).

Figures: `static/reports/care_nlu/confusion_matrix.png` and `learning_curve.png`. Every message with its label, Arabic label, split, prediction and word count is in `data/care_model/dataset.csv`; summary counts are in `summary.csv`. Both can be downloaded from the care-model page.

## 6. Safety
| | |
|---|---|
| Crisis messages that get the urgent alert from the model alone | 66.3 % |
| Crisis messages that get the alert **or** the support reply | **90.6 %** |
| Crisis recall as crisis or distress | 91.2 % |
| False care on neutral messages | 1.4 % |
| False crisis on neutral messages | 0.1 % |

The model is the **second** safety net. Clear crisis wording ("انا هنتحر", "عايز اموت", "ana 3ayez amot", "I want to end my life") is caught first by the care rules, which raise the alert every time. Most model misses are long, noisy Reddit posts whose dataset label says "Suicidal" while the text itself does not. The crisis threshold (0.6) was kept so the site does not raise false alarms on normal students.

Sample messages and what Rafiq does with each are in `static/reports/care_nlu/sample_phrases.csv` (`python scripts/rafiq_samples.py`) and are tested end to end in `tests/test_agent.py`.

## 7. Limits (honest)
* The weakest source is the team's 160-statement Egyptian CSV (28 % on 25 test rows). Its "Academic_Stress" sentences are often read as exam_date or negative, and "Sad_Anxious" as distress (a neighbouring class). More student-written Egyptian data is the most valuable next step.
* Tweet-based Arabic sentiment (ASTD, depression tweets) is noisy, at 54–68 %.
* Labels from different datasets do not mean exactly the same thing; the mapping is a judgement and is documented above.

## 8. How to reproduce
```
python scripts/build_real_corpus.py      # downloads the real datasets into data/care_model/raw/ (git-ignored)
python scripts/train_care_nlu.py         # trains, scores, writes the model, metrics, figures and the dataset CSV
python scripts/rafiq_samples.py          # sample phrases -> static/reports/care_nlu/sample_phrases.csv
```
Without the raw folder, training re-uses the real rows already stored in `data/care_model/dataset.csv`, so the admin's "Retrain now" works on the server too.
