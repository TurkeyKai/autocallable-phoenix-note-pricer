"""Antithetic Monte Carlo pricer for Phoenix Autocallable Notes with Memory Coupons & European Knock-In."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass


@dataclass(frozen=True)
class PhoenixSpec:
    """Contract terms for a quarterly-observed Phoenix Autocallable Structured Note."""

    notional: float = 100.0
    spot0: float = 100.0
    maturity_years: float = 3.0
    obs_per_year: int = 4
    autocall_barrier_pct: float = 1.00   # Early redemption at 100% of initial spot
    coupon_barrier_pct: float = 0.75     # Quarterly coupon paid if S_t >= 75% (with memory)
    knock_in_barrier_pct: float = 0.65   # Maturity downside put triggered if S_T < 65%
    annual_coupon_rate: float = 0.108    # 10.8% p.a. (2.7% per quarter)
    risk_free_rate: float = 0.042
    dividend_yield: float = 0.015
    volatility: float = 0.28


@dataclass(frozen=True)
class PhoenixValuation:
    """Valuation, Greeks, and redemption distribution of a Phoenix Autocallable Note."""

    spec: PhoenixSpec
    fair_price_pct: float
    std_error_pct: float
    autocall_prob: float
    knock_in_loss_prob: float
    expected_life_years: float
    delta_per_1pct: float
    vega_per_1vol: float
    obs_redemption_probs: list[tuple[float, float]]


def _simulate_pv(
    spec: PhoenixSpec,
    n_paths: int,
    seed: int,
    current_spot: float | None = None,
) -> tuple[float, float, float, float, float, list[tuple[float, float]]]:
    n_obs = int(round(spec.maturity_years * spec.obs_per_year))
    s_start = spec.spot0 if current_spot is None else current_spot
    if n_obs < 1 or spec.notional <= 0 or spec.spot0 <= 0 or s_start <= 0 or spec.volatility <= 0:
        raise ValueError("Invalid Phoenix contract parameters.")
    dt = spec.maturity_years / n_obs
    drift = (spec.risk_free_rate - spec.dividend_yield - 0.5 * spec.volatility * spec.volatility) * dt
    vol_s = spec.volatility * math.sqrt(dt)
    cpn_amt = spec.notional * (spec.annual_coupon_rate / spec.obs_per_year)
    # Barriers & put strike stay fixed to inception fixing level spec.spot0
    ac_lvl = spec.spot0 * spec.autocall_barrier_pct
    cpn_lvl = spec.spot0 * spec.coupon_barrier_pct
    ki_lvl = spec.spot0 * spec.knock_in_barrier_pct

    rng = random.Random(seed)
    n_pairs = max(1, n_paths // 2)
    pvs: list[float] = []
    ac_hits = 0
    ki_hits = 0
    tot_life = 0.0
    obs_counts = [0] * n_obs

    for _ in range(n_pairs):
        zs = [rng.gauss(0.0, 1.0) for _ in range(n_obs)]
        for sign in (1.0, -1.0):
            s = s_start
            pv = 0.0
            unpaid_coupons = 0
            called = False
            for step in range(1, n_obs + 1):
                t = step * dt
                s *= math.exp(drift + vol_s * sign * zs[step - 1])
                df = math.exp(-spec.risk_free_rate * t)
                if s >= cpn_lvl:
                    pv += (unpaid_coupons + 1) * cpn_amt * df
                    unpaid_coupons = 0
                else:
                    unpaid_coupons += 1
                if step < n_obs and s >= ac_lvl:
                    pv += spec.notional * df
                    ac_hits += 1
                    tot_life += t
                    obs_counts[step - 1] += 1
                    called = True
                    break
            if not called:
                df_T = math.exp(-spec.risk_free_rate * spec.maturity_years)
                if s < ki_lvl:
                    pv += spec.notional * (s / spec.spot0) * df_T
                    ki_hits += 1
                else:
                    pv += spec.notional * df_T
                tot_life += spec.maturity_years
                obs_counts[-1] += 1
            pvs.append(pv)

    n_tot = len(pvs)
    mean_pv = sum(pvs) / n_tot
    var_pv = sum((x - mean_pv) ** 2 for x in pvs) / max(n_tot - 1, 1)
    se = math.sqrt(var_pv / n_tot)
    dist = [(round((i + 1) * dt, 2), round(c / n_tot, 4)) for i, c in enumerate(obs_counts)]
    return mean_pv, se, ac_hits / n_tot, ki_hits / n_tot, tot_life / n_tot, dist


def price_phoenix_autocallable(spec: PhoenixSpec, n_paths: int = 4000, seed: int = 42) -> PhoenixValuation:
    """Price Phoenix Autocallable Note and compute common-random-number Delta & Vega."""
    if n_paths < 100:
        raise ValueError("n_paths must be >= 100.")
    pv, se, ac_p, ki_p, exp_life, dist = _simulate_pv(spec, n_paths, seed)

    # Bump current market spot while keeping inception strike & barriers fixed
    pv_su, *_ = _simulate_pv(spec, n_paths, seed, current_spot=spec.spot0 * 1.01)
    pv_sd, *_ = _simulate_pv(spec, n_paths, seed, current_spot=spec.spot0 * 0.99)
    delta_1pct = 0.5 * (pv_su - pv_sd)

    up_v = PhoenixSpec(**{**spec.__dict__, "volatility": spec.volatility + 0.01})
    dn_v = PhoenixSpec(**{**spec.__dict__, "volatility": max(0.02, spec.volatility - 0.01)})
    pv_vu, *_ = _simulate_pv(up_v, n_paths, seed)
    pv_vd, *_ = _simulate_pv(dn_v, n_paths, seed)
    vega_1vol = 0.5 * (pv_vu - pv_vd)

    return PhoenixValuation(
        spec=spec,
        fair_price_pct=round(pv, 3),
        std_error_pct=round(se, 3),
        autocall_prob=round(ac_p, 4),
        knock_in_loss_prob=round(ki_p, 4),
        expected_life_years=round(exp_life, 3),
        delta_per_1pct=round(delta_1pct, 3),
        vega_per_1vol=round(vega_1vol, 3),
        obs_redemption_probs=dist,
    )
