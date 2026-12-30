"""CLI entrypoint for Phoenix Autocallable Note Pricer."""

from __future__ import annotations

import argparse
from typing import Sequence

from .engine import PhoenixSpec, price_phoenix_autocallable
from .lm_studio import generate_phoenix_memo
from .report import render_phoenix_report_html


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="phoenix-pricer", description="Phoenix Autocallable Note MC Pricer.")
    parser.add_argument("--coupon", type=float, default=0.108)
    parser.add_argument("--vol", type=float, default=0.28)
    parser.add_argument("--paths", type=int, default=4000)
    parser.add_argument("--report", type=str, default=None)
    parser.add_argument("--lm-studio", action="store_true")
    parser.add_argument("--lm-studio-url", type=str, default="http://localhost:1234/v1")
    parser.add_argument("--model", type=str, default="local-model")
    args = parser.parse_args(argv)

    val = price_phoenix_autocallable(PhoenixSpec(annual_coupon_rate=args.coupon, volatility=args.vol), n_paths=args.paths)
    print(
        f"Phoenix Autocall: Fair={val.fair_price_pct:.2f}% (+/-{val.std_error_pct:.2f}%), "
        f"AC={val.autocall_prob:.1%}, KI={val.knock_in_loss_prob:.1%}, Vega={val.vega_per_1vol:+.2f}"
    )
    if args.lm_studio:
        memo = generate_phoenix_memo(val, base_url=args.lm_studio_url, model=args.model)
        print(f"\n--- Structuring Memo [{memo.source} / {memo.model}] ---\n{memo.memo_markdown}")
    if args.report:
        render_phoenix_report_html(val, args.report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
