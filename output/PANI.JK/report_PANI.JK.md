# 📊 BB Strategy Backtest — PANI.JK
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
| 1 | S1_BBH_No SL | 13 | 84.62 | 5.56 | 5.56 | 94.65 | 11.11 | 6.32 | Rp 194,652,751 |
| 2 | S1_BBM_No SL | 13 | 69.23 | 5.4 | 5.4 | 92.94 | 1.89 | 16.27 | Rp 192,944,496 |
| 3 | S2_BBH_SL ATR Trail | 24 | 66.67 | 1.53 | 1.53 | 37.41 | 15.15 | 1.74 | Rp 137,411,553 |
| 4 | S2_BBH_SL Low Entry | 25 | 60.0 | 1.32 | 1.32 | 32.96 | 20.43 | 1.71 | Rp 132,958,466 |
| 5 | S2_BBH_SL ATR Entry | 24 | 66.67 | 1.26 | 1.26 | 28.12 | 19.24 | 1.54 | Rp 128,120,991 |
| 6 | S2_BBH_No SL | 17 | 88.24 | 2.09 | 2.09 | 25.15 | 39.35 | 1.69 | Rp 125,148,712 |
| 7 | S1_BBM_SL ATR Entry | 16 | 50.0 | 1.63 | 1.63 | 21.75 | 28.23 | 1.59 | Rp 121,748,467 |
| 8 | S1_BBM_SL Low Entry | 16 | 50.0 | 1.18 | 1.18 | 10.82 | 34.67 | 1.37 | Rp 110,824,902 |
| 9 | S1_BBH_SL ATR Entry | 16 | 50.0 | 1.04 | 1.04 | 9.32 | 29.76 | 1.28 | Rp 109,320,636 |
| 10 | S1_BBH_SL Low Entry | 16 | 43.75 | 0.29 | 0.29 | -5.29 | 41.8 | 1.07 | Rp 94,708,169 |
| 11 | S1_BBH_SL ATR Trail | 16 | 43.75 | -1.17 | -1.17 | -19.21 | 28.42 | 0.58 | Rp 80,794,843 |
| 12 | S1_BBM_SL ATR Trail | 16 | 43.75 | -1.32 | -1.32 | -20.44 | 27.16 | 0.45 | Rp 79,559,446 |

### 🥇 Best: `S1_BBH_No SL`
- Return **94.65%** | Win 84.62% | PF 6.32 | MaxDD 11.11%
- 13 trades | Exp 5.56% per trade
- Final capital: **Rp 194,652,751**

### Exit Reason Breakdown

| Strategy | BB Exit | SL Exit | End-of-Data | Total |
|----------|---------|---------|-------------|-------|
| S1_BBH_No SL | 12 | 0 | 1 | 13 |
| S1_BBM_No SL | 12 | 0 | 1 | 13 |
| S2_BBH_SL ATR Trail | 16 | 8 | 0 | 24 |
| S2_BBH_SL Low Entry | 15 | 10 | 0 | 25 |
| S2_BBH_SL ATR Entry | 16 | 8 | 0 | 24 |
| S2_BBH_No SL | 17 | 0 | 0 | 17 |
| S1_BBM_SL ATR Entry | 9 | 6 | 1 | 16 |
| S1_BBM_SL Low Entry | 9 | 6 | 1 | 16 |
| S1_BBH_SL ATR Entry | 7 | 8 | 1 | 16 |
| S1_BBH_SL Low Entry | 7 | 8 | 1 | 16 |
| S1_BBH_SL ATR Trail | 4 | 12 | 0 | 16 |
| S1_BBM_SL ATR Trail | 6 | 10 | 0 | 16 |