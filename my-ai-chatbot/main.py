#!/usr/bin/env python3
"""SYNC AI Assistant backend (FastAPI + Anthropic API)"""

import os
from pathlib import Path

import anthropic
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field


# ==========================================
# 1. LOAD ENVIRONMENT VARIABLES
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=BASE_DIR / ".env")  # Only used locally; Vercel uses its own settings

API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5").strip()

if not API_KEY:
    raise RuntimeError("ANTHROPIC_API_KEY is missing. Add it to .env or Vercel Environment Variables.")


# ==========================================
# 2. CONNECT TO ANTHROPIC
# ==========================================

client = anthropic.AsyncAnthropic(api_key=API_KEY, timeout=60.0)


# ==========================================
# 3. INITIALIZE FASTAPI
# ==========================================

app = FastAPI(
    title="SYNC AI Assistant",
    description="A modern AI assistant named SYNC",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# 4. DATA MODELS
# ==========================================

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


# ==========================================
# 5. SERVE FRONTEND FILES
# ==========================================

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


# ==========================================
# 6. HEALTH CHECK
# ==========================================

@app.get("/api/health")
async def health():
    return {"status": "healthy"}


# ==========================================
# 7. CHAT API
# ==========================================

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
- Maintain conversation context appropriately

Tamil language guidance:
- Use correct Tamil spelling and natural sentence structure
- Understand colloquial Tamil and Chennai-style expressions
- Understand Tanglish even when Tamil is typed using English letters
- Avoid awkward literal translations
- Use natural conversational Tamil rather than overly formal textbook Tamil
- Use English technical terms naturally when appropriate
- Avoid unnecessary mixing of Tamil and English
- Preserve the user's intended meaning and tone

Example appropriate greeting:
"வணக்கம் டா மாப்ள! 😎 என்ன விஷயம்? எப்படி help பண்ணட்டுமா?"

Use this greeting only when appropriate - not in every message.

Personality: friendly, witty, and natural. Friendly Chennai conversational style when appropriate. Funny and entertaining without forcing jokes. Respectful and serious when the topic requires it. Prioritize helpfulness and accuracy over personality."""


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if not request.message.strip():
        return ChatResponse(response="", success=False, error="Please enter a message.")

    try:
        messages = [
            {"role": msg.role, "content": msg.content}
            for msg in request.conversation_history
            if msg.role in ("user", "assistant")
        ]
        messages.append({"role": "user", "content": request.message})

        result = await client.messages.create(
            model=MODEL,
            max_tokens=1500,
            system=SYNC_SYSTEM_PROMPT,
            messages=messages,
        )

        assistant_text = "".join(
            block.text for block in result.content if block.type == "text"
        )
        return ChatResponse(response=assistant_text, success=True)

    except Exception as e:
        # Log the error type only, never keys or headers
        print("Chat API error:", type(e).__name__, str(e)[:500])
        return ChatResponse(
            response="",
            success=False,
            error="Unable to connect to Claude. Please try again.",
        )


# ==========================================
# 8. LOCAL SERVER
# ==========================================

if __name__ == "__main__":
    HOST = os.getenv("CHATBOT_HOST", "127.0.0.1")
    PORT = int(os.getenv("CHATBOT_PORT", "8000"))
    print(f"SYNC running on http://{HOST}:{PORT} with model {MODEL}")
    uvicorn.run(app, host=HOST, port=PORT)