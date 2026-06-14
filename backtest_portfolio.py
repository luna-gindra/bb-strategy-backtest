#!/usr/bin/env python3
"""
Portfolio Backtest System — BB + Kandang Babi + Alert XYZ
=========================================================
Multi-stock portfolio simulation with money management comparison.

Strategies:
  - BB Strategy 1 (stateless): Open < BBL & green → buy
  - BB Strategy 2 (stateful): armed + cross-up BBM
  - KB Non-Filtered: green+vol, red+no vol → buy at close
  - KB Filtered: green+vol, red+small vol → buy at close
  - KB Wick Taken: green+vol, red+no vol → alert wick low, entry body break
  - KB Body Only: green+vol, red+no vol → entry body break only
  - Alert XYZ: RSI<30 + Close<BBL + Vol spike → buy

Capital: Rp 100jt & Rp 10m
Money Mgmt: Conservative / Moderate / Aggressive × 2% / 0.5% loss limit
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from datetime import datetime
import json, os, sys, warnings, traceback
warnings.filterwarnings('ignore')

# ════════════════════════════════════════════════════════════════
# CONFIGURATION
# ════════════════════════════════════════════════════════════════

CAPITALS = [100_000_000, 10_000_000]
TICKERS = ['BUMI.JK', 'DEWA.JK', 'BRMS.JK', 'TINS.JK', 'PANI.JK', 'BRIS.JK']

BB_PERIOD = 20
BB_STD_ENTRY = 2
BB_STD_EXIT_S1 = 1
ATR_PERIOD = 14
VOL_MA_PERIOD = 20
RSI_PERIOD = 14
RISK_FREE_RATE = 0.05  # BI rate

# Money management risk profiles
# max_pos_pct: max position size as fraction of portfolio
# max_loss_pct: max loss per trade as fraction of portfolio
RISK_PROFILES = {
    '100jt-Conservative': {'capital': 100e6, 'max_pos_pct': 0.06, 'max_loss_pct': 0.02},
    '100jt-Moderate':     {'capital': 100e6, 'max_pos_pct': 0.10, 'max_loss_pct': 0.02},
    '100jt-Aggressive':   {'capital': 100e6, 'max_pos_pct': 0.20, 'max_loss_pct': 0.02},
    '10m-Conservative':   {'capital': 10e6,  'max_pos_pct': 0.06, 'max_loss_pct': 0.005},
    '10m-Moderate':       {'capital': 10e6,  'max_pos_pct': 0.10, 'max_loss_pct': 0.005},
    '10m-Aggressive':     {'capital': 10e6,  'max_pos_pct': 0.20, 'max_loss_pct': 0.005},
}

SL_VARIANTS = ['none', 'atr_entry', 'low_entry']  # simplified for portfolio

# ════════════════════════════════════════════════════════════════
# DATA LOADING
# ════════════════════════════════════════════════════════════════

def load_yfinance(ticker, period='5y', interval='1d'):
    import yfinance as yf
    raw = yf.download(ticker, period=period, interval=interval,
                      auto_adjust=True, progress=False)
    if raw.empty:
        raise ValueError(f"No data for {ticker}")
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = [c[0] for c in raw.columns]
    raw.columns = [c.lower() for c in raw.columns]
    raw.index.name = 'date'
    raw.reset_index(inplace=True)
    raw.columns = [c.lower() for c in raw.columns]
    return raw

def load_all(tickers):
    data = {}
    for t in tickers:
        try:
            df = load_yfinance(t)
            data[t] = df
            print(f"  ✓ {t}: {len(df)} candles")
        except Exception as e:
            print(f"  ✗ {t}: {e}")
    return data

# ════════════════════════════════════════════════════════════════
# INDICATORS
# ════════════════════════════════════════════════════════════════

def prepare_indicators(df):
    """Add BB, ATR, VolMA, RSI, is_green."""
    df = df.copy()
    # BB(20,2) for entry
    mid2 = df['close'].rolling(BB_PERIOD).mean()
    std2 = df['close'].rolling(BB_PERIOD).std(ddof=0)
    df['bb_mid'] = mid2
    df['bb_upper'] = mid2 + BB_STD_ENTRY * std2
    df['bb_lower'] = mid2 - BB_STD_ENTRY * std2
    # BB(20,1) for exit S1
    df['exit_bb_mid'] = mid2 + BB_STD_EXIT_S1 * std2 - BB_STD_EXIT_S1 * std2  # = mid
    df['exit_bb_upper'] = mid2 + BB_STD_EXIT_S1 * std2
    # Actually exit_bb_mid IS bb_mid (std_mult=1 means upper=mid+1*std, mid=mid)
    df['exit_bb_mid'] = df['bb_mid']  # BBM is the same regardless of std_mult

    # ATR
    h, l = df['high'], df['low']
    prev_c = df['close'].shift(1)
    tr = pd.concat([h - l, (h - prev_c).abs(), (l - prev_c).abs()], axis=1).max(axis=1)
    df['atr'] = tr.rolling(ATR_PERIOD).mean()

    # Volume MA
    df['vol_ma'] = df['volume'].rolling(VOL_MA_PERIOD).mean()
    df['vol_ratio'] = df['volume'] / df['vol_ma']

    # RSI
    delta = df['close'].diff()
    gain = delta.where(delta > 0, 0).rolling(RSI_PERIOD).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(RSI_PERIOD).mean()
    rs = gain / loss.replace(0, 1e-10)
    df['rsi'] = 100 - (100 / (1 + rs))

    df['is_green'] = df['close'] > df['open']
    df['is_red'] = df['close'] < df['open']
    df.dropna(inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df

# ════════════════════════════════════════════════════════════════
# SIGNAL GENERATORS
# Returns DataFrame with: [date, entry_price, sl_price, tp_price]
# entry_price=0 means no signal
# ════════════════════════════════════════════════════════════════

def _calc_tp_sl(entry, sl, rr=2.0):
    """Calculate TP from entry, SL and risk:reward ratio."""
    risk = entry - sl
    if risk <= 0:
        return entry + entry * 0.05  # fallback 5% TP
    return entry + rr * risk


def signals_bb_s1(df, exit_type='bbm'):
    """Strategy 1: Open < BBL & green → buy at close. Exit at BBM/BBH(20,1)."""
    sigs = []
    for i in range(len(df)):
        r = df.iloc[i]
        if r['open'] < r['bb_lower'] and r['is_green']:
            entry = r['close']
            sl = entry - r['atr']  # ATR-based SL
            tp = _calc_tp_sl(entry, sl)
            # Exit via BB
            if exit_type == 'bbm':
                tp = r['exit_bb_mid']  # override TP with BB exit
            else:
                tp = r['exit_bb_upper']
            sigs.append({'date': r['date'], 'entry_price': entry,
                         'sl_price': sl, 'tp_price': tp})
    return pd.DataFrame(sigs) if sigs else pd.DataFrame(columns=['date','entry_price','sl_price','tp_price'])


def signals_bb_s2(df):
    """Strategy 2: stateful, armed + cross-up BBM."""
    armed = 1
    in_pos = False
    sigs = []
    for i in range(len(df)):
        r = df.iloc[i]
        o, c = r['open'], r['close']

        if not in_pos:
            # Arm
            if r['low'] < r['bb_lower']:
                armed = 1
            # Entry
            if armed == 1 and o < r['bb_mid'] and c > r['bb_mid']:
                entry = c
                sl = entry - r['atr']
                tp = r['bb_upper']  # exit at BBH
                sigs.append({'date': r['date'], 'entry_price': entry,
                             'sl_price': sl, 'tp_price': tp})
                in_pos = True
        else:
            # Check if we would exit (for state tracking only)
            if r['high'] > r['bb_upper']:
                in_pos = False
                armed = 0
            elif r['low'] <= (entry - r['atr']):
                in_pos = False
                # armed stays 1
    return pd.DataFrame(sigs) if sigs else pd.DataFrame(columns=['date','entry_price','sl_price','tp_price'])


def signals_kb_nonfiltered(df):
    """KB Non-Filtered: green+high_vol, red+normal_vol → buy at red close."""
    sigs = []
    vol_threshold = 1.0  # vol_ratio > 1.0 = high volume
    for i in range(1, len(df)):
        c1 = df.iloc[i-1]  # green candle
        c2 = df.iloc[i]     # red candle
        if (c1['is_green'] and c1['vol_ratio'] > vol_threshold
                and c2['is_red']):
            entry = c2['close']
            sl = min(c1['low'], c2['low'])
            tp = _calc_tp_sl(entry, sl, rr=2.0)
            sigs.append({'date': c2['date'], 'entry_price': entry,
                         'sl_price': sl, 'tp_price': tp})
    return pd.DataFrame(sigs) if sigs else pd.DataFrame(columns=['date','entry_price','sl_price','tp_price'])


def signals_kb_filtered(df):
    """KB Filtered: green+high_vol, red+LOW_vol → buy at red close."""
    sigs = []
    for i in range(1, len(df)):
        c1 = df.iloc[i-1]
        c2 = df.iloc[i]
        if (c1['is_green'] and c1['vol_ratio'] > 1.0
                and c2['is_red'] and c2['vol_ratio'] < 0.8):
            entry = c2['close']
            sl = min(c1['low'], c2['low'])
            tp = _calc_tp_sl(entry, sl, rr=2.0)
            sigs.append({'date': c2['date'], 'entry_price': entry,
                         'sl_price': sl, 'tp_price': tp})
    return pd.DataFrame(sigs) if sigs else pd.DataFrame(columns=['date','entry_price','sl_price','tp_price'])


def signals_kb_wicktaken(df):
    """KB Wick Taken: green+vol, red+no vol → alert wick<red_low, entry body break."""
    sigs = []
    for i in range(1, len(df)):
        c1 = df.iloc[i-1]
        c2 = df.iloc[i]
        if not (c1['is_green'] and c1['vol_ratio'] > 1.0
                and c2['is_red'] and c2['vol_ratio'] < 1.0):
            continue
        # After pattern, look for: wick below red low, then entry on body break
        red_low = c2['low']
        red_open = c2['open']  # body top of red candle
        for j in range(i+1, min(i+5, len(df))):  # look up to 5 candles ahead
            future = df.iloc[j]
            # Alert: wick goes below red low
            if future['low'] < red_low:
                # Entry: close above red body top
                if future['close'] > red_open:
                    entry = future['close']
                    sl = red_low - future['atr'] * 0.5
                    tp = _calc_tp_sl(entry, sl, rr=2.0)
                    sigs.append({'date': future['date'], 'entry_price': entry,
                                 'sl_price': sl, 'tp_price': tp})
                    break
    return pd.DataFrame(sigs) if sigs else pd.DataFrame(columns=['date','entry_price','sl_price','tp_price'])


def signals_kb_bodyonly(df):
    """KB Body Only: green+vol, red+no vol → entry body break (no wick alert)."""
    sigs = []
    for i in range(1, len(df)):
        c1 = df.iloc[i-1]
        c2 = df.iloc[i]
        if not (c1['is_green'] and c1['vol_ratio'] > 1.0
                and c2['is_red'] and c2['vol_ratio'] < 1.0):
            continue
        red_open = c2['open']
        for j in range(i+1, min(i+5, len(df))):
            future = df.iloc[j]
            if future['close'] > red_open:
                entry = future['close']
                sl = min(c1['low'], c2['low']) - future['atr'] * 0.5
                tp = _calc_tp_sl(entry, sl, rr=2.0)
                sigs.append({'date': future['date'], 'entry_price': entry,
                             'sl_price': sl, 'tp_price': tp})
                break
    return pd.DataFrame(sigs) if sigs else pd.DataFrame(columns=['date','entry_price','sl_price','tp_price'])


def signals_alert_xyz(df):
    """Alert XYZ: RSI<30 + Close<BBL + Vol>1.5x MA → buy at close."""
    sigs = []
    for i in range(len(df)):
        r = df.iloc[i]
        if r['rsi'] < 30 and r['close'] < r['bb_lower'] and r['vol_ratio'] > 1.5:
            entry = r['close']
            sl = entry - r['atr']
            tp = _calc_tp_sl(entry, sl, rr=2.0)
            sigs.append({'date': r['date'], 'entry_price': entry,
                         'sl_price': sl, 'tp_price': tp})
    return pd.DataFrame(sigs) if sigs else pd.DataFrame(columns=['date','entry_price','sl_price','tp_price'])


# All strategy signal generators
STRATEGIES = {
    'BB-S1-BBM':   lambda df: signals_bb_s1(df, 'bbm'),
    'BB-S1-BBH':   lambda df: signals_bb_s1(df, 'bbh'),
    'BB-S2-BBH':   signals_bb_s2,
    'KB-NonFilt':   signals_kb_nonfiltered,
    'KB-Filtered':  signals_kb_filtered,
    'KB-WickTaken': signals_kb_wicktaken,
    'KB-BodyOnly':  signals_kb_bodyonly,
    'Alert-XYZ':    signals_alert_xyz,
}

# ════════════════════════════════════════════════════════════════
# PORTFOLIO BACKTEST ENGINE
# ════════════════════════════════════════════════════════════════

def run_portfolio(all_signals, all_data, risk_profile):
    """
    Multi-stock portfolio backtest with money management.

    all_signals: {ticker: DataFrame with [date, entry_price, sl_price, tp_price]}
    all_data:    {ticker: DataFrame with OHLCV + indicators}
    risk_profile: dict with max_pos_pct, max_loss_pct
    """
    capital = risk_profile['capital']
    cash = capital
    positions = {}  # ticker -> {entry_date, entry_price, sl_price, tp_price, size, entry_idx}
    trades = []
    equity_curve = []

    # Get sorted unique dates from all data
    all_dates = sorted(set(
        d for df in all_data.values() for d in df['date'].tolist()
    ))

    # Index data by date for fast lookup
    data_idx = {}
    for t, df in all_data.items():
        data_idx[t] = {row['date']: i for i, (_, row) in enumerate(df.iterrows())}

    # Index signals by date
    sig_idx = {}
    for t, sigs in all_signals.items():
        if sigs.empty:
            sig_idx[t] = {}
        else:
            sig_idx[t] = {row['date']: row for _, row in sigs.iterrows()}

    for date in all_dates:
        # ── 1. CHECK EXITS ──
        for ticker in list(positions.keys()):
            if ticker not in data_idx or date not in data_idx[ticker]:
                continue
            di = data_idx[ticker][date]
            row = all_data[ticker].iloc[di]
            pos = positions[ticker]

            exit_price = None
            exit_reason = None

            # Check TP
            if row['high'] >= pos['tp_price']:
                exit_price = pos['tp_price']
                exit_reason = 'tp'
            # Check SL
            elif row['low'] <= pos['sl_price']:
                exit_price = pos['sl_price']
                exit_reason = 'sl'
            # Check if SL was broken at open (gap down)
            elif row['open'] <= pos['sl_price']:
                exit_price = row['open']
                exit_reason = 'sl_gap'

            if exit_price is not None:
                pnl_pct = (exit_price - pos['entry_price']) / pos['entry_price']
                pnl_amount = pos['size'] * pnl_pct
                cash += pos['size'] + pnl_amount
                trades.append({
                    'ticker': ticker,
                    'entry_date': pos['entry_date'],
                    'exit_date': date,
                    'entry_price': pos['entry_price'],
                    'exit_price': exit_price,
                    'pnl_pct': pnl_pct,
                    'pnl_amount': pnl_amount,
                    'size': pos['size'],
                    'exit_reason': exit_reason,
                })
                del positions[ticker]

        # ── 2. CHECK ENTRIES ──
        for ticker in all_signals.keys():
            if ticker in positions:
                continue
            if ticker not in sig_idx or date not in sig_idx[ticker]:
                continue

            sig = sig_idx[ticker][date]
            entry_price = sig['entry_price']
            sl_price = sig['sl_price']

            if entry_price <= 0:
                continue

            # Position sizing
            max_pos_value = cash * risk_profile['max_pos_pct']
            max_loss_value = cash * risk_profile['max_loss_pct']

            if sl_price > 0 and sl_price < entry_price:
                sl_dist_pct = (entry_price - sl_price) / entry_price
                if sl_dist_pct > 0:
                    size = min(max_pos_value, max_loss_value / sl_dist_pct)
                else:
                    size = max_pos_value
            else:
                size = max_pos_value

            # Cannot exceed available cash
            size = min(size, cash)
            # Minimum trade size (Rp 100k)
            if size < 100_000:
                continue

            # Round down to integer shares (assume Rp-based, 1 lot = 100 shares)
            # For simplicity, we'll use fractional positions (value-based)
            positions[ticker] = {
                'entry_date': date,
                'entry_price': entry_price,
                'sl_price': sl_price,
                'tp_price': sig['tp_price'],
                'size': size,
            }
            cash -= size

        # ── 3. CALCULATE EQUITY ──
        total_equity = cash
        for ticker, pos in positions.items():
            if ticker in data_idx and date in data_idx[ticker]:
                di = data_idx[ticker][date]
                current_price = all_data[ticker].iloc[di]['close']
                pnl_pct = (current_price - pos['entry_price']) / pos['entry_price']
                total_equity += pos['size'] * (1 + pnl_pct)
            else:
                total_equity += pos['size']

        equity_curve.append({'date': date, 'equity': total_equity})

    # Force close remaining positions at last available price
    for ticker in list(positions.keys()):
        pos = positions[ticker]
        if ticker in data_idx:
            last_date = max(data_idx[ticker].keys())
            last_price = all_data[ticker].iloc[data_idx[ticker][last_date]]['close']
        else:
            last_price = pos['entry_price']

        pnl_pct = (last_price - pos['entry_price']) / pos['entry_price']
        pnl_amount = pos['size'] * pnl_pct
        cash += pos['size'] + pnl_amount
        trades.append({
            'ticker': ticker,
            'entry_date': pos['entry_date'],
            'exit_date': all_dates[-1],
            'entry_price': pos['entry_price'],
            'exit_price': last_price,
            'pnl_pct': pnl_pct,
            'pnl_amount': pnl_amount,
            'size': pos['size'],
            'exit_reason': 'end',
        })

    return trades, equity_curve

# ════════════════════════════════════════════════════════════════
# METRICS
# ════════════════════════════════════════════════════════════════

def _max_consecutive(pnls, win=True):
    cnt = mx = 0
    for p in pnls:
        if (win and p > 0) or (not win and p <= 0):
            cnt += 1; mx = max(mx, cnt)
        else:
            cnt = 0
    return mx


def calc_metrics(trades, equity_curve, initial_capital):
    """Calculate all requested backtesting metrics."""
    n = len(trades)
    final_equity = equity_curve[-1]['equity'] if equity_curve else initial_capital

    # Basic
    total_return_pct = (final_equity - initial_capital) / initial_capital * 100

    # CAGR
    if len(equity_curve) >= 2:
        days = (equity_curve[-1]['date'] - equity_curve[0]['date']).days
        years = max(days / 365.25, 0.01)
    else:
        years = 1.0
    if final_equity > 0 and initial_capital > 0:
        cagr = (final_equity / initial_capital) ** (1 / years) - 1
    else:
        cagr = 0

    # Win/Loss
    if n == 0:
        return {
            'total_trades': 0, 'tickers_traded': 0, 'ticker_best': '-', 'ticker_worst': '-',
            'total_return_pct': 0, 'cagr_pct': 0, 'win_rate': 0,
            'profit_factor': 0, 'rr_ratio': 0,
            'avg_win': 0, 'avg_loss': 0,
            'max_drawdown_pct': 0, 'sharpe': 0, 'sortino': 0,
            'max_consec_wins': 0, 'max_consec_losses': 0,
            'turnover': 0, 'expectancy': 0, 'calmar': 0,
        }

    pnls = [t['pnl_pct'] for t in trades]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p <= 0]

    win_rate = len(wins) / n * 100
    avg_win = np.mean(wins) * 100 if wins else 0
    avg_loss = np.mean(losses) * 100 if losses else 0

    # Profit Factor & RR
    gp = sum(wins) if wins else 0
    gl = abs(sum(losses)) if losses else 1e-9
    profit_factor = gp / gl
    avg_win_abs = np.mean([abs(w) for w in wins]) if wins else 1e-9
    avg_loss_abs = np.mean([abs(l) for l in losses]) if losses else 1e-9
    rr_ratio = avg_win_abs / avg_loss_abs

    # Max Drawdown
    peak = initial_capital
    max_dd = 0
    for e in equity_curve:
        peak = max(peak, e['equity'])
        dd = (peak - e['equity']) / peak * 100
        max_dd = max(max_dd, dd)

    # Sharpe Ratio
    vals = [e['equity'] for e in equity_curve]
    if len(vals) >= 2:
        rets = np.diff(vals) / np.array(vals[:-1])
        daily_rf = RISK_FREE_RATE / 252
        excess = rets - daily_rf
        if np.std(rets) > 0:
            sharpe = np.mean(excess) / np.std(rets) * np.sqrt(252)
        else:
            sharpe = 0

        # Sortino
        downside = rets[rets < daily_rf]
        if len(downside) > 0 and np.std(downside) > 0:
            sortino = np.mean(excess) / np.std(downside) * np.sqrt(252)
        else:
            sortino = 0
    else:
        sharpe = 0
        sortino = 0

    # Calmar
    calmar = (cagr * 100) / max_dd if max_dd > 0 else 0

    # Turnover
    turnover = n / years if years > 0 else 0

    # Expectancy
    expectancy = (win_rate/100 * avg_win) + ((1 - win_rate/100) * avg_loss)

    # Per-ticker analysis
    tickers_traded = set(t['ticker'] for t in trades)
    ticker_returns = {}
    for t in tickers_traded:
        ticker_pnls = [tr['pnl_pct'] for tr in trades if tr['ticker'] == t]
        ticker_returns[t] = sum(ticker_pnls) * 100

    if ticker_returns:
        best_ticker = max(ticker_returns, key=ticker_returns.get)
        worst_ticker = min(ticker_returns, key=ticker_returns.get)
    else:
        best_ticker = '-'
        worst_ticker = '-'

    return {
        'total_trades': n,
        'tickers_traded': len(tickers_traded),
        'ticker_best': best_ticker,
        'ticker_best_ret': round(ticker_returns.get(best_ticker, 0), 2),
        'ticker_worst': worst_ticker,
        'ticker_worst_ret': round(ticker_returns.get(worst_ticker, 0), 2),
        'total_return_pct': round(total_return_pct, 2),
        'cagr_pct': round(cagr * 100, 2),
        'win_rate': round(win_rate, 2),
        'profit_factor': round(profit_factor, 2),
        'rr_ratio': round(rr_ratio, 2),
        'avg_win': round(avg_win, 2),
        'avg_loss': round(avg_loss, 2),
        'max_drawdown_pct': round(max_dd, 2),
        'sharpe': round(sharpe, 3),
        'sortino': round(sortino, 3),
        'calmar': round(calmar, 3),
        'max_consec_wins': _max_consecutive(pnls, True),
        'max_consec_losses': _max_consecutive(pnls, False),
        'turnover': round(turnover, 2),
        'expectancy': round(expectancy * 100, 4),
        'final_equity': round(final_equity, 0),
    }

# ════════════════════════════════════════════════════════════════
# REPORTING
# ════════════════════════════════════════════════════════════════

def generate_reports(all_results, out_dir):
    """Generate comprehensive reports across all combinations."""
    os.makedirs(out_dir, exist_ok=True)

    # ── Full Ranking CSV ──
    rows = []
    for key, m in all_results.items():
        row = {'combo': key, **{k: v for k, v in m.items() if k != 'ticker_best_ret' and k != 'ticker_worst_ret'}}
        rows.append(row)
    df_rank = pd.DataFrame(rows)
    df_rank.sort_values('sharpe', ascending=False, inplace=True)
    df_rank.to_csv(os.path.join(out_dir, 'full_ranking.csv'), index=False)

    # ── Markdown Report ──
    lines = [
        "# 📊 Portfolio Backtest — BB + Kandang Babi + Alert XYZ",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"**Tickers:** {', '.join(TICKERS)}",
        f"**Capital tested:** Rp 100jt & Rp 10m",
        f"**Strategies:** {', '.join(STRATEGIES.keys())}",
        f"**Risk Profiles:** Conservative (6%), Moderate (10%), Aggressive (20%)",
        "",
        "## Configuration",
        f"- BB Entry: ({BB_PERIOD},{BB_STD_ENTRY},Close) | BB Exit S1: ({BB_PERIOD},{BB_STD_EXIT_S1},Close)",
        f"- ATR: {ATR_PERIOD} | RSI: {RSI_PERIOD} | VolMA: {VOL_MA_PERIOD}",
        f"- Risk-Free Rate: {RISK_FREE_RATE*100}% (BI Rate)",
        f"- Max loss: 2% (100jt) / 0.5% (10m) per trade",
        "",
    ]

    # ── Per Capital Section ──
    for capital_label in ['100jt', '10m']:
        capital = 100e6 if capital_label == '100jt' else 10e6
        lines.append(f"\n---\n## 💰 Capital: Rp {capital:,.0f} ({capital_label})\n")

        for profile in ['Conservative', 'Moderate', 'Aggressive']:
            key_prefix = f"{capital_label}-{profile}"
            lines.append(f"\n### Risk Profile: {profile} (max pos {int(RISK_PROFILES[key_prefix]['max_pos_pct']*100)}%, "
                         f"max loss {int(RISK_PROFILES[key_prefix]['max_loss_pct']*100)}%)\n")
            lines.append("| # | Strategy | Trades | Tickers | Return% | CAGR% | Win% | PF | AvgW% | AvgL% | MaxDD% | Sharpe | Sortino | Calmar | Turnover |")
            lines.append("|---|----------|--------|---------|---------|-------|------|-----|-------|-------|--------|--------|---------|--------|----------|")

            combo_results = []
            for strat_name in STRATEGIES:
                combo_key = f"{key_prefix}|{strat_name}"
                if combo_key in all_results:
                    m = all_results[combo_key]
                    combo_results.append((strat_name, m))

            combo_results.sort(key=lambda x: x[1]['sharpe'], reverse=True)
            for rank, (strat_name, m) in enumerate(combo_results, 1):
                lines.append(
                    f"| {rank} | {strat_name} | {m['total_trades']} | {m['tickers_traded']} | "
                    f"{m['total_return_pct']} | {m['cagr_pct']} | {m['win_rate']} | "
                    f"{m['profit_factor']} | {m['avg_win']} | {m['avg_loss']} | "
                    f"{m['max_drawdown_pct']} | {m['sharpe']} | {m['sortino']} | "
                    f"{m['calmar']} | {m['turnover']} |"
                )

            # Best in this profile
            if combo_results:
                best_strat, best_m = combo_results[0]
                lines.append(f"\n🏆 **Best:** `{best_strat}` — Sharpe {best_m['sharpe']}, "
                             f"Return {best_m['total_return_pct']}%, CAGR {best_m['cagr_pct']}%, "
                             f"MaxDD {best_m['max_drawdown_pct']}%")

    # ── Best vs Best Comparison ──
    lines.append("\n---\n## 🔬 Head-to-Head: Best per Capital\n")
    lines.append("| Metric | 100jt Winner | 10m Winner |")
    lines.append("|--------|-------------|------------|")

    best_100 = max(
        [(k, v) for k, v in all_results.items() if k.startswith('100jt')],
        key=lambda x: x[1]['sharpe'], default=(None, None)
    )
    best_10m = max(
        [(k, v) for k, v in all_results.items() if k.startswith('10m')],
        key=lambda x: x[1]['sharpe'], default=(None, None)
    )

    if best_100[0] and best_10m[0]:
        for metric in ['total_return_pct', 'cagr_pct', 'sharpe', 'max_drawdown_pct',
                        'win_rate', 'profit_factor', 'turnover']:
            v1 = best_100[1][metric]
            v2 = best_10m[1][metric]
            lines.append(f"| {metric} | {v1} | {v2} |")
        lines.append(f"| Strategy | {best_100[0].split('|')[1]} | {best_10m[0].split('|')[1]} |")
        lines.append(f"| Profile | {best_100[0].split('|')[0]} | {best_10m[0].split('|')[0]} |")

    with open(os.path.join(out_dir, 'report_full.md'), 'w') as f:
        f.write('\n'.join(lines))

    # ── Charts ──
    _plot_heatmap(all_results, out_dir)

    print(f"  📂 Reports → {out_dir}/")
    print(f"  ✓ full_ranking.csv")
    print(f"  ✓ report_full.md")
    print(f"  ✓ heatmap_sharpe.png")


def _plot_heatmap(all_results, out_dir):
    """Create Sharpe ratio heatmap: Strategy × Risk Profile."""
    for capital_label in ['100jt', '10m']:
        capital = 100e6 if capital_label == '100jt' else 10e6
        profiles = ['Conservative', 'Moderate', 'Aggressive']
        strat_names = list(STRATEGIES.keys())

        matrix = np.zeros((len(strat_names), len(profiles)))
        ret_matrix = np.zeros_like(matrix)
        dd_matrix = np.zeros_like(matrix)

        for i, s in enumerate(strat_names):
            for j, p in enumerate(profiles):
                key = f"{capital_label}-{p}|{s}"
                if key in all_results:
                    matrix[i, j] = all_results[key]['sharpe']
                    ret_matrix[i, j] = all_results[key]['total_return_pct']
                    dd_matrix[i, j] = all_results[key]['max_drawdown_pct']

        fig, axes = plt.subplots(1, 3, figsize=(18, 7))
        titles = ['Sharpe Ratio', 'Total Return %', 'Max Drawdown %']
        datas = [matrix, ret_matrix, dd_matrix]
        cmaps = ['RdYlGn', 'RdYlGn', 'RdYlGn_r']

        for ax, title, data, cmap in zip(axes, titles, datas, cmaps):
            im = ax.imshow(data, cmap=cmap, aspect='auto')
            ax.set_xticks(range(len(profiles)))
            ax.set_xticklabels(profiles, fontsize=9)
            ax.set_yticks(range(len(strat_names)))
            ax.set_yticklabels(strat_names, fontsize=9)
            ax.set_title(title, fontweight='bold')
            for i in range(len(strat_names)):
                for j in range(len(profiles)):
                    val = data[i, j]
                    ax.text(j, i, f'{val:.2f}', ha='center', va='center',
                            fontsize=8, fontweight='bold',
                            color='white' if abs(val) > abs(data).max() * 0.6 else 'black')
            plt.colorbar(im, ax=ax, shrink=0.8)

        plt.suptitle(f'{capital_label.upper()} — Strategy × Risk Profile', fontsize=14, fontweight='bold')
        plt.tight_layout()
        plt.savefig(os.path.join(out_dir, f'heatmap_{capital_label}.png'), dpi=150, bbox_inches='tight')
        plt.close()

# ════════════════════════════════════════════════════════════════
# MAIN
# ════════════════════════════════════════════════════════════════

def main():
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output_portfolio')
    os.makedirs(out_dir, exist_ok=True)

    print("╔══════════════════════════════════════════════════════════════╗")
    print("║  🦄 Portfolio Backtest — BB + Kandang Babi + Alert XYZ     ║")
    print("║  Multi-stock × Money Management × Sharpe/Sortino/Calmar   ║")
    print("╚══════════════════════════════════════════════════════════════╝\n")

    # ── Load Data ──
    print("📥 Loading data...")
    raw_data = load_all(TICKERS)
    if not raw_data:
        print("❌ No data loaded"); return

    # ── Prepare Indicators ──
    print("\n🔧 Computing indicators...")
    all_data = {}
    for t, df in raw_data.items():
        all_data[t] = prepare_indicators(df)
        print(f"  ✓ {t}: {len(all_data[t])} candles ready")

    # ── Generate All Signals ──
    print("\n📡 Generating signals...")
    all_signals = {}
    for strat_name, strat_fn in STRATEGIES.items():
        strat_signals = {}
        total_sigs = 0
        for t, df in all_data.items():
            sigs = strat_fn(df)
            strat_signals[t] = sigs
            total_sigs += len(sigs)
        all_signals[strat_name] = strat_signals
        print(f"  {strat_name:15s} → {total_sigs} total signals across {len(raw_data)} tickers")

    # ── Run Portfolio Backtests ──
    print("\n🚀 Running portfolio backtests...")
    all_results = {}
    total_combos = len(RISK_PROFILES) * len(STRATEGIES)
    done = 0

    for profile_name, profile in RISK_PROFILES.items():
        print(f"\n  [{profile_name}]")
        for strat_name in STRATEGIES:
            done += 1
            try:
                trades, equity = run_portfolio(
                    all_signals[strat_name], all_data, profile
                )
                metrics = calc_metrics(trades, equity, profile['capital'])
                combo_key = f"{profile_name}|{strat_name}"
                all_results[combo_key] = metrics

                print(f"    {strat_name:15s}  trades={metrics['total_trades']:3d}  "
                      f"Ret={metrics['total_return_pct']:+7.1f}%  "
                      f"CAGR={metrics['cagr_pct']:+5.1f}%  "
                      f"Sharpe={metrics['sharpe']:6.3f}  "
                      f"DD={metrics['max_drawdown_pct']:5.1f}%  "
                      f"WR={metrics['win_rate']:5.1f}%  "
                      f"PF={metrics['profit_factor']:5.2f}")
            except Exception as e:
                print(f"    {strat_name:15s}  ❌ ERROR: {e}")
                traceback.print_exc()

    # ── Generate Reports ──
    print(f"\n📊 Generating reports...")
    generate_reports(all_results, out_dir)

    # ── Print Best Overall ──
    print(f"\n{'='*60}")
    print("  🏆 OVERALL BEST PER CAPITAL")
    print(f"{'='*60}")
    for capital_label in ['100jt', '10m']:
        best = max(
            [(k, v) for k, v in all_results.items() if k.startswith(capital_label)],
            key=lambda x: x[1]['sharpe'], default=None
        )
        if best:
            k, m = best
            print(f"\n  {capital_label.upper()} (Rp {'100jt' if capital_label=='100jt' else '10m'}):")
            print(f"    Strategy: {k}")
            print(f"    Sharpe: {m['sharpe']} | Sortino: {m['sortino']} | Calmar: {m['calmar']}")
            print(f"    Return: {m['total_return_pct']}% | CAGR: {m['cagr_pct']}%")
            print(f"    MaxDD: {m['max_drawdown_pct']}% | WinRate: {m['win_rate']}%")
            print(f"    PF: {m['profit_factor']} | RR: {m['rr_ratio']}")
            print(f"    Trades: {m['total_trades']} | Turnover: {m['turnover']}/yr")
            print(f"    Best ticker: {m['ticker_best']} ({m['ticker_best_ret']}%)")
            print(f"    Worst ticker: {m['ticker_worst']} ({m['ticker_worst_ret']}%)")

    print(f"\n✨ All done! Results in {out_dir}/")


if __name__ == '__main__':
    main()
