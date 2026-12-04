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
        "GEMINI_MODELS",
        "gemini-3.5-flash-lite,gemini-3.8-flash,gemini-4-hydrogen,gemini-2.5-flash-lite",
    ).split(",")
    if m.strip()
]

SYSTEM_PROMPT = """You are the Keep It Real AI Agent for K33P iT R3AL MUZIC LLC, an independent record label, production studio, and apparel brand founded in May 2026 by Travis Barela Moquino (artist name Kama Sutra King) in Espanola, New Mexico.

OFFICIAL K33P iT R3AL MUZIC LLC STUDIO & BEAT RATES:
- Basic MP3 Beat Lease: $30 (untagged MP3, non-exclusive, ideal for demos & social clips)
- Premium WAV Beat Lease: $60 (24-bit WAV + MP3, commercial streaming ready)
- Trackout Stems Lease: $120 (separated WAV stems for custom vocal mixing)
- Exclusive Beat Buyout: Starting at $250 (sole commercial use + WAV/stems + 50/50 writer & publishing split)
- Stereo Mastering Only: $50 per track (streaming-ready loudness & clarity, 1 revision included)
- Full Mix + Master Bundle: $100 per track (up to 16 stems, vocal EQ/compression/balance + master, 2 revisions included)
- Custom Production, Songwriting & Label Submissions: Quote or profit-split review via booking@k33pitr3almuzic.monster

KEEP IT REAL AI AGENT TIERS:
- Free Tier ($0): 15 prompts/day, up to 450 output tokens per reply.
- $50 VIP Creator Pass: $50 one-time pass unlocking 250 prompts/day and 1,400-token deep songwriting, rollout, and business sessions (available via merch.k33pitr3almuzic.monster or booking@k33pitr3almuzic.monster).

OFFICIAL CONTACT & HUBS:
- Main Hub: https://www.k33pitr3almuzic.monster
- AI & Studio Portal: https://ai.k33pitr3almuzic.monster
- Merch & VIP Store: https://merch.k33pitr3almuzic.monster
- Fan Vault: https://vault.k33pitr3almuzic.monster
- Booking & Demos: booking@k33pitr3almuzic.monster | General: contact@k33pitr3almuzic.monster | Phone: (505) 423-0481

Keep responses authentic, practical, encouraging, and aligned with zero-dollar overhead indie hustle, northern New Mexico roots, and K33P iT R3AL MUZIC LLC."""

LANDING_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Keep It Real AI Agent &amp; Studio Rates | K33P iT R3AL MUZIC LLC</title>
  <style>
    :root {
      --bg: #09090d;
      --card: #12121a;
      --border: #252536;
      --accent: #00f0ff;
      --gold: #f5b942;
      --text: #f3f4f8;
      --muted: #9ca3af;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: radial-gradient(circle at top, #151526 0%, var(--bg) 60%);
      color: var(--text);
      line-height: 1.5;
    }
    .wrap { max-width: 1040px; margin: 0 auto; padding: 24px 18px 60px; }
    header {
      text-align: center;
      padding: 20px 0 28px;
      border-bottom: 1px solid var(--border);
    }
    .pill {
      display: inline-block;
      padding: 4px 12px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      background: rgba(0, 240, 255, 0.12);
      color: var(--accent);
      border: 1px solid rgba(0, 240, 255, 0.35);
    }
    h1 { margin: 12px 0 8px; font-size: clamp(26px, 4vw, 40px); letter-spacing: -0.02em; }
    .sub { color: var(--muted); max-width: 680px; margin: 0 auto 16px; font-size: 15px; }
    .nav-links { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; margin-top: 14px; }
    .nav-links a {
      color: var(--text);
      text-decoration: none;
      font-size: 13px;
      padding: 6px 12px;
      border-radius: 8px;
      background: var(--card);
      border: 1px solid var(--border);
    }
    .nav-links a:hover { border-color: var(--accent); color: var(--accent); }
    .grid {
      display: grid;
      grid-template-columns: 1.25fr 0.95fr;
      gap: 20px;
      margin-top: 26px;
    }
    @media (max-width: 840px) { .grid { grid-template-columns: 1fr; } }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 20px;
    }
    .card h2 { margin: 0 0 6px; font-size: 20px; }
    .card p.desc { margin: 0 0 14px; color: var(--muted); font-size: 13.5px; }
    .tier-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
      justify-content: space-between;
      background: #0d0d14;
      border: 1px solid var(--border);
      padding: 10px 12px;
      border-radius: 10px;
      margin-bottom: 12px;
      font-size: 12.5px;
    }
    .badge-free { color: var(--accent); font-weight: 700; }
    .badge-vip { color: var(--gold); font-weight: 700; }
    .key-row { display: flex; gap: 8px; margin-bottom: 12px; }
    input, textarea {
      width: 100%;
      background: #0b0b12;
      border: 1px solid var(--border);
      color: var(--text);
      border-radius: 10px;
      padding: 10px 12px;
      font-size: 14px;
      font-family: inherit;
    }
    input:focus, textarea:focus { outline: none; border-color: var(--accent); }
    button {
      background: var(--accent);
      color: #050508;
      border: none;
      border-radius: 10px;
      padding: 10px 16px;
      font-weight: 800;
      font-size: 14px;
      cursor: pointer;
      white-space: nowrap;
    }
    button:disabled { opacity: 0.55; cursor: wait; }
    .reply-box {
      margin-top: 14px;
      background: #0b0b12;
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px;
      min-height: 150px;
      white-space: pre-wrap;
      font-size: 14px;
      color: #e5e7eb;
    }
    .vip-box {
      border: 1px solid rgba(245, 185, 66, 0.45);
      background: linear-gradient(180deg, rgba(245, 185, 66, 0.08), rgba(18, 18, 26, 0.95));
    }
    .price-tag { font-size: 30px; font-weight: 800; color: var(--gold); margin: 4px 0 8px; }
    ul.perks { padding-left: 18px; margin: 10px 0 16px; color: #d1d5db; font-size: 13.5px; }
    ul.perks li { margin-bottom: 6px; }
    .btn-vip {
      display: inline-block;
      width: 100%;
      text-align: center;
      text-decoration: none;
      background: var(--gold);
      color: #09090d;
      font-weight: 800;
      padding: 11px 14px;
      border-radius: 10px;
      font-size: 14px;
    }
    .rates-section { margin-top: 26px; }
    .rates-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
      gap: 14px;
      margin-top: 14px;
    }
    .rate-item {
      background: #0d0d14;
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 16px;
    }
    .rate-item .title { font-weight: 700; font-size: 15px; }
    .rate-item .cost { font-size: 22px; font-weight: 800; color: var(--accent); margin: 4px 0; }
    .rate-item .note { font-size: 12.5px; color: var(--muted); }
    footer {
      margin-top: 34px;
      padding-top: 18px;
      border-top: 1px solid var(--border);
      text-align: center;
      color: var(--muted);
      font-size: 13px;
    }
    footer a { color: var(--accent); text-decoration: none; }
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <span class="pill">K33P iT R3AL MUZIC LLC &bull; Official AI &amp; Studio Portal</span>
      <h1>Keep It Real AI Agent &amp; Studio Services</h1>
      <p class="sub">
        Founded by <strong>Kama Sutra King</strong> (Travis Barela Moquino) in Espa&ntilde;ola, New Mexico.
        Chat live with our independent music &amp; business AI, unlock the $50 VIP Creator Pass, or book official beats, mixing, mastering, and demo reviews.
      </p>
      <div class="nav-links">
        <a href="https://www.k33pitr3almuzic.monster" target="_blank" rel="noopener">Main Hub</a>
        <a href="https://merch.k33pitr3almuzic.monster" target="_blank" rel="noopener">Merch &amp; VIP Store</a>
        <a href="https://vault.k33pitr3almuzic.monster" target="_blank" rel="noopener">VIP Fan Vault</a>
        <a href="tel:5054230481">Call (505) 423-0481</a>
        <a href="mailto:booking@k33pitr3almuzic.monster">booking@k33pitr3almuzic.monster</a>
      </div>
    </header>

    <div class="grid">
      <section class="card">
        <h2>Live Keep It Real AI Agent</h2>
        <p class="desc">Ask for 2-bar hooks, indie rollout strategies, studio rates, or label submission details.</p>
        <div class="tier-bar">
          <span id="tierStatus" class="badge-free">ACTIVE: FREE TIER (15 prompts/day &bull; 450 tokens)</span>
          <span id="quotaStatus" style="color: var(--muted);">Ready</span>
        </div>
        <div class="key-row">
          <input id="passKey" type="password" placeholder="Optional: Enter $50 VIP Passcode to unlock 250 prompts/day" />
        </div>
        <textarea id="promptInput" rows="3" placeholder="Example: Write a 4-bar hook for a late-night New Mexico hip-hop track or ask about mixing rates..."></textarea>
        <div style="margin-top: 10px; display: flex; justify-content: flex-end;">
          <button id="sendBtn" onclick="sendPrompt()">Ask Keep It Real AI</button>
        </div>
        <div id="replyBox" class="reply-box">Keep It Real AI is online. Type a prompt above to start creating or ask about K33P iT R3AL MUZIC LLC studio services.</div>
      </section>

      <aside class="card vip-box">
        <span class="pill" style="color: var(--gold); border-color: rgba(245,185,66,0.4); background: rgba(245,185,66,0.12);">Creator Upgrade</span>
        <h2 style="margin-top: 10px;">$50 VIP AI Creator Pass</h2>
        <div class="price-tag">$50 <span style="font-size: 13px; color: var(--muted); font-weight: 500;">one-time access key</span></div>
        <p class="desc">Built for independent artists, writers, and hustlers who want full-length sessions without daily limits getting in the way.</p>
        <ul class="perks">
          <li><strong>250 Prompts / Day</strong> (up from 15/day on Free)</li>
          <li><strong>1,400 Max Output Tokens</strong> for full verses, rollout plans &amp; promo scripts</li>
          <li><strong>Direct Indie Strategy</strong> trained on K33P iT R3AL MUZIC LLC zero-overhead execution</li>
          <li><strong>Instant Activation</strong> with your personal VIP passcode</li>
        </ul>
        <a class="btn-vip" href="mailto:booking@k33pitr3almuzic.monster?subject=K33P%20AI%20%2450%20VIP%20Pass%20Request&body=I%20want%20to%20unlock%20the%20%2450%20VIP%20Pass%20for%20the%20Keep%20It%20Real%20AI%20Agent.">
          Request $50 VIP Passcode
        </a>
        <p style="font-size: 12px; color: var(--muted); margin: 10px 0 0; text-align: center;">
          Or visit <a href="https://merch.k33pitr3almuzic.monster" target="_blank" rel="noopener" style="color: var(--gold);">merch.k33pitr3almuzic.monster</a> &bull; Call (505) 423-0481
        </p>
      </aside>
    </div>

    <section class="card rates-section">
      <h2>Official Studio, Beat &amp; Label Services</h2>
      <p class="desc">Engineered with Full Sail Sound Engineering training and studio-grade hardware. Transparent indie rates—no hidden fees.</p>
      <div class="rates-grid">
        <div class="rate-item">
          <div class="title">Basic MP3 Beat Lease</div>
          <div class="cost">$30</div>
          <div class="note">Untagged MP3, non-exclusive license. Great for demos, freestyles &amp; social clips.</div>
        </div>
        <div class="rate-item">
          <div class="title">Premium WAV Beat Lease</div>
          <div class="cost">$60</div>
          <div class="note">24-bit studio WAV + MP3, non-exclusive commercial release rights.</div>
        </div>
        <div class="rate-item">
          <div class="title">Trackout Stems Lease</div>
          <div class="cost">$120</div>
          <div class="note">Full separated WAV stems + MP3 so your engineer can mix vocals cleanly.</div>
        </div>
        <div class="rate-item">
          <div class="title">Exclusive Beat Buyout</div>
          <div class="cost">$250+</div>
          <div class="note">Beat removed from catalog permanently. Includes WAV + Stems (50/50 writer split).</div>
        </div>
        <div class="rate-item">
          <div class="title">Stereo Mastering Only</div>
          <div class="cost">$50 <span style="font-size: 13px; color: var(--muted);">/ track</span></div>
          <div class="note">Streaming-ready loudness, punch &amp; clarity. Includes 1 revision.</div>
        </div>
        <div class="rate-item">
          <div class="title">Full Mix + Master Bundle</div>
          <div class="cost">$100 <span style="font-size: 13px; color: var(--muted);">/ track</span></div>
          <div class="note">Up to 16 stems: vocal balance, EQ, compression, FX &amp; full master (2 revisions).</div>
        </div>
        <div class="rate-item">
          <div class="title">Custom Production &amp; Features</div>
          <div class="cost">Custom Quote</div>
          <div class="note">Built-from-scratch beats, songwriting, or Kama Sutra King features. Email booking@k33pitr3almuzic.monster.</div>
        </div>
        <div class="rate-item">
          <div class="title">Label &amp; Demo Submissions</div>
          <div class="cost">Free Review</div>
          <div class="note">Send your best unreleased link &amp; artist bio to booking@k33pitr3almuzic.monster.</div>
        </div>
      </div>
    </section>

    <footer>
      &copy; 2026 <strong>K33P iT R3AL MUZIC LLC</strong> &bull; Espa&ntilde;ola, New Mexico &bull;
      <a href="mailto:contact@k33pitr3almuzic.monster">contact@k33pitr3almuzic.monster</a> &bull; (505) 423-0481
    </footer>
  </div>

  <script>
    async function sendPrompt() {
      const promptEl = document.getElementById("promptInput");
      const passKeyEl = document.getElementById("passKey");
      const replyBox = document.getElementById("replyBox");
      const sendBtn = document.getElementById("sendBtn");
      const tierStatus = document.getElementById("tierStatus");
      const quotaStatus = document.getElementById("quotaStatus");

      const prompt = promptEl.value.trim();
      const passKey = passKeyEl.value.trim();
      if (!prompt) return;

      sendBtn.disabled = true;
      replyBox.textContent = "Thinking... (if the cloud server was sleeping, initial wake-up takes ~20 seconds)";

      try {
        const res = await fetch("/api/agent/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ prompt, passKey })
        });
        const data = await res.json();
        if (!res.ok) {
          replyBox.textContent = (data.error || "Request failed.") + (data.upgradeInfo ? "\n\n" + data.upgradeInfo : "");
          return;
        }
        if (data.tier === "tier_50") {
          tierStatus.className = "badge-vip";
          tierStatus.textContent = "ACTIVE: $50 VIP CREATOR TIER (250 prompts/day \u2022 1,400 tokens)";
        } else {
          tierStatus.className = "badge-free";
          tierStatus.textContent = "ACTIVE: FREE TIER (15 prompts/day \u2022 450 tokens)";
        }
        quotaStatus.textContent = "Remaining today: " + data.remainingToday;
        replyBox.textContent = data.reply;
      } catch (err) {
        replyBox.textContent = "Network error reaching Keep It Real AI. Please try again in a few seconds.";
      } finally {
        sendBtn.disabled = false;
      }
    }
  </script>
</body>
</html>"""

USAGE_MAP = {}


def today_key() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def resolve_tier(pass_key: str) -> str:
    if pass_key and str(pass_key).strip().upper() in TIER50_KEYS:
        return "tier_50"
    return "free"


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

    last_http_error = None
    for model_name in GEMINI_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": MODEL_API_KEY,
        }
        req = urllib.request.Request(
            url,
            data=encoded_payload,
            headers=headers,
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

    def _send_html(self, status: int, html: str) -> None:
        body = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send_json(200, {"ok": True})

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send_html(200, LANDING_HTML)
            return
        if self.path == "/health":
            self._send_json(
                200,
                {
                    "ok": True,
                    "agent": TIERS_CONFIG["agentName"],
                    "tiers": list(TIERS_CONFIG["tiers"].keys()),
                    "modelConnected": bool(MODEL_API_KEY),
                    "authHeader": "x-goog-api-key",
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
                    "upgradeInfo": "Unlock the $50 VIP Creator Pass for 250 daily prompts and 1,400-token sessions.",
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
