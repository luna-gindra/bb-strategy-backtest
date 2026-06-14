# 📊 BB Strategy Backtest — BRIS.JK
**Generated:** 2026-06-14 04:58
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
| 1 | S2_BBH_No SL | 25 | 84.0 | 2.23 | 2.23 | 69.97 | 9.14 | 3.97 | Rp 169,967,655 |
| 2 | S1_BBH_SL ATR Entry | 25 | 48.0 | 2.24 | 2.24 | 64.8 | 9.36 | 2.41 | Rp 164,804,763 |
| 3 | S2_BBH_SL Low Entry | 36 | 63.89 | 1.39 | 1.39 | 60.02 | 8.9 | 2.46 | Rp 160,024,669 |
| 4 | S1_BBH_SL ATR Trail | 25 | 56.0 | 1.51 | 1.51 | 41.26 | 6.9 | 2.32 | Rp 141,263,180 |
| 5 | S2_BBH_SL ATR Entry | 37 | 56.76 | 0.91 | 0.91 | 36.0 | 11.66 | 1.72 | Rp 135,999,998 |
| 6 | S1_BBM_SL ATR Entry | 25 | 44.0 | 1.35 | 1.35 | 35.9 | 9.36 | 1.99 | Rp 135,897,556 |
| 7 | S1_BBH_SL Low Entry | 24 | 41.67 | 1.52 | 1.52 | 34.93 | 11.46 | 1.7 | Rp 134,931,237 |
| 8 | S1_BBM_SL ATR Trail | 25 | 52.0 | 1.21 | 1.21 | 31.72 | 6.9 | 2.02 | Rp 131,717,356 |
| 9 | S2_BBH_SL ATR Trail | 38 | 55.26 | 0.75 | 0.75 | 29.65 | 10.86 | 1.62 | Rp 129,648,301 |
| 10 | S1_BBM_No SL | 20 | 60.0 | 1.35 | 1.35 | 27.9 | 10.86 | 2.15 | Rp 127,904,723 |
| 11 | S1_BBM_SL Low Entry | 24 | 45.83 | 1.0 | 1.0 | 22.73 | 11.23 | 1.58 | Rp 122,730,549 |
| 12 | S1_BBH_No SL | 18 | 66.67 | 0.75 | 0.75 | 9.23 | 19.82 | 1.33 | Rp 109,227,583 |

### 🥇 Best: `S2_BBH_No SL`
- Return **69.97%** | Win 84.0% | PF 3.97 | MaxDD 9.14%
- 25 trades | Exp 2.23% per trade
- Final capital: **Rp 169,967,655**

### Exit Reason Breakdown

| Strategy | BB Exit | SL Exit | End-of-Data | Total |
|----------|---------|---------|-------------|-------|
| S2_BBH_No SL | 24 | 0 | 1 | 25 |
| S1_BBH_SL ATR Entry | 12 | 13 | 0 | 25 |
| S2_BBH_SL Low Entry | 24 | 11 | 1 | 36 |
| S1_BBH_SL ATR Trail | 7 | 18 | 0 | 25 |
| S2_BBH_SL ATR Entry | 22 | 14 | 1 | 37 |
| S1_BBM_SL ATR Entry | 14 | 11 | 0 | 25 |
| S1_BBH_SL Low Entry | 10 | 14 | 0 | 24 |
| S1_BBM_SL ATR Trail | 11 | 14 | 0 | 25 |
| S2_BBH_SL ATR Trail | 21 | 16 | 1 | 38 |
| S1_BBM_No SL | 20 | 0 | 0 | 20 |
| S1_BBM_SL Low Entry | 13 | 11 | 0 | 24 |
| S1_BBH_No SL | 18 | 0 | 0 | 18 |