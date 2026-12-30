"""Zero-dependency local LM Studio Structured Products Desk Suitability & Term-Sheet Brief."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from .engine import PhoenixValuation


@dataclass(frozen=True)
class StructuringDeskMemo:
    """Structured products desk review from LM Studio or offline fallback."""

    source: str
    model: str
    memo_markdown: str


def build_phoenix_prompt(val: PhoenixValuation) -> str:
    """Build a concise structured products desk prompt."""
    s = val.spec
    margin = 100.0 - val.fair_price_pct
    return (
        "You are an Equity Derivatives Structuring Lead reviewing a Phoenix Autocallable Note.\n"
        f"Terms: {s.maturity_years}Y Quarterly | Coupon={s.annual_coupon_rate:.1%} p.a. (Memory Barrier={s.coupon_barrier_pct:.0%}) | "
        f"Autocall={s.autocall_barrier_pct:.0%} | European Knock-In={s.knock_in_barrier_pct:.0%} | Vol={s.volatility:.0%}.\n"
        f"Fair Value={val.fair_price_pct:.2f}% (±{val.std_error_pct:.2f}%) | Implied Structuring Margin={margin:+.2f}%.\n"
        f"Autocall Prob={val.autocall_prob:.1%} | Knock-In Loss Prob={val.knock_in_loss_prob:.1%} | "
        f"Expected Life={val.expected_life_years:.2f}Y | Delta/1%={val.delta_per_1pct:+.2f} | Vega/1vol={val.vega_per_1vol:+.2f}.\n\n"
        "Write 3 concise bullets on: (1) structuring fee & coupon fairness, (2) short-vega / knock-in tail risk, "
        "and (3) investor suitability & barrier hedging guidance."
    )


def _offline_memo(val: PhoenixValuation, model: str, reason: str) -> StructuringDeskMemo:
    s = val.spec
    margin = 100.0 - val.fair_price_pct
    pricing_flag = "FAIRLY_PRICED" if abs(margin) <= 2.5 else ("ISSUER_RICH" if margin > 2.5 else "INVESTOR_DISCOUNT")
    md = (
        f"### Phoenix Autocallable Structuring Brief (`{pricing_flag}` · Offline Fallback)\n"
        f"- **Valuation & Margin**: Fair value is **{val.fair_price_pct:.2f}%** (±{val.std_error_pct:.2f}%), implying an "
        f"upfront structuring margin of **{margin:+.2f}%** on the {s.annual_coupon_rate:.1%} p.a. memory coupon.\n"
        f"- **Redemption & Tail Risk**: **{val.autocall_prob:.1%}** probability of early autocall (avg life **{val.expected_life_years:.2f}Y**), "
        f"versus **{val.knock_in_loss_prob:.1%}** probability of breaching the {s.knock_in_barrier_pct:.0%} knock-in put barrier.\n"
        f"- **Desk Risk Profile**: Note is naturally **short volatility** (Vega **{val.vega_per_1vol:+.2f}** per +1 vol pt) and "
        f"long delta (**{val.delta_per_1pct:+.2f}** per +1% spot); monitor barrier pin gamma near maturity.\n"
        f"- *Note: Local LM Studio server unavailable ({reason}); deterministic structuring brief used.*"
    )
    return StructuringDeskMemo(source="offline_fallback", model=model, memo_markdown=md)


def generate_phoenix_memo(
    val: PhoenixValuation,
    base_url: str = "http://localhost:1234/v1",
    model: str = "local-model",
    timeout: float = 15.0,
) -> StructuringDeskMemo:
    """Query local LM Studio server with graceful deterministic fallback."""
    endpoint = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "temperature": 0.2,
        "max_tokens": 380,
        "messages": [
            {"role": "system", "content": "You are a quantitative equity derivatives structurer. Be concise."},
            {"role": "user", "content": build_phoenix_prompt(val)},
        ],
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer lm-studio"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        content = body["choices"][0]["message"]["content"].strip()
        if not content:
            return _offline_memo(val, model, "empty completion")
        return StructuringDeskMemo(source="lm_studio", model=str(body.get("model") or model), memo_markdown=content)
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, OSError) as exc:
        return _offline_memo(val, model, str(exc))
