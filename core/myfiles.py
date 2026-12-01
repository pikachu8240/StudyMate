"""My files: a student uploads his own notes / summaries / slides and the site studies them with him.

Nothing is sent to an outside AI service. Each file is turned into short passages (one per page or section), every
passage gets the course topic it talks about (the course's own topic classifier), and the student gets a private
search index over his files. The Study Studio tools (summary, key terms, flash cards, quiz, mind map) then run on
these passages exactly as they run on the lecture slides.

Storage, one folder per student and course:
    data/myfiles/<student>/<course>/meta.json       list of files
    data/myfiles/<student>/<course>/passages.csv    the text, page by page
    data/myfiles/<student>/<course>/files/<id>.<ext>
"""
import io
import json
import re
import secrets
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import config

EXTS = {"pdf", "docx", "pptx", "txt", "md", "png", "jpg", "jpeg", "webp"}
MAX_FILES = 15                 # per course
MAX_BYTES = 15 * 1024 * 1024   # per file
MAX_TOTAL = 80 * 1024 * 1024   # per student, all courses
MAX_PAGES = 120                # pages read from one file
MAX_OCR = 10                   # picture-only pages read with OCR in one file
SECTION_WORDS = 180            # Word / text files are cut into sections of about this many words


def ROOT():
    return config.BASE_DIR / "data" / "myfiles"


def _safe(s):
    return re.sub(r"[^A-Za-z0-9_-]", "", (s or "").replace(":", "_"))[:60] or "x"


def folder(student, course):
    return ROOT() / _safe(student) / _safe(course)


def _meta_file(student, course):
    return folder(student, course) / "meta.json"


def files(student, course):
    try:
        return json.loads(_meta_file(student, course).read_text(encoding="utf-8")).get("files", [])
    except (OSError, ValueError):
        return []


def _save_meta(student, course, items):
    f = _meta_file(student, course)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps({"files": items}, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(f)


def used_bytes(student):
    d = ROOT() / _safe(student)
    return sum(p.stat().st_size for p in d.rglob("*") if p.is_file()) if d.exists() else 0


def get(student, course, fid):
    return next((f for f in files(student, course) if f["id"] == fid), None)


def path_of(student, course, fid):
    f = get(student, course, fid)
    if not f:
        return None
    p = folder(student, course) / "files" / f"{fid}.{f['ext']}"
    return p if p.exists() else None


# ------------------------------------------------------------------ reading the text
def _clean(t):
    t = (t or "").replace("\x00", " ").replace("\r", "")
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{2,}", "\n", t)
    return t.strip()


def _ocr_png(data):
    from core import photoq
    if not photoq.available():
        return ""
    try:
        return photoq.read(data)
    except Exception:
        return ""


def _sections(text):
    """Cut a long text into sections of about SECTION_WORDS words, on paragraph ends when possible."""
    out, cur, n = [], [], 0
    for para in [p for p in re.split(r"\n+", text) if p.strip()]:
        w = len(para.split())
        if cur and n + w > SECTION_WORDS:
            out.append("\n".join(cur)); cur, n = [], 0
        cur.append(para); n += w
    if cur:
        out.append("\n".join(cur))
    return out[:MAX_PAGES]


def _pdf_pages(data):
    """[(page, text)] and the number of pages that were read with OCR."""
    pages = []
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "f.pdf"
        p.write_bytes(data)
        try:
            out = subprocess.run(["pdftotext", "-enc", "UTF-8", str(p), "-"], capture_output=True, timeout=120).stdout.decode("utf-8", "ignore")
            pages = out.split("\f")
            if pages and not pages[-1].strip():
                pages = pages[:-1]
        except Exception:
            pages = []
        if not any(x.strip() for x in pages):
            try:
                from pypdf import PdfReader
                pages = [(pg.extract_text() or "") for pg in PdfReader(str(p)).pages]
            except Exception:
                pages = []
        pages = [_clean(x) for x in pages[:MAX_PAGES]]
        ocr = 0
        for i, txt in enumerate(pages):                     # picture-only pages: render and read them
            if len(txt.split()) >= 5 or ocr >= MAX_OCR:
                continue
            try:
                subprocess.run(["pdftoppm", "-f", str(i + 1), "-l", str(i + 1), "-r", "150", "-png", str(p), str(Path(d) / "pg")],
                               capture_output=True, timeout=60)
                img = sorted(Path(d).glob("pg*.png"))
                if img:
                    pages[i] = _clean(_ocr_png(img[0].read_bytes()))
                    for x in img:
                        x.unlink()
                    ocr += 1
            except Exception:
                pass
    return [(i + 1, t) for i, t in enumerate(pages)], ocr


def extract(name, data):
    """(ext, [(page, text)], ocr_pages). Raises ValueError('type' | 'size' | 'empty')."""
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in EXTS:
        raise ValueError("type")
    if not data or len(data) > MAX_BYTES:
        raise ValueError("size")
    ocr = 0
    if ext == "pdf":
        if not data.startswith(b"%PDF"):
            raise ValueError("type")
        pages, ocr = _pdf_pages(data)
    elif ext == "docx":
        import docx
        d = docx.Document(io.BytesIO(data))
        text = "\n".join(p.text for p in d.paragraphs)
        for tb in d.tables:
            for row in tb.rows:
                text += "\n" + " | ".join(c.text for c in row.cells)
        pages = list(enumerate(_sections(_clean(text)), start=1))
    elif ext == "pptx":
        from pptx import Presentation
        prs = Presentation(io.BytesIO(data))
        pages = []
        for i, s in enumerate(prs.slides, start=1):
            parts = [sh.text_frame.text for sh in s.shapes if getattr(sh, "has_text_frame", False) and sh.has_text_frame]
            pages.append((i, _clean("\n".join(parts))))
        pages = pages[:MAX_PAGES]
    elif ext in ("txt", "md"):
        pages = list(enumerate(_sections(_clean(data.decode("utf-8", "ignore"))), start=1))
    else:                                                     # a photo of notes
        txt = _ocr_png(data)
        ocr = 1
        pages = list(enumerate(_sections(_clean(txt)), start=1)) or [(1, "")]
    if not any(len(t.split()) >= 5 for _, t in pages):
        raise ValueError("empty")
    return ext, pages, ocr


# ------------------------------------------------------------------ adding / deleting
def add(student, course, name, data, topic_of=None):
    """Store a file and its passages. topic_of(text) -> topic code or ''. Returns the file record."""
    items = files(student, course)
    if len(items) >= MAX_FILES:
        raise ValueError("count")
    from core import quota
    if not quota.allows("s:" + student, len(data)):                 # the admin sets each person's space (core/quota.py)
        raise ValueError("quota")
    ext, pages, ocr = extract(name, data)
    fid = secrets.token_hex(5)
    num = max([f["n"] for f in items] or [0]) + 1
    d = folder(student, course)
    (d / "files").mkdir(parents=True, exist_ok=True)
    (d / "files" / f"{fid}.{ext}").write_bytes(data)
    title = re.sub(r"\s+", " ", Path(name).stem).strip()[:80] or f"File {num}"
    rows = []
    for page, text in pages:
        if len(text.split()) < 5:
            continue
        tps = (topic_of(text) if topic_of else []) or []
        if isinstance(tps, str):
            tps = [tps] if tps else []
        rows.append({"passage_id": f"{fid}-{page}", "course": course, "lecture": num, "lecture_title": title, "slide": page,
                     "text": text, "topic": tps[0] if tps else "", "topics": "|".join(tps), "file": fid})
    import pandas as pd
    old = _passages(student, course)
    new = pd.DataFrame(rows)
    allp = pd.concat([old, new], ignore_index=True) if not old.empty else new
    allp.to_csv(d / "passages.csv", index=False)
    rec = {"id": fid, "n": num, "name": name[:120], "title": title, "ext": ext, "size": len(data),
           "pages": len(pages), "read": len(rows), "empty": len(pages) - len(rows), "ocr": ocr,
           "words": int(sum(len(r["text"].split()) for r in rows)), "uploaded": time.strftime("%Y-%m-%d %H:%M")}
    _save_meta(student, course, items + [rec])
    return rec


def delete(student, course, fid):
    items = files(student, course)
    keep = [f for f in items if f["id"] != fid]
    if len(keep) == len(items):
        return False
    d = folder(student, course)
    for f in items:
        if f["id"] == fid:
            try:
                (d / "files" / f"{fid}.{f['ext']}").unlink()
            except OSError:
                pass
    p = _passages(student, course)
    if not p.empty:
        p = p[p["file"] != fid]
        p.to_csv(d / "passages.csv", index=False)
    _save_meta(student, course, keep)
    return True


def delete_all(student):
    """Everything of one student (account deletion)."""
    shutil.rmtree(ROOT() / _safe(student), ignore_errors=True)


def _passages(student, course):
    import pandas as pd
    f = folder(student, course) / "passages.csv"
    if not f.exists():
        return pd.DataFrame(columns=["passage_id", "course", "lecture", "lecture_title", "slide", "text", "topic", "topics", "file"])
    p = pd.read_csv(f, dtype={"file": str, "topic": str, "topics": str}).fillna("")
    if "topics" not in p.columns:
        p["topics"] = p["topic"]
    return p


def passages(student, course):
    return _passages(student, course)


# ------------------------------------------------------------------ search over my files
def search(student, course, question, k=5):
    """[{file, title, n, page, text, score}] best passages for the question (TF-IDF + cosine, the course's method)."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    from core.assistant import norm
    p = _passages(student, course)
    if p.empty or not question.strip():
        return []
    docs = [norm(t) for t in p["text"]]
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1)
    try:
        m = vec.fit_transform(docs)
    except ValueError:
        return []
    s = cosine_similarity(vec.transform([norm(question)]), m).ravel()
    out = []
    for i in s.argsort()[::-1][:k]:
        if s[i] <= 0.04:
            break
        r = p.iloc[int(i)]
        out.append({"file": r["file"], "title": r["lecture_title"], "n": int(r["lecture"]), "page": int(r["slide"]),
                    "text": r["text"], "score": round(float(s[i]), 3)})
    return out


# ------------------------------------------------------------------ notes (what the site tells the student about his files)
def notes(student, course, topics_df, mastery, lang="en", engine=None, lecture_titles=None):
    """Short remarks about the student's files of this course: [{kind, text, topic?}].

    topics_df:   the course topics (topic, name, name_ar)
    mastery:     {topic: level 0..1} of this student
    engine:      the course search engine (optional) to tell which lecture each file follows
    """
    ar = lang == "ar"
    items = files(student, course)
    p = _passages(student, course)
    if not items or p.empty:
        return []
    name = dict(zip(topics_df.topic, topics_df.name_ar if ar else topics_df.name))
    out = []
    import pandas as pd
    covered = pd.Series([t for ts in p["topics"] for t in str(ts).split("|") if t]).value_counts()
    if covered.empty:
        out.append({"kind": "info", "text": "ملفاتك مش شبه مواضيع المادة دي؛ اتأكد إنك مختار المادة الصح من فوق." if ar
                    else "Your files do not look like the topics of this course; check that the right course is chosen above."})
    else:
        missing = [name.get(t, t) for t in topics_df.topic if t not in covered.index]
        if missing:
            lst = "، ".join(missing[:6]) if ar else ", ".join(missing[:6])
            more = " …" if len(missing) > 6 else ""
            out.append({"kind": "gap", "text": (f"ملفاتك مش بتغطي: {lst}{more}. راجع المواضيع دي من المحاضرات." if ar
                                                else f"Your files do not cover: {lst}{more}. Revise these topics from the lectures.")})
        else:
            out.append({"kind": "ok", "text": "ملفاتك بتغطي كل مواضيع المادة." if ar else "Your files cover every topic of the course."})
        weak = [(t, mastery.get(t, 0.0)) for t in covered.index if mastery.get(t, 0.0) < 0.4]
        for t, lvl in sorted(weak, key=lambda x: x[1])[:3]:
            pages = p[p["topics"].astype(str).str.split("|").apply(lambda ts: t in ts)]
            by_file = {}
            for r in pages.itertuples():
                by_file.setdefault(r.lecture_title, []).append(str(int(r.slide)))
            where = "؛ ".join(f"«{k}» ص {', '.join(v[:5])}" for k, v in list(by_file.items())[:2]) if ar else \
                "; ".join(f"“{k}” p. {', '.join(v[:5])}" for k, v in list(by_file.items())[:2])
            out.append({"kind": "weak", "topic": t,
                        "text": (f"«{name.get(t, t)}» موجود في ملفاتك ومستواك فيه لسه ضعيف ({round(lvl * 100)}%). اقرا: {where}، وبعدين اتدرب."
                                 if ar else f"“{name.get(t, t)}” is in your files and your level is still low ({round(lvl * 100)}%). Read {where}, then practise.")})

    if engine is not None:
        for f in items:
            sub = p[p["file"] == f["id"]]
            votes = {}
            for txt in sub["text"].head(40):
                try:
                    hits = engine.search(txt[:600], k=1)[1]
                except Exception:
                    hits = []
                if hits:
                    lec = str(hits[0].get("lecture", ""))
                    votes[lec] = votes.get(lec, 0) + 1
            if votes:
                lec, n = max(votes.items(), key=lambda x: x[1])
                if lec and n >= max(2, 0.5 * len(sub)):
                    t = (lecture_titles or {}).get(lec, "")
                    out.append({"kind": "match", "text": (f"«{f['title']}» ماشي مع محاضرة {lec}" + (f" ({t})" if t else "") + "."
                                                          if ar else f"“{f['title']}” follows lecture {lec}" + (f" ({t})" if t else "") + ".")})
    unread = [f for f in items if f.get("empty")]
    for f in unread[:3]:
        out.append({"kind": "info", "text": (f"«{f['title']}»: {f['empty']} صفحة مفيهاش نص اتقري (صور أو صفحات فاضية)."
                                             if ar else f"“{f['title']}”: {f['empty']} page(s) had no readable text (pictures or blank pages).")})
    words = int(sum(f.get("words", 0) for f in items))
    out.append({"kind": "time", "text": (f"قراءة كل ملفاتك بتاخد حوالي {max(1, round(words / 180))} دقيقة."
                                         if ar else f"Reading all your files takes about {max(1, round(words / 180))} minutes.")})
    return out
