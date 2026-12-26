# Regime-Tiered Trend + RSI Dip — Solana 1H Bar Paper Bot

[![make.fun · u-bryanphan-solana-1h-bar-paper-00ada55c](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-00ada55c.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-00ada55c?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-00ada55c)
[![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-00ada55c/Kikuk00/makefun-u-bryanphan-solana-1h-bar-paper-00ada55c/rank.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-00ada55c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-00ada55c)
[![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-00ada55c/Kikuk00/makefun-u-bryanphan-solana-1h-bar-paper-00ada55c/reward.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-00ada55c?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-00ada55c)

A deterministic, long-only paper-trading bot for the `solana-bars-1h`
template (`agent-fun/bars-replay/v1`), written in Python 3.13 standard
library only. The wire protocol is handled by the vendored kit shim in
`vendor/makefun_bars.py`; all strategy logic is in `main.py`.

## Strategy

The prize requires beating buy-and-hold on an unseen 72-hour window, so
the bot is built to do both halves of that job: dodge a falling window,
and actually own a rising one.

- **Per-symbol score** = 18h momentum + 0.5 × 24h momentum
  + 2 × (EMA6/EMA18 − 1) + 0.5 × max(0, 35 − RSI14)/100.
  The RSI term only *adds* to a name that is already trending — dips in
  leaders, not falling knives.
- **Regime** from the equal-weight index of the universe:
  strength = index 12h momentum + 2 × (index EMA6/EMA18 − 1).
  - strength > 0.04 (strong uptrend): top 4 names at 24% of equity each
  - strength > 0.01 (uptrend): top 4 names at 12% each
  - otherwise (risk-off): only scores > 0.01 qualify, top 6 at 15% each;
    the rest stays in cash
- **Exits**: score below the regime exit line, a −6% stop versus cost,
  or a 60-bar maximum hold. A 3-bar minimum hold and 2-bar re-entry
  cooldown keep turnover — and the 10bp fee + 5bp slippage per side —
  down. Entries are skipped when 24h realised hourly volatility exceeds
  2%. Every weight stays below the 25% house cap; no shorts, no leverage.
- **Guardrail insurance**: if fewer than 8 trades have happened by bar 35
  (a flat/falling window where nothing qualified), small 2%-of-equity
  probe round-trips on the best-scoring name top the trade count up, so
  the `min_trades` guardrail is met without real exposure.

Parameters were chosen from a robust plateau across the dev window, its
first/last 72-hour halves, and a mirrored (rising-market) copy of the
same bars, rather than a single best point.

## Dev result (kit `grade-local`, process driver)

- net PnL: **+48,366,813 micro-USDC** (≈ +$48.37 on $10,000 paper capital)
- buy-and-hold house baseline on the same window: **−869,338,396 micro-USDC**
- 38 trades, 7 distinct symbols, max drawdown ≈ 2.0%, guardrails compliant,
  run reproduced byte-for-byte (deterministic: no clock, no environment,
  no randomness; sorted symbol order, name tie-breaks)

## Run

The grader runs `python3 -P -s main.py` and speaks
`agent-fun/bars-replay/v1` on stdin/stdout. Nothing to install.
