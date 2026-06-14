# 📊 BB Strategy Backtest — BUMI.JK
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
| 1 | S2_BBH_SL ATR Entry | 30 | 60.0 | 1.87 | 1.87 | 66.95 | 16.89 | 2.1 | Rp 166,951,832 |
| 2 | S1_BBM_No SL | 16 | 75.0 | 3.12 | 3.12 | 54.96 | 15.14 | 2.57 | Rp 154,958,121 |
| 3 | S1_BBH_SL ATR Entry | 17 | 47.06 | 2.24 | 2.24 | 33.62 | 25.05 | 1.75 | Rp 133,623,118 |
| 4 | S1_BBH_No SL | 15 | 60.0 | 2.6 | 2.6 | 32.57 | 34.25 | 1.72 | Rp 132,574,049 |
| 5 | S2_BBH_No SL | 19 | 78.95 | 1.65 | 1.65 | 27.29 | 27.23 | 1.76 | Rp 127,290,592 |
| 6 | S2_BBH_SL ATR Trail | 36 | 50.0 | 0.7 | 0.7 | 22.43 | 16.89 | 1.35 | Rp 122,426,368 |
| 7 | S2_BBH_SL Low Entry | 34 | 44.12 | 0.6 | 0.6 | 18.45 | 11.68 | 1.34 | Rp 118,454,102 |
| 8 | S1_BBH_SL ATR Trail | 17 | 52.94 | 1.13 | 1.13 | 14.86 | 20.09 | 1.46 | Rp 114,860,632 |
| 9 | S1_BBM_SL Low Entry | 17 | 47.06 | 0.91 | 0.91 | 11.58 | 13.51 | 1.34 | Rp 111,583,214 |
| 10 | S1_BBM_SL ATR Entry | 17 | 47.06 | 0.93 | 0.93 | 10.94 | 20.09 | 1.31 | Rp 110,935,174 |
| 11 | S1_BBM_SL ATR Trail | 17 | 47.06 | 0.17 | 0.17 | -1.65 | 20.09 | 1.06 | Rp 98,347,785 |
| 12 | S1_BBH_SL Low Entry | 17 | 41.18 | 0.07 | 0.07 | -4.37 | 28.49 | 1.02 | Rp 95,634,487 |

### 🥇 Best: `S2_BBH_SL ATR Entry`
- Return **66.95%** | Win 60.0% | PF 2.1 | MaxDD 16.89%
- 30 trades | Exp 1.87% per trade
- Final capital: **Rp 166,951,832**

### Exit Reason Breakdown

| Strategy | BB Exit | SL Exit | End-of-Data | Total |
|----------|---------|---------|-------------|-------|
| S2_BBH_SL ATR Entry | 18 | 12 | 0 | 30 |
| S1_BBM_No SL | 15 | 0 | 1 | 16 |
| S1_BBH_SL ATR Entry | 8 | 9 | 0 | 17 |
| S1_BBH_No SL | 14 | 0 | 1 | 15 |
| S2_BBH_No SL | 19 | 0 | 0 | 19 |
| S2_BBH_SL ATR Trail | 17 | 19 | 0 | 36 |
| S2_BBH_SL Low Entry | 15 | 19 | 0 | 34 |
| S1_BBH_SL ATR Trail | 5 | 12 | 0 | 17 |
| S1_BBM_SL Low Entry | 9 | 8 | 0 | 17 |
| S1_BBM_SL ATR Entry | 9 | 8 | 0 | 17 |
| S1_BBM_SL ATR Trail | 7 | 10 | 0 | 17 |
| S1_BBH_SL Low Entry | 8 | 9 | 0 | 17 |