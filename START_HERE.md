# NexChecker — Advanced Build

Phone registration checker for major Indian apps/sites.
Browser automation + HTTP engines + optional proxy.

## Platforms included

### Solid / tested
| Key | Platform | Engine |
|-----|----------|--------|
| flipkart | Flipkart | HTTP |
| meesho | Meesho | HTTP |
| myntra | Myntra | HTTP + browser |
| amazon | Amazon | Playwright |
| swiggy | Swiggy | Playwright + API |
| ajio | AJIO | Browser |
| nykaa | Nykaa | Browser |

### Browser / proxy recommended
| Key | Platform |
|-----|----------|
| blinkit | Blinkit (Cloudflare — needs home IP or residential proxy) |
| zepto | Zepto (AWS WAF — same) |
| zomato | Zomato |
| bigbasket | BigBasket |
| jiomart | JioMart |
| dominos | Domino's |
| toing | Toing (Swiggy budget — mostly app) |
| rapido | Rapido |
| tatacliq | Tata CLiQ |
| lenskart | Lenskart |
| snapdeal | Snapdeal |
| firstcry | FirstCry |
| croma | Croma |

## Setup (Windows / Linux / Mac)

```bash
# 1. Unzip and enter folder
cd NexChecker

# 2. Virtual env (recommended)
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

# 3. Install
pip install -r requirements.txt
python -m playwright install chromium

# 4. Config
copy .env.example .env          # Windows
# cp .env.example .env          # Linux/Mac

# 5. Optional proxy (HTTP or SOCKS5 — NOT Telegram MTProto)
# Edit .env:
# PROXY=http://username:password@host:port
# or
# PROXY=socks5://user:pass@host:1080

# 6. Run API + UI
python -m uvicorn api.main:app --host 0.0.0.0 --port 3000
```

Open: http://localhost:3000

## Proxy (important)

```bash
# .env or shell
PROXY=http://user:pass@1.2.3.4:8080
# or
PLAYWRIGHT_PROXY=socks5://127.0.0.1:1080
```

Supported env names: `PROXY`, `PLAYWRIGHT_PROXY`, `NEX_PROXY`, `HTTP_PROXY`, `HTTPS_PROXY`

Telegram `tg://proxy?...` (MTProto) will **not** work for browsers.

Residential / ISP proxies work best for Blinkit & Zepto.

## Quick test without UI

```bash
python verify_working.py 8178664200
```

## API example

```bash
curl -X POST http://127.0.0.1:3000/api/check \
  -H "Content-Type: application/json" \
  -d "{\"mobile\":\"8178664200\",\"platform\":\"swiggy\"}"
```

(Exact path may vary — see http://localhost:3000/docs)

## Files to read
- `WORKING.md` — last verified results
- `UPDATES.md` — what changed in this build
- `.env.example` — all config keys including PROXY
