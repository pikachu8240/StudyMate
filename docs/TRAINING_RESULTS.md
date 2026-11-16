# Training data and results — the 20 Mechatronics courses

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
| **FLUD** | Fluid Mechanics | ميكانيكا الموائع | 7 | 105 | 420 (259 / 161) |
| **PELC** | Power Electronics | إلكترونيات القدرة | 7 | 105 | 420 (259 / 161) |
| **STAT** | Statics | الاستاتيكا | 7 | 105 | 420 (259 / 161) |
| **DYNA** | Engineering Dynamics | الديناميكا الهندسية | 7 | 105 | 420 (259 / 161) |
| **STRM** | Strength of Materials | مقاومة المواد | 7 | 105 | 420 (259 / 161) |
| **THRM** | Engineering Thermodynamics | الديناميكا الحرارية | 7 | 105 | 420 (259 / 161) |
| **HEAT** | Heat Transfer | انتقال الحرارة | 7 | 105 | 420 (259 / 161) |
| **MDSN** | Machine Design | تصميم الآلات | 7 | 105 | 420 (259 / 161) |
| **CIRC** | Electric Circuits | الدوائر الكهربية | 7 | 105 | 420 (259 / 161) |
| **EMCH** | Electrical Machines | الآلات الكهربية | 7 | 105 | 420 (259 / 161) |
| **DLOG** | Digital Logic Design | التصميم المنطقي الرقمي | 7 | 105 | 420 (259 / 161) |
| **SIGS** | Signals and Systems | الإشارات والنظم | 7 | 105 | 420 (259 / 161) |
| **MCNC** | Manufacturing Processes and CNC | عمليات التصنيع والتحكم الرقمي CNC | 7 | 105 | 420 (259 / 161) |
| | **Total** | | **140** | **2100** | **8400** |

**Sources** (all inside the repository):

* `data/<CODE>/lectures/` — the 7 lecture PDFs of each course (15 slides each).
* `data/<CODE>/lecture_json/` — the same lectures as structured files (title, bullets, note, equations of every slide).
* `data/<CODE>/question_variants.csv` — the TRAINING questions attached to their best slide (search index expansion; test questions are never added).
* `data/<CODE>/question_bank_source/` — the original question banks: *Questions* (for students) and *Questions and Answers* (with the correct answer and an explanation).
* `data/<CODE>/questions_labeled.csv` — the 420 bank questions, each labelled with its lecture (`lec1` … `lec7`) and marked `train` or `test`.
* `data/<CODE>/passages.csv` — the slide texts the search engine answers from.
* `data/<CODE>/exams/bank.json` — the exam bank (420 questions with their correct answers) used by the Exams page.
* `data/<CODE>/question_bank.csv` — practice questions with two hints each (from the multiple-choice questions).
* `data/<CODE>/offtopic_test.csv` — 40 questions outside every course (English and Arabic) that the site must refuse.

## 2. How the models were trained

1. **Split** — for each course the 420 labelled questions are split **80 % / 20 %** (336 train / 84 test), stratified by lecture, `random_state = 42`. The test questions are never used for training or tuning.
2. **Topic classifier** — TF-IDF of word 1–2-grams + character 3–5-grams, then **Multinomial Naive Bayes**, **Logistic Regression** and their **soft-vote ensemble**. Training data = the 336 training questions + the slide texts of the course: one row per slide from the PDF, plus one row per slide and one per bullet from the structured slide files.
3. **Model choice without looking at the test set** — 5-fold cross-validation on the 336 training questions (each fold also gets the slide texts); the model with the best CV accuracy is kept and re-trained on all 420 questions + slides: `models/<CODE>/topic_classifier.joblib`. Test accuracy of all three is reported.
4. **Search index** — TF-IDF / BM25 / LSA over the slide texts. **Index expansion:** every training question is attached to the best slide of its own lecture (`question_variants.csv`), so student wording finds the slide; the 84 test questions are never added.
5. **"Not found" gate** — the similarity threshold and word-coverage rule are chosen by grid search on the 336 training questions + 20 off-topic questions. Because the training questions are inside the expanded index, each half of them is scored on an index expanded with the *other* half only (2-fold cross-fitting); results are reported on the 84 test questions + the other 20 off-topic questions.

## 3. Topic classifier (84 held-out questions per course)

| Course | NB acc. | LR acc. | Ensemble acc. | Kept model | Kept acc. | Kept macro-F1 | Kept CV (train) |
|---|---|---|---|---|---|---|---|
| AUTO | 85.7% | 83.3% | 85.7% | Ensemble NB + LR | **85.7%** | 0.853 | 88.1% |
| AUTN | 88.1% | 88.1% | 89.3% | Naive Bayes | **88.1%** | 0.877 | 89.9% |
| BIOM | 91.7% | 89.3% | 91.7% | Ensemble NB + LR | **91.7%** | 0.916 | 87.5% |
| CTRL | 88.1% | 86.9% | 86.9% | Ensemble NB + LR | **86.9%** | 0.869 | 84.8% |
| ROBO | 77.4% | 78.6% | 77.4% | Logistic Regression | **78.6%** | 0.790 | 81.0% |
| SENA | 94.0% | 89.3% | 92.9% | Logistic Regression | **89.3%** | 0.894 | 90.5% |
| EPLC | 89.3% | 83.3% | 89.3% | Logistic Regression | **83.3%** | 0.828 | 84.5% |
| FLUD | 89.3% | 84.5% | 86.9% | Ensemble NB + LR | **86.9%** | 0.866 | 86.6% |
| PELC | 78.6% | 79.8% | 79.8% | Naive Bayes | **78.6%** | 0.778 | 79.8% |
| STAT | 84.5% | 86.9% | 86.9% | Ensemble NB + LR | **86.9%** | 0.869 | 87.5% |
| DYNA | 83.3% | 77.4% | 82.1% | Ensemble NB + LR | **82.1%** | 0.821 | 84.2% |
| STRM | 94.0% | 94.0% | 94.0% | Logistic Regression | **94.0%** | 0.941 | 92.2% |
| THRM | 81.0% | 78.6% | 81.0% | Ensemble NB + LR | **81.0%** | 0.807 | 88.7% |
| HEAT | 89.3% | 85.7% | 90.5% | Naive Bayes | **89.3%** | 0.893 | 89.0% |
| MDSN | 89.3% | 90.5% | 89.3% | Ensemble NB + LR | **89.3%** | 0.892 | 93.2% |
| CIRC | 96.4% | 92.9% | 96.4% | Ensemble NB + LR | **96.4%** | 0.964 | 92.3% |
| EMCH | 91.7% | 86.9% | 90.5% | Naive Bayes | **91.7%** | 0.917 | 89.3% |
| DLOG | 96.4% | 92.9% | 92.9% | Ensemble NB + LR | **92.9%** | 0.928 | 92.0% |
| SIGS | 88.1% | 84.5% | 85.7% | Naive Bayes | **88.1%** | 0.874 | 87.2% |
| MCNC | 91.7% | 88.1% | 92.9% | Ensemble NB + LR | **92.9%** | 0.927 | 87.5% |
| **Mean** | 88.4% | 86.1% | 88.1% | | **87.7%** | | |

Chance level with 7 lectures is 14.3 %. Before this round (seven courses, questions + PDF slide text only, model chosen on the test set) the mean was 84.0 % (NB) / 83.2 % (LR). Most remaining mistakes are between neighbouring lectures that share vocabulary; the confusion matrices show where.

## 4. Search and the "Not found" gate

A question is counted as correct when the first slide returned comes from the lecture the question belongs to (Top-1), or when one of the three slides shown does (Top-3). Refused course questions count as wrong.

| Course | Top-1 (test) | Top-3 (test) | Course questions refused (test) | Top-1 (all 420) | Top-3 (all 420) | Off-topic refused | Threshold (similarity / coverage) |
|---|---|---|---|---|---|---|---|
| AUTO | 73.8% | 81.0% | 11 / 84 | 94.3% | 96.2% | 19 / 20 | 0.02 / 0.8 |
| AUTN | 78.6% | 90.5% | 7 / 84 | 95.7% | 98.1% | 20 / 20 | 0.02 / 0.7 |
| BIOM | 81.0% | 90.5% | 6 / 84 | 96.0% | 97.9% | 19 / 20 | 0.09 / 0.6 |
| CTRL | 77.4% | 88.1% | 10 / 84 | 94.5% | 97.1% | 16 / 20 | 0.13 / 0.3 |
| ROBO | 71.4% | 85.7% | 7 / 84 | 93.3% | 97.1% | 20 / 20 | 0.02 / 0.7 |
| SENA | 86.9% | 94.0% | 2 / 84 | 96.7% | 98.3% | 19 / 20 | 0.11 / 0.4 |
| EPLC | 77.4% | 86.9% | 7 / 84 | 95.2% | 97.4% | 18 / 20 | 0.02 / 0.7 |
| FLUD | 82.1% | 92.9% | 1 / 84 | 95.5% | 98.6% | 19 / 20 | 0.09 / 0.6 |
| PELC | 75.0% | 91.7% | 4 / 84 | 94.8% | 98.3% | 20 / 20 | 0.11 / 0.6 |
| STAT | 79.8% | 90.5% | 1 / 84 | 95.2% | 98.1% | 20 / 20 | 0.02 / 0.6 |
| DYNA | 84.5% | 92.9% | 3 / 84 | 96.0% | 98.6% | 20 / 20 | 0.13 / 0.6 |
| STRM | 82.1% | 90.5% | 6 / 84 | 96.4% | 98.1% | 20 / 20 | 0.02 / 0.8 |
| THRM | 71.4% | 84.5% | 11 / 84 | 92.1% | 96.7% | 19 / 20 | 0.14 / 0.4 |
| HEAT | 75.0% | 86.9% | 8 / 84 | 94.0% | 96.9% | 19 / 20 | 0.14 / 0.3 |
| MDSN | 88.1% | 94.0% | 4 / 84 | 96.2% | 97.9% | 20 / 20 | 0.11 / 0.6 |
| CIRC | 83.3% | 91.7% | 7 / 84 | 96.0% | 97.9% | 20 / 20 | 0.13 / 0.6 |
| EMCH | 82.1% | 97.6% | 2 / 84 | 95.7% | 99.1% | 19 / 20 | 0.13 / 0.3 |
| DLOG | 79.8% | 92.9% | 6 / 84 | 94.8% | 97.4% | 19 / 20 | 0.02 / 0.7 |
| SIGS | 78.6% | 89.3% | 2 / 84 | 92.6% | 96.4% | 20 / 20 | 0.12 / 0.6 |
| MCNC | 89.3% | 89.3% | 6 / 84 | 97.1% | 97.4% | 20 / 20 | 0.12 / 0.6 |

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

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/AUTO/confusion_matrix_logreg.png) | ![nb](../static/reports/AUTO/confusion_matrix_nb.png) | ![ens](../static/reports/AUTO/confusion_matrix_ens.png) |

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

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/AUTN/confusion_matrix_logreg.png) | ![nb](../static/reports/AUTN/confusion_matrix_nb.png) | ![ens](../static/reports/AUTN/confusion_matrix_ens.png) |

![f1](../static/reports/AUTN/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| Inertial navigation alone provides drift-free long-term position. ( ) True ( ) False ✔ | lec4 | lec2 |
| Mode confusion occurs when: | lec7 | lec3 |
| Shadow mode runs software in parallel without controlling the vehicle. ( ) True ✔ ( ) False | lec7 | lec1 |
| The DARPA Grand Challenge (2004–2005) focused on: | lec1 | lec7 |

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

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/BIOM/confusion_matrix_logreg.png) | ![nb](../static/reports/BIOM/confusion_matrix_nb.png) | ![ens](../static/reports/BIOM/confusion_matrix_ens.png) |

![f1](../static/reports/BIOM/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| A cochlear implant electrode array is placed in: | lec1 | lec7 |
| The K-level classification of amputees describes: | lec5 | lec4 |
| A common benchmark for exoskeleton performance is reduction in: | lec1 | lec6 |
| Agonist-antagonist myoneural interface (AMI) aims to: | lec5 | lec3 |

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

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/CTRL/confusion_matrix_logreg.png) | ![nb](../static/reports/CTRL/confusion_matrix_nb.png) | ![ens](../static/reports/CTRL/confusion_matrix_ens.png) |

![f1](../static/reports/CTRL/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| Model-based design tools can automatically generate controller code. ( ) True ✔ ( ) False | lec7 | lec5 |
| The characteristic polynomial of a state-space system is: | lec6 | lec3 |
| In parallel PID form, Ki equals: | lec5 | lec1 |
| Lead compensation primarily improves: | lec3 | lec5 |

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

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/ROBO/confusion_matrix_logreg.png) | ![nb](../static/reports/ROBO/confusion_matrix_nb.png) | ![ens](../static/reports/ROBO/confusion_matrix_ens.png) |

![f1](../static/reports/ROBO/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| Damping in DLS reduces accuracy slightly in exchange for stability. ( ) True ✔ ( ) False | lec4 | lec1 |
| The transform from frame A to frame C can be found by chaining A→B and B→C transforms. ( ) True ✔ ( ) False | lec2 | lec3 |
| Artificial potential field methods may suffer from: | lec7 | lec4 |
| Back-drivability refers to: | lec6 | lec1 |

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

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/SENA/confusion_matrix_logreg.png) | ![nb](../static/reports/SENA/confusion_matrix_nb.png) | ![ens](../static/reports/SENA/confusion_matrix_ens.png) |

![f1](../static/reports/SENA/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| Quadrature channels A and B are offset by 90° in order to: | lec2 | lec1 |
| A servo drive typically includes: | lec5 | lec1 |
| A resolver output consists of: | lec2 | lec1 |
| An LVDT output is: | lec2 | lec1 |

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

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/EPLC/confusion_matrix_logreg.png) | ![nb](../static/reports/EPLC/confusion_matrix_nb.png) | ![ens](../static/reports/EPLC/confusion_matrix_ens.png) |

![f1](../static/reports/EPLC/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| The ESP32 is notable for integrating: | lec1 | lec2 |
| Alarm floods can overwhelm operators. ( ) True ✔ ( ) False | lec7 | lec3 |
| A data block (DB) in Siemens PLCs is used to: | lec6 | lec5 |
| An interrupt vector table is typically located at: | lec1 | lec2 |

### FLUD — Fluid Mechanics

| Lecture | Topic |
|---|---|
| L1 | Fluid Properties and Fundamental Concepts |
| L2 | Fluid Statics and Hydrostatic Forces |
| L3 | Fluid Kinematics and the Continuity Equation |
| L4 | Bernoulli and Energy Equations |
| L5 | Momentum Analysis of Flow Systems |
| L6 | Dimensional Analysis and Similitude |
| L7 | Viscous Pipe Flow, Losses and External Flow |

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/FLUD/confusion_matrix_logreg.png) | ![nb](../static/reports/FLUD/confusion_matrix_nb.png) | ![ens](../static/reports/FLUD/confusion_matrix_ens.png) |

![f1](../static/reports/FLUD/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| Pressure head is p divided by specific weight. ( ) True ✔ ( ) False | lec4 | lec1 |
| Lift is the aerodynamic force: | lec7 | lec6 |
| The Froude number compares: | lec5 | lec6 |
| Head loss h_L has units of: | lec4 | lec7 |

### PELC — Power Electronics

| Lecture | Topic |
|---|---|
| L1 | Introduction to Power Electronics and Power Semiconductor Devices |
| L2 | Diode Rectifiers |
| L3 | Phase-Controlled Rectifiers |
| L4 | DC-DC Converters: Buck, Boost and Buck-Boost |
| L5 | Isolated DC-DC Converters and Switch-Mode Power Supplies |
| L6 | DC-AC Inverters and PWM Techniques |
| L7 | Motor Drives, Gate Drivers, Thermal Design and Applications |

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/PELC/confusion_matrix_logreg.png) | ![nb](../static/reports/PELC/confusion_matrix_nb.png) | ![ens](../static/reports/PELC/confusion_matrix_ens.png) |

![f1](../static/reports/PELC/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| A thyristor (SCR) can be turned on by: | lec1 | lec3 |
| The Ćuk converter uses a capacitor for energy transfer. ( ) True ✔ ( ) False | lec4 | lec5 |
| Sine-wave filters at drive outputs are used to: | lec7 | lec6 |
| The dual active bridge (DAB) converter is: | lec5 | lec3 |

### STAT — Statics

| Lecture | Topic |
|---|---|
| L1 | Introduction to Statics, Units and Force Vectors |
| L2 | Equilibrium of a Particle |
| L3 | Moments and Equivalent Force Systems |
| L4 | Equilibrium of Rigid Bodies |
| L5 | Structural Analysis: Trusses, Frames and Machines |
| L6 | Distributed Loads, Centroids and Centers of Gravity |
| L7 | Friction and Area Moments of Inertia |

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/STAT/confusion_matrix_logreg.png) | ![nb](../static/reports/STAT/confusion_matrix_nb.png) | ![ens](../static/reports/STAT/confusion_matrix_ens.png) |

![f1](../static/reports/STAT/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| The cross product is commutative. ( ) True ( ) False ✔ | lec3 | lec1 |
| A two-force member's forces act along the line joining the two points of application. ( ) True ✔ ( ) False | lec2 | lec4 |
| Equilibrium equations are independent of the chosen coordinate system orientation. ( ) True ✔ ( ) False | lec4 | lec2 |
| The cross product j × i equals: | lec3 | lec1 |

### DYNA — Engineering Dynamics

| Lecture | Topic |
|---|---|
| L1 | Kinematics of Particles |
| L2 | Kinetics of Particles: Newton's Second Law |
| L3 | Work-Energy and Impulse-Momentum for Particles |
| L4 | Planar Kinematics of Rigid Bodies |
| L5 | Planar Kinetics of Rigid Bodies |
| L6 | Energy and Momentum Methods for Rigid Bodies |
| L7 | Mechanical Vibrations |

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/DYNA/confusion_matrix_logreg.png) | ![nb](../static/reports/DYNA/confusion_matrix_nb.png) | ![ens](../static/reports/DYNA/confusion_matrix_ens.png) |

![f1](../static/reports/DYNA/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| Kinetic energy can be negative. ( ) True ( ) False ✔ | lec3 | lec6 |
| In the moment equation about a point P not at G: | lec5 | lec4 |
| A pendulum rod rotates about a fixed axis. ( ) True ✔ ( ) False | lec4 | lec5 |
| Crumple zones in cars are designed to: | lec3 | lec2 |

### STRM — Strength of Materials

| Lecture | Topic |
|---|---|
| L1 | Stress and Strain Fundamentals |
| L2 | Mechanical Properties and Axial Deformation |
| L3 | Torsion of Shafts |
| L4 | Shear Force and Bending Moment Diagrams |
| L5 | Bending and Shear Stresses in Beams |
| L6 | Stress Transformation, Mohr's Circle and Combined Loading |
| L7 | Beam Deflection and Column Buckling |

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/STRM/confusion_matrix_logreg.png) | ![nb](../static/reports/STRM/confusion_matrix_nb.png) | ![ens](../static/reports/STRM/confusion_matrix_ens.png) |

![f1](../static/reports/STRM/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| Indeterminate beams can be solved by equilibrium alone. ( ) True ( ) False ✔ | lec4 | lec2 |
| Columns buckle about the axis of maximum moment of inertia. ( ) True ( ) False ✔ | lec7 | lec5 |
| Plane stress means all stresses are zero. ( ) True ( ) False ✔ | lec1 | lec6 |
| A material with higher E under the same stress has: | lec2 | lec6 |

### THRM — Engineering Thermodynamics

| Lecture | Topic |
|---|---|
| L1 | Basic Concepts, Properties and Energy |
| L2 | Properties of Pure Substances |
| L3 | First Law for Closed Systems |
| L4 | First Law for Control Volumes |
| L5 | The Second Law and Heat Engines |
| L6 | Entropy and Isentropic Efficiency |
| L7 | Power and Refrigeration Cycles |

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/THRM/confusion_matrix_logreg.png) | ![nb](../static/reports/THRM/confusion_matrix_nb.png) | ![ens](../static/reports/THRM/confusion_matrix_ens.png) |

![f1](../static/reports/THRM/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| A process at constant pressure is: | lec1 | lec3 |
| 27 °C in kelvin is: | lec1 | lec5 |
| Heat at constant pressure equals enthalpy change. ( ) True ✔ ( ) False | lec3 | lec2 |
| Superheating reduces turbine exit moisture. ( ) True ✔ ( ) False | lec7 | lec6 |

### HEAT — Heat Transfer

| Lecture | Topic |
|---|---|
| L1 | Introduction and Modes of Heat Transfer |
| L2 | Steady One-Dimensional Conduction and Thermal Resistance |
| L3 | Extended Surfaces: Fins and Heat Sinks |
| L4 | Transient Conduction |
| L5 | Convection Fundamentals and External Flow |
| L6 | Internal Flow and Natural Convection |
| L7 | Radiation and Heat Exchangers |

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/HEAT/confusion_matrix_logreg.png) | ![nb](../static/reports/HEAT/confusion_matrix_nb.png) | ![ens](../static/reports/HEAT/confusion_matrix_ens.png) |

![f1](../static/reports/HEAT/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| Anodized black heat sinks improve: | lec3 | lec7 |
| Forced convection in air with a few m/s typically gives h compared with natural convection: | lec5 | lec1 |
| Forced convection uses fans or pumps. ( ) True ✔ ( ) False | lec1 | lec6 |
| Increasing NTU beyond about 3: | lec7 | lec3 |

### MDSN — Machine Design

| Lecture | Topic |
|---|---|
| L1 | Design Process, Materials and Factor of Safety |
| L2 | Fatigue Failure and Endurance Limit |
| L3 | Shafts, Keys and Couplings |
| L4 | Rolling-Element and Journal Bearings |
| L5 | Gears |
| L6 | Fasteners, Power Screws and Springs |
| L7 | Belts, Chains, Clutches and Brakes |

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/MDSN/confusion_matrix_logreg.png) | ![nb](../static/reports/MDSN/confusion_matrix_nb.png) | ![ens](../static/reports/MDSN/confusion_matrix_ens.png) |

![f1](../static/reports/MDSN/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| Vertical ball screw axes may need holding brakes. ( ) True ✔ ( ) False | lec6 | lec7 |
| Gear forces acting on a shaft produce: | lec3 | lec5 |
| Precision robot joints often use: | lec5 | lec6 |
| CFRP has very high: | lec1 | lec7 |

### CIRC — Electric Circuits

| Lecture | Topic |
|---|---|
| L1 | Circuit Variables and Basic Laws |
| L2 | Circuit Analysis Techniques and Theorems |
| L3 | Operational Amplifiers |
| L4 | Capacitors, Inductors and First-Order Circuits |
| L5 | Second-Order Circuits |
| L6 | Sinusoidal Steady-State Analysis |
| L7 | AC Power and Three-Phase Circuits |

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/CIRC/confusion_matrix_logreg.png) | ![nb](../static/reports/CIRC/confusion_matrix_nb.png) | ![ens](../static/reports/CIRC/confusion_matrix_ens.png) |

![f1](../static/reports/CIRC/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| A second-order Butterworth filter rolls off at: | lec3 | lec5 |
| KCL can be applied to a closed surface. ( ) True ✔ ( ) False | lec1 | lec2 |
| Power p = v i. ( ) True ✔ ( ) False | lec1 | lec7 |

### EMCH — Electrical Machines

| Lecture | Topic |
|---|---|
| L1 | Magnetic Circuits and Electromechanical Energy Conversion |
| L2 | Transformers |
| L3 | DC Machines: Construction and Generators |
| L4 | DC Motors and Speed Control |
| L5 | Three-Phase Induction Motors |
| L6 | Synchronous Machines |
| L7 | Special Machines: BLDC, Stepper, Servo and Motor Selection |

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/EMCH/confusion_matrix_logreg.png) | ![nb](../static/reports/EMCH/confusion_matrix_nb.png) | ![ens](../static/reports/EMCH/confusion_matrix_ens.png) |

![f1](../static/reports/EMCH/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| Efficiency of a DC generator is: | lec3 | lec4 |
| Servo motors in robots are usually: | lec6 | lec3 |
| f = n P / 120. ( ) True ✔ ( ) False | lec6 | lec5 |
| Induction motors are popular because they are: | lec5 | lec4 |

### DLOG — Digital Logic Design

| Lecture | Topic |
|---|---|
| L1 | Number Systems and Codes |
| L2 | Boolean Algebra and Logic Gates |
| L3 | Combinational Logic Minimization |
| L4 | Combinational Building Blocks |
| L5 | Sequential Logic: Latches and Flip-Flops |
| L6 | Counters, Registers and Finite State Machines |
| L7 | Memory, Programmable Logic and HDLs |

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/DLOG/confusion_matrix_logreg.png) | ![nb](../static/reports/DLOG/confusion_matrix_nb.png) | ![ens](../static/reports/DLOG/confusion_matrix_ens.png) |

![f1](../static/reports/DLOG/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| A quadrature encoder decoder can be implemented as: | lec6 | lec4 |
| F = sum m(0, 2, 8, 10) in four variables simplifies to: | lec3 | lec2 |
| Lookup tables (ROM) can replace: | lec4 | lec7 |
| HDLs describe sequential software only. ( ) True ( ) False ✔ | lec7 | lec5 |

### SIGS — Signals and Systems

| Lecture | Topic |
|---|---|
| L1 | Signals: Classification and Operations |
| L2 | LTI Systems and Convolution |
| L3 | Fourier Series |
| L4 | Fourier Transform |
| L5 | Laplace Transform and System Analysis |
| L6 | Sampling and Discrete-Time Systems |
| L7 | Digital Filters and the Discrete Fourier Transform |

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/SIGS/confusion_matrix_logreg.png) | ![nb](../static/reports/SIGS/confusion_matrix_nb.png) | ![ens](../static/reports/SIGS/confusion_matrix_ens.png) |

![f1](../static/reports/SIGS/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| A pole at z = 0.9 corresponds to a response that: | lec6 | lec5 |
| A sensor with 200 Hz bandwidth should be sampled at least at: | lec6 | lec4 |
| Linear time-invariant systems never: | lec2 | lec1 |
| Moving averages are low-pass filters. ( ) True ✔ ( ) False | lec2 | lec7 |

### MCNC — Manufacturing Processes and CNC

| Lecture | Topic |
|---|---|
| L1 | Introduction to Manufacturing and Materials Processing |
| L2 | Casting, Forming and Sheet Metal Processes |
| L3 | Metal Cutting Fundamentals |
| L4 | Machining Operations and Machine Tools |
| L5 | CNC Fundamentals |
| L6 | CNC Programming and CAM |
| L7 | Additive Manufacturing, Metrology and Industry 4.0 |

| Logistic Regression | Naive Bayes | Ensemble |
|---|---|---|
| ![lr](../static/reports/MCNC/confusion_matrix_logreg.png) | ![nb](../static/reports/MCNC/confusion_matrix_nb.png) | ![ens](../static/reports/MCNC/confusion_matrix_ens.png) |

![f1](../static/reports/MCNC/per_class_f1.png)

Examples of mistakes of the kept model:

| Question | True | Predicted |
|---|---|---|
| Laser engravers are commonly controlled by: | lec6 | lec5 |
| Zirconia is used in dental milling. ( ) True ✔ ( ) False | lec1 | lec4 |
| FDM print time is roughly proportional to: | lec7 | lec1 |
| Linear motion in CNC axes is typically provided by: | lec4 | lec5 |

## 6. Image model (which course / lecture is a slide photo from?)

2100 slides of 20 courses (140 lectures) rendered as images; 1478 for training, 202 for choosing the fusion weight, **420 for the test, as phone-like photos** (tilt, crop, light, blur, JPEG). Script: `scripts/train_image_model.py`; Colab: `notebooks/StudyMate_Image_Model_v2.ipynb`.

| Model | Course accuracy (20) | Lecture accuracy (140) |
|---|---|---|
| November: CNN only, AI course (7 lectures, 250 pictures) | — | 26% |
| CNN only (MobileNetV2 transfer learning) | 19.8% | 4.5% |
| OCR + text model | 93.8% | 89.8% |
| CNN + OCR combined (w = 0.1) — **used** | 93.6% | 90.0% |

* **CNN** — MobileNetV2 with ImageNet weights (transfer learning), 224×224, global average pooling → softmax head, trained on the clean slides + 3 augmented photo copies.
* **OCR + text** — Tesseract → TF-IDF (words + letters) → P(course) × P(lecture | course), trained on the training slides' text and the question banks.
* **Fusion** — log p = log p_text + w · log p_CNN, w = 0.1 chosen on the validation photos.
* Every slide uses the same template, so the CNN alone sees only layout and figures; reading the words is what separates 140 lectures. The site uses the text half after OCR (the free host has no TensorFlow).

| Accuracy | Combined model | CNN only |
|---|---|---|
| ![acc](../static/reports/image_model/accuracy.png) | ![cm](../static/reports/image_model/confusion_course_combined.png) | ![cnn](../static/reports/image_model/confusion_course_cnn.png) |

## 7. Reproduce

```bash
python scripts/build_mechatronics.py "<path to Course Material>"   # build + train + evaluate every course
python scripts/train_image_model.py                           # image model (needs the rendered slides and Tesseract)
python scripts/write_training_report.py                         # rewrite this file
```
