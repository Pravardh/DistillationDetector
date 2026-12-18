# DistillationDetector

An OpenAI-compatible proxy that sits in front of a local LLM (like Ollama) and checks incoming prompts for model distillation attacks before forwarding them.

It uses a fine-tuned version of [Laya](https://huggingface.co/convaiinnovations/laya) (`pravvv/laya-distillation`, 0.4B parameters) to classify prompts in real time, blocks high-confidence attacks (`>= 0.85`), and logs every request to OpenObserve.

---

## How it works

1. Your client (e.g. OpenCode via `opencode.json`) sends requests to `http://localhost:8000/v1/chat/completions` instead of directly to Ollama.
2. The FastAPI proxy (`proxy/main.py`) grabs the latest `user` message and runs it through the fine-tuned Laya model on CPU.
3. Every prompt, label, confidence score, and decision gets logged to **OpenObserve** (`http://localhost:5080`).
4. If the prompt is flagged as an attack with confidence `>= 0.85`, the proxy returns a `403 Forbidden` (`distillation_attack`). Otherwise, it forwards the request to Ollama (`11434`) and streams the response back.

---

## Project structure

- `proxy/main.py` & `proxy/Dockerfile` — FastAPI proxy service
- `docker-compose.yml` — runs `laya-proxy` (port `8000`) and `openobserve` (port `5080`)
- `data_manager.py` — pulls 600 English prompts per class from `validia-ai/distillery` and creates an 80/20 split in `data/train.csv` and `data/test.csv`
- `evaluate.py` — compares base Laya vs. fine-tuned Laya on `data/test.csv` and pushes results to OpenObserve
- `opencode.json` — sample OpenCode config pointing to the proxy with `qwen3:14b`

---

## Setup & Running Locally

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- [Ollama](https://ollama.com/) running locally with `qwen3:14b` (`ollama pull qwen3:14b`)

### 1. Clone and install Python dependencies
```bash
git clone [https://github.com/Pravardh/DistillationDetector.git](https://github.com/Pravardh/DistillationDetector.git)
cd DistillationDetector
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
