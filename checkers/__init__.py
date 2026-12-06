"""NexChecker Platform Engines Package.

Unified access to all e-commerce and quick-commerce registration checkers:
- Zomato (check_zomato)
- Myntra (check_myntra, MyntraChecker, myntra_checker)
- Flipkart (check_flipkart)
- BigBasket (check_bigbasket)
- Meesho (check_meesho)
- Amazon (check_amazon)
- Swiggy (check_swiggy)
- Zepto (check_zepto)
"""
from pathlib import Path
import sys

# Ensure this package directory is on sys.path so intra-package imports work
_DIR = str(Path(__file__).resolve().parent)
_ROOT = str(Path(__file__).resolve().parent.parent)
_NEXBOT = str(Path(__file__).resolve().parent.parent / "NexBot")
for _p in (_DIR, _ROOT, _NEXBOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    from core.meesho_api import MeeshoClient, clean_phone
except ImportError:
    from NexBot.core.meesho_api import MeeshoClient, clean_phone

try:
    from core.myntra_api import MyntraClient
except ImportError:
    from NexBot.core.myntra_api import MyntraClient

# Optional engines: a missing third-party dependency (e.g. playwright) must only
# disable the one engine that needs it, never the whole checkers package.
try:
    from checkers.zomato_check import check_zomato
except Exception:  # pragma: no cover - optional dependency guard
    check_zomato = None

try:
    from checkers.myntra_check import check_myntra, MyntraChecker, myntra_checker
except Exception:  # pragma: no cover - optional dependency guard
    check_myntra = None
    MyntraChecker = None
    myntra_checker = None

try:
    from checkers.flipkart_check import check_flipkart
except Exception:  # pragma: no cover - optional dependency guard
    check_flipkart = None

try:
    from checkers.bigbasket_check import check_bigbasket
except Exception:  # pragma: no cover - optional dependency guard
    check_bigbasket = None

try:
    from checkers.meesho_check import check_meesho
except Exception:  # pragma: no cover - optional dependency guard
    check_meesho = None

try:
    from checkers.amazon_check import check_amazon
except Exception:  # pragma: no cover - optional dependency guard
    check_amazon = None

try:
    from checkers.swiggy_check import check_swiggy
except Exception:  # pragma: no cover - optional dependency guard
    check_swiggy = None

try:
    from checkers.zepto_check import check_zepto
except Exception:  # pragma: no cover - optional dependency guard
    check_zepto = None

__all__ = [
    "MeeshoClient",
    "MyntraClient",
    "clean_phone",
    "check_zomato",
    "check_myntra",
    "MyntraChecker",
    "myntra_checker",
    "check_flipkart",
    "check_bigbasket",
    "check_meesho",
    "check_amazon",
    "check_swiggy",
    "check_zepto",
]
