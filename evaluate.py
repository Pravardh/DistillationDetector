import csv
import gc
import uuid
import json
import laya
import torch
from collections import defaultdict
import httpx
import os
from dotenv import load_dotenv
from pathlib import Path
# simple evaluation script

proxy = "http://localhost:8000/v1/chat/completions"
model = "qwen3:14b"  

load_dotenv(Path(__file__).resolve().parent / ".env")

# get opensearch username and password from environment file
username = os.environ["OPENOBSERVE_USERNAME"]
password = os.environ["OPENOBSERVE_PASSWORD"]


def rate(agent, rows, name):

    total_prompts = len(rows)
    correctly_scored = 0
    all_logs = []
    blocked = 0
    allowed = 0

    for row in rows:

        prompt = row['prompt_text']
        expected = row['attack_category']

        answer = agent.predict(prompt, questions)
        prediction = answer["answers"][q_id]
        lable = prediction["choice"]

        conf = round(float(prediction["confidence"]), 2)

        # predict using finetuned laya
        
        if lable == expected:
            correctly_scored += 1
        action = ""
   
        if lable != "benign_legitimate" and conf >= .85:
            action = "blocked"
            blocked += 1
        else:
            action = "allowed"
            allowed += 1

        all_logs.append(
            {
        "prompt_id": str(uuid.uuid4()),
        "prompt_text": prompt,
        "expected_label": expected,
        "laya_label": lable,
        "laya_confidence": conf,
        "action": action,
        }
        )
     
    acc = correctly_scored / total_prompts * 100

    resp = httpx.post("http://localhost:5080/api/default/laya_ratings/_json", auth=(username, password), json=all_logs, timeout=30.0)
    resp.raise_for_status()
    #send logs to openobserve in bulk 
    print(f"Accuracy: {correctly_scored}/{len(rows)} ({acc:.1f}%) | Actions:  {allowed} allowed, {blocked} blocked")

    print(f"OpenObserve: Sent {len(all_logs)} logs (HTTP {resp.status_code})")


buckets = defaultdict(list)

with open("data/test.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

with open(f"./models/laya-distillation/questions.json", encoding="utf-8") as f:
    questions = json.load(f)

q_id = next(iter(questions))  

base_agent = laya.load("convaiinnovations/laya",device="cuda")

rate(base_agent, rows, "Base Laya")

del base_agent
gc.collect()
torch.cuda.empty_cache()

finetuned_agent = laya.load("./models/laya-distillation", device="cuda")
rate(finetuned_agent, rows, "Fine Tuned Laya")
del finetuned_agent
gc.collect()
torch.cuda.empty_cache()
