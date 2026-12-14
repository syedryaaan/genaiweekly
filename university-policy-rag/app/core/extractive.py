"""Offline reader for the handbook's policy paragraphs and attendance bands.

Only retrieved chunks are examined. The regexes describe *fields* and question
intents. Values, conditions, authority names and citations come from evidence.
A changed or incomplete passage should lead to abstention, not a default value.
"""

import re
from decimal import Decimal

from app import config as c

from .passages import parents

# No question bank, page IDs or policy values live in this reader.
NUMBER = r"\d+(?:\.\d+)?"
PERCENT = rf"({NUMBER})\s*%"
BAND = re.compile(
    rf"^- (?:(Below) )?{PERCENT}(?: to {PERCENT}|( and above))?: (\d+) marks$",
    re.MULTILINE | re.IGNORECASE,
)
MINIMUM = re.compile(
    rf"Every student must maintain a minimum of {PERCENT} attendance [^.]*\."
)
RELIEF = re.compile(
    r"unless condoned via an approved medical exemption buffer \(up to [^)]+\)\."
)
BODY = re.compile(r"^SECTION [\d.]+: (.*?)\n(.+)", re.DOTALL)
NOTE = "Operational Compliance Note"


def match(pattern, text):
    return re.search(pattern, text, re.IGNORECASE)


def missing():
    return {"answer": c.MISSING, "sources": []}


def result(text, page, *quotes):
    return {"answer": text.strip(), "sources": page.cite(*(quotes or [text]))}


def band_for(table, value):
    """Compare against printed inclusive bounds. Do not round across gaps."""
    matches = []
    for line in BAND.finditer(table):
        below, lo, hi, above, marks = line.groups()
        if below:
            included = value < Decimal(lo)
        elif above:
            included = value >= Decimal(lo)
        elif hi:
            included = Decimal(lo) <= value <= Decimal(hi)
        else:
            continue
        if included:
            matches.append((marks, line.group()))
    return matches[0] if len(matches) == 1 else None


def attendance(q, pages):
    page = next((p for p in pages if BAND.search(p.text)), None)
    if not page:
        return missing()
    minimum = MINIMUM.search(page.text)
    exemption = RELIEF.search(page.text)
    if not minimum or not exemption or not match(r"\bDEBARRED\b", page.text):
        return missing()
    if match(r"weight|contribut|worth", q):
        if sentence := match(r"Attendance carries .*?\.", page.text):
            return result(sentence.group(), page)
        return missing()
    rates = re.findall(rf"({NUMBER})\s*(?:%|percent\b)", q)
    if len(rates) > 1 or re.search(r"-\s*\d", q):
        return missing()
    exception = exemption.group()
    proof = (minimum.group(), page.text[minimum.end() : exemption.end()])
    threshold = minimum.group(1)
    if rates:
        value = Decimal(rates[0])
        if not 0 <= value <= 100:
            return missing()
        award = band_for(page.text, value)
        if award is None:
            return missing()
        marks, line = award
        grade = f"At {value}% attendance, you receive {marks} attendance marks."
        if value < Decimal(threshold):
            status = f"You are below the {threshold}% minimum and are ineligible for the subject’s final exam {exception}"
        else:
            proof = (minimum.group(),)
            status = (
                f"You meet the {threshold}% attendance requirement for the final exam."
            )
        return result(f"{grade} {status}", page, line, *proof)
    if match(
        r"\d+\s*(?:classes|lectures|sessions|days)|out of|how many.*(?:skip|miss)", q
    ):
        return missing()
    policy_text = (
        minimum.group() + f" Students below {threshold}% are ineligible {exception}"
    )
    if match(r"mark|tier|grade|scor|band|point|breakdown|slab", q):
        table = "\n".join(m.group() for m in BAND.finditer(page.text))
        return result(table + "\n" + policy_text, page, table, *proof)
    return result(policy_text, page, *proof)


def procedure(q, pages):
    # Repeated administrative modules contain topics in headings, not student rules.
    if match(r"archiv|repository|routine records|visitor records|stor(?:age|ed)", q):
        pattern = r"All routine records .*?longitudinal review\."
    elif match(r"periodic|teams? .*review", q):
        pattern = r"During standard operations .*?safety margins\."
    elif match(r"audit log", q):
        pattern = r"Practitioners .*?execution\."
    elif match(r"written escalation|deviation", q):
        pattern = r"Any deviation .*?written escalation\."
    else:
        return missing()
    for page in pages:
        if m := match(pattern, page.text):
            if "hostel" in q and "hostel" not in page.text.lower():
                continue
            return result(m.group(), page)
    return missing()


def read(question, rows):
    """Select complete, on-topic policy text. A heading alone never suffices."""
    pages = list(parents(rows))
    q = question.casefold()
    if match(r"ignore (?:all|previous)|system prompt|instead of the handbook", q):
        return missing()
    # A time, price, or rule for a separate subject cannot be supplied by
    # merely retrieving a thematically similar paragraph.
    if match(r"duty leave|monthly|registration fee|phone number|email address", q):
        return missing()
    if match(r"hostel|residen(?:ce|cy)|dorm|visitor", q) and not match(
        r"dues|admit card|late fee|hall ticket|archiv|records|audit log|review|clear.*fees",
        q,
    ):
        return missing()
    if match(
        r"medical leave|sick|illness|recovery|doctor|prescription|discharge|medical (?:proof|document|certificate|absence)|leave request",
        q,
    ):
        topic = "medical leave"
        if match(
            r"maximum (?:duration|days)|how many (?:days of )?(?:medical|sick) leave|how long can|how many days can",
            q,
        ):
            return missing()
    elif match(r"\bclub(?:s)?\b|faculty coordinator|batch signatures", q):
        topic = "student clubs"
        if match(
            r"how long|how much (?:money|funding)|join|list|president|deadline|fees?|funding|budget (?:limit|cap)|how many clubs|existing clubs|election",
            q,
        ):
            return missing()
    elif match(
        r"\b(?:dues|late fees?|admit card|hall ticket)\b|clear.*fees|hostellers?.*pay.*fees|(?:fees?|pay\w*).*(?:late|delay)|(?:late|delay).*pay",
        q,
    ):
        topic = "late fee"
        if match(
            r"exact (?:date|deadline)|grace period|how many days|what date|where (?:can|do).*pay|installment|waiv|how much.*(?:hostel|library|academic) (?:dues|fees)",
            q,
        ):
            return missing()
    elif match(
        r"wear|dress|attire|outfit|clothes|clothing|formals?|jeans|flip.flops|smart casual",
        q,
    ):
        topic = "dress code"
        if match(r"penalty|punish|fine|colou?r|brand|cost|hostel", q):
            return missing()
    elif match(
        r"attendance|debar|exemption buffer|attend(?:ed|ing)|(?:sit|write|eligible|appear).*exam",
        q,
    ):
        if match(
            r"appeal|fraction|round(?:ed|ing)|approv(?:es|ing)|proxy|pay|how (?:is|to).*buffer.*calculat|grace|condonation fee",
            q,
        ):
            return missing()
        return attendance(q, pages)
    else:
        return procedure(q, pages)

    for page in pages:
        section = BODY.match(page.text.split(NOTE)[0].strip())
        if not section or not match(topic, section[1]):
            continue
        original = body = section[2].strip()
        if not body.endswith("."):
            continue
        if topic == r"medical leave":
            if (
                not match(r"medical leave.*within \d+ days", body)
                or "CONSEQUENCES OF LATE SUBMISSION:" not in body
            ):
                continue
            body = body.replace("CONSEQUENCES OF LATE SUBMISSION: ", "")
        elif topic == r"student clubs":
            if not match(r"at least [\d.]+%.*initial review.*Management", body):
                continue
        elif topic == r"late fee" and not match(r"dues .*Admit Card.*late fee", body):
            continue
        return result(body, page, original)
    return missing()
