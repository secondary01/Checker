# NexChecker — Update package (extracted + enhanced)

## What changed in this build

### Structure
- Original GitHub file was a single ZIP blob (`NexChecker-fixed`).
- This package is the **full extracted source tree** ready to run.

### New / improved platforms
| Platform | Status |
|----------|--------|
| Toing (Swiggy) | Added (generic browser) |
| Rapido | Added (generic browser) |
| Tata CLiQ | Added (generic browser) |
| Lenskart | Added (generic browser) |
| Snapdeal | Added (generic browser) |
| FirstCry | Added (generic browser) |
| Croma | Added (generic browser) |
| Blinkit / AJIO / Nykaa / JioMart / Domino's | Already present; login detection improved |

### Engine improvements
- Stronger mobile-field detection + Login button open first
- Cookie / overlay dismiss
- Cloudflare detection with clear error
- **Proxy support** for all browser engines:
  - `PROXY=http://user:pass@host:port`
  - `PLAYWRIGHT_PROXY=...`
  - `NEX_PROXY=...`
  - SOCKS5 also supported (`socks5://...`)
- Shared `browser_engine.launch()` / `new_context()` honor proxy env

### Already solid (HTTP)
- Flipkart, Meesho, Myntra, Swiggy, Amazon work well without proxy on normal networks.

### Notes
- Blinkit / Zepto often need **residential proxy** or home PC IP (Cloudflare / WAF).
- Telegram MTProto proxies (`tg://proxy?...`) do **not** work for browser checks.
- Use HTTP or SOCKS5 only.

## Quick start
```bash
cd NexChecker
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium
cp .env.example .env
# optional: echo 'PROXY=http://user:pass@host:port' >> .env
python -m uvicorn api.main:app --host 0.0.0.0 --port 3000
```

Open http://localhost:3000
