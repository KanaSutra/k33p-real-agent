import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
TIERS_CONFIG = json.loads((BASE_DIR / "tiers.json").read_text(encoding="utf-8"))

TIER50_KEYS = {
    k.strip().upper()
    for k in os.environ.get("TIER50_KEYS", "").split(",")
    if k.strip()
}

MODEL_API_KEY = os.environ.get("MODEL_API_KEY", "").strip()
GEMINI_MODELS = [
    m.strip()
    for m in os.environ.get(
        "GEMINI_MODELS", "gemini-2.5-flash,gemini-2.0-flash,gemini-1.5-flash"
    ).split(",")
    if m.strip()
]

SYSTEM_PROMPT = (
    "You are the Keep It Real AI Agent for K33P iT R3AL MUZIC LLC, founded by Travis Barela Moquino "
    "(artist name Kama Sutra King) in Espanola, New Mexico. Keep responses authentic, practical, "
    "and aligned with zero-dollar overhead indie music execution, community empowerment, and creative hustle."
)

USAGE_MAP = {}


def today_key() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def resolve_tier(pass_key: str) -> str:
    if pass_key and str(pass_key).strip().upper() in TIER50_KEYS:
        return "tier_50"
    return "free"


def endpoint_base_for_key(api_key: str) -> str:
    if api_key.startswith("AQ."):
        return "https://aiplatform.googleapis.com/v1/publishers/google/models"
    return "https://generativelanguage.googleapis.com/v1beta/models"


def generate_live_reply(prompt: str, max_tokens: int) -> str:
    if not MODEL_API_KEY:
        return (
            "Blueprint online. Add MODEL_API_KEY in Render Environment Variables "
            "to enable live AI completions."
        )

    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.7},
    }
    encoded_payload = json.dumps(payload).encode("utf-8")
    base_url = endpoint_base_for_key(MODEL_API_KEY)

    last_http_error = None
    for model_name in GEMINI_MODELS:
        url = f"{base_url}/{model_name}:generateContent?key={MODEL_API_KEY}"
        req = urllib.request.Request(
            url,
            data=encoded_payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            candidates = data.get("candidates") or []
            if not candidates:
                return "No response generated. Try rephrasing your prompt."
            parts = candidates[0].get("content", {}).get("parts") or []
            return "".join(p.get("text", "") for p in parts).strip()
        except urllib.error.HTTPError as err:
            last_http_error = err
            if err.code == 404:
                continue
            raise

    if last_http_error is not None:
        raise last_http_error
    return "No supported Gemini model responded."


class AgentHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send_json(200, {"ok": True})

    def do_GET(self):
        if self.path == "/health":
            self._send_json(
                200,
                {
                    "ok": True,
                    "agent": TIERS_CONFIG["agentName"],
                    "tiers": list(TIERS_CONFIG["tiers"].keys()),
                    "modelConnected": bool(MODEL_API_KEY),
                    "keyMode": "aiplatform" if MODEL_API_KEY.startswith("AQ.") else "generativelanguage",
                    "models": GEMINI_MODELS,
                },
            )
            return
        self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        if self.path != "/api/agent/chat":
            self._send_json(404, {"error": "Not found"})
            return

        content_len = int(self.headers.get("Content-Length", 0))
        if content_len > 32768:
            self._send_json(413, {"error": "Payload too large"})
            return

        try:
            raw = self.rfile.read(content_len).decode("utf-8")
            data = json.loads(raw) if raw else {}
        except Exception:
            self._send_json(400, {"error": "Invalid JSON body"})
            return

        prompt = data.get("prompt", "")
        pass_key = data.get("passKey", "")

        if not isinstance(prompt, str) or not prompt.strip():
            self._send_json(400, {"error": "Prompt is required."})
            return

        tier_name = resolve_tier(pass_key)
        policy = TIERS_CONFIG["tiers"][tier_name]
        forwarded_for = self.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        client_ip = forwarded_for or self.client_address[0]
        client_id = (
            f"t50:{str(pass_key).strip().upper()}"
            if tier_name == "tier_50"
            else f"free:{client_ip}"
        )

        bucket_key = f"{today_key()}:{client_id}"
        current_count = USAGE_MAP.get(bucket_key, 0)

        if current_count >= policy["dailyPromptLimit"]:
            self._send_json(
                429,
                {
                    "error": "Daily prompt quota reached for your tier.",
                    "tier": tier_name,
                    "limit": policy["dailyPromptLimit"],
                    "upgradeInfo": "Unlock the $50 Tier pass for higher daily limits.",
                },
            )
            return

        try:
            reply_text = generate_live_reply(prompt.strip(), policy["maxOutputTokens"])
        except urllib.error.HTTPError as err:
            detail = ""
            try:
                detail = err.read().decode("utf-8", errors="ignore")[:240]
            except Exception:
                pass
            self._send_json(502, {"error": f"Upstream model HTTP {err.code}", "detail": detail})
            return
        except Exception:
            self._send_json(502, {"error": "Upstream model request failed."})
            return

        USAGE_MAP[bucket_key] = current_count + 1

        self._send_json(
            200,
            {
                "tier": tier_name,
                "remainingToday": policy["dailyPromptLimit"] - (current_count + 1),
                "maxOutputTokens": policy["maxOutputTokens"],
                "reply": reply_text,
            },
        )

    def log_message(self, fmt, *args):
        print(f"[{self.log_date_time_string()}] {fmt % args}")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "3000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), AgentHandler)
    print(f"Keep It Real AI Agent (Python) listening on http://127.0.0.1:{port}")
    server.serve_forever()
