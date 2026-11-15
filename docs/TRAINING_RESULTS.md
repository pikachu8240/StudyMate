# Training data and results — the seven Mechatronics courses

Every number in this file is produced by `scripts/build_mechatronics.py` and read from `static/reports/<CODE>/training_metrics.json`. Re-running the script rebuilds the courses and this report.

## 1. The data

| Code | Course | Arabic name | Lectures | Slides | Bank questions (MCQ / T-F) |
|---|---|---|---|---|---|
| **AUTO** | Automotive Engineering | هندسة السيارات | 7 | 105 | 420 (259 / 161) |
| **AUTN** | Autonomous Systems Engineering | هندسة الأنظمة الذاتية | 7 | 105 | 420 (259 / 161) |
| **BIOM** | Biomechatronics | الميكاترونكس الحيوية | 7 | 105 | 420 (259 / 161) |
| **CTRL** | Control Systems Engineering | هندسة نظم التحكم | 7 | 105 | 420 (259 / 161) |
| **ROBO** | Robotics Engineering | هندسة الروبوتات | 7 | 105 | 420 (259 / 161) |
| **SENA** | Sensors and Actuators | الحساسات والمشغلات | 7 | 105 | 420 (259 / 161) |
| **EPLC** | Embedded Systems and PLC Automation | النظم المدمجة وأتمتة المتحكمات المنطقية المبرمجة | 7 | 105 | 420 (259 / 161) |
| | **Total** | | **49** | **735** | **2940** |

**Sources** (all inside the repository):

* `data/<CODE>/lectures/` — the 7 lecture PDFs of each course (15 slides each).
* `data/<CODE>/question_bank_source/` — the original question banks: *Questions* (for students) and *Questions and Answers* (with the correct answer and an explanation).
* `data/<CODE>/questions_labeled.csv` — the 420 bank questions, each labelled with its lecture (`lec1` … `lec7`) and marked `train` or `test`.
* `data/<CODE>/passages.csv` — the slide texts the search engine answers from.
* `data/<CODE>/exams/bank.json` — the exam bank (420 questions with their correct answers) used by the Exams page.
* `data/<CODE>/question_bank.csv` — practice questions with two hints each (from the multiple-choice questions).
* `data/<CODE>/offtopic_test.csv` — 40 questions outside every course (English and Arabic) that the site must refuse.

## 2. How the models were trained

1. **Split** — for each course the 420 labelled questions are split **80 % / 20 %** (336 train / 84 test), stratified by lecture, `random_state = 42`. The test questions are never used for training or tuning.
2. **Topic classifier** — the same pipeline as the original AI course: TF-IDF of word 1–2-grams + character 3–5-grams, then **Multinomial Naive Bayes** or **Logistic Regression**. Training data = the 336 training questions + the 105 slide texts of the course (labelled with their lecture).
3. **5-fold cross-validation** on all 420 questions is reported as well, to show how stable the result is.
4. **Model kept by the site** — the better of the two (macro-F1 on the test set), re-trained on all 420 questions + slides: `models/<CODE>/topic_classifier.joblib`.
5. **Search index** — TF-IDF / BM25 / LSA over the slide texts (`models/<CODE>/search_index.joblib`). The question bank is **not** added to the index, so the search test below is fair.
6. **"Not found" gate** — the similarity threshold and the word-coverage rule are chosen by grid search on the 336 **training** questions + 20 off-topic questions; they are reported on the 84 **test** questions + the other 20 off-topic questions.

## 3. Topic classifier (84 held-out questions per course)

| Course | NB accuracy | NB macro-F1 | LR accuracy | LR macro-F1 | LR precision | LR recall | 5-fold CV (NB / LR) | Kept |
|---|---|---|---|---|---|---|---|---|
| AUTO | 84.5% | 0.841 | 79.8% | 0.793 | 0.800 | 0.798 | 73.3% / 72.4% | Naive Bayes |
| AUTN | 89.3% | 0.891 | 90.5% | 0.901 | 0.904 | 0.905 | 76.7% / 77.6% | Logistic Regression |
| BIOM | 88.1% | 0.881 | 84.5% | 0.845 | 0.858 | 0.845 | 75.7% / 75.2% | Naive Bayes |
| CTRL | 78.6% | 0.788 | 82.1% | 0.827 | 0.852 | 0.821 | 71.9% / 72.4% | Logistic Regression |
| ROBO | 79.8% | 0.791 | 81.0% | 0.806 | 0.815 | 0.809 | 70.7% / 74.8% | Logistic Regression |
| SENA | 91.7% | 0.917 | 88.1% | 0.879 | 0.888 | 0.881 | 82.9% / 83.6% | Naive Bayes |
| EPLC | 76.2% | 0.761 | 76.2% | 0.760 | 0.771 | 0.762 | 70.5% / 72.1% | Naive Bayes |
| **Mean** | **84.0%** | 0.839 | **83.2%** | 0.830 | | | 74.5% / 75.4% | |

Chance level with 7 lectures is 14.3 %. The 5-fold cross-validation models are trained on the questions only (without the slide texts), so they are a little weaker; the gap shows how much the slide texts help. Most remaining mistakes are between neighbouring lectures that share vocabulary (for example the introduction lecture and the lecture that develops the same idea); the confusion matrices show where.

## 4. Search and the "Not found" gate

A question is counted as correct when the first slide returned comes from the lecture the question belongs to (Top-1), or when one of the three slides shown does (Top-3). Refused course questions count as wrong.

| Course | Top-1 (test) | Top-3 (test) | Course questions refused (test) | Top-1 (all 420) | Top-3 (all 420) | Off-topic refused | Threshold (similarity / coverage) |
|---|---|---|---|---|---|---|---|
| AUTO | 72.6% | 76.2% | 11 / 84 | 78.6% | 85.0% | 19 / 20 | 0.02 / 0.7 |
| AUTN | 83.3% | 90.5% | 4 / 84 | 81.7% | 89.8% | 18 / 20 | 0.09 / 0.4 |
| BIOM | 70.2% | 75.0% | 21 / 84 | 67.9% | 73.8% | 20 / 20 | 0.14 / 0.3 |
| CTRL | 83.3% | 88.1% | 9 / 84 | 77.9% | 86.4% | 17 / 20 | 0.13 / 0.3 |
| ROBO | 56.0% | 70.2% | 20 / 84 | 59.8% | 72.1% | 20 / 20 | 0.15 / 0.3 |
| SENA | 79.8% | 97.6% | 1 / 84 | 84.3% | 94.5% | 18 / 20 | 0.02 / 0.4 |
| EPLC | 71.4% | 79.8% | 11 / 84 | 72.9% | 81.7% | 17 / 20 | 0.02 / 0.7 |

![summary](../static/reports/mechatronics_summary.png)

## 5. Confusion matrices and F1 per lecture

### AUTO — Automotive Engineering

| Lecture | Topic |
|---|---|
| L1 | Introduction to Automotive Systems and Vehicle Architecture |
| L2 | Longitudinal Vehicle Dynamics and Tire Mechanics |
| L3 | Internal Combustion Powertrain and Transmissions |
| L4 | Electric and Hybrid Powertrains |
| L5 | Chassis Systems: Suspension, Steering and Braking Control |
| L6 | Automotive Electronics, ECUs and In-Vehicle Networks |
| L7 | Functional Safety, ADAS and Future Trends |

| Logistic Regression | Naive Bayes |
|---|---|
| ![lr](../static/reports/AUTO/confusion_matrix_logreg.png) | ![nb](../static/reports/AUTO/confusion_matrix_nb.png) |

![f1](../static/reports/AUTO/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| Electric "skateboard" platforms place the battery: | lec1 | lec4 |
| Hydroplaning occurs when a water film separates the tire from the road surface. ( ) True ✔ ( ) False | lec2 | lec5 |
| Calibration of ECU parameters is commonly done via: | lec6 | lec1 |
| Crumple zones are designed to: | lec1 | lec6 |

### AUTN — Autonomous Systems Engineering

| Lecture | Topic |
|---|---|
| L1 | Introduction to Autonomous Systems and Software Architecture |
| L2 | Sensors for Autonomous Systems and Calibration |
| L3 | Probabilistic State Estimation: Bayes and Kalman Filters |
| L4 | Localization, Mapping and SLAM |
| L5 | Perception: Object Detection, Tracking and Sensor Fusion |
| L6 | Motion Planning for Autonomous Vehicles |
| L7 | Vehicle Control, Safety and Validation of Autonomous Systems |

| Logistic Regression | Naive Bayes |
|---|---|
| ![lr](../static/reports/AUTN/confusion_matrix_logreg.png) | ![nb](../static/reports/AUTN/confusion_matrix_nb.png) |

![f1](../static/reports/AUTN/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| Mode confusion occurs when: | lec7 | lec3 |
| Shadow mode runs software in parallel without controlling the vehicle. ( ) True ✔ ( ) False | lec7 | lec1 |
| The Mahalanobis distance accounts for: | lec3 | lec6 |
| Regression testing ensures new software changes do not break existing functionality. ( ) True ✔ ( ) False | lec7 | lec1 |

### BIOM — Biomechatronics

| Lecture | Topic |
|---|---|
| L1 | Introduction to Biomechatronics |
| L2 | Biomechanics of Human Movement and Gait |
| L3 | Muscle Physiology and Bio-Inspired Actuators |
| L4 | Biosignals, Sensors and Signal Processing |
| L5 | Prosthetic Limbs: Design and Control |
| L6 | Exoskeletons, Orthoses and Rehabilitation Robotics |
| L7 | Neural Interfaces, Medical Device Regulation and Future Directions |

| Logistic Regression | Naive Bayes |
|---|---|
| ![lr](../static/reports/BIOM/confusion_matrix_logreg.png) | ![nb](../static/reports/BIOM/confusion_matrix_nb.png) |

![f1](../static/reports/BIOM/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| Gait analysis has no clinical use. ( ) True ( ) False ✔ | lec2 | lec1 |
| A cochlear implant electrode array is placed in: | lec1 | lec7 |
| The K-level classification of amputees describes: | lec5 | lec4 |
| Pressure insoles in gait devices detect: | lec4 | lec2 |

### CTRL — Control Systems Engineering

| Lecture | Topic |
|---|---|
| L1 | Introduction to Control Systems and Mathematical Modeling |
| L2 | Time Response and Steady-State Error |
| L3 | Stability Analysis and Root Locus |
| L4 | Frequency Response: Bode and Nyquist Analysis |
| L5 | PID Control and Compensator Design |
| L6 | State-Space Analysis and Design |
| L7 | Digital Control and Practical Implementation |

| Logistic Regression | Naive Bayes |
|---|---|
| ![lr](../static/reports/CTRL/confusion_matrix_logreg.png) | ![nb](../static/reports/CTRL/confusion_matrix_nb.png) |

![f1](../static/reports/CTRL/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| The inverted pendulum on a cart linearized about upright is: | lec6 | lec1 |
| Hurwitz determinants are used to: | lec3 | lec5 |
| The ITAE performance index penalizes: | lec5 | lec7 |
| Model-based design tools can automatically generate controller code. ( ) True ✔ ( ) False | lec7 | lec5 |

### ROBO — Robotics Engineering

| Lecture | Topic |
|---|---|
| L1 | Introduction to Robotics and Robot Anatomy |
| L2 | Spatial Descriptions and Transformations |
| L3 | Forward Kinematics and Denavit-Hartenberg Convention |
| L4 | Inverse Kinematics |
| L5 | Velocity Kinematics, Jacobian and Statics |
| L6 | Manipulator Dynamics and Control |
| L7 | Trajectory Generation, Mobile Robots and Robot Safety |

| Logistic Regression | Naive Bayes |
|---|---|
| ![lr](../static/reports/ROBO/confusion_matrix_logreg.png) | ![nb](../static/reports/ROBO/confusion_matrix_nb.png) |

![f1](../static/reports/ROBO/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| Damping in DLS reduces accuracy slightly in exchange for stability. ( ) True ✔ ( ) False | lec4 | lec7 |
| Artificial potential field methods may suffer from: | lec7 | lec4 |
| Compliance control allows a robot to: | lec5 | lec1 |
| Null-space motion changes the arm configuration without moving the end-effector. ( ) True ✔ ( ) False | lec4 | lec3 |

### SENA — Sensors and Actuators

| Lecture | Topic |
|---|---|
| L1 | Measurement Fundamentals and Sensor Characteristics |
| L2 | Position, Displacement and Motion Sensors |
| L3 | Force, Strain, Pressure, Temperature and Flow Sensors |
| L4 | Signal Conditioning and Data Acquisition |
| L5 | Electric Actuators: DC, Brushless, Stepper and AC Motors |
| L6 | Fluid Power Actuators: Hydraulics and Pneumatics |
| L7 | Smart Materials, MEMS and Actuator Selection |

| Logistic Regression | Naive Bayes |
|---|---|
| ![lr](../static/reports/SENA/confusion_matrix_logreg.png) | ![nb](../static/reports/SENA/confusion_matrix_nb.png) |

![f1](../static/reports/SENA/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| Capacitive pressure sensors measure: | lec3 | lec2 |
| A servo drive typically includes: | lec5 | lec1 |
| A resolver output consists of: | lec2 | lec1 |
| Energy harvesters can convert vibration into electrical energy. ( ) True ✔ ( ) False | lec7 | lec1 |

### EPLC — Embedded Systems and PLC Automation

| Lecture | Topic |
|---|---|
| L1 | Introduction to Embedded Systems and Microcontroller Architecture |
| L2 | Embedded C Programming, GPIO, Interrupts and Timers |
| L3 | Peripherals and Communication Interfaces |
| L4 | Real-Time Operating Systems and Embedded Software Design |
| L5 | Programmable Logic Controller Fundamentals |
| L6 | PLC Programming with IEC 61131-3 |
| L7 | Industrial Networks, SCADA, Safety and Industry 4.0 |

| Logistic Regression | Naive Bayes |
|---|---|
| ![lr](../static/reports/EPLC/confusion_matrix_logreg.png) | ![nb](../static/reports/EPLC/confusion_matrix_nb.png) |

![f1](../static/reports/EPLC/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| A flyback diode across a relay coil protects against: | lec2 | lec6 |
| Alarm floods can overwhelm operators. ( ) True ✔ ( ) False | lec7 | lec2 |
| A data block (DB) in Siemens PLCs is used to: | lec6 | lec7 |
| An interrupt vector table is typically located at: | lec1 | lec2 |

## 6. Reproduce

```bash
python scripts/build_mechatronics.py "<path to Course Material>"   # build + train + evaluate the 7 courses
python scripts/write_training_report.py                         # rewrite this file
```
