"""Rule-based Telugu/English parser for worker requests. No API keys needed."""
import re
from datetime import date, timedelta

SKILLS = {
    "mason": ("Mason", "మేస్త్రి", ["mason", "mistri", "mestri", "మేస్త్రి", "మేస్త్రీ", "తాపీ", "మేస్ట్రి"]),
    "helper": ("Helper", "కూలీ", ["helper", "labourer", "laborer", "labour", "కూలీ", "కూలి", "హెల్పర్"]),
    "painter": ("Painter", "పెయింటర్", ["painter", "painting", "పెయింటర్", "పెయింటింగ్", "రంగులు"]),
    "electrician": ("Electrician", "ఎలక్ట్రీషియన్", ["electrician", "ఎలక్ట్రీషియన్", "ఎలక్ట్రిషియన్"]),
    "plumber": ("Plumber", "ప్లంబర్", ["plumber", "ప్లంబర్"]),
    "carpenter": ("Carpenter", "వడ్రంగి", ["carpenter", "వడ్రంగి", "కార్పెంటర్"]),
    "welder": ("Welder", "వెల్డర్", ["welder", "వెల్డర్"]),
}

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "ఒకరు": 1, "ఒక్క": 1, "ఒక": 1,
    "ఇద్దరు": 2, "రెండు": 2,
    "ముగ్గురు": 3, "మూడు": 3,
    "నలుగురు": 4, "నాలుగు": 4,
    "ఐదుగురు": 5, "ఐదు": 5,
    "ఆరుగురు": 6, "ఆరు": 6,
    "ఏడుగురు": 7, "ఏడు": 7,
    "ఎనిమిదిమంది": 8, "ఎనిమిది": 8,
    "తొమ్మిదిమంది": 9, "తొమ్మిది": 9,
    "పదిమంది": 10, "పది": 10,
}

LOCATIONS = {
    "Guntur": ["guntur", "గుంటూరు"], "Vijayawada": ["vijayawada", "విజయవాడ"],
    "Tenali": ["tenali", "తెనాలి"], "Mangalagiri": ["mangalagiri", "మంగళగిరి"],
    "Narasaraopet": ["narasaraopet", "నరసరావుపేట"], "Ongole": ["ongole", "ఒంగోలు"],
    "Nellore": ["nellore", "నెల్లూరు"], "Visakhapatnam": ["visakhapatnam", "vizag", "విశాఖపట్నం"],
    "Tirupati": ["tirupati", "తిరుపతి"], "Kakinada": ["kakinada", "కాకినాడ"],
    "Rajahmundry": ["rajahmundry", "రాజమండ్రి"],
}

DAYS = [  # order matters: "day after tomorrow" before "tomorrow"
    (2, "day after tomorrow", ["day after tomorrow", "ఎల్లుండి"]),
    (1, "tomorrow", ["tomorrow", "రేపు"]),
    (0, "today", ["today", "ఈరోజు", "ఈ రోజు", "ఇవాళ", "ఈ రోజే"]),
]
PARTS = [
    ("morning", ["morning", "ఉదయం", "పొద్దున"]),
    ("afternoon", ["afternoon", "మధ్యాహ్నం"]),
    ("evening", ["evening", "సాయంత్రం"]),
]


def _rx(words):
    alts = []
    for w in sorted(words, key=len, reverse=True):
        e = re.escape(w)
        alts.append(f"(?<![A-Za-z]){e}(?:e?s)?(?![A-Za-z])" if w.isascii() else e)
    return "|".join(alts)


def _contains(text, words):
    return re.search(_rx(words), text, re.I) is not None


def parse_request(text: str) -> dict:
    t = text.lower()
    count_rx = f"(?:{_rx(list(NUMBER_WORDS))}|\\d+)"

    def to_int(s):
        s = s.lower()
        return int(s) if s.isdigit() else NUMBER_WORDS[s]

    # --- wage ---
    wage = None
    m = re.search(rf"({count_rx})\s*(?:వందలు|వందల|వంద|hundred)", t)
    if m:
        wage = to_int(m.group(1)) * 100
        t = t[:m.start()] + " " * (m.end() - m.start()) + t[m.end():]
    if wage is None:
        m = re.search(r"(?:₹|rs\.?|rupees?)\s*(\d+)|(\d+)\s*(?:₹|rs\b|rupees?|రూపాయలు|రూపాయల|రూపాయి|రూ)", t)
        if m:
            wage = int(m.group(1) or m.group(2))
            t = t[:m.start()] + " " * (m.end() - m.start()) + t[m.end():]
    if wage is None:
        m = re.search(r"\b(\d{3,5})\b", t)
        if m:
            wage = int(m.group(1))
            t = t[:m.start()] + " " * (m.end() - m.start()) + t[m.end():]

    # --- skills and counts, paired by nearest distance ---
    skills = []
    for key, (en, te, words) in SKILLS.items():
        m = re.search(_rx(words), t, re.I)
        if m:
            skills.append({"key": key, "en": en, "te": te, "span": m.span()})
    counts = [(m.span(), to_int(m.group(0))) for m in re.finditer(count_rx, t, re.I)]
    pairs = []
    for si, s in enumerate(skills):
        for ci, (cs, _) in enumerate(counts):
            gap = max(cs[0] - s["span"][1], s["span"][0] - cs[1], 0)
            pairs.append((gap, si, ci))
    used_s, used_c, assigned = set(), set(), {}
    for gap, si, ci in sorted(pairs):
        if si in used_s or ci in used_c or gap > 25:
            continue
        used_s.add(si); used_c.add(ci); assigned[si] = counts[ci][1]
    result_skills = [
        {"key": s["key"], "en": s["en"], "te": s["te"], "count": assigned.get(i, 1)}
        for i, s in enumerate(sorted(skills, key=lambda x: x["span"][0]))
    ]

    # --- location, day, part of day ---
    location = next((name for name, w in LOCATIONS.items() if _contains(t, w)), None)
    offset, day_label = None, None
    for off, label, w in DAYS:
        if _contains(t, w):
            offset, day_label = off, label
            break
    part = next((name for name, w in PARTS if _contains(t, w)), None)
    iso = (date.today() + timedelta(days=offset)).isoformat() if offset is not None else None

    return {"skills": result_skills, "location": location, "wage": wage,
            "day_label": day_label, "date": iso, "part_of_day": part}
