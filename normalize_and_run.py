from fastapi import FastAPI, Request
from openai import AzureOpenAI

import os

app = FastAPI()

client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
)

DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT")

# 🔒 Load SYSTEM PROMPT ONCE (startup-safe)
def load_system_prompt() -> str:
    with open("system_prompt.txt", "r", encoding="utf-8") as f:
        return f.read()

SYSTEM_PROMPT = load_system_prompt()


def normalize_source(code: str) -> str:
    """
    CRITICAL:
    - Preserve line boundaries
    - Ensure every line is separated by exactly ONE newline
    - No trimming that could fuse tokens
    """
    lines = code.splitlines()
    return "\n".join(lines) + "\n"


@app.post("/api/ai/insights")
async def ai_insights(req: Request):
    body = await req.json()
    code = normalize_source(body["code"])

    res = client.chat.completions.create(
        model=DEPLOYMENT,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": code},
        ],
        temperature=0,
    )

    return {"content": res.choices[0].message.content}


@app.post("/api/ai/complete")
async def ai_complete(req: Request):
    body = await req.json()

    # Only the CURRENT line is sent for completion
    line = body["line"].rstrip() + "\n"

    res = client.chat.completions.create(
        model=DEPLOYMENT,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Complete the following EVAL line:\n{line}"
            },
        ],
        temperature=0,
        max_tokens=40,
    )

    return {
        "completion": res.choices[0].message.content.strip()
    }