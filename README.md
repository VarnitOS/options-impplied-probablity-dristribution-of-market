# options-impplied-probablity-dristribution-of-market

Plot a live, option-implied probability heatmap for SPY (or any ticker supported by OIPD). This uses the [OIPD](https://github.com/tyrneh/options-implied-probability) package to fit the risk-neutral density from option chains, then renders a time/price heatmap to show how the market prices the distribution of future prices.

## Setup

```bash
python3 -m pip install --upgrade pip
python3 -m pip install oipd matplotlib python-dateutil
```

## Usage

Generate a heatmap with live SPY options (saves PNG):

```bash
python3 spy_options_heatmap.py --expiries 12 --padding 0.6 --grid 600 --output spy_heatmap.png
```

Key flags:
- `--ticker` default `SPY`
- `--expiries` number of future expiries to include (e.g., 12)
- `--padding` fractional price padding around spot (e.g., 0.6 gives ±60%)
- `--grid` price grid resolution
- `--rate` annualized risk-free rate (e.g., 0.05)
- `--output` filename for the chart (omit to `plt.show()`)

Example single-expiry cone:

```bash
python3 spy_options_heatmap.py --expiries 1 --padding 0.8 --grid 600 --output spy_cone.png
```

## Notes

- Uses live option chains via OIPD’s yfinance integration; you’ll see warnings about stale strikes—OIPD filters them automatically.
- The plotted distribution is risk-neutral (market-implied), not a physical/subjective forecast.
- To avoid committing cached vendor data or plots, `.gitignore` excludes `.yfinance_cache` and image files.

