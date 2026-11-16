"""Image model of StudyMate: which course / lecture is this slide photo from?

  CNN   : MobileNetV2 (ImageNet weights, transfer learning) -> 1280 features -> softmax head (logistic regression),
          trained on the training slides + 3 photo-like augmented copies of each.
  OCR   : Tesseract reads the photo -> TF-IDF (words + letters) -> logistic regression trained on the text of the
          training slides and the course question banks.
  Fusion: log p = log p_ocr + w * log p_cnn, w chosen on a validation set taken from the training slides.
Test    : 20 % of the slides (never used for training or for choosing w), as phone-like photos.
"""
import glob, json, os, re, subprocess, sys
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
import numpy as np, pandas as pd
from PIL import Image, ImageFilter, ImageEnhance
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

REPO = "/home/claude/StudyMate"
OUT = REPO + "/static/reports/image_model"
os.makedirs(OUT, exist_ok=True)
files = np.load("/tmp/cnn/feat/files.npy")
base = [os.path.basename(f)[:-4] for f in files]
pref = np.array([b.split("_L")[0] for b in base])
CODE = {"AUTO": "AUTO", "AUTON": "AUTN", "BIOM": "BIOM", "CTRL": "CTRL", "ROBO": "ROBO", "SENS": "SENA", "EMBD": "EPLC", "FLUID": "FLUD",
        "PWR": "PELC", "STAT": "STAT", "DYN": "DYNA", "SOM": "STRM", "THERMO": "THRM", "HEAT": "HEAT", "MD": "MDSN", "CIRC": "CIRC",
        "EMACH": "EMCH", "DLD": "DLOG", "SIG": "SIGS", "MFG": "MCNC"}
course = np.array([CODE[p] for p in pref])
lecn = np.array([int(re.search(r"_L(\d+)_", b).group(1)) for b in base])
slide = np.array([int(b.rsplit("-", 1)[1]) for b in base])
lec = np.array([f"{c}-L{n}" for c, n in zip(course, lecn)])
idx = np.arange(len(files))
strat = np.array([p + re.search(r"_L(\d+)_", b).group(1) for p, b in zip(pref, base)])      # same split as ocr_test.py
tr_all, te = train_test_split(idx, test_size=0.2, stratify=strat, random_state=42)
assert (np.sort(te) == np.sort(np.load("/tmp/cnn/feat/split_te.npy"))).all()
tr, va = train_test_split(tr_all, test_size=0.12, stratify=lec[tr_all], random_state=1)

# ------------------------------------------------------------------ photos (test from ocr_test.py; validation made here)
rng = np.random.RandomState(11)
pdf_of = {os.path.basename(p)[:-4]: p for p in glob.glob("/tmp/cm7/Mechatronics_Lectures_v7/*/*.pdf")}
def photo(i, tag):
    out = f"/tmp/cnn/ocr/{tag}{i}_photo.jpg"
    if os.path.exists(out):
        return out
    stem, page = base[i].rsplit("-", 1)
    tmp = f"/tmp/cnn/ocr/{tag}{i}"
    subprocess.run(["pdftoppm", "-r", "90", "-png", "-f", str(int(page)), "-l", str(int(page)), "-singlefile", pdf_of[stem], tmp], check=True)
    im = Image.open(tmp + ".png").convert("RGB")
    im = im.rotate(rng.uniform(-6, 6), resample=Image.BICUBIC, expand=True, fillcolor=(200, 200, 200))
    W, H = im.size
    im = im.crop((int(W * rng.uniform(0, .05)), int(H * rng.uniform(0, .05)), W - int(W * rng.uniform(0, .05)), H - int(H * rng.uniform(0, .05))))
    im = ImageEnhance.Brightness(im).enhance(rng.uniform(.7, 1.15)).filter(ImageFilter.GaussianBlur(rng.uniform(0, .9)))
    im.save(out, quality=70)
    return out
def ocr(path):
    return subprocess.run(["tesseract", path, "-", "--psm", "3", "-l", "eng"], capture_output=True, text=True).stdout
test_ocr = {int(k): v for k, v in json.load(open("/tmp/cnn/ocr/test_ocr.json")).items()}
va_file = "/tmp/cnn/ocr/val_ocr.json"
if os.path.exists(va_file):
    val_ocr = {int(k): v for k, v in json.load(open(va_file)).items()}
else:
    val_ocr = {int(i): ocr(photo(i, "v")) for i in va}
    json.dump(val_ocr, open(va_file, "w"))
print("ocr ready", len(test_ocr), len(val_ocr), flush=True)

# ------------------------------------------------------------------ CNN features
import tensorflow as tf
cnn = tf.keras.applications.MobileNetV2(include_top=False, weights="/tmp/cnn/w/mnv2_notop.h5", pooling="avg", input_shape=(224, 224, 3))
pre = tf.keras.applications.mobilenet_v2.preprocess_input
arng = np.random.RandomState(3)
def aug(im):
    im = im.convert("RGB")
    im = im.rotate(arng.uniform(-6, 6), resample=Image.BICUBIC, expand=True, fillcolor=(200, 200, 200))
    W, H = im.size
    im = im.crop((int(W * arng.uniform(0, .05)), int(H * arng.uniform(0, .05)), W - int(W * arng.uniform(0, .05)), H - int(H * arng.uniform(0, .05))))
    return ImageEnhance.Brightness(im).enhance(arng.uniform(.7, 1.15)).filter(ImageFilter.GaussianBlur(arng.uniform(0, .9)))
def prep(im, size=224):
    im = im.convert("RGB"); im.thumbnail((size, size))
    c = Image.new("RGB", (size, size), (255, 255, 255)); c.paste(im, ((size - im.width) // 2, (size - im.height) // 2))
    return np.asarray(c, dtype="float32")
def feats(images):
    X = []
    for i in range(0, len(images), 64):
        X.append(cnn.predict(pre(np.stack([prep(im) for im in images[i:i + 64]])), verbose=0))
    return np.concatenate(X)
clean = np.load("/tmp/cnn/feat/mnv2_clean.npy")
cache = "/tmp/cnn/feat/train_aug3.npy"
if os.path.exists(cache):
    A = np.load(cache)
else:
    A = np.concatenate([feats([aug(Image.open(files[i])) for i in tr]) for _ in range(3)]); np.save(cache, A)
Xtr_cnn = np.vstack([clean[tr], A]); ytr_cnn = np.concatenate([lec[tr]] * 4)
F_te = feats([Image.open(f"/tmp/cnn/ocr/p{i}_photo.jpg") for i in te])
F_va = feats([Image.open(photo(i, "v")) for i in va])
sc = StandardScaler().fit(Xtr_cnn)
head = LogisticRegression(max_iter=3000, C=0.3).fit(sc.transform(Xtr_cnn), ytr_cnn)
classes = head.classes_
print("cnn trained", flush=True)

# ------------------------------------------------------------------ OCR text model
texts = {}
for f in glob.glob("/tmp/cm7/Mechatronics_Lectures_v7/*/*.json"):
    d = json.load(open(f)); stem = os.path.basename(f)[:-5]
    for s in d["slides"]:
        texts[f"{stem}-{int(s['slide_number']):02d}"] = " ".join([s.get("title", "")] + s.get("bullets", []) + [s.get("note", "")] + s.get("equations", []))
def slide_text(i):
    b = base[i]; stem, pg = b.rsplit("-", 1)
    return texts.get(f"{stem}-{int(pg):02d}", "")
tx, ty = [slide_text(i) for i in tr], list(lec[tr])
for code in set(course):
    lab = pd.read_csv(f"{REPO}/data/{code}/questions_labeled.csv")
    tx += list(lab.question); ty += [f"{code}-L{int(t[3:])}" for t in lab.topic]
vec = FeatureUnion([("w", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1, stop_words="english", max_features=30000)),
                    ("c", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2, max_features=50000))])
Xt = vec.fit_transform(tx)
ty = np.array(ty); tcourse = np.array([t.split("-L")[0] for t in ty])
# two levels keep the model small: P(lecture) = P(course) * P(lecture | course)
txt_course = LogisticRegression(max_iter=500, C=20).fit(Xt, tcourse)
txt_lec = {c: LogisticRegression(max_iter=500, C=20).fit(Xt[tcourse == c], ty[tcourse == c]) for c in txt_course.classes_}
class _Txt:
    classes_ = np.array(classes)
    def predict_proba(self, X):
        pc = txt_course.predict_proba(X); out = np.zeros((X.shape[0], len(classes)))
        col = {c: i for i, c in enumerate(classes)}
        for j, c in enumerate(txt_course.classes_):
            pl = txt_lec[c].predict_proba(X)
            for k, l in enumerate(txt_lec[c].classes_):
                out[:, col[l]] = pc[:, j] * pl[:, k]
        return out
txt = _Txt()
print("text trained", flush=True)

def probs(F, ocr_txt):
    pc = head.predict_proba(sc.transform(F))
    pt = txt.predict_proba(vec.transform(ocr_txt))
    return pc, pt
pc_va, pt_va = probs(F_va, [val_ocr[int(i)] for i in va])
best_w, best_acc = 0.0, -1
for w in (0, .1, .2, .3, .5, .7, 1.0):
    acc = accuracy_score(lec[va], classes[(np.log(pt_va + 1e-9) + w * np.log(pc_va + 1e-9)).argmax(1)])
    if acc > best_acc + 1e-9:
        best_w, best_acc = w, acc
pc_te, pt_te = probs(F_te, [test_ocr[int(i)] for i in te])
def course_of(lab): return np.array([l.split("-L")[0] for l in lab])
res = {}
for name, P in (("CNN only (MobileNetV2 transfer learning)", pc_te), ("OCR + text model", pt_te),
                (f"CNN + OCR combined (w = {best_w})", np.exp(np.log(pt_te + 1e-9) + best_w * np.log(pc_te + 1e-9)))):
    pred = classes[P.argmax(1)]
    res[name] = {"lecture": accuracy_score(lec[te], pred), "course": accuracy_score(course_of(lec[te]), course_of(pred)), "pred": pred}
    print(name, round(res[name]["course"], 3), round(res[name]["lecture"], 3), flush=True)

# old number for comparison (November, AI course, 250 pictures, 7 lectures): 26 %
comb = list(res)[2]
codes = sorted(set(course))
cm = confusion_matrix(course_of(lec[te]), course_of(res[comb]["pred"]), labels=codes)
fig, ax = plt.subplots(figsize=(8.4, 7.2), dpi=140)
im = ax.imshow(cm, cmap="Blues"); ax.set_xticks(range(len(codes)), codes, rotation=90, fontsize=8); ax.set_yticks(range(len(codes)), codes, fontsize=8)
for i in range(len(codes)):
    for j in range(len(codes)):
        if cm[i, j]:
            ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=7, color="white" if cm[i, j] > cm.max() / 2 else "#1e293b")
ax.set_xlabel("Predicted course"); ax.set_ylabel("True course")
ax.set_title(f"Image model (CNN + OCR) · course of a slide photo\naccuracy {res[comb]['course']:.1%} on {len(te)} test photos", fontsize=10)
fig.colorbar(im, fraction=.046); fig.tight_layout(); fig.savefig(f"{OUT}/confusion_course_combined.png"); plt.close(fig)
cmc = confusion_matrix(course_of(lec[te]), course_of(res[list(res)[0]]["pred"]), labels=codes)
fig, ax = plt.subplots(figsize=(8.4, 7.2), dpi=140)
im = ax.imshow(cmc, cmap="Oranges"); ax.set_xticks(range(len(codes)), codes, rotation=90, fontsize=8); ax.set_yticks(range(len(codes)), codes, fontsize=8)
for i in range(len(codes)):
    for j in range(len(codes)):
        if cmc[i, j]:
            ax.text(j, i, cmc[i, j], ha="center", va="center", fontsize=7, color="white" if cmc[i, j] > cmc.max() / 2 else "#1e293b")
ax.set_xlabel("Predicted course"); ax.set_ylabel("True course")
ax.set_title(f"CNN only (MobileNetV2) · course of a slide photo\naccuracy {res[list(res)[0]]['course']:.1%}", fontsize=10)
fig.colorbar(im, fraction=.046); fig.tight_layout(); fig.savefig(f"{OUT}/confusion_course_cnn.png"); plt.close(fig)
# accuracy bars
fig, ax = plt.subplots(figsize=(7.4, 3.4), dpi=150)
names = ["Nov: CNN, AI course\n(7 lectures)", "CNN only", "OCR + text", "CNN + OCR"]
course_v = [None, res[list(res)[0]]["course"], res[list(res)[1]]["course"], res[comb]["course"]]
lect_v = [0.26, res[list(res)[0]]["lecture"], res[list(res)[1]]["lecture"], res[comb]["lecture"]]
x = np.arange(4)
ax.bar(x - .2, [v or 0 for v in course_v], .4, label="course (20 classes)", color="#2f5d9e")
ax.bar(x + .2, lect_v, .4, label="lecture (Nov: 7 / now: 140 classes)", color="#f2a541")
for xi, v in zip(x - .2, course_v):
    if v: ax.text(xi, v + .02, f"{v:.0%}", ha="center", fontsize=8)
for xi, v in zip(x + .2, lect_v): ax.text(xi, v + .02, f"{v:.0%}", ha="center", fontsize=8)
ax.set_xticks(x, names, fontsize=8); ax.set_ylim(0, 1.1); ax.legend(fontsize=8); ax.set_title("Image model: accuracy on phone-like photos of unseen slides", fontsize=10)
ax.grid(axis="y", alpha=.3); fig.tight_layout(); fig.savefig(f"{OUT}/accuracy.png"); plt.close(fig)
metrics = {"slides": int(len(files)), "courses": len(codes), "lectures": int(len(set(lec))), "train": int(len(tr)), "validation": int(len(va)), "test": int(len(te)),
           "fusion_weight": best_w, "validation_accuracy": round(best_acc, 4),
           "table": [{"name": "November: CNN only, AI course (7 lectures, 250 pictures)", "course": "—", "lecture": "26%", "used": False}] +
                    [{"name": k, "course": f"{v['course']:.1%}", "lecture": f"{v['lecture']:.1%}", "used": k == comb} for k, v in res.items()],
           "figures": ["accuracy.png", "confusion_course_combined.png", "confusion_course_cnn.png"],
           "method": __doc__}
json.dump(metrics, open(f"{OUT}/metrics.json", "w"), indent=1)
import joblib
os.makedirs(f"{REPO}/models/image_model", exist_ok=True)
joblib.dump({"vectorizer": vec, "text_course_model": txt_course, "text_lecture_models": txt_lec, "cnn_scaler": sc, "cnn_head": head, "fusion_weight": best_w, "classes": list(classes),
             "backbone": "MobileNetV2 ImageNet (keras.applications), 224x224, avg pooling"}, f"{REPO}/models/image_model/image_model.joblib", compress=3)
print(json.dumps({k: v for k, v in metrics.items() if k not in ("method",)}, indent=1))
