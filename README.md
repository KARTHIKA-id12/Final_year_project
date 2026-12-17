# FamilyShield AI — Prototype

A click-through demo of an AI-powered dashboard that helps protect elderly users from
voice-cloning / family-impersonation phone scams.

**This is a prototype.** It does not intercept, record, or listen to real phone calls.
It starts from one sample recording (already obtained with consent) and simulates how a
post-call analysis pipeline would work: speech-to-text, scam-intent detection, AI voice /
deepfake analysis, speaker verification, risk scoring, and family verification. All model
scores shown are simulated demo output, clearly labelled "Prototype model output."

## How to run it locally

No build step, no server, no dependencies to install.

1. Unzip this folder.
2. Double-click `index.html` (or right-click → Open with → your browser).

That's it — it runs entirely in the browser. An internet connection is only needed to
load the two Google Fonts (Sora, Inter); if you're offline the app still works with
system fonts.

If you'd rather serve it over a local server (some browsers restrict certain features
for `file://` pages, though this app doesn't need any):

```bash
cd familyshield-ai
python3 -m http.server 8000
# then open http://localhost:8000 in your browser
```

## Demo flow

Home → Analyse Call Recording → Call Recording → AI Analysis → Transcript →
Voice Analysis → Scam Intent Analysis → Risk Engine → Notify Trusted Family →
Family Verification (auto-resolves to "NOT ME" after a moment, or tap a button
yourself) → Elderly Warning → Evidence Report → Delete Analysis.

There's also a "View system architecture" link on the Home screen, and a
"Family Safety Circle" screen showing the trusted contacts used for verification.

## Files

- `index.html` — the entire app (HTML + CSS + JS, self-contained, single file)
- `README.md` — this file

## Notes on the design

- Dark navy background with violet/blue accents, large readable text, minimal motion —
  built for an elder-friendly, professional-cybersecurity feel rather than a generic
  admin dashboard.
- Original Tamil/Tanglish transcript stays visible by default; an optional toggle shows
  the English meaning rather than auto-translating everything.
- Privacy messaging (consent-based analysis, temporary audio deletion, no OTP/PIN/bank
  details ever shown) is present on the Home and Evidence Report screens.

---

## Stage 1–2 update: backend + connected frontend

The app now has a FastAPI backend (`backend/`) and the frontend talks to it.

### Run (one command serves both API and UI)
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --port 8000
# open http://localhost:8000     (API docs: http://localhost:8000/docs)
```
If the backend is not running, `index.html` still works in **Demo mode** (badge in the top bar).

### API endpoints
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Liveness check |
| POST | `/api/audio` | Upload a recording (wav/mp3/m4a/ogg/webm/flac, ≤25 MB) |
| POST | `/api/analyze?audio_id=` | Run the analysis pipeline (no id → sample call) |
| GET | `/api/analysis/{id}` | Fetch a stored analysis |
| GET | `/api/report/{id}` | Evidence report |
| DELETE | `/api/analysis/{id}` | Delete analysis and its audio |
| GET | `/api/family/contacts` | Trusted contacts |
| POST | `/api/family/notify` | Alert trusted family |
| GET | `/api/family/status/{request_id}` | Poll verification status |
| POST | `/api/family/respond/{request_id}` | Family answers YES / NO |

### Tests
```bash
cd backend && python -m pytest -q
```
