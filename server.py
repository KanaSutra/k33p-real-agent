import json
import os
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

USAGE_MAP = {}


def today_key() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def resolve_tier(pass_key: str) -> str:
    if pass_key and str(pass_key).strip().upper() in TIER50_KEYS:
        return "tier_50"
    return "free"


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
        client_id = (
            f"t50:{str(pass_key).strip().upper()}"
            if tier_name == "tier_50"
            else f"free:{self.client_address[0]}"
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

        USAGE_MAP[bucket_key] = current_count + 1

        # Connect process.env / os.environ["MODEL_API_KEY"] inference call here
        self._send_json(
            200,
            {
                "tier": tier_name,
                "remainingToday": policy["dailyPromptLimit"] - (current_count + 1),
                "maxOutputTokens": policy["maxOutputTokens"],
                "reply": (
                    f"[{TIERS_CONFIG['agentName']} | {tier_name.upper()}] "
                    "Blueprint online. Connect MODEL_API_KEY in environment variables to return live model completions."
                ),
            },
        )

    def log_message(self, fmt, *args):
        print(f"[{self.log_date_time_string()}] {fmt % args}")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "3000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), AgentHandler)
    print(f"Keep It Real AI Agent (Python) listening on http://127.0.0.1:{port}")
    server.serve_forever()
