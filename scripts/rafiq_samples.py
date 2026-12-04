"""Sample messages for the report: what layer 0 (care rules) and layer 1 (the trained model) decide for each one.
Writes static/reports/care_nlu/sample_phrases.csv.   Run: python scripts/rafiq_samples.py"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import care, franco, quick, rafiq_nlu as N

SAMPLES = ["انا هنتحر", "ana 3ayez amot", "I want to end my life", "عايز اموت", "هموت من الضحك",
           "انا مخنوق اوي", "انا مخنوق", "ana mekhno2", "I feel so empty and hopeless", "انا تعبان", "اناتعبان", "انا عيان ومش هقدر احضر امتحان بكرة",
           "انا قلقان من امتحان الكنترول", "I'm so stressed about the finals", "مش عايز اذاكر", "I passed the exam!", "انا مبسوط النهاردة",
           "اعملي خطة 10 ايام للامبيديد", "make me a study plan for 5 days", "امتحني في الدوائر", "quiz me on control",
           "عندي امتحان يوم 21/12", "فكرني ان عندي امتحان يوم 15/12", "remind me to revise lecture 3 tomorrow",
           "ابعت رسالة لدكتور الامبيديد قوله اني تعبان النهاردة", "send a message to the control doctor", "ايه هو قانون كيرشوف",
           "what is a PID controller", "مستوايا عامل ازاي", "مين كسب الماتش امبارح", "what's the weather tomorrow", "ازيك يا رفيق"]

ACTION = {"crisis": "urgent alert to admin + course doctors, hotline to the student (human takes over)",
          "support": "warm reply + counselling unit and hotline, no alert", "excuse": "excuse sent to the course doctor in Chat",
          "ask_reason": "asks what happened (sick? miss an exam?)", "ask_absence": "asks which exam / lecture"}
L1 = {"plan_request": "builds a study plan + calendar sessions", "quiz_request": "creates a real exam on the Exams page", "exam_date": "saves the exam date, asks the time",
      "reminder": "adds a reminder (site + e-mail)", "message_doctor": "sends the message to the course doctor", "study_question": "finds the course + lecture, short answer, link",
      "progress_request": "shows the student's levels", "off_topic": "says it only helps with study", "smalltalk": "greets / small talk"}


def main():
    out = os.path.join("static", "reports", "care_nlu", "sample_phrases.csv")
    rows = []
    for t in SAMPLES:
        rule = care.classify(t)["kind"]
        if rule != "crisis" and quick.is_message_doctor(t):
            rule = None                                   # the site does the same: "message the doctor: I'm tired" is a request to send
        p = N.predict(t)
        lvl = N.care_level(t, p.get("scores", {})) if p else None
        intent = str(p["intent"]) if p else ""
        if rule:
            layer, action = "0 (care rules)", ACTION.get(rule, rule)
        elif lvl:
            layer, action = "1 (model)", ACTION.get(lvl, lvl)
        else:
            layer, action = "1 (model)", L1.get(intent, "admin-editable reply for " + intent)
        rows.append({"message": t, "franco_reading": franco.to_arabic(t) if franco.is_franco(t) else "", "rule": rule or "",
                     "model_class": intent, "model_class_ar": N.LABEL_AR.get(intent, ""), "confidence": round(float(p["conf"]), 3) if p else "",
                     "decided_by_layer": layer, "what_rafiq_does": action})
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    for r in rows:
        print(r["message"], "|", r["rule"], "|", r["model_class"], r["confidence"], "|", r["what_rafiq_does"])


if __name__ == "__main__":
    main()
