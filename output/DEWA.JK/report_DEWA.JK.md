# 📊 BB Strategy Backtest — DEWA.JK
**Generated:** 2026-06-14 04:57
**Period:** 2021-07-09 → 2026-06-12
**Candles:** 1184 | **Capital:** Rp 100,000,000

### Configuration
- BB Entry: (20,2,Close)  |  BB Exit S1: (20,1,Close)
- ATR: 14  |  SL Variants: No SL, SL ATR Entry, SL ATR Trail, SL Low Entry

### Strategy 1 (Stateless)
- **Buy:** Open < BBL & green candle → buy at close
- **Exit:** High ≥ BBM or BBH(20,1) — two variants tested

### Strategy 2 (Stateful: armed + in_position)
- **Arm:** Low < BBL → armed=1
- **Buy:** armed=1 & no pos & Open < BBM & Close > BBM → buy at close
- **Exit:** High > BBH → exit + armed=0 | SL → exit, armed stays 1

### 🏆 Ranking (by Total Return)

| # | Strategy | Trades | Win% | AvgR% | Exp% | Return% | MaxDD% | PF | Capital |
|---|----------|--------|------|-------|------|---------|--------|-----|---------|
| 1 | S1_BBH_No SL | 10 | 90.0 | 6.02 | 6.02 | 71.85 | 12.7 | 5.74 | Rp 171,852,666 |
| 2 | S1_BBM_No SL | 10 | 80.0 | 3.5 | 3.5 | 37.56 | 12.7 | 3.72 | Rp 137,561,356 |
| 3 | S2_BBH_SL ATR Trail | 20 | 55.0 | 0.11 | 0.11 | -0.8 | 14.44 | 1.05 | Rp 99,195,500 |
| 4 | S1_BBH_SL ATR Entry | 11 | 63.64 | 0.25 | 0.25 | -2.44 | 17.8 | 1.06 | Rp 97,556,987 |
| 5 | S2_BBH_SL Low Entry | 21 | 57.14 | -0.01 | -0.01 | -3.7 | 20.28 | 1.0 | Rp 96,299,716 |
| 6 | S2_BBH_No SL | 13 | 61.54 | -0.18 | -0.18 | -6.07 | 16.77 | 0.95 | Rp 93,928,388 |
| 7 | S1_BBM_SL ATR Entry | 11 | 54.55 | -0.92 | -0.92 | -13.29 | 21.54 | 0.77 | Rp 86,709,055 |
| 8 | S2_BBH_SL ATR Entry | 20 | 55.0 | -0.55 | -0.55 | -13.79 | 18.9 | 0.81 | Rp 86,211,457 |
| 9 | S1_BBM_SL ATR Trail | 12 | 50.0 | -1.41 | -1.41 | -18.7 | 20.13 | 0.63 | Rp 81,296,824 |
| 10 | S1_BBH_SL Low Entry | 13 | 38.46 | -1.36 | -1.36 | -20.94 | 26.94 | 0.7 | Rp 79,062,831 |
| 11 | S1_BBH_SL ATR Trail | 12 | 58.33 | -2.21 | -2.21 | -25.36 | 25.36 | 0.41 | Rp 74,642,694 |
| 12 | S1_BBM_SL Low Entry | 13 | 30.77 | -2.51 | -2.51 | -30.82 | 30.82 | 0.44 | Rp 69,179,786 |

### 🥇 Best: `S1_BBH_No SL`
- Return **71.85%** | Win 90.0% | PF 5.74 | MaxDD 12.7%
- 10 trades | Exp 6.02% per trade
- Final capital: **Rp 171,852,666**

### Exit Reason Breakdown

| Strategy | BB Exit | SL Exit | End-of-Data | Total |
|----------|---------|---------|-------------|-------|
| S1_BBH_No SL | 9 | 0 | 1 | 10 |
| S1_BBM_No SL | 9 | 0 | 1 | 10 |
| S2_BBH_SL ATR Trail | 12 | 8 | 0 | 20 |
| S1_BBH_SL ATR Entry | 7 | 4 | 0 | 11 |
| S2_BBH_SL Low Entry | 13 | 8 | 0 | 21 |
| S2_BBH_No SL | 13 | 0 | 0 | 13 |
| S1_BBM_SL ATR Entry | 7 | 4 | 0 | 11 |
| S2_BBH_SL ATR Entry | 12 | 8 | 0 | 20 |
| S1_BBM_SL ATR Trail | 5 | 7 | 0 | 12 |
| S1_BBH_SL Low Entry | 5 | 8 | 0 | 13 |
| S1_BBH_SL ATR Trail | 3 | 9 | 0 | 12 |
| S1_BBM_SL Low Entry | 5 | 8 | 0 | 13 |