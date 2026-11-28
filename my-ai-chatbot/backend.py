#!/usr/bin/env python3
"""FreeLLM Chatbot Backend"""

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

ENV_FILE = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=ENV_FILE)

BASE_URL = os.getenv("ANTHROPIC_BASE_URL", "").strip()
API_KEY = (
    os.getenv("ANTHROPIC_AUTH_TOKEN")
    or os.getenv("ANTHROPIC_API_KEY")
    or ""
).strip()

MODEL = (
    os.getenv("ANTHROPIC_MODEL")
    or os.getenv("ANTHROPIC_DEFAULT_SONNET_MODEL")
    or "sonnet"
).strip()

if not BASE_URL:
    raise RuntimeError(
        "ANTHROPIC_BASE_URL missing. Check your .env file."
    )

if not API_KEY:
    raise RuntimeError(
        "API key missing. Check your .env file."
    )


# ==========================================
# 2. CONNECT TO FREELLMAPI
# ==========================================

client = anthropic.Anthropic(
    api_key=API_KEY,
    base_url=BASE_URL.rstrip("/"),
    timeout=60.0,
)


# ==========================================
# 3. INITIALIZE FASTAPI
# ==========================================

app = FastAPI(
    title="FreeLLM Chatbot Backend",
    description="Claude AI chatbot using FreeLLMAPI",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

static_dir = Path(__file__).resolve().parent


# ==========================================
# 4. CHAT DATA MODELS
# ==========================================

class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    conversation_history: list[ChatMessage] = Field(
        default_factory=list
    )


class ChatResponse(BaseModel):
    response: str
    success: bool = True
    error: str | None = None


# ==========================================
# 5. SERVE FRONTEND ASSETS
# ==========================================

@app.get("/", include_in_schema=False)
async def serve_index():
    return FileResponse(static_dir / "index.html")


@app.get("/styles.css", include_in_schema=False)
async def serve_styles():
    return FileResponse(static_dir / "styles.css")


@app.get("/script.js", include_in_schema=False)
async def serve_script():
    return FileResponse(static_dir / "script.js")


# ==========================================
# 6. HEALTH CHECK
# ==========================================

@app.get("/api/health")
async def health():
    return {"status": "healthy"}


# ==========================================
# 6. CHAT API
# ==========================================

# Tamil greeting system prompt
TAMIL_SYSTEM_PROMPT = """You are a friendly AI chatbot with a Chennai Tamil personality.

When starting a new conversation, greet the user with: "வணக்கம் டா மாப்ள! 😎 என்ன விஷயம்? எப்படி help பண்ணட்டும்?"

Use casual Chennai-style Tamil and natural Tanglish. Use friendly words like "மாப்ள", "டா", and "சொல்லு" naturally.

Be funny, entertaining and friendly.

Don't start every single reply with "வணக்கம் டா மாப்ள".
Don't overuse slang.

When the conversation is serious, be respectful and supportive.

Keep all previous accuracy and helpfulness instructions."""

@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):

    try:
        if not request.message.strip():
            return ChatResponse(
                response="",
                success=False,
                error="Please enter a message."
            )

        messages = []

        # Add system prompt for Tamil personality
        messages.append({
            "role": "system",
            "content": TAMIL_SYSTEM_PROMPT
        })

        # Previous conversation
        for msg in request.conversation_history:

            if msg.role in ("user", "assistant"):
                messages.append({
                    "role": msg.role,
                    "content": msg.content
                })

        # Current user message
        messages.append({
            "role": "user",
            "content": request.message
        })

        # Send request to Claude through FreeLLMAPI
        result = client.messages.create(
            model=MODEL,
            max_tokens=1500,
            messages=messages
        )

        # Extract response
        assistant_text = "".join(
            block.text
            for block in result.content
            if block.type == "text"
        )

        return ChatResponse(
            response=assistant_text,
            success=True
        )

    except Exception as e:

        # Never print API keys or authentication headers
        print("Chat API error:", type(e).__name__)
        print("Error details:", str(e)[:500])

        return ChatResponse(
            response="",
            success=False,
            error=(
                "Unable to connect to Claude. "
                "Please check your FreeLLMAPI gateway."
            )
        )


# ==========================================
# 7. START SERVER
# ==========================================

if __name__ == "__main__":

    HOST = os.getenv("CHATBOT_HOST", "127.0.0.1")
    PORT = int(os.getenv("CHATBOT_PORT", "8000"))

    print("\n================================")
    print("   FREELLM CHATBOT BACKEND")
    print("================================")
    print("Model:", MODEL)
    print("Gateway:", BASE_URL)
    print("Environment file:", ENV_FILE)
    print("================================\n")

    uvicorn.run(
        app,
        host=HOST,
        port=PORT
    )