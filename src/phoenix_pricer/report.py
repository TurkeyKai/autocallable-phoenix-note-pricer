"""Warm editorial HTML + inline SVG report for Phoenix Autocallable Note Pricer."""

from __future__ import annotations

from pathlib import Path

from .engine import PhoenixValuation


def render_phoenix_report_html(val: PhoenixValuation, output_path: str | Path | None = None) -> str:
    """Render standalone warm SVG redemption-timing bar chart & note scorecard."""
    dist = val.obs_redemption_probs
    w, h, pad_l, pad_r, pad_t, pad_b = 760, 260, 56, 24, 24, 42
    max_p = max(max(p for _, p in dist), 0.1) * 1.15
    step = (w - pad_l - pad_r) / len(dist)
    bars = []
    for i, (t, p) in enumerate(dist):
        x = pad_l + i * step + 8
        bw = max(14.0, step - 16)
        bh = (p / max_p) * (h - pad_t - pad_b)
        y = h - pad_b - bh
        col = "#15803d" if i < len(dist) - 1 else "#c2410c"
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="4" fill="{col}"/>'
            f'<text x="{x+bw/2:.1f}" y="{y-5:.1f}" font-size="10" text-anchor="middle" fill="#2c1d13">{p:.0%}</text>'
            f'<text x="{x+bw/2:.1f}" y="{h-pad_b+16:.1f}" font-size="10" text-anchor="middle" fill="#6b4c3b">{t:.2f}Y</text>'
        )
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Phoenix Autocallable Valuation Report</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#fffaf4;color:#2c1d13;margin:0;padding:32px}}
.wrap{{max-width:920px;margin:0 auto;background:#fffdf9;border:1px solid #efd8c2;border-radius:16px;padding:28px}}
h1{{margin:0 0 6px;color:#7c2d12}} .sub{{color:#6b4c3b;margin:0 0 20px}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:20px}}
.kpi{{background:#fff7ed;border:1px solid #fed7aa;border-radius:12px;padding:14px}}
.kpi .lbl{{font-size:12px;color:#9a3412;text-transform:uppercase}} .kpi .val{{font-size:19px;font-weight:700;margin-top:4px}}
</style></head><body><div class="wrap">
<h1>Phoenix Autocallable Structured Note Valuation</h1>
<p class="sub">{val.spec.maturity_years}Y Memory Coupon {val.spec.annual_coupon_rate:.1%} · Autocall {val.spec.autocall_barrier_pct:.0%} · Knock-In {val.spec.knock_in_barrier_pct:.0%} · Vol {val.spec.volatility:.0%}</p>
<div class="grid">
  <div class="kpi"><div class="lbl">Fair Value (% Par)</div><div class="val">{val.fair_price_pct:.2f}%</div></div>
  <div class="kpi"><div class="lbl">Autocall Prob</div><div class="val">{val.autocall_prob:.1%}</div></div>
  <div class="kpi"><div class="lbl">Knock-In Loss Prob</div><div class="val">{val.knock_in_loss_prob:.1%}</div></div>
  <div class="kpi"><div class="lbl">Vega / +1 Vol</div><div class="val">{val.vega_per_1vol:+.2f}%</div></div>
</div>
<svg viewBox="0 0 {w} {h}" width="100%" style="background:#fffaf2;border:1px solid #f1dfce;border-radius:12px">
  {"".join(bars)}
</svg>
</div></body></html>
"""
    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
    return html
