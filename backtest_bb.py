#!/usr/bin/env python3
"""
Bollinger Band Strategy Backtester
===================================
Two strategies × four SL variants, candle-by-candle event-driven backtest.

Strategy 1 (Stateless):
  Buy:  Open < BBL(20,2) & Close is green
  Exit: H >= BBM(20,1) or H >= BBH(20,1) — two exit variants tested

Strategy 2 (Stateful):
  Arm:  Low < BBL(20,2) → armed=1
  Buy:  armed=1, in_position=0, Open < BBM, Close > BBM → buy at close
  Exit: H > BBH → exit, armed=0 | SL hit → exit, armed stays 1

SL Variants:
  1. None
  2. ATR of entry candle (entry_close - ATR)
  3. Trailing ATR (update on green candle close)
  4. Low of entry candle

Author: Luna Lovegood 🦄
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime
import json
import os
import sys
import warnings
warnings.filterwarnings('ignore')

# ════════════════════════════════════════════════════════════════
# CONFIGURATION
# ════════════════════════════════════════════════════════════════

BB_PERIOD = 20
BB_STD_ENTRY = 2       # BB(20,2,Close) — entry / state logic
BB_STD_EXIT_S1 = 1     # BB(20,1,Close) — exit Strategy 1
BB_STD_EXIT_S2 = 2     # BB(20,2,Close) — exit Strategy 2 (uses same BB)
ATR_PERIOD = 14
INITIAL_CAPITAL = 100_000_000  # Rp 100 juta

SL_VARIANTS = ['none', 'atr_entry', 'atr_trailing', 'low_entry']
SL_LABELS = {
    'none': 'No SL',
    'atr_entry': 'SL ATR Entry',
    'atr_trailing': 'SL ATR Trail',
    'low_entry': 'SL Low Entry',
}

# ════════════════════════════════════════════════════════════════
# INDICATORS (manual, no pandas-ta needed)
# ════════════════════════════════════════════════════════════════

def calc_bollinger(df, period=20, std_mult=2, prefix='bb'):
    """Bollinger Bands on close price."""
    mid = df['close'].rolling(period).mean()
    std = df['close'].rolling(period).std(ddof=0)
    df[f'{prefix}_mid'] = mid
    df[f'{prefix}_upper'] = mid + std_mult * std
    df[f'{prefix}_lower'] = mid - std_mult * std
    return df


def calc_atr(df, period=14):
    """Average True Range."""
    h, l = df['high'], df['low']
    prev_c = df['close'].shift(1)
    tr = pd.concat([h - l, (h - prev_c).abs(), (l - prev_c).abs()], axis=1).max(axis=1)
    df['atr'] = tr.rolling(period).mean()
    return df


def prepare_indicators(df):
    """Add all indicator columns needed by both strategies."""
    df = df.copy()
    # BB(20,2) for entry/state
    df = calc_bollinger(df, BB_PERIOD, BB_STD_ENTRY, 'bb')
    # BB(20,1) for exit S1
    df = calc_bollinger(df, BB_PERIOD, BB_STD_EXIT_S1, 'exit_bb')
    # ATR
    df = calc_atr(df, ATR_PERIOD)
    # is_green flag
    df['is_green'] = df['close'] > df['open']
    df.dropna(inplace=True)
    df.reset_index(drop=False, inplace=True)
    if 'Date' in df.columns:
        df.rename(columns={'Date': 'date'}, inplace=True)
    elif 'Datetime' in df.columns:
        df.rename(columns={'Datetime': 'date'}, inplace=True)
    return df


# ════════════════════════════════════════════════════════════════
# SL HELPERS
# ════════════════════════════════════════════════════════════════

def get_sl_price(sl_variant, entry_price, entry_row, trailing_sl, current_close, current_atr, is_green):
    """Calculate the current stop-loss price."""
    if sl_variant == 'atr_entry':
        return entry_price - entry_row['atr']
    elif sl_variant == 'low_entry':
        return entry_row['low']
    elif sl_variant == 'atr_trailing':
        if is_green:
            new_trail = current_close - current_atr
            if trailing_sl is None or new_trail > trailing_sl:
                return new_trail
        return trailing_sl
    return None  # 'none'


def check_sl_exit(sl_variant, low, sl_price):
    """Check if SL is hit this candle. Returns (hit, exit_price)."""
    if sl_variant == 'none' or sl_price is None:
        return False, 0
    if low <= sl_price:
        # Exit at SL price (assuming no gap down through SL)
        return True, sl_price
    return False, 0


# ════════════════════════════════════════════════════════════════
# STRATEGY 1 — STATELESS
# ════════════════════════════════════════════════════════════════

def backtest_s1(df, exit_type='bbm', sl_variant='none'):
    """
    Strategy 1: stateless, no armed flag.
    Entry: Open < BBL(20,2) & green candle → buy at close.
    Exit:  H >= BBM(20,1) or H >= BBH(20,1).
    """
    trades = []
    equity = [INITIAL_CAPITAL]
    cap = INITIAL_CAPITAL

    in_pos = False
    entry_px = 0.0
    entry_row = None
    entry_i = 0
    trailing_sl = None

    for i in range(len(df)):
        row = df.iloc[i]
        o, h, l, c = row['open'], row['high'], row['low'], row['close']
        green = row['is_green']
        atr = row['atr']

        # Exit level
        if exit_type == 'bbm':
            exit_lvl = row['exit_bb_mid']
        else:
            exit_lvl = row['exit_bb_upper']

        if in_pos:
            # Update trailing SL
            if sl_variant == 'atr_trailing':
                trailing_sl = get_sl_price(sl_variant, entry_px, entry_row,
                                           trailing_sl, c, atr, green)

            # Check exit via BB
            if h >= exit_lvl:
                pnl = (exit_lvl - entry_px) / entry_px
                cap *= (1 + pnl)
                trades.append(dict(
                    entry_date=df.iloc[entry_i]['date'],
                    exit_date=row['date'],
                    entry_px=entry_px, exit_px=exit_lvl,
                    pnl_pct=pnl, exit_reason=exit_type, capital=cap,
                ))
                in_pos = False
                trailing_sl = None
            else:
                # Check SL
                sl_px = get_sl_price(sl_variant, entry_px, entry_row,
                                     trailing_sl, c, atr, green)
                hit, ex_px = check_sl_exit(sl_variant, l, sl_px)
                if hit:
                    pnl = (ex_px - entry_px) / entry_px
                    cap *= (1 + pnl)
                    trades.append(dict(
                        entry_date=df.iloc[entry_i]['date'],
                        exit_date=row['date'],
                        entry_px=entry_px, exit_px=ex_px,
                        pnl_pct=pnl, exit_reason='sl', capital=cap,
                    ))
                    in_pos = False
                    trailing_sl = None

        else:
            # Stateless entry check
            if o < row['bb_lower'] and green:
                entry_px = c
                entry_row = row
                entry_i = i
                in_pos = True
                if sl_variant == 'atr_trailing':
                    trailing_sl = c - atr

        equity.append(cap)

    # Force close at end
    if in_pos:
        last_px = df.iloc[-1]['close']
        pnl = (last_px - entry_px) / entry_px
        cap *= (1 + pnl)
        trades.append(dict(
            entry_date=df.iloc[entry_i]['date'],
            exit_date=df.iloc[-1]['date'],
            entry_px=entry_px, exit_px=last_px,
            pnl_pct=pnl, exit_reason='end', capital=cap,
        ))
        equity[-1] = cap

    return trades, equity


# ════════════════════════════════════════════════════════════════
# STRATEGY 2 — STATEFUL
# ════════════════════════════════════════════════════════════════

def backtest_s2(df, sl_variant='none'):
    """
    Strategy 2: stateful with armed & in_position flags.
    Arm:   Low < BBL → armed=1
    Entry: armed=1, in_pos=0, O < BBM & C > BBM → buy at close
    Exit:  H > BBH → exit+armed=0 | SL hit → exit, armed stays 1
    """
    trades = []
    equity = [INITIAL_CAPITAL]
    cap = INITIAL_CAPITAL

    armed = 1       # default
    in_pos = False
    entry_px = 0.0
    entry_row = None
    entry_i = 0
    trailing_sl = None

    for i in range(len(df)):
        row = df.iloc[i]
        o, h, l, c = row['open'], row['high'], row['low'], row['close']
        green = row['is_green']
        atr = row['atr']
        bbl = row['bb_lower']
        bbm = row['bb_mid']
        bbh = row['bb_upper']

        if in_pos:
            # Update trailing SL
            if sl_variant == 'atr_trailing':
                trailing_sl = get_sl_price(sl_variant, entry_px, entry_row,
                                           trailing_sl, c, atr, green)

            # Normal exit via BBH
            if h > bbh:
                pnl = (bbh - entry_px) / entry_px
                cap *= (1 + pnl)
                trades.append(dict(
                    entry_date=df.iloc[entry_i]['date'],
                    exit_date=row['date'],
                    entry_px=entry_px, exit_px=bbh,
                    pnl_pct=pnl, exit_reason='bbh', capital=cap,
                ))
                in_pos = False
                armed = 0
                trailing_sl = None
            else:
                # SL exit
                sl_px = get_sl_price(sl_variant, entry_px, entry_row,
                                     trailing_sl, c, atr, green)
                hit, ex_px = check_sl_exit(sl_variant, l, sl_px)
                if hit:
                    pnl = (ex_px - entry_px) / entry_px
                    cap *= (1 + pnl)
                    trades.append(dict(
                        entry_date=df.iloc[entry_i]['date'],
                        exit_date=row['date'],
                        entry_px=entry_px, exit_px=ex_px,
                        pnl_pct=pnl, exit_reason='sl', capital=cap,
                    ))
                    in_pos = False
                    # armed stays 1!
                    trailing_sl = None
        else:
            # Arming
            if l < bbl:
                armed = 1

            # Entry check
            if armed == 1 and o < bbm and c > bbm:
                entry_px = c
                entry_row = row
                entry_i = i
                in_pos = True
                if sl_variant == 'atr_trailing':
                    trailing_sl = c - atr

        equity.append(cap)

    # Force close at end
    if in_pos:
        last_px = df.iloc[-1]['close']
        pnl = (last_px - entry_px) / entry_px
        cap *= (1 + pnl)
        trades.append(dict(
            entry_date=df.iloc[entry_i]['date'],
            exit_date=df.iloc[-1]['date'],
            entry_px=entry_px, exit_px=last_px,
            pnl_pct=pnl, exit_reason='end', capital=cap,
        ))
        equity[-1] = cap

    return trades, equity


# ════════════════════════════════════════════════════════════════
# METRICS
# ════════════════════════════════════════════════════════════════

def _max_consecutive(pnls, win=True):
    cnt = mx = 0
    for p in pnls:
        if (win and p > 0) or (not win and p <= 0):
            cnt += 1
            mx = max(mx, cnt)
        else:
            cnt = 0
    return mx


def calc_metrics(trades, equity):
    n = len(trades)
    if n == 0:
        return dict(
            total_trades=0, win_rate=0, avg_r=0, total_return_pct=0,
            max_drawdown_pct=0, profit_factor=0, final_capital=INITIAL_CAPITAL,
            avg_win=0, avg_loss=0, max_consec_win=0, max_consec_loss=0,
            expectancy=0,
        )

    pnls = [t['pnl_pct'] for t in trades]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p <= 0]

    wr = len(wins) / n * 100
    avg_r = np.mean(pnls) * 100
    ret = (equity[-1] - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100

    peak = INITIAL_CAPITAL
    max_dd = 0
    for e in equity:
        peak = max(peak, e)
        dd = (peak - e) / peak * 100
        max_dd = max(max_dd, dd)

    gp = sum(wins) if wins else 0
    gl = abs(sum(losses)) if losses else 1e-9
    pf = gp / gl

    exp = np.mean(pnls) * 100

    return dict(
        total_trades=n,
        win_rate=round(wr, 2),
        avg_r=round(avg_r, 2),
        total_return_pct=round(ret, 2),
        max_drawdown_pct=round(max_dd, 2),
        profit_factor=round(pf, 2),
        final_capital=round(equity[-1], 0),
        avg_win=round(np.mean(wins) * 100, 2) if wins else 0,
        avg_loss=round(np.mean(losses) * 100, 2) if losses else 0,
        max_consec_win=_max_consecutive(pnls, True),
        max_consec_loss=_max_consecutive(pnls, False),
        expectancy=round(exp, 2),
    )


# ════════════════════════════════════════════════════════════════
# DATA LOADING
# ════════════════════════════════════════════════════════════════

def load_yfinance(ticker, period='5y', interval='1d'):
    import yfinance as yf
    raw = yf.download(ticker, period=period, interval=interval, auto_adjust=True, progress=False)
    if raw.empty:
        raise ValueError(f"No data returned for {ticker}")
    # Flatten multi-level columns
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = [c[0] for c in raw.columns]
    raw.columns = [c.lower() for c in raw.columns]
    raw.index.name = 'Date'
    raw.reset_index(inplace=True)
    raw.rename(columns={'date': 'Date'}, inplace=True)
    return raw


def generate_synthetic(n=1250):
    """Generate synthetic OHLC for demo — random walk with mean-reversion."""
    rng = np.random.default_rng(42)
    dates = pd.bdate_range('2020-01-02', periods=n)

    base = 100.0
    prices = [base]
    for _ in range(n - 1):
        prices.append(prices[-1] * (1 + rng.normal(0.0002, 0.018)))
    closes = np.array(prices)

    opens = closes * (1 + rng.normal(0, 0.005, n))
    highs = np.maximum(opens, closes) * (1 + np.abs(rng.normal(0, 0.008, n)))
    lows = np.minimum(opens, closes) * (1 - np.abs(rng.normal(0, 0.008, n)))
    vols = rng.integers(100_000, 5_000_000, n).astype(float)

    df = pd.DataFrame({'Date': dates, 'Open': opens, 'High': highs,
                        'Low': lows, 'Close': closes, 'Volume': vols})
    return df


# ════════════════════════════════════════════════════════════════
# REPORTING
# ════════════════════════════════════════════════════════════════

def build_reports(results, all_equity, df, ticker, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    ranked = sorted(results, key=lambda r: r['total_return_pct'], reverse=True)

    # ── CSV ──
    csv_rows = []
    for r in ranked:
        csv_rows.append({k: r.get(k, '') for k in [
            'strategy', 'total_trades', 'win_rate', 'avg_r', 'expectancy',
            'total_return_pct', 'max_drawdown_pct', 'profit_factor',
            'final_capital', 'avg_win', 'avg_loss',
            'max_consec_win', 'max_consec_loss',
        ]})
    pd.DataFrame(csv_rows).to_csv(os.path.join(out_dir, f'ranking_{ticker}.csv'), index=False)

    # ── Markdown ──
    lines = [
        f"# 📊 BB Strategy Backtest — {ticker}",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"**Period:** {df.iloc[0]['date'].strftime('%Y-%m-%d')} → {df.iloc[-1]['date'].strftime('%Y-%m-%d')}",
        f"**Candles:** {len(df)} | **Capital:** Rp {INITIAL_CAPITAL:,.0f}\n",
        f"### Configuration",
        f"- BB Entry: ({BB_PERIOD},{BB_STD_ENTRY},Close)  |  BB Exit S1: ({BB_PERIOD},{BB_STD_EXIT_S1},Close)",
        f"- ATR: {ATR_PERIOD}  |  SL Variants: {', '.join(SL_LABELS.values())}\n",
        f"### Strategy 1 (Stateless)",
        "- **Buy:** Open < BBL & green candle → buy at close",
        "- **Exit:** High ≥ BBM or BBH(20,1) — two variants tested\n",
        f"### Strategy 2 (Stateful: armed + in_position)",
        "- **Arm:** Low < BBL → armed=1",
        "- **Buy:** armed=1 & no pos & Open < BBM & Close > BBM → buy at close",
        "- **Exit:** High > BBH → exit + armed=0 | SL → exit, armed stays 1\n",
        "### 🏆 Ranking (by Total Return)\n",
        "| # | Strategy | Trades | Win% | AvgR% | Exp% | Return% | MaxDD% | PF | Capital |",
        "|---|----------|--------|------|-------|------|---------|--------|-----|---------|",
    ]
    for i, r in enumerate(ranked):
        lines.append(
            f"| {i+1} | {r['strategy']} | {r['total_trades']} | {r['win_rate']} | "
            f"{r['avg_r']} | {r['expectancy']} | {r['total_return_pct']} | "
            f"{r['max_drawdown_pct']} | {r['profit_factor']} | "
            f"Rp {r['final_capital']:,.0f} |"
        )

    best = ranked[0]
    lines.extend([
        f"\n### 🥇 Best: `{best['strategy']}`",
        f"- Return **{best['total_return_pct']}%** | Win {best['win_rate']}% | "
        f"PF {best['profit_factor']} | MaxDD {best['max_drawdown_pct']}%",
        f"- {best['total_trades']} trades | Exp {best['expectancy']}% per trade",
        f"- Final capital: **Rp {best['final_capital']:,.0f}**",
    ])

    # Exit reason breakdown
    lines.append("\n### Exit Reason Breakdown\n")
    lines.append("| Strategy | BB Exit | SL Exit | End-of-Data | Total |")
    lines.append("|----------|---------|---------|-------------|-------|")
    for r in ranked:
        trd = r.get('_trades', [])
        bb = sum(1 for t in trd if t['exit_reason'] in ('bbm', 'bbh'))
        sl = sum(1 for t in trd if t['exit_reason'] == 'sl')
        end = sum(1 for t in trd if t['exit_reason'] == 'end')
        lines.append(f"| {r['strategy']} | {bb} | {sl} | {end} | {r['total_trades']} |")

    with open(os.path.join(out_dir, f'report_{ticker}.md'), 'w') as f:
        f.write('\n'.join(lines))

    # ── Charts ──
    _plot_equity(all_equity, ticker, out_dir)
    _plot_comparison(ranked, ticker, out_dir)
    _plot_trade_distribution(ranked, ticker, out_dir)

    return ranked


def _plot_equity(all_equity, ticker, out_dir):
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(16, 11),
                                    gridspec_kw={'height_ratios': [2.5, 1]})
    cmap = plt.cm.tab20
    names = list(all_equity.keys())

    for idx, name in enumerate(names):
        dates, eq = all_equity[name]
        color = cmap(idx / max(len(names) - 1, 1))
        ax1.plot(dates, eq, label=name, linewidth=1.3, alpha=0.85, color=color)
        eq_arr = np.array(eq)
        peak = np.maximum.accumulate(eq_arr)
        dd = -(peak - eq_arr) / peak * 100
        ax2.fill_between(dates, 0, dd, alpha=0.25, color=color)
        ax2.plot(dates, dd, linewidth=0.7, color=color, alpha=0.7)

    ax1.axhline(INITIAL_CAPITAL, color='grey', ls='--', alpha=0.4, lw=0.8)
    ax1.set_title(f'Equity Curves — {ticker}', fontsize=14, fontweight='bold')
    ax1.set_ylabel('Capital (Rp)')
    ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f'{x:,.0f}'))
    ax1.legend(loc='upper left', fontsize=7, ncol=3, framealpha=0.9)
    ax1.grid(True, alpha=0.25)

    ax2.set_title('Drawdown (%)', fontsize=11)
    ax2.set_ylabel('DD %')
    ax2.grid(True, alpha=0.25)
    ax2.set_xlabel('Date')

    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, f'equity_{ticker}.png'), dpi=150, bbox_inches='tight')
    plt.close()


def _plot_comparison(ranked, ticker, out_dir):
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    names = [r['strategy'] for r in ranked]
    n = len(names)
    colors = plt.cm.RdYlGn(np.linspace(0.15, 0.85, n))

    metrics = [
        ('total_return_pct', 'Total Return %'),
        ('win_rate', 'Win Rate %'),
        ('max_drawdown_pct', 'Max Drawdown %'),
        ('profit_factor', 'Profit Factor'),
    ]

    for ax, (key, title) in zip(axes.flat, metrics):
        vals = [r[key] for r in ranked]
        bars = ax.barh(names[::-1], vals[::-1], color=colors[::-1], edgecolor='white', linewidth=0.3)
        ax.set_title(title, fontweight='bold', fontsize=11)
        ax.grid(True, alpha=0.2, axis='x')
        for bar, val in zip(bars, vals[::-1]):
            ax.text(bar.get_width() + max(vals) * 0.01,
                    bar.get_y() + bar.get_height() / 2,
                    f'{val}', va='center', fontsize=8)

    plt.suptitle(f'Strategy Comparison — {ticker}', fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, f'comparison_{ticker}.png'), dpi=150, bbox_inches='tight')
    plt.close()


def _plot_trade_distribution(ranked, ticker, out_dir):
    n_strats = len(ranked)
    fig, axes = plt.subplots(1, min(n_strats, 6), figsize=(4 * min(n_strats, 6), 4),
                              squeeze=False)
    axes = axes.flatten()
    for ax, r in zip(axes, ranked):
        pnls = [t['pnl_pct'] * 100 for t in r['_trades']]
        if pnls:
            colors_h = ['#2ecc71' if p > 0 else '#e74c3c' for p in pnls]
            ax.bar(range(len(pnls)), pnls, color=colors_h, alpha=0.7, width=1.0)
        ax.axhline(0, color='grey', lw=0.5)
        ax.set_title(r['strategy'], fontsize=8, fontweight='bold')
        ax.set_xlabel('Trade #', fontsize=7)
        ax.set_ylabel('PnL %', fontsize=7)
        ax.tick_params(labelsize=6)
        ax.grid(True, alpha=0.2)

    plt.suptitle(f'Trade PnL Distribution — {ticker}', fontsize=12, fontweight='bold')
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, f'trades_{ticker}.png'), dpi=150, bbox_inches='tight')
    plt.close()


# ════════════════════════════════════════════════════════════════
# MAIN
# ════════════════════════════════════════════════════════════════

def run_ticker(ticker, out_base):
    """Run full backtest pipeline for one ticker."""
    print(f"\n{'='*60}")
    print(f"  🦄  {ticker}")
    print(f"{'='*60}")

    # Load data
    try:
        raw = load_yfinance(ticker)
        print(f"  ✓ {len(raw)} candles from Yahoo Finance")
    except Exception as e:
        print(f"  ✗ Yahoo Finance: {e}")
        print(f"  ⚡ Using synthetic data")
        raw = generate_synthetic()
        ticker = f'{ticker}_SYNTH'

    # Prepare
    df = prepare_indicators(raw)
    print(f"  ✓ {len(df)} candles after indicator warmup\n")

    results = []
    all_equity = {}

    # ── Strategy 1: two exit variants × four SL ──
    for exit_type in ['bbm', 'bbh']:
        for sl in SL_VARIANTS:
            name = f"S1_{exit_type.upper()}_{SL_LABELS[sl]}"
            trades, equity = backtest_s1(df, exit_type, sl)
            m = calc_metrics(trades, equity)
            m['strategy'] = name
            m['_trades'] = trades
            results.append(m)
            # equity has len(df)+1 points (initial capital + per candle)
            eq_dates = [df['date'].iloc[0]] + df['date'].tolist()
            all_equity[name] = (eq_dates, equity)
            print(f"  {name:40s}  trades={m['total_trades']:3d}  "
                  f"WR={m['win_rate']:5.1f}%  Ret={m['total_return_pct']:+7.1f}%  "
                  f"DD={m['max_drawdown_pct']:5.1f}%  PF={m['profit_factor']:5.2f}")

    # ── Strategy 2: four SL ──
    for sl in SL_VARIANTS:
        name = f"S2_BBH_{SL_LABELS[sl]}"
        trades, equity = backtest_s2(df, sl)
        m = calc_metrics(trades, equity)
        m['strategy'] = name
        m['_trades'] = trades
        results.append(m)
        eq_dates = [df['date'].iloc[0]] + df['date'].tolist()
        all_equity[name] = (eq_dates, equity)
        print(f"  {name:40s}  trades={m['total_trades']:3d}  "
              f"WR={m['win_rate']:5.1f}%  Ret={m['total_return_pct']:+7.1f}%  "
              f"DD={m['max_drawdown_pct']:5.1f}%  PF={m['profit_factor']:5.2f}")

    # Reports
    out_dir = os.path.join(out_base, ticker)
    ranked = build_reports(results, all_equity, df, ticker, out_dir)
    print(f"\n  📂 Reports → {out_dir}/")
    print(f"  🏆 Best: {ranked[0]['strategy']} ({ranked[0]['total_return_pct']:+.1f}%)")

    return ranked


def main():
    out_base = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')

    # Tickers to test — Gilang's watchlist + a couple blue chips
    tickers = ['BUMI.JK', 'DEWA.JK', 'TINS.JK', 'PANI.JK', 'BRIS.JK']

    # Allow override via CLI: python backtest_bb.py BUMI.JK BBRI.JK
    if len(sys.argv) > 1:
        tickers = sys.argv[1:]

    print("╔══════════════════════════════════════════════════════════╗")
    print("║    🦄  BB Strategy Backtester — Luna Lovegood Edition   ║")
    print("║    BB(20,2,Close) × 2 Strategies × 4 SL Variants      ║")
    print("╚══════════════════════════════════════════════════════════╝")

    all_ranked = {}
    for t in tickers:
        try:
            ranked = run_ticker(t, out_base)
            all_ranked[t] = ranked
        except Exception as e:
            print(f"\n  ⚠️  {t} failed: {e}")

    # Cross-ticker summary
    if len(all_ranked) > 1:
        print(f"\n{'='*60}")
        print("  📊 CROSS-TICKER SUMMARY")
        print(f"{'='*60}")
        summary_rows = []
        for t, ranked in all_ranked.items():
            best = ranked[0]
            summary_rows.append({
                'Ticker': t,
                'Best Strategy': best['strategy'],
                'Return%': best['total_return_pct'],
                'WinRate%': best['win_rate'],
                'PF': best['profit_factor'],
                'MaxDD%': best['max_drawdown_pct'],
                'Trades': best['total_trades'],
            })
        sdf = pd.DataFrame(summary_rows)
        sdf.sort_values('Return%', ascending=False, inplace=True)
        sdf.to_csv(os.path.join(out_base, 'cross_ticker_summary.csv'), index=False)
        print(sdf.to_string(index=False))

    print(f"\n✨ All done! Results in {out_base}/")


if __name__ == '__main__':
    main()
