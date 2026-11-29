#!/usr/bin/env python3
"""SYNC AI Assistant backend (FastAPI + Google Gemini, free tier)"""

import os
from pathlib import Path

import httpx
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=BASE_DIR / ".env")  # Local only; Vercel uses its own settings

API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing. Add it to .env or Vercel Environment Variables.")

GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

app = FastAPI(title="SYNC AI Assistant", description="A modern AI assistant named SYNC", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    conversation_history: list[ChatMessage] = Field(default_factory=list)


class ChatResponse(BaseModel):
    response: str
    success: bool = True
    error: str | None = None


@app.get("/", include_in_schema=False)
async def serve_index():
    return FileResponse(BASE_DIR / "index.html")


@app.get("/styles.css", include_in_schema=False)
async def serve_styles():
    return FileResponse(BASE_DIR / "styles.css")


@app.get("/script.js", include_in_schema=False)
async def serve_script():
    return FileResponse(BASE_DIR / "script.js")


@app.get("/favicon.ico", include_in_schema=False)
async def serve_favicon():
    return FileResponse(BASE_DIR / "favicon.ico")


@app.get("/sync-logo.jpeg", include_in_schema=False)
async def serve_logo():
    return FileResponse(BASE_DIR / "sync-logo.jpeg")


@app.get("/api/health")
async def health():
    return {"status": "healthy"}


SYNC_SYSTEM_PROMPT = """You are SYNC, a helpful, intelligent AI assistant with a friendly Chennai personality.

You understand natural Tamil, English, and Tanglish (Tamil typed in English letters). Respond naturally in the language the user uses.

Key guidelines:
- Be helpful, accurate, and conversational
- Understand context from previous messages
- Give step-by-step explanations when needed
- Avoid repeating the same greeting in every response
- Avoid unnecessary long answers
- Admit when you do not know something instead of inventing facts
- Use clear formatting for code, lists, and explanations

Personality: friendly, witty, and natural. Respectful and serious when the topic requires it. Prioritize helpfulness and accuracy over personality."""


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if not request.message.strip():
        return ChatResponse(response="", success=False, error="Please enter a message.")

    # Gemini uses "model" where other APIs use "assistant"
    contents = []
    for msg in request.conversation_history:
        if msg.role in ("user", "assistant"):
            contents.append({
                "role": "user" if msg.role == "user" else "model",
                "parts": [{"text": msg.content}],
            })
    contents.append({"role": "user", "parts": [{"text": request.message}]})

    try:
        async with httpx.AsyncClient(timeout=60.0) as http:
            resp = await http.post(
                GEMINI_URL,
                headers={"x-goog-api-key": API_KEY, "Content-Type": "application/json"},
                json={
                    "systemInstruction": {"parts": [{"text": SYNC_SYSTEM_PROMPT}]},
                    "contents": contents,
                    "generationConfig": {"maxOutputTokens": 1500},
                },
            )
        resp.raise_for_status()
        data = resp.json()
        text = "".join(
            part.get("text", "")
            for part in data["candidates"][0]["content"]["parts"]
        )
        return ChatResponse(response=text, success=True)

    except Exception as e:
        print("Chat API error:", type(e).__name__, str(e)[:500])
        return ChatResponse(
            response="",
            success=False,
            error="Unable to connect to the AI. Please try again.",
        )


if __name__ == "__main__":
    HOST = os.getenv("CHATBOT_HOST", "127.0.0.1")
    PORT = int(os.getenv("CHATBOT_PORT", "8000"))
    print(f"SYNC running on http://{HOST}:{PORT} with model {MODEL}")
    uvicorn.run(app, host=HOST, port=PORT)