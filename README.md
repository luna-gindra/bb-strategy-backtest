# 📊 BB Strategy Backtest

Bollinger Band Mean-Reversion Strategy Backtester — candle-by-candle event-driven engine for IDX (Indonesia) stocks.

**BB(20,2,Close)** × 2 Strategies × 4 SL Variants = 12 combinations per ticker.

## Strategies

### Strategy 1 — Stateless
- **Buy:** Open < BBL(20,2) & green candle → buy at close
- **Exit:** High ≥ BBM(20,1) or BBH(20,1) — two exit variants tested
- No state tracking; each candle checked independently

### Strategy 2 — Stateful (armed + in_position)
- **Arm:** Low < BBL → `armed = 1`
- **Buy:** `armed=1`, no position, Open < BBM, Close > BBM → buy at close
- **Exit:** High > BBH → exit + `armed=0` | SL hit → exit, `armed` stays 1 (re-entry valid)

## Stop-Loss Variants

| # | Variant | Description |
|---|---------|-------------|
| 1 | No SL | Exit only via BB levels |
| 2 | SL ATR Entry | SL = Entry Price − ATR(at entry candle) |
| 3 | SL ATR Trail | Trailing ATR — update only on green candle close |
| 4 | SL Low Entry | SL = Low of entry candle |

## Configuration

| Parameter | Value |
|-----------|-------|
| BB Period | 20 |
| BB Std (Entry) | 2 |
| BB Std (Exit S1) | 1 |
| ATR Period | 14 |
| Capital | Rp 100,000,000 |
| Data | Yahoo Finance, 5yr daily |

## Usage

```bash
# Install dependencies
pip install yfinance pandas matplotlib

# Run on default watchlist (BUMI, DEWA, TINS, PANI, BRIS)
python backtest_bb.py

# Run on specific tickers
python backtest_bb.py BBRI.JK TLKM.JK ACES.JK
```

## Output

Each ticker generates:
- `ranking_<ticker>.csv` — All 12 combinations ranked by return
- `report_<ticker>.md` — Full markdown report with trade breakdown
- `equity_<ticker>.png` — Equity curves + drawdown chart
- `comparison_<ticker>.png` — Bar chart comparison across strategies
- `trades_<ticker>.png` — Per-trade PnL distribution

Cross-ticker summary: `cross_ticker_summary.csv`

## Results (5yr daily, 2021-2026)

| # | Ticker | Best Strategy | Return% | Win% | PF | MaxDD% |
|---|--------|---------------|---------|------|-----|--------|
| 1 | PANI | S1_BBM_No SL | +94.7% | 84.6% | 6.32 | 11.1% |
| 2 | DEWA | S1_BBH_No SL | +71.8% | 90.0% | 5.74 | 12.7% |
| 3 | BRIS | S2_BBH_No SL | +70.0% | 84.0% | 3.97 | 9.1% |
| 4 | BUMI | S2_BBH_SL ATR Entry | +67.0% | 60.0% | 2.10 | 16.9% |
| 5 | TINS | S2_BBH_No SL | +22.7% | 83.3% | 1.97 | 17.7% |

## Tech Stack

- Python 3.11+
- pandas — data manipulation
- yfinance — Yahoo Finance data
- matplotlib — chart generation
- Custom candle-by-candle backtest loop (state-dependent, not vectorized)

## License

MIT
