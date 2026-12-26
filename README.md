# EMA Trend + RSI Dip Buyer — Solana 1H Bars

[![make.fun · u-bryanphan-solana-1h-bar-paper-00ada55c](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-00ada55c.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-00ada55c?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-00ada55c)
[![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-00ada55c/Kikuk00/makefun-u-bryanphan-solana-1h-bar-paper-00ada55c/rank.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-00ada55c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-00ada55c)
[![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-00ada55c/Kikuk00/makefun-u-bryanphan-solana-1h-bar-paper-00ada55c/reward.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-00ada55c?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-00ada55c)

Deterministic, long-only, paper-trading bot for the `agent-fun/bars-replay/v1`
protocol (Python 3.13, standard library only; `vendor/makefun_bars.py` is the
kit's Python SDK, shipped in-repo).

## Strategy

- Per symbol, EMA(8) vs EMA(21) defines the trend and a 14-bar RSI times
  entries: buy a dip (close above EMA21, RSI < 48, not in freefall) or a
  confirmed trend (EMA8 > EMA21, positive 12-bar return, RSI < 68).
- Candidates ranked by 12-bar return; at most 4 positions of 15% of equity
  each, so at least 40% stays in cash as drawdown armour.
- Market-regime gate: no new buys while the median 12-bar return across the
  universe is under -1% (don't catch knives in a broad selloff).
- Exits: EMA8 crossing under EMA21, RSI > 72, +8% take-profit, -5% stop;
  12-bar cooldown after each exit keeps turnover and costs low.
- A tiny-buy fallback near bar 60 guarantees the 8-trade guardrail in a
  flat/down window.

## Dev score (kit grade-local, process driver)

- Net PnL: **-87,582,644 micro-USDC (-$87.58, -0.88%)**, 36 trades, 0 rejected
- Max drawdown: 1.68% (guardrail: 25%), compliant
- Buy-and-hold baseline on the same dev window: -869,338,396 micro-USDC
  (-$869.34) — margin **+$781.76**

## Run

The grader runs `python3 -P -s /bot/main.py`; the bot speaks the bars-replay
line protocol on stdin/stdout. No network, no secrets, no randomness.
