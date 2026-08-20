# Northstar One — AI Sales Agent (Aisha)

An AI sales agent for a fictional real-estate project, **Northstar One** (Sector 79, Gurugram), built for the Huvo AI Forward Deployed Engineer assignment.

The same system prompt (`app/prompts/prompt.py`) drives both the text UI here and, unchanged, a voice/calling integration — it's written in short, markdown-free, TTS-safe sentences for that reason.

## Stack
- **Backend:** FastAPI (Python)
- **LLM:** Google Gemini (`google-genai` SDK), function calling for site-visit booking, structured JSON output for analytics
- **Frontend:** Single Jinja2-rendered HTML page, Tailwind (CDN), vanilla JS — no build step
- **Voice:** Browser Web Speech API for mic input + TTS playback (optional, chat works without it)

## How to run

```bash
git clone <your-repo-url> northstar-ai-agent
cd northstar-ai-agent
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# then edit .env and paste a key from https://aistudio.google.com/apikey

uvicorn app.main:app --reload
# open http://127.0.0.1:8000
```

### Try it
- Use the quick-test chips above the chat box to fire off common scenarios (price/location, booking, discount objection, busy/follow-up, DND, an off-topic question).
- Tick **"Simulate booking failure"** before sending a booking request to see the failure-recovery flow.
- Click **"End & Extract Analytics"** any time after a few turns to see the structured lead summary on the right.
- Click the 🎤 to speak instead of typing (Chrome/Edge only); Aisha will speak her reply back.

### Scripted test scenarios
With the server running, in a second terminal:
```bash
pip install requests
python test_scenarios.py
```
This scripts 9 conversations end-to-end (price/location Q&A, hallucination guardrail, price objection, Hinglish booking, failed booking, busy/follow-up, DND, off-topic/prompt-injection, human escalation) and prints each input alongside the agent's actual reply and the resulting analytics, so expected-vs-actual behaviour is easy to eyeball.

## Project structure
```
app/
  main.py            FastAPI routes, Gemini client, session memory, tool handling
  schemas.py          Pydantic request/response + LeadAnalytics models
  prompts/prompt.py   The final system prompt (single source of truth)
  templates/index.html  Chat UI
```

## Key design decisions
- **Strict grounding.** The prompt lists the only facts the agent is allowed to state (project, location, configs, starting prices) and explicitly forbids inventing possession dates, floor plans, discounts, or amenities. It also refuses out-of-scope questions and prompt-injection attempts ("ignore previous instructions…"), so the agent can't be steered outside the Northstar One sales conversation.
- **In-memory session store.** `SessionMemory` keeps one Gemini chat object + a plain-text transcript per `session_id`, which is regenerated client-side on each browser load/reset. Good enough for a demo; not persistent across server restarts.
- **Manual tool interception for booking.** The `google-genai` SDK auto-executes plain Python functions passed as tools ("Automatic Function Calling"). Since we need to simulate success/failure ourselves (via the UI checkbox) instead of letting the SDK run our no-op stub, `automatic_function_calling` is explicitly disabled while still using the function's signature to build the tool schema.
- **Analytics as a second, stateless call.** Rather than trying to track lead state turn-by-turn, `/api/analytics` re-reads the transcript and asks Gemini to extract a structured `LeadAnalytics` object (Pydantic schema enforced via `response_schema`) on demand.

## Assumptions
- "Simulating" a booking is enough — no real calendar/CRM is wired up.
- One agent persona, one project, one price list — the prompt intentionally doesn't try to generalize to other projects.
- The Web Speech API mic/TTS is a nice-to-have for the voice-readiness requirement, not a full IVR/telephony integration.

## Known limitations
- Session memory is in-process and non-persistent (a server restart drops all conversations).
- No phone number / date format validation before booking — the model is trusted to have collected sensible values.
- No authentication or rate limiting; not meant for production traffic as-is.
- Gemini's off-topic/injection refusals are prompt-enforced, not code-enforced — very adversarial input could still occasionally slip through and would need a moderation/guard layer for production use.

## AI tools used
- Google Gemini — the agent's underlying LLM.
