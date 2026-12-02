# Rafiq layer-1 care & intent model — full analysis
*Masar (مسار) · AI Laboratory · 2 December 2026 (v2, 1,154 core messages) · code: `core/rafiq_nlu.py`, `core/nlu_seeds.py`, `core/nlu_lexicon.py`, `core/care.py` · notebook: `notebooks/Rafiq_Care_Model.ipynb` ([open in Colab](https://colab.research.google.com/github/pikachu8240/StudyMate/blob/main/notebooks/Rafiq_Care_Model.ipynb))*

## 1. Why this model exists
Rafiq has two layers. **Layer 2** is an LLM agent (plans, calls tools, re-plans) and needs an API key. **Layer 1** is small, always on and free of any key: it must still do the important things when layer 2 is off, slow, out of quota or blocked by the host.
Layer 1 used to be keyword rules only. This model adds *understanding*: it reads a message in **English, Egyptian/modern Arabic or Franco** and decides what the student **feels** or **wants**, so Rafiq can answer "I'm tired", "I'm so stressed about the exam", "make me a 5-day plan for CTRL" or "I can't go on" without any LLM.

## 2. How the layers work together (one agent, two layers)
```
message ─▶ ① care rules (core/care.py)        crisis · excuse · "what is wrong?"
        ─▶ ② trained model + rules (care_level) crisis / support even for wording the rules miss
        ─▶ ③ quick actions (core/quick.py)     "exam on 10/12" → countdown + calendar
        ─▶ ④ layer 1 by itself (only when layer 2 is OFF and the model is sure)
              plan_request → builds + saves the plan, adds calendar sessions (days and course read from the text)
              exam_stress / unmotivated / positive / sick_tired → a kind, useful reply (+ a button)
        ─▶ ⑤ layer 2 agent (when ON): receives layer 1's reading as a hint ("plan_request 0.97, days=5")
              and has the tools; if it fails, layer 1's answer from ④ is used
```
* **Safety is never delegated.** Steps ①–② run first, in both modes, with no model call. A crisis gets the hotline and an urgent alert to the admin and the course doctors at once; "support" (distress that is not a crisis) gets a warm reply with the hotline and the university counselling line, and **no alert** (the student's privacy).
* Layer 2 also has a `wellbeing_support` tool for wording both of the above miss (the LLM judges; `level=crisis` triggers the same urgent alert).
* The doctor sees cases (`/care`) but only admins with the **care** permission can edit hotline, reply texts, training phrases and retrain (`/care-model`, inside the AI-models area).

## 3. Data
| | |
|---|---|
| Classes (12) | crisis · distress · sick_tired · exam_stress · unmotivated · positive · plan_request · quiz_request · progress_request · exam_date · study_question · smalltalk (includes dark-sounding idioms such as "dying of laughter") |
| **Core messages (hand-written)** | **1,154** distinct messages — English 419 · Arabic 447 · Franco 288 (v1 had 565; round 2 added 589, aimed at the weakest classes: exam_date, progress_request, exam_stress, unmotivated, plan_request, plus longer, mixed and misspelled phrasing) |
| Per class (core messages) | crisis 149 · distress 108 · sick_tired 110 · exam_stress 88 · unmotivated 92 · positive 99 · plan_request 86 · quiz_request 76 · progress_request 95 · exam_date 75 · study_question 69 · smalltalk 107 |
| Feeling words | **316** words (distress 80, sick/tired 66, exam stress 61, unmotivated 40, positive 69…) put into 3–5 sentence frames per language |
| Training/test messages | **6,269** after growing each core message (openers, closers, typos, slot values: days, course names): English 2,341 · Arabic 2,435 · Franco 1,493 |
| **Split** | **grouped 75 % / 25 %**: 1,099 core messages/words (4,744 rows) for training, **363 core messages/words (1,525 rows) held out for testing**; every variant of a message is on one side only |
| **Blind set (new)** | **51 further messages written before this round's training and never used for tuning**, scored once (see §5) |
| Admin phrases | added from the page; understood at once (exact match) and used at the next retraining |
**Honest limit.** All of it is written by the project team. None of it is real student text. Real students write differently (longer, mixed, sarcastic, with spelling we did not imagine).

## 4. Method
* Features: TF-IDF, **word 1–2 grams + character 2–5 grams** on normalised text (Arabic letter variants merged, diacritics removed). Character n-grams make it tolerant to typos and to Franco spelling.
* Candidates: Logistic Regression, Multinomial Naive Bayes, calibrated linear SVM. **Chosen by grouped 5-fold cross-validation** on the training part (every core message / word is a group, so a test message is never a variant of a training message). Winner: **Logistic Regression** (CV macro-F1 0.745 vs 0.744 SVM vs 0.742 NB; v1: 0.684 / 0.673 / 0.657).
* Held-out test: 25 % of the groups per class (363 core messages/words, 1,525 messages), never used for training or model choice. The deployed model is then refit on everything.
* Decision rule: layer 1 answers by itself only when the top probability passes a class threshold (0.45 crisis/distress, 0.5 sick/stress/unmotivated, 0.55 positive/plan). Below that it hands over to layer 2 / the page router.

## 5. Results (held-out, unseen wording) — v2, 1,154 core messages
| | v1 (565 core messages) | **v2 (1,154 core messages)** |
|---|---|---|
| Accuracy (12 classes, chance 8.3 %) | 65.4 % | **77.6 %** |
| Macro-F1 | 0.646 | **0.784** |
| English / Arabic / Franco | 69.6 / 66.3 / 56.8 % | **78.5 / 80.9 / 71.0 %** |
| When layer 1 acts by itself | 78.1 % accurate on 57 % of messages | **83.6 % accurate on 56.5 % of messages** |
| Grouped 5-fold CV macro-F1 (chosen model) | 0.684 | 0.745 (LogReg; NB 0.742, SVM 0.744) |
| Crisis messages that get the urgent alert | 91.3 % | **87.0 %** (rules alone 60.4 %, model alone ≈ 80 %) |
| … or at least the support reply | 96.5 % | **92.3 %** |
| Ordinary messages sent to care by mistake | 5.5 % (false crisis 3.0 %) | **1.1 % (false crisis 0.5 %)** |
Per-class F1 (v2): crisis .80 · distress .78 · sick_tired .83 · exam_stress .72 · unmotivated .75 · positive .65 · plan_request .80 · quiz_request .84 · progress_request .70 · exam_date .85 · study_question .91 · smalltalk .78 (v1: .70 / .70 / .72 / .56 / .66 / .59 / .64 / .75 / .41 / .49 / .97 / .58).
**Read the safety row carefully.** The test set is new (363 core messages, a fresh split that now contains many hard, misspelled crisis phrasings), so the crisis-alert number fell from 91 % to 87 % even though the model got better overall: v1's 91 % was measured on an easier, partly tuned test. Round 2 also added a few general crisis rules after the first test run showed misses ("better off without me", "rather be dead", "جنازتي", a Franco "mesh 3ayez a3eesh" pattern) and a guard so that "I don't want to study" can never be read as a crisis; those additions were made after seeing test misses, so the 87 % is still somewhat optimistic.
**Blind set (51 messages, scored once, never tuned on):** accuracy **92.2 %**; crisis messages **7 of 8** got the urgent alert (87.5 %); **0 %** of its ordinary messages were sent to care. The one missed crisis was a Franco phrasing ("hamoot nafsy el naharda"). This is the best honest estimate we have of "new messages written by us", but it is only 51 messages: treat it as a sanity check, not a precise rate.

## 6. Failure analysis
* **Franco is still the weakest language** (71.0 %, up from 56.8 %): many spellings of the same word. More Franco phrases are the cheapest improvement.
* **positive** (F1 .65) and **exam_stress** (.72) overlap with distress and each other; the replies are safe in all three cases. **progress_request / exam_date** have deterministic parsers (`core/quick.py`) and the page router, so the model is only a hint there.
* **Crisis misspellings** ("btter", "wnat", "يحاتي") are the remaining misses: the character n-grams help but do not catch every slip. Next: a typo-tolerant crisis check.
* **exam_stress vs distress vs sick_tired** overlap in real life ("I'm exhausted and scared of the exam"); the model gives probabilities and the reply is safe in all three cases (kind, offers help, offers the doctor).
* Idioms ("هموت من الضحك") are filtered by rules; a very confident model may overrule them (probability ≥ 0.8).

## 7. Ethics and safety design
* Rafiq says it is **not a therapist**, never diagnoses, and always points to a human: the hotline (default 16328, editable), emergency number, the university counselling unit (editable line).
* Crisis → urgent alert to the admin and the student's course doctors, who contact the student. Support (not crisis) → **no alert**; nothing is stored beyond the normal chat history.
* The rules and the model err on the side of *showing support*: a wrongly shown support message costs little; a missed crisis costs a lot.
* The model never replaces a person. Cases are listed for staff (`/care`), marked handled, and audited.

## 8. Operations
* Shipped model: `models/care/care_nlu.joblib`, report `static/reports/care_nlu/`, data `data/care_model/dataset.csv` (rebuild with `python scripts/train_care_nlu.py` or the notebook).
* Admin "Retrain now" writes to `data/care_model/runtime/` (git-ignored) so a `git pull` on PythonAnywhere never conflicts; the site loads the runtime model if it exists, else the shipped one. Admin phrases and edited replies live in `data/care_model/custom.json` / `replies.json` (also git-ignored, included in the site backup).
* Cost: no API calls; one prediction ≈ a few milliseconds; the model file is ≈ 4 MB.

## 9. What is needed next (priority)
1. **Real data:** collect anonymised, consented messages (pilot) and have a psychologist/counsellor review the crisis and distress labels; retrain and re-measure on a *real* test set.
2. **More Franco and mixed-language phrases;** typo-robust crisis rules.
3. Optional stronger encoder (multilingual sentence embeddings, e.g. `fastembed`, already an optional project dependency) when the host allows it.
4. Counsellor-approved reply texts (editable from the admin page) and the real counselling-unit contact line.
5. A review loop: admin sees low-confidence messages and adds them as training phrases.

## 10. Fit with the competition (Track 2, Agentic AI)
* **Autonomy / reasoning / planning / tool use / collaboration:** layer 1 plans by itself; layer 2 plans, uses tools and re-plans; the two share one reading of the message.
* **AI methodology (20):** a trained, grouped-CV-selected, honestly evaluated model with safety metrics and an explicit data-limits statement; graceful degradation when the LLM is unavailable.
* **Real-world impact / Best Social Impact (15):** student care with human hand-off.
* **Best Arabic AI Solution:** English/Arabic/Franco understanding in layer 1, Egyptian-Arabic replies.
* **Scalability (10):** no per-message cost for layer 1; layer 2 is used only when needed.
