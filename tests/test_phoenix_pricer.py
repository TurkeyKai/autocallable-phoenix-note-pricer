"""Unit tests for Phoenix Autocallable Note Pricer."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from phoenix_pricer import (
    PhoenixSpec,
    generate_phoenix_memo,
    price_phoenix_autocallable,
    render_phoenix_report_html,
)
from phoenix_pricer.cli import main as cli_main


class TestPhoenixPricer(unittest.TestCase):
    def test_redemption_probabilities_sum_to_one(self) -> None:
        val = price_phoenix_autocallable(PhoenixSpec(), n_paths=2000, seed=42)
        tot_p = sum(p for _, p in val.obs_redemption_probs)
        self.assertAlmostEqual(tot_p, 1.0, places=2)
        self.assertTrue(0.5 < val.expected_life_years <= 3.0)

    def test_higher_coupon_strictly_increases_fair_price(self) -> None:
        low = price_phoenix_autocallable(PhoenixSpec(annual_coupon_rate=0.06), n_paths=2000, seed=7)
        high = price_phoenix_autocallable(PhoenixSpec(annual_coupon_rate=0.14), n_paths=2000, seed=7)
        self.assertGreater(high.fair_price_pct, low.fair_price_pct)

    def test_phoenix_note_is_short_vega_when_vol_rises(self) -> None:
        val = price_phoenix_autocallable(PhoenixSpec(volatility=0.28), n_paths=3000, seed=42)
        self.assertLess(val.vega_per_1vol, 0.0)
        self.assertGreater(val.delta_per_1pct, 0.0)

    def test_higher_knock_in_barrier_increases_loss_probability(self) -> None:
        safe = price_phoenix_autocallable(PhoenixSpec(knock_in_barrier_pct=0.50), n_paths=2000, seed=11)
        risky = price_phoenix_autocallable(PhoenixSpec(knock_in_barrier_pct=0.80), n_paths=2000, seed=11)
        self.assertGreater(risky.knock_in_loss_prob, safe.knock_in_loss_prob)

    def test_invalid_paths_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            price_phoenix_autocallable(PhoenixSpec(), n_paths=10)

    def test_warm_svg_report_renders(self) -> None:
        val = price_phoenix_autocallable(PhoenixSpec(), n_paths=1000, seed=42)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "phoenix.html"
            html = render_phoenix_report_html(val, out)
            self.assertTrue(out.exists())
            self.assertIn("<svg", html)

    def test_lm_studio_live_mock_and_offline_fallback(self) -> None:
        val = price_phoenix_autocallable(PhoenixSpec(), n_paths=1000, seed=42)
        fake_resp = MagicMock()
        fake_resp.read.return_value = json.dumps(
            {"model": "qwen2.5-7b", "choices": [{"message": {"content": "- Short vega peaks near 65% knock-in."}}]}
        ).encode("utf-8")
        fake_resp.__enter__.return_value = fake_resp
        with patch("urllib.request.urlopen", return_value=fake_resp):
            live = generate_phoenix_memo(val, model="qwen2.5-7b")
        self.assertEqual(live.source, "lm_studio")
        self.assertIn("knock-in", live.memo_markdown)

        with patch("urllib.request.urlopen", side_effect=OSError("offline")):
            fb = generate_phoenix_memo(val)
        self.assertEqual(fb.source, "offline_fallback")
        self.assertIn("short volatility", fb.memo_markdown)

    def test_cli_with_lm_studio_flag(self) -> None:
        buf = io.StringIO()
        with patch("urllib.request.urlopen", side_effect=OSError("offline")), patch("sys.stdout", buf):
            rc = cli_main(["--paths", "800", "--lm-studio"])
        self.assertEqual(rc, 0)
        self.assertIn("Structuring Memo [offline_fallback", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
