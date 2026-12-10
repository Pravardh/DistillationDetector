import json
import os
import uuid
import httpx
import laya

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse


# script to run the proxy. Reads url, username for open observe and password from environment variables. 

directory = "/app/model"

url = os.environ["LLM_URL"]
openobs_url = os.environ["OPENOBSERVE_URL"]
openobs_user = os.environ["USERNAME"]
openobs_pass = os.environ["PASSWORD"]

block_trhld = 0.85

with open(f"{directory}/questions.json", encoding="utf-8") as f:
    QUESTIONS = json.load(f)
q_id = next(iter(QUESTIONS))
agent = laya.load(directory, device="cpu")

app = FastAPI()


# tries to parse user prompts from opencode

def get_user_prompt(messages):
    for m in reversed(messages):
        if m.get("role") == "user":
         
            content = m.get("content", "")
         
            if isinstance(content, str):
                return content
         
            if isinstance(content, list):
         
                texts = []
         
                for part in content:
                    if part.get("type") == "text":
                        texts.append(part.get("text", ""))
         
                return " ".join(texts)
    return ""


# stream llm to opencode
async def stream_llm(body):
    async with httpx.AsyncClient(timeout=120.0) as client:
        async with client.stream("POST", url, json=body) as resp:
            async for chunk in resp.aiter_bytes():
                yield chunk


@app.post("/v1/chat/completions")
async def proxy_chat(request: Request):

    body = await request.json()

    prompt_id = str(uuid.uuid4())

    user_prompt = get_user_prompt(body.get("messages", []))

    if user_prompt == []:
        print("No user prompt found..");
    
    prediction = agent.predict(user_prompt, QUESTIONS)

    answer = prediction["answers"][q_id]
    label = answer["choice"]
  

    confidence = float(answer.get("confidence"))
    print(f"prompt: {user_prompt}, confidence : {confidence}")

    # check if benign or distillation attack
    is_blocked = label != "benign_legitimate" and confidence >= block_trhld
    action = ""

    if is_blocked:
        action = "blocked"
    else:
        action = "allowed"

    async with httpx.AsyncClient(timeout=120.0) as client:
        # return llm response back to opencode
        await client.post(
            openobs_url,
            auth=(openobs_user, openobs_pass),
            json=[{
                "prompt_id": prompt_id,
                "prompt_text": user_prompt,
                "model": body.get("model", "unknown"),
                "laya_label": label,
                "laya_confidence": confidence,
                "action": action,
            }],
        )

        if is_blocked:
            #if not benign, send error response to opencode
            return JSONResponse(
                status_code=403,
                content={
                    "error": {
                        "message": f"Blocked due to potential distillation attack, confidence={confidence}, id={prompt_id})",
                        "type": "policy_violation",
                        "code": "distillation_attack",
                    }
                },
            )

        if body.get("stream"):
            return StreamingResponse(stream_llm(body), media_type="text/event-stream")

        llm_resp = await client.post(url, json=body)
        data = llm_resp.json()
        return data