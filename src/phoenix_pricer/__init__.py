"""Phoenix Autocallable Structured Note (Memory Coupon & Knock-In) Pricer."""

from .engine import PhoenixSpec, PhoenixValuation, price_phoenix_autocallable
from .lm_studio import StructuringDeskMemo, build_phoenix_prompt, generate_phoenix_memo
from .report import render_phoenix_report_html

__all__ = [
    "PhoenixSpec",
    "PhoenixValuation",
    "price_phoenix_autocallable",
    "StructuringDeskMemo",
    "build_phoenix_prompt",
    "generate_phoenix_memo",
    "render_phoenix_report_html",
]
