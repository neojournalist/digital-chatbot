import modal
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime
from openai import OpenAI
import os, json, uuid, sys

sys.path.append("/root") 

from context import prompt
import resources

MAX_USER_MESSAGES = 5 # or 5 if you prefer


# -----------------------------
# Modal App Setup
# -----------------------------
app = modal.App("digital-twin-agent")
volume = modal.Volume.from_name("session-memory", create_if_missing=True)

# Build image with dependencies & bundled data folder
image = (
    modal.Image.debian_slim()
    .pip_install(
        "fastapi",
        "uvicorn",
        "python-dotenv",
        "openai",       # used for DeepSeek (OpenAI-compatible)
        "pypdf",
    )
    # This is the correct way to include your local ./data directory
    .add_local_dir(local_path="./data", remote_path="/root/data")
    .add_local_file("context.py", "/root/context.py")
    .add_local_file("resources.py", "/root/resources.py")
)

# -----------------------------
# FastAPI Setup
# -----------------------------
fastapi_app = FastAPI()

fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # server-to-server calls only
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)



# -----------------------------
# DeepSeek Client
# -----------------------------
def get_client():
    return OpenAI(
        api_key=os.environ["DEEPSEEK_API_KEY"],
        base_url="https://api.deepseek.com",
    )

FRONTEND_SECRET = os.environ.get("FRONTEND_SHARED_SECRET")

# Memory Storage via Modal Volume
# -----------------------------
MEMORY_DIR = "/memory"

def memory_path(session_id: str) -> str:
    return f"{MEMORY_DIR}/{session_id}.json"

def load_conversation(session_id: str):
    file_path = memory_path(session_id)
    try:
        with open(file_path, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def save_conversation(session_id: str, history):
    os.makedirs(MEMORY_DIR, exist_ok=True)
    file_path = memory_path(session_id)
    with open(file_path, "w") as f:
        json.dump(history, f, indent=2)

# -----------------------------
# Request / Response Models
# -----------------------------
class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None

class ChatResponse(BaseModel):
    response: str
    session_id: str

# -----------------------------
# Routes
# -----------------------------
@fastapi_app.get("/")
async def root():
    return {"status": "DeepSeek Agent Running on Modal"}

@fastapi_app.options("/chat")
async def options_chat():
    return {"allow": ["GET", "POST", "OPTIONS"]}

@fastapi_app.post("/chat", response_model=ChatResponse)
async def chat(
    req: ChatRequest,
    x_frontend_secret: str = Header(default=""),
):
    # 🔐 Shared-secret check (from Deno proxy)
    if FRONTEND_SECRET and x_frontend_secret != FRONTEND_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")

    try:
        session_id = req.session_id or str(uuid.uuid4())
        history = load_conversation(session_id)

        # Count how many user messages so far
        user_message_count = sum(1 for m in history if m.get("role") == "user")

        if user_message_count >= MAX_USER_MESSAGES:
            # Don't call DeepSeek, just reply with a polite limit message
            limit_reply = (
                "Thanks for the great conversation! "
                "For now, this chat is limited to a few messages. "
                "If you’d like to continue, please drop me a message on LinkedIn. See you!"
            )
            now = datetime.now().isoformat()
            history.append({"role": "assistant", "content": limit_reply, "timestamp": now})
            save_conversation(session_id, history)

            return ChatResponse(response=limit_reply, session_id=session_id)

        # Normal flow below...
        system_prompt = prompt(
            resources.facts,
            resources.summary,
            resources.style,
            resources.linkedin,
        )

        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(history[-10:])
        messages.append({"role": "user", "content": req.message})

        client = get_client()
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=messages,
        )

        assistant_reply = response.choices[0].message.content

        now = datetime.now().isoformat()
        history.append({"role": "user", "content": req.message, "timestamp": now})
        history.append({"role": "assistant", "content": assistant_reply, "timestamp": now})
        save_conversation(session_id, history)

        return ChatResponse(response=assistant_reply, session_id=session_id)


    except Exception as e:
        print("ERROR:", e)
        raise HTTPException(status_code=500, detail=str(e))

# -----------------------------
# Modal API Exposure
# -----------------------------
@app.function(
    image=image,
    volumes={"/memory": volume},
    secrets=[modal.Secret.from_name("deepseek"),
    modal.Secret.from_name("frontend-secret")],
)
@modal.asgi_app()
def api():
    return fastapi_app
