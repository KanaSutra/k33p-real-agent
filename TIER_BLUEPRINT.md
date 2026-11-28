# Keep It Real AI Agent — Public Free Tier & $50 Tier Blueprint
- **Label:** K33P iT R3AL MUZIC LLC (Founder & CEO: Travis Barela Moquino — Española, NM)
- **Ecosystem Domains:** `www.k33pitr3almuzic.monster` | `vault.k33pitr3almuzic.monster` | `merch.k33pitr3almuzic.monster`
- **Operating Rules:** Protect margins, enforce hard rate limits, never expose API keys or private records in client HTML.

## 1. Free Tier ($0)
- Purpose: Public entry point from K33P Lab, YouTube, TikTok, and the Vault.
- Controls: Strict IP/session rate limiting, capped daily message count, concise responses.
- Conversion Path: Prompts upgrade/pass inquiry or merch/vault visit when hitting Free Tier limits.

## 2. $50 Tier
- Purpose: Higher-throughput access for power users, indie artists, and supporters.
- Controls: Verified pass/access token (`TIER50_KEYS` stored in server environment variables, never in Git), higher daily prompt allowance, priority queue behavior.
- Guardrail: Even $50 Tier keys have a clear daily/monthly usage ceiling to keep profit margins predictable.
