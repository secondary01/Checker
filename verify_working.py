#!/usr/bin/env python3
"""Quick smoke-test for known-working checkers."""
from __future__ import annotations
import asyncio, sys, inspect
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "checkers"), str(ROOT / "NexBot")]

MOBILE = (sys.argv[1] if len(sys.argv) > 1 else "8178664200").replace("+91", "").replace(" ", "")[-10:]

CHECKS = []

def load():
    global CHECKS
    from checkers.flipkart_check import check_flipkart
    from checkers.myntra_check import check_myntra
    from checkers.amazon_check import check_amazon
    from checkers.swiggy_check import check_swiggy
    from checkers.generic_login_check import check_ajio, check_nykaa
    try:
        from checkers.meesho_check import check_meesho
        meesho = check_meesho
    except Exception:
        meesho = None
    CHECKS = [
        ("Flipkart", check_flipkart),
        ("Myntra", check_myntra),
        ("Amazon", check_amazon),
        ("Swiggy", check_swiggy),
        ("AJIO", check_ajio),
        ("Nykaa", check_nykaa),
    ]
    if meesho:
        CHECKS.insert(1, ("Meesho", meesho))

async def run_one(name, fn, timeout=45):
    try:
        if inspect.iscoroutinefunction(fn):
            res = await asyncio.wait_for(fn(MOBILE), timeout=timeout)
        else:
            res = await asyncio.wait_for(asyncio.to_thread(fn, MOBILE), timeout=timeout)
            if inspect.isawaitable(res):
                res = await res
        status = str(res.get("status", "?")).upper() if isinstance(res, dict) else str(res)
        print(f"  {name:12} -> {status}")
        return status
    except asyncio.TimeoutError:
        print(f"  {name:12} -> TIMEOUT")
        return "TIMEOUT"
    except Exception as e:
        print(f"  {name:12} -> ERROR: {e}")
        return "ERROR"

async def main():
    print(f"Verifying working checkers for {MOBILE}\n")
    load()
    ok = 0
    for name, fn in CHECKS:
        s = await run_one(name, fn)
        if s in ("REGISTERED", "NOT_REGISTERED"):
            ok += 1
    print(f"\n{ok}/{len(CHECKS)} clear answers")

if __name__ == "__main__":
    asyncio.run(main())
