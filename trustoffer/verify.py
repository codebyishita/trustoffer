"""
"Verify the Real Way" — the key differentiator.

We never ask the student to trust our score. For whatever company the message
names, we generate the independent lookup paths that let them confirm or
disprove the offer themselves in about a minute.
"""

from urllib.parse import quote_plus
from typing import List, Optional

from .companies import KNOWN_COMPANIES, careers_url, display_name
from .engine import find_lookalike
from .schema import NormalizedMessage


def _guess_company(msg: NormalizedMessage) -> Optional[str]:
    """Best available company name: the real brand if impersonated, else parsed."""
    look = find_lookalike(msg.domain)
    if look:
        return display_name(look[0]) or look[0]
    if msg.domain and msg.domain in KNOWN_COMPANIES:
        return display_name(msg.domain)
    return msg.company_name


def verification_paths(msg: NormalizedMessage) -> dict:
    company = _guess_company(msg)
    look = find_lookalike(msg.domain)
    real_domain = look[0] if look else (msg.domain if msg.domain in KNOWN_COMPANIES else None)

    links: List[dict] = []

    # 1. official careers portal
    if real_domain and careers_url(real_domain):
        links.append({
            "label": "Official careers portal",
            "url": careers_url(real_domain),
            "note": f"The real hiring page for {display_name(real_domain)}. "
                    "If this role is genuine, it is listed here.",
        })
    elif company:
        links.append({
            "label": "Search for the official careers page",
            "url": f"https://www.google.com/search?q={quote_plus(company + ' official careers site')}",
            "note": "Open the company's own domain from the results — never a link in the message.",
        })

    # 2. LinkedIn company page
    if company:
        links.append({
            "label": "LinkedIn company page",
            "url": f"https://www.linkedin.com/search/results/companies/?keywords={quote_plus(company)}",
            "note": "Check the company exists, has real employees, and lists this opening.",
        })

    # 3. MCA registry — does the entity legally exist in India?
    links.append({
        "label": "MCA company registry (India)",
        "url": "https://www.mca.gov.in/mcafoportal/viewCompanyMasterData.do",
        "note": f"Look up {company or 'the company'} in the government register of companies.",
    })

    # 4. crowd reports on the sender
    if msg.sender_email or msg.phone_numbers:
        needle = msg.sender_email or msg.phone_numbers[0]
        links.append({
            "label": "Search this contact publicly",
            "url": f"https://www.google.com/search?q={quote_plus(needle + ' scam')}",
            "note": "Others often report the same recruiter contact before you.",
        })

    return {
        "company": company,
        "real_domain": real_domain,
        "claimed_domain": msg.domain,
        "links": links,
        "hr_template": hr_template(msg, company),
    }


def hr_template(msg: NormalizedMessage, company: Optional[str]) -> str:
    role = msg.role or "the advertised role"
    name = company or "your organisation"
    return (
        f"Subject: Verification of a job offer received in {name}'s name\n\n"
        f"Dear HR Team,\n\n"
        f"I received a communication offering me {role} at {name}. "
        f"Before sharing any personal documents or making any payment, I would like to "
        f"confirm whether this offer is genuine and whether the sender is authorised to "
        f"recruit on your behalf.\n\n"
        f"Sender details in the message:\n"
        f"  Email: {msg.sender_email or 'not provided'}\n"
        f"  Phone: {', '.join(msg.phone_numbers) if msg.phone_numbers else 'not provided'}\n\n"
        f"I would be grateful for a confirmation either way.\n\n"
        f"Thank you for your time.\n"
        f"[Your name] · [Your college] · [Your contact]"
    )


def domain_diff(claimed: Optional[str], real: Optional[str]) -> Optional[List[tuple]]:
    """
    Character-level diff for the side-by-side domain comparison.

    Returns a list of (char, is_different) for the claimed domain.
    """
    if not claimed or not real:
        return None
    out = []
    for i, ch in enumerate(claimed):
        differs = i >= len(real) or real[i] != ch
        out.append((ch, differs))
    return out
