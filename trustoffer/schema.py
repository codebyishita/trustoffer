"""
The single normalized object every input path produces.

Paste, screenshot and PDF all converge here, so the scoring engine never
needs to know which door a message came through.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Optional


@dataclass
class NormalizedMessage:
    raw_text: str
    source_channel: str = "paste"          # paste | screenshot | pdf
    company_name: Optional[str] = None
    role: Optional[str] = None
    sender_email: Optional[str] = None
    domain: Optional[str] = None
    urls: List[str] = field(default_factory=list)
    phone_numbers: List[str] = field(default_factory=list)
    fee_demanded: Optional[float] = None
    upi_ids: List[str] = field(default_factory=list)
    documents_requested: List[str] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)


@dataclass
class MarkerHit:
    key: str
    label: str
    weight: int
    evidence: str
    explanation: str


@dataclass
class RiskResult:
    score: int
    band: str                               # LIKELY GENUINE | CAUTION | HIGH RISK
    hits: List[MarkerHit] = field(default_factory=list)
    message: Optional[NormalizedMessage] = None

    @property
    def color(self) -> str:
        return {
            "LIKELY GENUINE": "#00B39F",
            "CAUTION": "#FFA62B",
            "HIGH RISK": "#FF5A5F",
        }[self.band]
