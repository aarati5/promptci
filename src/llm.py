import os, time
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = os.environ.get("MODEL_NAME", "gemini-3.5-flash-lite")

MIN_INTERVAL = 4.5  # seconds between calls, keeps us under the 15 requests/min free-tier limit
_last_call = 0.0

def call_llm(prompt: str, retries: int = 5) -> dict:
    global _last_call
    for attempt in range(retries):
        wait = MIN_INTERVAL - (time.time() - _last_call)
        if wait > 0:
            time.sleep(wait)
        try:
            _last_call = time.time()
            t0 = time.time()
            r = _client.models.generate_content(
                model=MODEL, contents=prompt,
                config=types.GenerateContentConfig(temperature=0))
            u = r.usage_metadata
            return {
                "text": r.text or "",
                "latency": round(time.time() - t0, 3),
                "in_tokens": getattr(u, "prompt_token_count", 0) or 0,
                "out_tokens": getattr(u, "candidates_token_count", 0) or 0,
            }
        except Exception as e:
            msg = str(e)
            print(f"  retry {attempt+1}: {msg[:150]}")
            if "PerDay" in msg:
                break  # daily quota gone, retrying is pointless
            time.sleep(60 if "429" in msg else 5 * (attempt + 1))
    return {"text": "", "latency": 0, "in_tokens": 0, "out_tokens": 0}