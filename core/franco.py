"""Franco-Arabic (Arabizi: "ana ta3ban", "3ayez a3zakr") -> Arabic script, so layer 1 reads Franco as the Arabic it stands for.

The admin only chooses Arabic or English when adding phrases; a phrase typed in Franco is detected here and stored as Arabic
(with its Arabic spelling next to it).  At prediction time a Franco message is read twice - as typed and transliterated - and
the two readings are averaged.  Pure functions, no model."""
import re

# common Egyptian Franco words -> Arabic (checked first; the letter rules below handle everything else)
WORDS = {
    "ana": "انا", "enta": "انت", "enty": "انتي", "howa": "هو", "heya": "هي", "e7na": "احنا", "ehna": "احنا", "mesh": "مش", "msh": "مش", "mish": "مش",
    "3ayez": "عايز", "3ayz": "عايز", "3awez": "عاوز", "3aiz": "عايز", "3ayza": "عايزه", "3awza": "عاوزه", "3aizen": "عايزين", "3ayzeen": "عايزين",
    "ta3ban": "تعبان", "t3ban": "تعبان", "ta3bana": "تعبانه", "ta3bana2": "تعبانه", "mabsoot": "مبسوط", "mabsout": "مبسوط", "far7an": "فرحان", "za3lan": "زعلان",
    "ma5no2": "مخنوق", "makhnoo2": "مخنوق", "makhno2": "مخنوق", "mdaye2": "مضايق", "medaye2": "مضايق", "2al2an": "قلقان", "2alqan": "قلقان", "khayef": "خايف", "5ayef": "خايف",
    "zah2an": "زهقان", "zahe2t": "زهقت", "mot3ab": "متعب", "3ayan": "عيان", "3ayyan": "عيان", "mareed": "مريض", "da5": "دايخ",
    "a3zakr": "اذاكر", "azaker": "اذاكر", "azakr": "اذاكر", "mozakra": "مذاكره", "mzakra": "مذاكره", "mo7adra": "محاضره", "m7adra": "محاضره",
    "emt7an": "امتحان", "imt7an": "امتحان", "emte7an": "امتحان", "emt7any": "امتحاني", "quiz": "كويز", "kwiz": "كويز", "as2ela": "اسئله", "so2al": "سؤال",
    "khetta": "خطه", "5ota": "خطه", "5etta": "خطه", "ayam": "ايام", "yom": "يوم", "youm": "يوم", "bokra": "بكره", "el": "ال", "fel": "في ال", "fe": "في", "fi": "في",
    "el naharda": "النهارده", "naharda": "النهارده", "ennaharda": "النهارده", "awy": "اوي", "2awy": "اوي", "gedan": "جدا", "khales": "خالص", "5ales": "خالص",
    "doctor": "دكتور", "dktor": "دكتور", "eb3at": "ابعت", "eb3atly": "ابعتلي", "2ool": "قول", "2olo": "قوله", "fakarny": "فكرني", "fakkarny": "فكرني",
    "e3melly": "اعملي", "e3mely": "اعملي", "e3mel": "اعمل", "a3mel": "اعمل", "leh": "ليه", "eh": "ايه", "ezay": "ازاي", "feen": "فين", "emta": "امتى",
    "amoot": "اموت", "a3eesh": "اعيش", "a3ish": "اعيش", "nafsy": "نفسي", "nafsi": "نفسي", "7aya": "حياه", "7ayaty": "حياتي", "7aga": "حاجه", "kol": "كل",
    "shokran": "شكرا", "sho2ran": "شكرا", "ahlan": "اهلا", "salam": "سلام", "sabah": "صباح", "el kheir": "الخير", "kheir": "خير", "tamam": "تمام", "kwayes": "كويس",
    "mafeesh": "مفيش", "mafish": "مفيش", "ma3rafsh": "معرفش", "mesh 3aref": "مش عارف", "3aref": "عارف", "2ader": "قادر", "ha2dar": "هقدر", "a7dar": "احضر",
}
# letters / digraphs -> Arabic letters (longest first)
LETTERS = [("sh", "ش"), ("ch", "ش"), ("kh", "خ"), ("gh", "غ"), ("th", "ث"), ("dh", "ذ"), ("ou", "و"), ("oo", "و"), ("ee", "ي"), ("ei", "ي"), ("aa", "ا"),
           ("2", "ء"), ("3", "ع"), ("5", "خ"), ("6", "ط"), ("7", "ح"), ("8", "ق"), ("9", "ص"),
           ("a", "ا"), ("b", "ب"), ("c", "ك"), ("d", "د"), ("e", ""), ("f", "ف"), ("g", "ج"), ("h", "ه"), ("i", "ي"), ("j", "ج"), ("k", "ك"), ("l", "ل"),
           ("m", "م"), ("n", "ن"), ("o", "و"), ("p", "ب"), ("q", "ق"), ("r", "ر"), ("s", "س"), ("t", "ت"), ("u", "و"), ("v", "ف"), ("w", "و"), ("x", "كس"),
           ("y", "ي"), ("z", "ز")]
_FR_DIGIT = re.compile(r"[a-z][2-9]|[2-9][a-z]", re.I)
_EN_COMMON = set("i im i'm me my the a an is are am to of and in on for it this that you your with not can do have be at so but".split())


def is_franco(text):
    """True for Latin-script text that is Egyptian Franco (digits used as letters, or known Franco words), not English."""
    t = str(text or "").lower()
    if re.search(r"[؀-ۿ]", t) or not re.search(r"[a-z]", t):
        return False
    words = re.findall(r"[a-z0-9']+", t)
    if not words:
        return False
    digit_words = sum(1 for w in words if _FR_DIGIT.search(w))
    known = sum(1 for w in words if w in WORDS and w not in ("el", "fe", "fi", "doctor", "quiz", "eh", "salam"))
    english = sum(1 for w in words if w in _EN_COMMON)
    return (digit_words + known) >= max(1, english) and (digit_words >= 1 or known >= 2 or (known >= 1 and len(words) <= 2))


def _word(w):
    if w in WORDS:
        return WORDS[w]
    if re.fullmatch(r"[a-z]{2,}", w) and w.upper() == w.upper() and w in ("ctrl", "robo", "plc", "ai", "dlog", "circ", "eplc"):
        return w.upper()
    out, i = "", 0
    if w.startswith("el") and len(w) > 4:                            # "elmo7adra" -> "ال" + rest
        out, i = "ال", 2
    while i < len(w):
        for a, b in LETTERS:
            if w.startswith(a, i):
                if a == "e" and i == 0:
                    out += "ا"
                elif a in ("a", "o", "i", "u") and i > 0 and i < len(w) - 1 and a == "a":
                    out += ""                                       # short "a" inside a word is usually not written in Arabic
                else:
                    out += b
                i += len(a)
                break
        else:
            out += w[i] if w[i].isdigit() else ""
            i += 1
    return out or w


def to_arabic(text):
    """Transliterate a Franco message to Arabic script (multi-word dictionary entries first, then word by word)."""
    t = " " + re.sub(r"\s+", " ", str(text or "").lower()).strip() + " "
    for k in sorted((k for k in WORDS if " " in k), key=len, reverse=True):
        t = t.replace(" " + k + " ", " " + WORDS[k] + " ")
    parts = []
    for tok in t.split():
        if re.search(r"[؀-ۿ]", tok):
            parts.append(tok)
            continue
        m = re.fullmatch(r"([a-z0-9']+)([^a-z0-9']*)", tok)
        if not m:
            parts.append(tok)
            continue
        if re.fullmatch(r"\d+", m[1]):                              # real numbers ("10 ayam", "21/12") stay numbers
            parts.append(tok)
            continue
        parts.append(_word(m[1].replace("'", "")) + m[2])
    return re.sub(r"(?:^|(?<=\s))ال\s+(?=[\u0600-\u06FF])", "ال", " ".join(parts))       # "el mo7adra" -> "المحاضره"
