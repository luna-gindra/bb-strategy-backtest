# 📊 BB Strategy Backtest — TINS.JK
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
| 1 | S2_BBH_No SL | 18 | 83.33 | 1.3 | 1.3 | 22.66 | 17.69 | 1.97 | Rp 122,658,764 |
| 2 | S1_BBH_SL Low Entry | 19 | 36.84 | 0.78 | 0.78 | 11.72 | 15.87 | 1.39 | Rp 111,716,469 |
| 3 | S1_BBM_SL Low Entry | 19 | 42.11 | 0.48 | 0.48 | 6.35 | 11.77 | 1.25 | Rp 106,346,152 |
| 4 | S1_BBH_No SL | 16 | 50.0 | 0.65 | 0.65 | 5.16 | 29.19 | 1.24 | Rp 105,162,505 |
| 5 | S2_BBH_SL Low Entry | 36 | 41.67 | 0.03 | 0.03 | -1.63 | 22.41 | 1.02 | Rp 98,370,343 |
| 6 | S1_BBM_No SL | 18 | 50.0 | -0.13 | -0.13 | -4.74 | 19.54 | 0.93 | Rp 95,256,590 |
| 7 | S1_BBM_SL ATR Entry | 19 | 31.58 | -0.7 | -0.7 | -15.34 | 27.87 | 0.75 | Rp 84,664,075 |
| 8 | S2_BBH_SL ATR Entry | 38 | 39.47 | -0.36 | -0.36 | -15.55 | 25.87 | 0.82 | Rp 84,447,642 |
| 9 | S1_BBH_SL ATR Trail | 19 | 26.32 | -1.11 | -1.11 | -20.27 | 25.05 | 0.5 | Rp 79,731,140 |
| 10 | S1_BBM_SL ATR Trail | 19 | 26.32 | -1.13 | -1.13 | -21.34 | 32.88 | 0.56 | Rp 78,658,956 |
| 11 | S2_BBH_SL ATR Trail | 43 | 34.88 | -0.51 | -0.51 | -21.89 | 31.44 | 0.71 | Rp 78,109,696 |
| 12 | S1_BBH_SL ATR Entry | 19 | 26.32 | -1.1 | -1.1 | -21.91 | 26.22 | 0.65 | Rp 78,086,386 |

### 🥇 Best: `S2_BBH_No SL`
- Return **22.66%** | Win 83.33% | PF 1.97 | MaxDD 17.69%
- 18 trades | Exp 1.3% per trade
- Final capital: **Rp 122,658,764**

### Exit Reason Breakdown

| Strategy | BB Exit | SL Exit | End-of-Data | Total |
|----------|---------|---------|-------------|-------|
| S2_BBH_No SL | 18 | 0 | 0 | 18 |
| S1_BBH_SL Low Entry | 8 | 11 | 0 | 19 |
| S1_BBM_SL Low Entry | 10 | 9 | 0 | 19 |
| S1_BBH_No SL | 15 | 0 | 1 | 16 |
| S2_BBH_SL Low Entry | 16 | 20 | 0 | 36 |
| S1_BBM_No SL | 18 | 0 | 0 | 18 |
| S1_BBM_SL ATR Entry | 8 | 11 | 0 | 19 |
| S2_BBH_SL ATR Entry | 16 | 22 | 0 | 38 |
| S1_BBH_SL ATR Trail | 4 | 15 | 0 | 19 |
| S1_BBM_SL ATR Trail | 6 | 13 | 0 | 19 |
| S2_BBH_SL ATR Trail | 15 | 28 | 0 | 43 |
| S1_BBH_SL ATR Entry | 6 | 13 | 0 | 19 |