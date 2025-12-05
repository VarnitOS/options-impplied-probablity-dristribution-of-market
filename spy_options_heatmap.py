#!/usr/bin/env python3
"""
SPY options-implied probability surface/heatmap.

This script pulls live SPY option chains, computes risk-neutral
probability densities using the OIPD package, and plots a time/price
heatmap similar to the widening cone shown in the prompt.

Requirements (install if needed):
    python3 -m pip install oipd matplotlib python-dateutil

Usage:
    python3 spy_options_heatmap.py --expiries 12 --output spy_heatmap.png
"""

from __future__ import annotations

import argparse
from datetime import date
from typing import List, Sequence

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
from dateutil import parser

from oipd import MarketInputs, RND


def future_expiries(ticker: str, limit: int) -> List[date]:
    """Return future expiry dates for the ticker (sorted soonest-first)."""
    today = date.today()
    all_expiries = [parser.parse(dt).date() for dt in RND.list_expiry_dates(ticker)]
    future = [dt for dt in all_expiries if dt > today]
    return sorted(future)[:limit]


def fetch_density(ticker: str, expiry: date, risk_free_rate: float):
    """Fetch risk-neutral density for one expiry."""
    market = MarketInputs(
        valuation_date=date.today(),
        expiry_date=expiry,
        risk_free_rate=risk_free_rate,
    )
    res = RND.from_ticker(ticker, market)
    return {
        "expiry": expiry,
        "prices": res.prices,
        "pdf": res.pdf,
        "spot": res.market.underlying_price,
        "forward": res.meta.get("forward_price"),
        "days_to_expiry": res.market.days_to_expiry,
    }


def build_surface(
    ticker: str = "SPY",
    expiries: int = 8,
    risk_free_rate: float = 0.05,
    padding: float = 0.25,
    grid_size: int = 400,
):
    """
    Compute interpolated probability surface across expiries.

    Returns (price_grid, expiry_dates, density_matrix, forwards, spot).
    density_matrix shape: (len(expiry_dates), len(price_grid)).
    """
    rows = []
    for expiry in future_expiries(ticker, expiries):
        try:
            rows.append(fetch_density(ticker, expiry, risk_free_rate))
        except Exception as err:  # noqa: BLE001
            print(f"Skipping expiry {expiry}: {err}")
            continue

    if not rows:
        raise RuntimeError("No expiries could be resolved; aborting.")

    spot = rows[0]["spot"]
    # Build a common price grid (spot ± padding)
    min_price = min(r["prices"].min() for r in rows)
    max_price = max(r["prices"].max() for r in rows)
    padded_min = min_price if min_price < spot * (1 - padding) else spot * (1 - padding)
    padded_max = max_price if max_price > spot * (1 + padding) else spot * (1 + padding)
    price_grid = np.linspace(padded_min, padded_max, grid_size)

    density = []
    forwards = []
    expiries_out = []
    for r in rows:
        pdf_interp = np.interp(price_grid, r["prices"], r["pdf"], left=0.0, right=0.0)
        # Re-normalize after interpolation
        dx = price_grid[1] - price_grid[0]
        pdf_interp = pdf_interp / (pdf_interp.sum() * dx)
        density.append(pdf_interp)
        forwards.append(r["forward"])
        expiries_out.append(r["expiry"])

    density_matrix = np.vstack(density)
    return price_grid, expiries_out, density_matrix, forwards, spot


def plot_surface(
    price_grid: np.ndarray,
    expiries: Sequence[date],
    density: np.ndarray,
    forwards: Sequence[float],
    spot: float,
    output: str | None = None,
):
    """Render the probability heatmap."""
    fig, ax = plt.subplots(figsize=(12, 6))
    y_dates = mdates.date2num(list(expiries))
    X, Y = np.meshgrid(price_grid, y_dates)
    cmap = plt.get_cmap("YlOrRd")
    pc = ax.pcolormesh(X, Y, density, cmap=cmap, shading="auto")
    cbar = fig.colorbar(pc, ax=ax, label="Probability density")

    # Overlay current spot and forward line
    ax.axvline(spot, color="black", linestyle="--", linewidth=1.2, label="Spot")
    ax.plot(forwards, y_dates, color="tab:green", linestyle="-.", linewidth=1.2, label="Forward")

    ax.set_ylabel("Expiry date")
    ax.set_xlabel("SPY price")
    ax.set_title("SPY option-implied price movement probability (risk-neutral)")
    ax.yaxis_date()
    ax.xaxis.set_major_formatter(plt.FormatStrFormatter("$%.0f"))
    ax.yaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    fig.autofmt_xdate()
    ax.legend(loc="upper right")
    cbar.ax.set_ylabel("Probability density", rotation=90)

    if output:
        plt.savefig(output, dpi=200, bbox_inches="tight")
        print(f"Saved heatmap to {output}")
    else:
        plt.show()


def parse_args():
    parser_obj = argparse.ArgumentParser(description="Plot SPY option-implied probability surface.")
    parser_obj.add_argument("--ticker", default="SPY", help="Underlying ticker (default: SPY)")
    parser_obj.add_argument("--expiries", type=int, default=8, help="Number of future expiries to include")
    parser_obj.add_argument("--rate", type=float, default=0.05, help="Risk-free rate (annualized, e.g. 0.05)")
    parser_obj.add_argument("--padding", type=float, default=0.25, help="Price padding fraction around spot")
    parser_obj.add_argument("--grid", type=int, default=400, help="Number of price grid points")
    parser_obj.add_argument("--output", help="Optional output filename (PNG, SVG, etc.)")
    return parser_obj.parse_args()


def main():
    args = parse_args()
    price_grid, expiries, density, forwards, spot = build_surface(
        ticker=args.ticker,
        expiries=args.expiries,
        risk_free_rate=args.rate,
        padding=args.padding,
        grid_size=args.grid,
    )
    plot_surface(price_grid, expiries, density, forwards, spot, output=args.output)


if __name__ == "__main__":
    main()

