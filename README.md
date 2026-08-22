# TrustOffer — Layer 1 Prototype

Fake Internship & Job Offer Verifier · Hacks 11.0 × Elicit'26 · Problem Statement #13

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

Opens at http://localhost:8501. No API key, no GPU, no network required
(WHOIS domain-age is optional and off by default).

## What Layer 1 does

Scores **structural invariants** — properties a scam cannot remove without
ceasing to be profitable. It must eventually ask for money, ask for identity
documents, or divert you to a non-official channel.

| Marker | Weight |
|---|---|
| Upfront payment demanded | 30 |
| Identity documents requested early | 25 |
| Domain imitates a real company | 25 |
| Domain registered < 90 days ago (WHOIS) | 20 |
| Recruiter using a free email account | 15 |
| Payment routed to a personal UPI ID | 15 |
| Process runs entirely on WhatsApp | 10 |
| Link hidden behind a shortener | 10 |
| Artificial time pressure | 10 |
| Selected without any interview | 10 |

Capped at 100. Under 30 likely genuine · 30–60 caution · above 60 high risk.

## Verified sample results

| Sample | Score | Band |
|---|---|---|
| Classic fee scam | 90 | HIGH RISK |
| Document harvesting (no fee) | 80 | HIGH RISK |
| Lookalike domain | 75 | HIGH RISK |
| Genuine offer (control) | 0 | LIKELY GENUINE |

The document-harvesting sample asks for **no money at all** — it scores 80
purely on document and channel markers. That is the case a fee-detector misses.

## Layout

```
app.py                    Streamlit UI
trustoffer/
  schema.py               NormalizedMessage · MarkerHit · RiskResult
  extract.py              regex entity extraction -> normalized object
  engine.py               Layer 1 markers, weights, lookalike detection
  verify.py               "Verify the Real Way" link + HR template generation
  companies.py            curated real recruiter domains
  samples.py              demo messages
requirements.txt
packages.txt              system deps for Streamlit Cloud (tesseract, poppler)
```

## Next

- **Ingestion**: screenshot OCR + PDF routing (tabs already stubbed in the UI)
- **Layer 2**: MiniLM embeddings + FAISS + Groq phrase extraction
- **Layer 3**: crowdsourced reports, marker weight decay, drift dashboard
