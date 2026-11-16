"""Build the seven Mechatronics courses of StudyMate from the course material and train / evaluate their models.

Input (the folder given by the lecturer):
    Course Material/Mechatronics_Lectures/<NN_name>/*_L01_*.pdf ... *_L07_*.pdf      7 lectures per course
    Course Material/Mechatronics_Question_Banks_v5/<NN_name>/*_Questions_and_Answers_EN.pdf   420 questions (37 MCQ + 23 T/F per lecture)
    Course Material/course_codes.xlsx                                                 suggested course codes

Output, for every course <CODE>:
    data/<CODE>/lectures/                 the lecture PDFs
    data/<CODE>/question_bank_source/     the original question-bank PDFs (what the models were trained on)
    data/<CODE>/passages.csv              slide texts (one row per slide)
    data/<CODE>/topics.csv                one topic per lecture (English + Arabic names)
    data/<CODE>/questions_labeled.csv     the 420 bank questions labelled with their lecture (classifier data)
    data/<CODE>/question_bank.csv         practice questions with hints and keywords
    data/<CODE>/offtopic_test.csv         questions that must be refused
    data/<CODE>/exams/bank.json           the exam bank (MCQ + true/false with the correct answers)
    models/<CODE>/                        topic classifier + search index + threshold
    static/reports/<CODE>/                metrics.json, confusion matrices, per-topic F1, search hit rates
    static/reports/mechatronics_summary.png and docs/TRAINING_RESULTS.md

Run:  python scripts/build_mechatronics.py "<path to Course Material>"
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

import config
from core import exams as EX
from core.autocourse import regenerate, save_lecture
from core.classifier import TopicClassifier, make_pipeline
from core.search import SearchEngine, threshold_file

SEED = 42

COURSES = {
    "01_automotive": ("AUTO", "Automotive Engineering", "هندسة السيارات", [
        "مقدمة في أنظمة السيارات ومعمارية المركبة", "ديناميكا المركبة الطولية وميكانيكا الإطارات", "مجموعة نقل الحركة بمحرك الاحتراق الداخلي وصناديق التروس",
        "مجموعات نقل الحركة الكهربائية والهجينة", "أنظمة الشاسيه: التعليق والتوجيه والتحكم في الفرامل", "إلكترونيات السيارات ووحدات التحكم الإلكترونية وشبكات المركبة",
        "السلامة الوظيفية وأنظمة مساعدة السائق والاتجاهات المستقبلية"]),
    "02_autonomous": ("AUTN", "Autonomous Systems Engineering", "هندسة الأنظمة الذاتية", [
        "مقدمة في الأنظمة الذاتية ومعمارية البرمجيات", "حساسات الأنظمة الذاتية ومعايرتها", "تقدير الحالة الاحتمالي: مرشحات بايز وكالمان",
        "تحديد الموقع ورسم الخرائط وSLAM", "الإدراك: اكتشاف الأجسام وتتبعها ودمج الحساسات", "تخطيط الحركة للمركبات الذاتية",
        "التحكم في المركبة وسلامة الأنظمة الذاتية والتحقق منها"]),
    "03_biomechatronics": ("BIOM", "Biomechatronics", "الميكاترونكس الحيوية", [
        "مقدمة في الميكاترونكس الحيوية", "الميكانيكا الحيوية لحركة الإنسان والمشي", "فسيولوجيا العضلات والمشغلات المستوحاة من الأحياء",
        "الإشارات الحيوية والحساسات ومعالجة الإشارات", "الأطراف الصناعية: التصميم والتحكم", "الهياكل الخارجية والأجهزة التقويمية وروبوتات التأهيل",
        "الواجهات العصبية وتنظيم الأجهزة الطبية والاتجاهات المستقبلية"]),
    "04_control": ("CTRL", "Control Systems Engineering", "هندسة نظم التحكم", [
        "مقدمة في نظم التحكم والنمذجة الرياضية", "الاستجابة الزمنية وخطأ الحالة المستقرة", "تحليل الاستقرار والمحل الهندسي للجذور",
        "الاستجابة الترددية: تحليل بود ونايكويست", "التحكم PID وتصميم المعوِّضات", "تحليل وتصميم فضاء الحالة",
        "التحكم الرقمي والتطبيق العملي"]),
    "05_robotics": ("ROBO", "Robotics Engineering", "هندسة الروبوتات", [
        "مقدمة في الروبوتات وتشريح الروبوت", "الأوصاف المكانية والتحويلات", "الكينماتيكا الأمامية وطريقة دينافيت-هارتنبرج",
        "الكينماتيكا العكسية", "كينماتيكا السرعة والجاكوبيان والاستاتيكا", "ديناميكا الأذرع الروبوتية والتحكم فيها",
        "توليد المسارات والروبوتات المتنقلة وسلامة الروبوتات"]),
    "06_sensors_actuators": ("SENA", "Sensors and Actuators", "الحساسات والمشغلات", [
        "أساسيات القياس وخصائص الحساسات", "حساسات الموضع والإزاحة والحركة", "حساسات القوة والانفعال والضغط والحرارة والتدفق",
        "تهيئة الإشارات واكتساب البيانات", "المشغلات الكهربائية: محركات التيار المستمر وعديمة الفرش والخطوية والتيار المتردد",
        "مشغلات القدرة المائعة: الهيدروليك والنيوماتيك", "المواد الذكية وMEMS واختيار المشغل"]),
    "07_embedded_plc": ("EPLC", "Embedded Systems and PLC Automation", "النظم المدمجة وأتمتة المتحكمات المنطقية المبرمجة", [
        "مقدمة في النظم المدمجة ومعمارية المتحكمات الدقيقة", "برمجة C المدمجة والمداخل والمخارج والمقاطعات والمؤقتات",
        "الطرفيات وواجهات الاتصال", "أنظمة التشغيل في الزمن الحقيقي وتصميم البرمجيات المدمجة", "أساسيات المتحكمات المنطقية المبرمجة PLC",
        "برمجة PLC بمعيار IEC 61131-3", "الشبكات الصناعية وSCADA والسلامة والصناعة 4.0"]),
    "08_fluid_mechanics": ("FLUD", "Fluid Mechanics", "ميكانيكا الموائع", [
        "خواص الموائع والمفاهيم الأساسية", "استاتيكا الموائع والقوى الهيدروستاتيكية", "كينماتيكا الموائع ومعادلة الاستمرارية",
        "معادلتا برنولي والطاقة", "تحليل كمية الحركة لأنظمة السريان", "التحليل البُعدي والتشابه", "السريان اللزج في المواسير والفواقد والسريان الخارجي"]),
    "09_power_electronics": ("PELC", "Power Electronics", "إلكترونيات القدرة", [
        "مقدمة في إلكترونيات القدرة وأشباه موصلات القدرة", "مقومات الدايود", "المقومات المتحكم في زاوية إطلاقها",
        "محولات DC-DC: الخافض والرافع والخافض-الرافع", "محولات DC-DC المعزولة ومصادر القدرة ذات التبديل", "العواكس DC-AC وتقنيات PWM",
        "مشغلات المحركات ومشغلات البوابات والتصميم الحراري والتطبيقات"]),
    "10_statics": ("STAT", "Statics", "الاستاتيكا", [
        "مقدمة في الاستاتيكا والوحدات ومتجهات القوة", "اتزان الجسيم", "العزوم وأنظمة القوى المكافئة", "اتزان الأجسام الجاسئة",
        "التحليل الإنشائي: الجمالونات والإطارات والآلات", "الأحمال الموزعة والمراكز الهندسية ومراكز الثقل", "الاحتكاك وعزوم القصور الذاتي للمساحات"]),
    "11_dynamics": ("DYNA", "Engineering Dynamics", "الديناميكا الهندسية", [
        "كينماتيكا الجسيمات", "كيناتيكا الجسيمات: قانون نيوتن الثاني", "الشغل والطاقة والدفع وكمية الحركة للجسيمات",
        "الكينماتيكا المستوية للأجسام الجاسئة", "الكيناتيكا المستوية للأجسام الجاسئة", "طرق الطاقة وكمية الحركة للأجسام الجاسئة", "الاهتزازات الميكانيكية"]),
    "12_strength_of_materials": ("STRM", "Strength of Materials", "مقاومة المواد", [
        "أساسيات الإجهاد والانفعال", "الخواص الميكانيكية والتشوه المحوري", "لي الأعمدة", "مخططات قوى القص وعزوم الانحناء",
        "إجهادات الانحناء والقص في الكمرات", "تحويل الإجهادات ودائرة مور والأحمال المركبة", "انحراف الكمرات وانبعاج الأعمدة"]),
    "13_thermodynamics": ("THRM", "Engineering Thermodynamics", "الديناميكا الحرارية", [
        "المفاهيم الأساسية والخواص والطاقة", "خواص المواد النقية", "القانون الأول للأنظمة المغلقة", "القانون الأول لأحجام التحكم",
        "القانون الثاني والآلات الحرارية", "الإنتروبي والكفاءة الأيزنتروبية", "دورات القدرة والتبريد"]),
    "14_heat_transfer": ("HEAT", "Heat Transfer", "انتقال الحرارة", [
        "مقدمة وأنماط انتقال الحرارة", "التوصيل المستقر أحادي البعد والمقاومة الحرارية", "الأسطح الممتدة: الزعانف ومشتتات الحرارة",
        "التوصيل العابر", "أساسيات الحمل والسريان الخارجي", "السريان الداخلي والحمل الطبيعي", "الإشعاع والمبادلات الحرارية"]),
    "15_machine_design": ("MDSN", "Machine Design", "تصميم الآلات", [
        "عملية التصميم والمواد ومعامل الأمان", "الفشل بالكلال وحد التحمل", "الأعمدة والخوابير والوصلات", "رولمان البلي والكراسي الانزلاقية",
        "التروس", "وسائل الربط وأعمدة القدرة اللولبية والياي", "السيور والجنازير والقوابض والفرامل"]),
    "16_electric_circuits": ("CIRC", "Electric Circuits", "الدوائر الكهربية", [
        "متغيرات الدائرة والقوانين الأساسية", "طرق تحليل الدوائر والنظريات", "مكبرات العمليات", "المكثفات والملفات ودوائر الرتبة الأولى",
        "دوائر الرتبة الثانية", "تحليل الحالة المستقرة الجيبية", "القدرة المترددة والدوائر ثلاثية الأوجه"]),
    "17_electrical_machines": ("EMCH", "Electrical Machines", "الآلات الكهربية", [
        "الدوائر المغناطيسية وتحويل الطاقة الكهروميكانيكي", "المحولات", "آلات التيار المستمر: التركيب والمولدات",
        "محركات التيار المستمر والتحكم في السرعة", "المحركات الحثية ثلاثية الأوجه", "الآلات التزامنية", "الآلات الخاصة: BLDC والخطوية والسيرفو واختيار المحرك"]),
    "18_digital_logic": ("DLOG", "Digital Logic Design", "التصميم المنطقي الرقمي", [
        "أنظمة العد والأكواد", "الجبر البولياني والبوابات المنطقية", "تبسيط الدوائر التوافقية", "وحدات البناء التوافقية",
        "المنطق التتابعي: الماسكات والقلابات", "العدادات والمسجلات وآلات الحالة المحدودة", "الذاكرة والمنطق القابل للبرمجة ولغات وصف العتاد"]),
    "19_signals_systems": ("SIGS", "Signals and Systems", "الإشارات والنظم", [
        "الإشارات: التصنيف والعمليات", "النظم الخطية الثابتة زمنيًا والالتفاف", "متسلسلة فورييه", "تحويل فورييه",
        "تحويل لابلاس وتحليل النظم", "أخذ العينات والنظم المتقطعة", "المرشحات الرقمية وتحويل فورييه المتقطع"]),
    "20_manufacturing_cnc": ("MCNC", "Manufacturing Processes and CNC", "عمليات التصنيع والتحكم الرقمي CNC", [
        "مقدمة في التصنيع وتشغيل المواد", "السباكة والتشكيل وعمليات الصاج", "أساسيات قطع المعادن", "عمليات التشغيل وماكينات العدد",
        "أساسيات CNC", "برمجة CNC وCAM", "التصنيع الإضافي والقياسات والصناعة 4.0"]),
}

OFFTOPIC = ["who won the last football world cup", "how do i cook koshari at home", "what is the capital of australia",
            "best phone to buy this year", "how many calories are in a banana", "who wrote romeo and juliet", "when did world war two end",
            "how do i make a youtube channel", "what is the price of gold today", "how to grow tomatoes on a balcony",
            "what is the plot of the movie titanic", "how do i learn to play guitar", "what is photosynthesis in plants",
            "who is the richest person in the world", "how to tie a tie", "what is the meaning of life", "recommend a good novel to read",
            "how to lose weight quickly", "what time is it in tokyo", "how do vaccines work in the body",
            "what is the history of the pyramids", "how to bake a chocolate cake", "explain the rules of chess", "what is bitcoin",
            "how do i apply for a passport", "which planet is the largest", "how to write a cover letter", "who painted the mona lisa",
            "what is the boiling point of water at sea level", "how do i change my wifi password", "ايه افضل مطعم في القاهرة",
            "مين كسب كاس العالم", "ازاي اعمل كيكة شوكولاتة", "ايه عاصمة فرنسا", "ازاي اتعلم السواقة", "ايه سعر الدهب النهارده",
            "مين كتب رواية الحرافيش", "ازاي اعمل حساب انستجرام", "ايه احسن موبايل", "ازاي اخس بسرعة"]


# ------------------------------------------------------------------ the question bank PDF
def parse_bank(pdf: Path):
    """[{n, lecture, type, question, options, answer, explanation}] from a 'Questions and Answers' PDF."""
    text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True).stdout.decode("utf-8", "ignore")
    counts = [(int(m.group(1)), int(m.group(2)), int(m.group(3)))
              for m in re.finditer(r"^\s*Lecture (\d+):.*?\s(\d+)\s+(\d+)\s*$", text.split("Total:")[0], re.M)]
    bounds, start = {}, 1
    for lec, mcq, tf in counts:
        bounds[lec] = (start, start + mcq + tf - 1)
        start += mcq + tf
    lecture_of = lambda n: next(l for l, (a, b) in bounds.items() if a <= n <= b)
    items, _ = EX.parse_file(pdf.name, pdf.read_bytes())
    out = []
    for it in items:
        opts = [re.sub(r"\s*✔\s*$", "", o).strip() for o in it["options"]]
        expl = re.sub(r"^\(?[a-dA-D]\)?\s*[—-]\s*|^(True|False)\s*[—-]\s*", "", it.get("answer_raw", "")).strip()
        kind = "tf" if len(opts) == 2 and {o.lower() for o in opts} == {"true", "false"} else "mcq"
        out.append({"n": it["n"], "lecture": lecture_of(it["n"]), "type": kind, "question": it["q"].strip(), "options": opts,
                    "answer": it["answer"], "explanation": expl})
    return out, counts


def _keywords(text):
    words = [w for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9\-\.]+", text) if len(w) > 2 and w.lower() not in
             {"the", "and", "for", "with", "are", "that", "its", "this", "from", "into", "only", "than", "not"}]
    return ";".join(dict.fromkeys(w.lower() for w in words[:4])) or text.lower()[:20]


# ------------------------------------------------------------------ one course
def _sub(root, base):
    """The newest version of a material folder: <base>_v7, <base>_v5 … or <base>."""
    cands = sorted(root.glob(base + "*"), key=lambda p: int((re.search(r"_v(\d+)$", p.name) or [0, 0])[1]), reverse=True)
    return next((c for c in cands if c.is_dir()), root / base)


def build_course(folder: str, root: Path, log):
    code, name_en, name_ar, ar_titles = COURSES[folder]
    P = config.course_paths(code)
    if P.data.exists():
        shutil.rmtree(P.data)
    shutil.rmtree(P.models, ignore_errors=True)
    shutil.rmtree(P.reports, ignore_errors=True)
    P.data.mkdir(parents=True)
    # 1) lectures
    for f in sorted((_sub(root, "Mechatronics_Lectures") / folder).glob("*.pdf")):
        m = re.search(r"_L(\d+)_(.*)\.pdf$", f.name)
        save_lecture(code, f.name, f.read_bytes(), number=int(m.group(1)), title=m.group(2).replace("_", " "))
    js = P.data / "lecture_json"
    js.mkdir()
    for f in sorted((_sub(root, "Mechatronics_Lectures") / folder).glob("*.json")):
        shutil.copy(f, js / f.name)                                         # slide titles / bullets / notes (structured text)
    src = P.data / "question_bank_source"
    src.mkdir()
    for f in (_sub(root, "Mechatronics_Question_Banks") / folder).glob("*.pdf"):
        shutil.copy(f, src / f.name)
    bank_pdf = next(src.glob("*_Questions_and_Answers_EN.pdf"))
    qs, counts = parse_bank(bank_pdf)
    titles_en = {}
    for line in subprocess.run(["pdftotext", "-layout", str(bank_pdf), "-"], capture_output=True).stdout.decode().split("Total:")[0].splitlines():
        m = re.match(r"^\s*Lecture (\d+):\s*(.*?)\s{2,}\d+\s+\d+\s*$", line)
        if m:
            titles_en[int(m.group(1))] = m.group(2).strip()
    # 2) course.json + topics (one per lecture) before the automatic build, so it keeps them
    P.info.write_text(json.dumps({"name_en": name_en, "name_ar": name_ar, "full": False, "curated": True,
                                  "source": "Mechatronics course material + question bank (" + _sub(root, "Mechatronics_Question_Banks").name + ")",
                                  "examples_en": [q["question"] for q in qs if q["question"].endswith("?") and len(q["question"]) < 70][:5],
                                  "examples_ar": []}, ensure_ascii=False, indent=1), encoding="utf-8")
    nums = sorted(titles_en)
    pd.DataFrame({"topic": [f"lec{n}" for n in nums], "name": [f"L{n}: {titles_en[n]}" for n in nums],
                  "name_ar": [f"م{n}: {ar_titles[n - 1]}" for n in nums],
                  "prerequisites": [""] + [f"lec{n}" for n in nums[:-1]],
                  "why": [f"lecture {n} builds on lecture {n - 1}" if n > 1 else "the introduction of the course" for n in nums]}
                 ).to_csv(P.topics, index=False, encoding="utf-8")
    # 3) labelled questions (the classifier data) and the practice bank
    lab = pd.DataFrame({"question": [q["question"] for q in qs], "topic": [f"lec{q['lecture']}" for q in qs],
                        "type": [q["type"] for q in qs], "n": [q["n"] for q in qs]})
    lab.to_csv(P.labeled, index=False, encoding="utf-8-sig")
    prac = []
    for q in qs:
        if q["type"] != "mcq" or q["answer"] is None:
            continue
        right = q["options"][q["answer"]]
        others = [o for i, o in enumerate(q["options"]) if i != q["answer"]]
        prac.append({"q_id": f"{code}-Q{q['n']:03d}", "topic": f"lec{q['lecture']}",
                     "question": q["question"] + "  (" + " / ".join(q["options"]) + ")",
                     "hint1": f"It is not: {others[0]}.", "hint2": q["explanation"] or f"It is not {others[1]} either.",
                     "answer": right + (f" — {q['explanation']}" if q["explanation"] else ""), "keywords": _keywords(right),
                     "lecture": q["lecture"], "slide": ""})
    pd.DataFrame(prac).to_csv(P.bank, index=False, encoding="utf-8-sig")
    pd.DataFrame({"question": OFFTOPIC}).to_csv(P.offtopic, index=False, encoding="utf-8-sig")
    # 4) passages, topics kept, search index (the same code the admin page uses)
    rep = regenerate(code)
    log(f"{code}: {rep['lectures']} lectures, {rep['slides']} slides, {len(qs)} bank questions")
    # 5) exam bank with answers
    items, _ = EX.parse_file(bank_pdf.name, bank_pdf.read_bytes())
    for it in items:
        it["options"] = [re.sub(r"\s*✔\s*$", "", o).strip() for o in it["options"]]
    EX.add_items(code, items, True)
    return code, qs, titles_en


# ------------------------------------------------------------------ training and evaluation
def train_and_evaluate(code, qs, titles):
    P = config.course_paths(code)
    lab = pd.read_csv(P.labeled)
    passages = pd.read_csv(P.passages).fillna("")
    tr_idx, te_idx = train_test_split(lab.index, test_size=0.2, stratify=lab.topic, random_state=SEED)
    tr, te = lab.loc[tr_idx], lab.loc[te_idx]
    lab["split"] = ["test" if i in set(te_idx) else "train" for i in lab.index]
    lab.to_csv(P.labeled, index=False, encoding="utf-8-sig")             # which questions trained the model and which tested it
    extra = pd.concat([passages.rename(columns={"text": "question"})[["question", "topic"]], slide_texts(code)], ignore_index=True)
    train_df = pd.concat([tr[["question", "topic"]], extra], ignore_index=True)
    labels = sorted(lab.topic.unique(), key=lambda t: int(t[3:]))
    names = [f"L{t[3:]}" for t in labels]
    res = {}
    for kind in KINDS:
        pipe = make_pipeline(kind).fit(train_df.question, train_df.topic)
        pred = pipe.predict(te.question)
        # model choice uses only the training questions: 5-fold CV on them (each fold also gets the slide texts)
        cvs = []
        for a, b in StratifiedKFold(5, shuffle=True, random_state=SEED).split(tr.question, tr.topic):
            f_tr = pd.concat([tr.iloc[a][["question", "topic"]], extra], ignore_index=True)
            m_ = make_pipeline(kind).fit(f_tr.question, f_tr.topic)
            cvs.append(accuracy_score(tr.iloc[b].topic, m_.predict(tr.iloc[b].question)))
        cv = np.array(cvs)
        rep = classification_report(te.topic, pred, labels=labels, output_dict=True, zero_division=0)
        res[kind] = {"accuracy": round(accuracy_score(te.topic, pred), 4), "macro_f1": round(f1_score(te.topic, pred, average="macro"), 4),
                     "macro_precision": round(rep["macro avg"]["precision"], 4), "macro_recall": round(rep["macro avg"]["recall"], 4),
                     "cv5_accuracy": round(float(cv.mean()), 4), "cv5_std": round(float(cv.std()), 4),
                     "per_topic": {t: {"precision": round(rep[t]["precision"], 3), "recall": round(rep[t]["recall"], 3),
                                       "f1": round(rep[t]["f1-score"], 3), "n": int(rep[t]["support"])} for t in labels},
                     "confusion": confusion_matrix(te.topic, pred, labels=labels).tolist()}
        res[kind]["errors"] = [{"question": q, "true": t, "pred": p} for q, t, p in zip(te.question, te.topic, pred) if t != p][:15]
    best = max(res, key=lambda k: (res[k]["cv5_accuracy"], k == "ens"))          # chosen on training CV, never on the test set
    # the model kept by the site: the best kind, trained on ALL labelled questions + slides
    full = make_pipeline(best).fit(pd.concat([lab[["question", "topic"]], extra]).question, pd.concat([lab[["question", "topic"]], extra]).topic)
    TopicClassifier(full, best).save(best=True, course=code)
    for extra in P.models.glob("topic_classifier_*.joblib"):          # one copy is enough: the site loads topic_classifier.joblib
        extra.unlink()
    # search index expansion: every TRAINING question is attached to the best slide of its own lecture
    # (data/<CODE>/question_variants.csv); test questions are never added
    expand_index(code, passages, tr)
    # the "Not found" gate: tuned on the TRAINING questions + half of the off-topic set, reported on the rest (no leakage)
    eng = SearchEngine.load(code)
    rng = np.random.RandomState(SEED)
    off_all = list(OFFTOPIC); rng.shuffle(off_all)
    off_tune, off_test = off_all[: len(off_all) // 2], off_all[len(off_all) // 2:]
    tune_q = list(tr.question)
    feats = lambda e, qq: [(e.best_score(q, "tfidf"), e.coverage(q)) for q in qq]
    # a training question is in the expanded index, so it would match itself: score each half of the training
    # questions on an index expanded with the OTHER half only (2-fold cross-fitting)
    var = pd.read_csv(P.data / "question_variants.csv", encoding="utf-8-sig")
    half = np.arange(len(tr)) % 2
    f_in = []
    for h in (0, 1):
        keep = set(np.array(tune_q)[half != h])
        e_h = engine_with(code, passages, var[var.question.isin(keep)])
        f_in += feats(e_h, list(np.array(tune_q)[half == h]))
    f_off = feats(eng, off_tune)
    best_t = (-1, 0.1, 0.5)
    for th in np.arange(0.02, 0.32, 0.01):
        for cov in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
            acc_in = np.mean([b >= th and c >= cov for b, c in f_in])
            rej = np.mean([not (b >= th and c >= cov) for b, c in f_off])
            score = 0.5 * acc_in + 0.5 * rej
            if score > best_t[0] + 1e-9:
                best_t = (score, round(float(th), 3), cov)
    joblib.dump({"similarity": best_t[1], "coverage": best_t[2], "topic_weight": 0.0}, threshold_file(code))
    eng.threshold, eng.min_coverage, eng.topic_weight = best_t[1], best_t[2], 0.0
    eng.save(code)
    test_n = set(te["n"])
    # search: does the first slide come from the lecture of the question? (the held-out test questions, and all 420)
    hits1 = hits3 = refused = 0
    t1 = t3 = tref = 0
    for q in qs:
        ok, hits = eng.search(q["question"], k=3)
        if not ok or not hits:
            refused += 1
            continue
        lecs = [h["lecture"] for h in hits]
        hits1 += lecs[0] == q["lecture"]
        hits3 += q["lecture"] in lecs
        if q["n"] in test_n:
            t1 += lecs[0] == q["lecture"]; t3 += q["lecture"] in lecs
    tref = sum(1 for q in qs if q["n"] in test_n) - 0
    test_refused = sum(1 for q in qs if q["n"] in test_n and not eng.is_in_course(q["question"])[0])
    off = off_test
    off_ref = sum(1 for q in off if not eng.is_in_course(q)[0])
    n, nt = len(qs), len(test_n)
    search = {"questions": n, "lecture_top1": round(hits1 / n, 4), "lecture_top3": round(hits3 / n, 4), "refused_course_questions": refused,
              "test_questions": nt, "test_top1": round(t1 / nt, 4), "test_top3": round(t3 / nt, 4), "test_refused": test_refused,
              "threshold": {"similarity": best_t[1], "coverage": best_t[2], "tuned_on": f"{len(tune_q)} training questions + {len(off_tune)} off-topic"},
              "offtopic_total": len(off), "offtopic_refused": off_ref}
    metrics = {"course": code, "train_questions": len(tr), "test_questions": len(te), "slides": int(len(passages)),
               "slide_texts_added_to_training": int(len(extra)), "topics": {t: titles[int(t[3:])] for t in labels},
               "classifier": res, "best_model": best, "search": search,
               "bank": {"total": n, "mcq": sum(q["type"] == "mcq" for q in qs), "tf": sum(q["type"] == "tf" for q in qs)}}
    P.reports.mkdir(parents=True, exist_ok=True)
    (P.reports / "training_metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=1), encoding="utf-8")
    _charts(P.reports, code, res, names, labels, search)
    return metrics


KINDS = ("nb", "logreg", "ens")


def slide_texts(code):
    """Training text from the structured slide files: one row per slide (title + bullets + note) and one per bullet."""
    rows = []
    for f in sorted((config.course_paths(code).data / "lecture_json").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        lec = f"lec{int(d['lecture_number'])}"
        for sl in d.get("slides", []):
            title = sl.get("title", "")
            rows.append((" ".join([title] + sl.get("bullets", []) + [sl.get("note", "")] + sl.get("equations", [])), lec))
            rows += [(title + " " + b, lec) for b in sl.get("bullets", [])]
    return pd.DataFrame(rows, columns=["question", "topic"])


def engine_with(code, passages, variants):
    """An in-memory search engine whose slides are expanded with these (passage_id, question) rows only."""
    from core.topics import topic_names
    p = passages.copy()
    p["topic_name"] = p["topic"].map(topic_names(code)).fillna("")
    p["index_extra"] = p["passage_id"].map(variants.groupby("passage_id")["question"].apply(" ".join).to_dict()).fillna("")
    return SearchEngine(p)


def expand_index(code, passages, train):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    from core.search import build_index
    vec = TfidfVectorizer(stop_words="english", sublinear_tf=True).fit(passages.text)
    M = vec.transform(passages.text)
    rows = []
    for q, t in zip(train.question, train.topic):
        idx = np.where(passages.lecture.values == int(t[3:]))[0]
        if not len(idx):
            continue
        sims = cosine_similarity(vec.transform([q]), M[idx]).ravel()
        rows.append({"passage_id": passages.passage_id.values[idx[sims.argmax()]], "question": q})
    pd.DataFrame(rows).to_csv(config.course_paths(code).data / "question_variants.csv", index=False, encoding="utf-8-sig")
    build_index(course=code)


def _charts(out, code, res, names, labels, search):
    for kind, title in (("logreg", "Logistic Regression"), ("nb", "Multinomial Naive Bayes"), ("ens", "Ensemble NB + LR")):
        cm = np.array(res[kind]["confusion"])
        fig, ax = plt.subplots(figsize=(5.4, 4.6), dpi=150)
        im = ax.imshow(cm, cmap="Blues")
        ax.set_xticks(range(len(names)), names); ax.set_yticks(range(len(names)), names)
        for i in range(len(names)):
            for j in range(len(names)):
                ax.text(j, i, cm[i, j], ha="center", va="center", color="white" if cm[i, j] > cm.max() / 2 else "#1e293b", fontsize=9)
        ax.set_xlabel("Predicted lecture"); ax.set_ylabel("True lecture")
        ax.set_title(f"{code} · {title}\naccuracy {res[kind]['accuracy']:.1%} · macro-F1 {res[kind]['macro_f1']:.3f}", fontsize=10)
        fig.colorbar(im, fraction=0.046); fig.tight_layout(); fig.savefig(out / f"confusion_matrix_{kind}.png"); plt.close(fig)
    fig, ax = plt.subplots(figsize=(6, 3.4), dpi=150)
    x = np.arange(len(names)); w = 0.38
    w = 0.27
    ax.bar(x - w, [res["nb"]["per_topic"][t]["f1"] for t in labels], w, label="Naive Bayes", color="#94a3b8")
    ax.bar(x, [res["logreg"]["per_topic"][t]["f1"] for t in labels], w, label="Logistic Regression", color="#2f5d9e")
    ax.bar(x + w, [res["ens"]["per_topic"][t]["f1"] for t in labels], w, label="Ensemble", color="#3d9970")
    ax.set_xticks(x, names); ax.set_ylim(0, 1.05); ax.set_ylabel("F1"); ax.set_title(f"{code} · F1 per lecture (test set)", fontsize=10)
    ax.legend(fontsize=8, loc="lower right"); ax.grid(axis="y", alpha=.3); fig.tight_layout(); fig.savefig(out / "per_class_f1.png"); plt.close(fig)


def summary(all_metrics, docs: Path):
    codes = [m["course"] for m in all_metrics]
    fig, ax = plt.subplots(figsize=(max(8, len(codes) * 0.62), 3.8), dpi=150)
    x = np.arange(len(codes)); w = 0.2
    series = [("Kept model accuracy", [m["classifier"][m["best_model"]]["accuracy"] for m in all_metrics], "#2f5d9e"),
              ("Kept model macro-F1", [m["classifier"][m["best_model"]]["macro_f1"] for m in all_metrics], "#94a3b8"),
              ("Search lecture Top-1", [m["search"]["test_top1"] for m in all_metrics], "#f2a541"),
              ("Search lecture Top-3", [m["search"]["test_top3"] for m in all_metrics], "#3d9970")]
    for i, (lab, vals, col) in enumerate(series):
        ax.bar(x + (i - 1.5) * w, vals, w, label=lab, color=col)
    ax.set_xticks(x, codes); ax.set_ylim(0, 1.05); ax.grid(axis="y", alpha=.3); ax.legend(fontsize=7, ncol=4, loc="lower center")
    ax.set_title("Mechatronics courses: topic classifier and search (held-out bank questions)", fontsize=10)
    fig.tight_layout(); fig.savefig(config.REPORTS_DIR / "mechatronics_summary.png"); plt.close(fig)
    (config.REPORTS_DIR / "mechatronics_summary.json").write_text(json.dumps(all_metrics, ensure_ascii=False, indent=1), encoding="utf-8")


def main(root):
    root = Path(root)
    out = []
    for folder in COURSES:
        code, qs, titles = build_course(folder, root, print)
        m = train_and_evaluate(code, qs, titles)
        try:
            from core import autoeval
            autoeval.run(code)
        except Exception as e:                                 # noqa: BLE001
            print("autoeval", code, e)
        s_ = m['search']
        print(f"  {code}: LR {m['classifier']['logreg']['accuracy']:.1%} / NB {m['classifier']['nb']['accuracy']:.1%} · "
              f"search test Top-1 {s_['test_top1']:.1%} Top-3 {s_['test_top3']:.1%}, refused {s_['test_refused']}/{s_['test_questions']} · "
              f"off-topic {s_['offtopic_refused']}/{s_['offtopic_total']} refused · θ={s_['threshold']}")
        out.append(m)
    summary(out, config.BASE_DIR / "docs")
    return out


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "Course Material")
