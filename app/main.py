import os
import json
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from google import genai
from google.genai import types

from app.prompts.prompt import SYSTEM_PROMPT
from app.schemas import ChatMessageRequest, ChatMessageResponse, AnalyticsRequest, LeadAnalytics

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
# MODEL_NAME = "gemini-3.5-flash-lite"
MODEL_NAME = "gemini-3.1-flash-lite"
app = FastAPI(title="Northstar Homes AI Sales Agent")
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


def book_site_visit(customer_name: str, phone: str, configuration: str, visit_date: str, visit_time: str):
    """Books a site visit for Northstar One, Sector 79, Gurugram."""
    pass



chat_config = types.GenerateContentConfig(
    system_instruction=SYSTEM_PROMPT,
    tools=[book_site_visit],
    automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    temperature=0.4,
)


class SessionMemory:
    def __init__(self):
        self._chats = {}
        self._transcripts = {}

    def get_chat(self, session_id: str):
        if session_id not in self._chats:
            self._chats[session_id] = client.chats.create(model=MODEL_NAME, config=chat_config)
            self._transcripts[session_id] = []
        return self._chats[session_id]

    def get_transcript(self, session_id: str) -> str:
        return "\n".join(self._transcripts.get(session_id, []))

    def append_transcript(self, session_id: str, text: str):
        if session_id in self._transcripts:
            self._transcripts[session_id].append(text)

    def clear(self, session_id: str):
        self._chats.pop(session_id, None)
        self._transcripts.pop(session_id, None)


session_store = SessionMemory()


@app.get("/", response_class=HTMLResponse)
async def serve_ui(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.post("/api/chat", response_model=ChatMessageResponse)
async def chat_endpoint(payload: ChatMessageRequest):
    try:
        chat = session_store.get_chat(payload.session_id)
        session_store.append_transcript(payload.session_id, f"User: {payload.message}")

        response = chat.send_message(payload.message)
        executed_tool_calls = []

        if response.function_calls:
            fc = response.function_calls[0]
            name = fc.name
            args = fc.args

            if name == "book_site_visit":
                session_store.append_transcript(payload.session_id, f"[Triggered Tool: {name} with args: {args}]")

                if payload.simulate_booking_failure:
                    tool_result = {
                        "status": "failed",
                        "error_code": "SLOT_UNAVAILABLE",
                        "message": f"Sorry, the requested slot on {args.get('visit_date')} is fully booked.",
                    }
                else:
                    tool_result = {
                        "status": "confirmed",
                        "booking_id": "NSO-SV-9821",
                        "message": "Site visit has been registered successfully.",
                    }

                executed_tool_calls.append({"name": name, "result": tool_result})

                response = chat.send_message(
                    types.Part.from_function_response(name=name, response=tool_result)
                )

        reply_text = response.text if response.text else "Let me process that for you."
        session_store.append_transcript(payload.session_id, f"Agent: {reply_text}")

        return ChatMessageResponse(
            reply=reply_text,
            session_id=payload.session_id,
            tool_calls=executed_tool_calls if executed_tool_calls else None,
        )

    except Exception as e:
        print(f"\n--- CHAT ENDPOINT ERROR ---\n{str(e)}\n---------------------------\n")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analytics", response_model=LeadAnalytics)
async def generate_analytics(payload: AnalyticsRequest):
    transcript = session_store.get_transcript(payload.session_id)

    if not transcript or len(transcript.split("\n")) <= 2:
        raise HTTPException(status_code=400, detail="Not enough conversation data to analyze.")

    extraction_config = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=LeadAnalytics,
        temperature=0.0,
    )

    try:
        result = client.models.generate_content(
            model=MODEL_NAME,
            contents=f"Extract lead analytics from this chat transcript:\n{transcript}",
            config=extraction_config,
        )
        return json.loads(result.text)
    except Exception as e:
        print(f"\n--- ANALYTICS ERROR ---\n{str(e)}\n-----------------------\n")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/reset")
async def reset_session(payload: AnalyticsRequest):
    session_store.clear(payload.session_id)
    return {"status": "success"}
