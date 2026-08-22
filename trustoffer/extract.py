"""
Entity extraction — turns a raw blob of forwarded text into a NormalizedMessage.

Layer 1 is deliberately regex-only: no API keys, no network, fully offline.
An LLM pass can be added later for company/role, but everything the scoring
engine needs is recoverable with patterns.
"""

import re
from typing import List, Optional

from .schema import NormalizedMessage

# --------------------------------------------------------------------------
# Patterns
# --------------------------------------------------------------------------

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
URL_RE = re.compile(r"https?://[^\s<>\"')]+|www\.[^\s<>\"')]+", re.I)
PHONE_RE = re.compile(r"(?:(?:\+|00)91[\-\s]?)?[6-9]\d{9}\b")
UPI_RE = re.compile(r"\b[\w.\-]{2,}@(?:ok\w+|paytm|ybl|upi|axl|ibl|apl|sbi|hdfcbank|icici)\b", re.I)

# money: ₹5,000 / Rs. 5000 / INR 5,000 / 5000 rupees / 2k
MONEY_RE = re.compile(
    r"(?:(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d+)?)\s*(k|thousand)?)"
    r"|(?:\b([\d,]{3,})\s*(?:/-)?\s*(?:rupees|rs\b|inr\b))",
    re.I,
)

FEE_CONTEXT = re.compile(
    r"registration|refundable|security\s+deposit|processing\s+(?:fee|charge)|"
    r"onboarding\s+(?:fee|charge)|training\s+(?:fee|kit|charge)|application\s+fee|"
    r"documentation\s+charge|verification\s+(?:fee|charge)|joining\s+(?:fee|amount)|"
    r"laptop\s+(?:deposit|charge)|kit\s+charge|admin\s+(?:fee|charge)|token\s+amount",
    re.I,
)

DOC_PATTERNS = {
    "Aadhaar": re.compile(r"\baadha?ar\b|\buidai\b", re.I),
    "PAN card": re.compile(r"\bpan\s*(?:card|number|no)\b", re.I),
    "Passport": re.compile(r"\bpassport\b", re.I),
    "Bank passbook": re.compile(r"\bpass\s?book\b|\bbank\s+(?:details|account\s+details)\b", re.I),
    "Cancelled cheque": re.compile(r"cancell?ed\s+che(?:que|ck)", re.I),
    "Marksheet": re.compile(r"\bmark\s?sheet\b|\bdegree\s+certificate\b", re.I),
    "Signed blank cheque": re.compile(r"blank\s+che(?:que|ck)", re.I),
    "Selfie with ID": re.compile(r"selfie\s+(?:with|holding)", re.I),
}

ROLE_RE = re.compile(
    r"\b(?:for the (?:post|position|role) of|selected as|hiring for|position:|role:)\s*"
    r"([A-Za-z /&\-]{3,45})",
    re.I,
)

COMPANY_RE = re.compile(
    r"\b(?:at|from|with|by|joining)\s+"
    r"([A-Z][A-Za-z0-9&.\-]{1,20}(?:\s+[A-Z][A-Za-z0-9&.\-]{1,20}){0,3}"
    r"(?:\s+(?:Technologies|Technology|Solutions|Systems|Services|Software|Labs|"
    r"Pvt|Private|Limited|Ltd|Inc|Corp|Consultancy|Infotech|Global|Group))?)"
)

FREE_MAIL = {
    "gmail.com", "yahoo.com", "yahoo.in", "outlook.com", "hotmail.com",
    "rediffmail.com", "protonmail.com", "aol.com", "mail.com", "yandex.com",
    "zoho.com", "gmx.com", "live.com", "icloud.com",
}

SHORTENERS = {
    "bit.ly", "tinyurl.com", "cutt.ly", "rb.gy", "t.ly", "shorturl.at",
    "is.gd", "buff.ly", "ow.ly", "rebrand.ly", "shorte.st", "linktr.ee",
    "surl.li", "tiny.cc", "clck.ru", "bit.do",
}


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def _clean_url(u: str) -> str:
    return u.rstrip(".,);:!?'\"")


def domain_of(value: str) -> Optional[str]:
    """Best-effort registrable domain from an email address or URL."""
    if not value:
        return None
    v = value.strip().lower()
    if "@" in v and not v.startswith("http"):
        v = v.split("@")[-1]
    v = re.sub(r"^https?://", "", v)
    v = re.sub(r"^www\.", "", v)
    v = v.split("/")[0].split("?")[0].split(":")[0]
    return v or None


def _parse_amount(match: re.Match) -> Optional[float]:
    num = match.group(1) or match.group(3)
    if not num:
        return None
    try:
        value = float(num.replace(",", ""))
    except ValueError:
        return None
    if match.group(2):  # 'k' / 'thousand'
        value *= 1000
    return value


SALARY_CONTEXT = re.compile(
    r"salary|stipend|ctc|per\s+month|per\s+annum|p\.?a\.?\b|monthly|lpa|"
    r"package|remuneration|in\s+hand|take\s?home",
    re.I,
)


def extract_fee(text: str) -> Optional[float]:
    """
    Return the money amount the message asks the candidate to *pay*.

    Two figures usually appear together — an attractive salary and a smaller
    fee — so picking the largest match reads the salary as the fee. Instead we
    score each amount by its distance to the nearest fee keyword, and drop any
    amount that sits closer to salary language than to fee language.
    """
    fee_kw = [m.start() for m in FEE_CONTEXT.finditer(text)]
    if not fee_kw:
        return None
    salary_kw = [m.start() for m in SALARY_CONTEXT.finditer(text)]

    best = None          # (distance_to_fee_keyword, amount)
    for m in MONEY_RE.finditer(text):
        amount = _parse_amount(m)
        if amount is None:
            continue

        pos = m.start()
        d_fee = min(abs(pos - k) for k in fee_kw)
        if d_fee > 160:
            continue
        if salary_kw:
            d_sal = min(abs(pos - k) for k in salary_kw)
            if d_sal < d_fee:      # this figure belongs to the salary, not the fee
                continue

        if best is None or d_fee < best[0]:
            best = (d_fee, amount)

    return best[1] if best else None


def extract_documents(text: str) -> List[str]:
    return [name for name, pat in DOC_PATTERNS.items() if pat.search(text)]


_TRAILING_NOISE = re.compile(
    r"\b(?:your|the|our|this|and|for|with|is|are|was|were|has|have|please|kindly|we|you)\b.*$",
    re.I,
)


def _first_group(pattern: re.Pattern, text: str) -> Optional[str]:
    m = pattern.search(text)
    if not m:
        return None
    value = m.group(1)
    value = value.split(".")[0].split(",")[0].split("\n")[0]   # stop at sentence end
    value = _TRAILING_NOISE.sub("", value)
    value = " ".join(value.split()).strip(" .,-")
    return value or None


# --------------------------------------------------------------------------
# Public API
# --------------------------------------------------------------------------

def normalize(raw_text: str, source_channel: str = "paste") -> NormalizedMessage:
    text = (raw_text or "").strip()

    emails = EMAIL_RE.findall(text)
    urls = [_clean_url(u) for u in URL_RE.findall(text)]
    upis = UPI_RE.findall(text)

    # a UPI handle can look like an email; keep them out of the email list
    emails = [e for e in emails if e.lower() not in {u.lower() for u in upis}]

    sender_email = emails[0] if emails else None
    domain = domain_of(sender_email) if sender_email else (
        domain_of(urls[0]) if urls else None
    )

    return NormalizedMessage(
        raw_text=text,
        source_channel=source_channel,
        company_name=_first_group(COMPANY_RE, text),
        role=_first_group(ROLE_RE, text),
        sender_email=sender_email,
        domain=domain,
        urls=list(dict.fromkeys(urls)),
        phone_numbers=list(dict.fromkeys(PHONE_RE.findall(text))),
        fee_demanded=extract_fee(text),
        upi_ids=list(dict.fromkeys(upis)),
        documents_requested=extract_documents(text),
    )
