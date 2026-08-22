"""
Layer 1 — structural invariants.

Every marker here targets something a scam cannot remove without ceasing to
be a profitable scam: it must eventually ask for money, ask for identity
documents, or divert the victim to a non-official channel. That is why these
are not a keyword list to be maintained — they are properties of the fraud.

Pure Python. No network required (WHOIS is optional and degrades gracefully),
no API key, no model download.
"""

import re
from datetime import datetime, timezone
from typing import List, Optional

from rapidfuzz.distance import Levenshtein

from .companies import REAL_DOMAINS, display_name
from .extract import FREE_MAIL, SHORTENERS, domain_of
from .schema import MarkerHit, NormalizedMessage, RiskResult

# --------------------------------------------------------------------------
# Marker weights
# --------------------------------------------------------------------------

WEIGHTS = {
    "money_demanded":     30,
    "documents_pre_hire": 25,
    "lookalike_domain":   25,
    "young_domain":       20,
    "free_mail_recruiter":15,
    "upi_to_individual":  15,
    "whatsapp_only":      10,
    "url_shortener":      10,
    "urgency_pressure":   10,
    "no_interview":       10,
}

BANDS = [(60, "HIGH RISK"), (30, "CAUTION"), (0, "LIKELY GENUINE")]

URGENCY_RE = re.compile(
    r"\b(?:within\s+(?:24|48)\s*(?:hrs|hours)|limited\s+(?:seats|slots|vacanc)|"
    r"hurry|act\s+(?:fast|now)|immediately|urgent(?:ly)?|last\s+date|"
    r"confirm\s+(?:today|now)|only\s+\d+\s+(?:seats|slots|positions)\s+left|"
    r"expires?\s+(?:today|tonight|soon)|first\s+come\s+first\s+serve)\b",
    re.I,
)

NO_INTERVIEW_RE = re.compile(
    r"\b(?:no\s+interview|without\s+(?:any\s+)?interview|direct\s+joining|"
    r"direct(?:ly)?\s+selected|shortlisted\s+without|no\s+test|"
    r"selected\s+based\s+on\s+your\s+resume|congratulations[!,.\s]+you\s+(?:have\s+been|are)\s+selected)\b",
    re.I,
)

WHATSAPP_RE = re.compile(r"\bwhats\s?app\b|\bwa\.me\b|\bchat\s+on\s+\+?\d", re.I)


# --------------------------------------------------------------------------
# Lookalike domain detection
# --------------------------------------------------------------------------

def _strip_tld(domain: str) -> str:
    parts = domain.split(".")
    return parts[0] if parts else domain


# common decoration attached to an impersonated brand
_FILLER = {
    "careers", "career", "jobs", "job", "hiring", "hr", "recruit", "recruitment",
    "team", "india", "in", "official", "portal", "apply", "onboarding", "verify",
    "support", "global", "group", "corp", "inc", "ltd",
}


def _tokens(label: str):
    """Split a domain label into candidate brand tokens, dropping filler."""
    parts = [p for p in re.split(r"[-_.]+", label) if p]
    return [p for p in parts if p not in _FILLER] or parts


def find_lookalike(domain: Optional[str]) -> Optional[tuple]:
    """
    Return (real_domain, distance) if `domain` impersonates a known recruiter
    domain without being an exact match.

    Catches three shapes:
      · same brand, different TLD      infosys.xyz
      · brand plus decoration          infosys-careers.in, hr-tcs.com
      · character substitution         amaz0n.in, linkedln.com
    and combinations of the last two   amaz0n-careers.in
    """
    if not domain:
        return None
    domain = domain.lower()
    if domain in REAL_DOMAINS:
        return None

    label = _strip_tld(domain)
    candidates = _tokens(label)
    best = None

    for real in REAL_DOMAINS:
        real_label = _strip_tld(real)

        # whole label matches the brand exactly — only the TLD differs
        if label == real_label:
            return (real, 0)

        for tok in candidates:
            if tok == real_label:
                return (real, 0)

            # brand sits inside the token, e.g. "hrinfosys"
            if len(real_label) >= 5 and real_label in tok:
                return (real, 0)

            # character substitution within a token of similar length
            if abs(len(tok) - len(real_label)) <= 2 and len(real_label) >= 4:
                dist = Levenshtein.distance(tok, real_label)
                threshold = 1 if len(real_label) <= 5 else 2
                if dist <= threshold and (best is None or dist < best[1]):
                    best = (real, dist)

    return best


# --------------------------------------------------------------------------
# Domain age (optional, network-dependent)
# --------------------------------------------------------------------------

def domain_age_days(domain: Optional[str], timeout: float = 3.0) -> Optional[int]:
    """
    Age of a domain in days, or None if it can't be determined.

    WHOIS is slow and rate-limited, so this must never be allowed to block
    the UI — every failure path returns None and the marker simply doesn't
    fire.
    """
    if not domain:
        return None
    try:
        import whois  # imported lazily so the app runs without it installed
        data = whois.whois(domain)
        created = data.creation_date
        if isinstance(created, list):
            created = created[0] if created else None
        if not isinstance(created, datetime):
            return None
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - created).days
    except Exception:
        return None


# --------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------

def _fmt_money(amount: float) -> str:
    return f"₹{amount:,.0f}"


def score(msg: NormalizedMessage, check_whois: bool = False) -> RiskResult:
    hits: List[MarkerHit] = []
    text = msg.raw_text

    # --- 1. money demanded up front -------------------------------------
    if msg.fee_demanded:
        hits.append(MarkerHit(
            key="money_demanded",
            label="Upfront payment demanded",
            weight=WEIGHTS["money_demanded"],
            evidence=f"{_fmt_money(msg.fee_demanded)} requested before joining",
            explanation="Legitimate employers never charge candidates to be hired. "
                        "A scam has to collect money somewhere — this is the collection point.",
        ))

    # --- 2. identity documents before any interview ---------------------
    if msg.documents_requested:
        hits.append(MarkerHit(
            key="documents_pre_hire",
            label="Identity documents requested early",
            weight=WEIGHTS["documents_pre_hire"],
            evidence=", ".join(msg.documents_requested),
            explanation="Real onboarding collects these after a signed offer, through an HR "
                        "portal. Collected over chat, they enable identity theft and loan fraud.",
        ))

    # --- 3. lookalike domain --------------------------------------------
    look = find_lookalike(msg.domain)
    if look:
        real, dist = look
        name = display_name(real) or real
        hits.append(MarkerHit(
            key="lookalike_domain",
            label="Domain imitates a real company",
            weight=WEIGHTS["lookalike_domain"],
            evidence=f"{msg.domain}  vs real  {real}",
            explanation=f"This domain is a near-copy of {name}'s. Impersonating the brand is "
                        "the whole mechanism — the message is not from the company it names.",
        ))

    # --- 4. very young domain (optional WHOIS) --------------------------
    if check_whois and msg.domain:
        age = domain_age_days(msg.domain)
        if age is not None and age < 90:
            hits.append(MarkerHit(
                key="young_domain",
                label="Domain registered very recently",
                weight=WEIGHTS["young_domain"],
                evidence=f"{msg.domain} is {age} days old",
                explanation="Registration dates cannot be backdated. A real recruiting domain "
                            "has years of history; scam domains are disposable and new.",
            ))

    # --- 5. free-mail recruiter -----------------------------------------
    if msg.sender_email:
        sender_domain = domain_of(msg.sender_email)
        if sender_domain in FREE_MAIL:
            hits.append(MarkerHit(
                key="free_mail_recruiter",
                label="Recruiter using a free email account",
                weight=WEIGHTS["free_mail_recruiter"],
                evidence=msg.sender_email,
                explanation="Corporate HR writes from the company domain. A free account means "
                            "there is no company mail system behind this person.",
            ))

    # --- 6. UPI handle for an individual --------------------------------
    if msg.upi_ids:
        hits.append(MarkerHit(
            key="upi_to_individual",
            label="Payment routed to a personal UPI ID",
            weight=WEIGHTS["upi_to_individual"],
            evidence=", ".join(msg.upi_ids),
            explanation="Companies collect money through invoiced corporate accounts, never a "
                        "personal UPI handle pasted into a chat.",
        ))

    # --- 7. WhatsApp-only channel ---------------------------------------
    if WHATSAPP_RE.search(text) and not (msg.sender_email and domain_of(msg.sender_email) not in FREE_MAIL):
        hits.append(MarkerHit(
            key="whatsapp_only",
            label="Process runs entirely on WhatsApp",
            weight=WEIGHTS["whatsapp_only"],
            evidence="No official email or careers portal offered",
            explanation="Diverting you off official channels is required for the scam to work — "
                        "it removes every trace the company could later verify.",
        ))

    # --- 8. URL shortener -----------------------------------------------
    shortened = [u for u in msg.urls if (domain_of(u) or "") in SHORTENERS]
    if shortened:
        hits.append(MarkerHit(
            key="url_shortener",
            label="Link hidden behind a shortener",
            weight=WEIGHTS["url_shortener"],
            evidence=", ".join(shortened[:3]),
            explanation="A shortener conceals the real destination until you have already "
                        "clicked. Genuine recruiters link to their own domain.",
        ))

    # --- 9. urgency pressure --------------------------------------------
    urgency = URGENCY_RE.findall(text)
    if urgency:
        found = sorted({u.strip().lower() for u in URGENCY_RE.finditer(text)
                        for u in [u.group(0)]})
        hits.append(MarkerHit(
            key="urgency_pressure",
            label="Artificial time pressure",
            weight=WEIGHTS["urgency_pressure"],
            evidence=", ".join(list(found)[:3]),
            explanation="Deadlines exist to stop you verifying. Real offers survive a day of "
                        "checking; scams depend on you not taking it.",
        ))

    # --- 10. selection without any interview ----------------------------
    if NO_INTERVIEW_RE.search(text):
        m = NO_INTERVIEW_RE.search(text)
        hits.append(MarkerHit(
            key="no_interview",
            label="Selected without any interview",
            weight=WEIGHTS["no_interview"],
            evidence=m.group(0).strip(),
            explanation="No employer commits salary to someone they have never assessed. "
                        "The flattery is the bait.",
        ))

    total = min(100, sum(h.weight for h in hits))
    band = next(label for threshold, label in BANDS if total >= threshold)

    return RiskResult(score=total, band=band, hits=hits, message=msg)


def highlight_spans(msg: NormalizedMessage) -> List[str]:
    """Substrings worth highlighting in the original message for the UI."""
    spans = []
    for pat in (URGENCY_RE, NO_INTERVIEW_RE):
        spans += [m.group(0) for m in pat.finditer(msg.raw_text)]
    spans += msg.upi_ids
    spans += msg.documents_requested
    if msg.sender_email:
        spans.append(msg.sender_email)
    spans += msg.urls
    return [s for s in dict.fromkeys(spans) if s and len(s) > 2]
