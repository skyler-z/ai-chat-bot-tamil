#!/usr/bin/env python3
"""FreeLLM Chatbot Backend"""

import os
from pathlib import Path

import anthropic
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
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
# 5. HOME / HEALTH CHECK
# ==========================================

@app.get("/")
async def root():
    return {
        "message": "FreeLLM Chatbot Backend is running",
        "status": "ok",
        "model": MODEL
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


# ==========================================
# 6. CHAT API
# ==========================================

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