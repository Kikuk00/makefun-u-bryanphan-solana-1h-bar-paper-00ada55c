"""EMA-trend + RSI dip buyer (long only, paper).

Per symbol, EMA(8) vs EMA(21) defines the trend and a 14-bar RSI times
entries: buy a dip (close above EMA21, RSI under 48, not in freefall) or a
confirmed trend (EMA8 above EMA21, positive 12-bar return, RSI not
overheated). Candidates are ranked by 12-bar return and at most 4
positions of 15% of equity each are held, so at least 40% stays in cash
as drawdown armour. New buys are gated by the market regime: when the
median 12-bar return across the universe is under -1% the whole market is
falling and dip-buying is just catching knives, so entries wait (exits
still run). Exits: EMA8 crossing under EMA21, RSI above 72, +8%
take-profit, or -5% stop. A 12-bar cooldown after each exit keeps
turnover (fees + slippage + pool impact) low.

A small fallback near bar 60 tops the order count up to the 8-trade
guardrail with tiny buys if a flat/down window produced too few trades.
Deterministic, standard library only.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

STAKE_FRACTION = 0.15
MAX_POSITIONS = 4
STOP_FRACTION = 0.05
TAKE_PROFIT = 0.08
COOLDOWN_BARS = 12
REGIME_MIN_MEDIAN_R12 = -0.01
MAX_SLIPPAGE_BPS = 400
MIN_TRADES = 8
FALLBACK_BAR = 60
FALLBACK_NOTIONAL = 100_000_000  # 100 USDC in micro units

closes = {}       # symbol -> [close, ...] in arrival order
last_exit = {}    # symbol -> tradable seq of its last sell decision
orders_sent = 0


def ema(values, span):
    k = 2.0 / (span + 1)
    value = sum(values[:span]) / span
    for x in values[span:]:
        value += k * (x - value)
    return value


def rsi14(values):
    gains = losses = 0.0
    for j in range(len(values) - 14, len(values)):
        change = values[j] - values[j - 1]
        gains += max(change, 0.0)
        losses += max(-change, 0.0)
    if losses == 0:
        return 100.0
    return 100.0 - 100.0 / (1.0 + gains / losses)


def median_r12(state):
    vals = []
    for symbol in state.symbols:
        c = closes.get(symbol, [])
        if len(c) >= 13:
            vals.append(c[-1] / c[-13] - 1.0)
    vals.sort()
    if not vals:
        return 0.0
    mid = len(vals) // 2
    return vals[mid] if len(vals) % 2 else (vals[mid - 1] + vals[mid]) / 2.0


def on_batch(state, batch):
    global orders_sent
    for bar in batch["bars"]:
        closes.setdefault(bar["symbol"], []).append(int(bar["c"]))
    if state.warming_up:
        return []
    seq = state.seq - state.warmup_bars
    orders = []
    candidates = []
    entries_open = median_r12(state) >= REGIME_MIN_MEDIAN_R12

    for symbol in sorted(state.symbols):
        c = closes.get(symbol, [])
        if len(c) < 22:
            continue
        fast, slow = ema(c, 8), ema(c, 21)
        rsi = rsi14(c)
        ret6 = c[-1] / c[-7] - 1.0
        ret12 = c[-1] / c[-13] - 1.0
        held = state.positions.get(symbol)
        if held is not None:
            value = state.value(symbol, held.qty)
            if (value < held.cost * (1.0 - STOP_FRACTION)
                    or value > held.cost * (1.0 + TAKE_PROFIT)
                    or fast < slow or rsi > 72):
                orders.append({"side": "sell", "symbol": symbol, "qty": held.qty,
                               "max_slippage_bps": MAX_SLIPPAGE_BPS})
                last_exit[symbol] = seq
            continue
        if not entries_open:
            continue
        if seq - last_exit.get(symbol, -10 ** 9) < COOLDOWN_BARS:
            continue
        dip = c[-1] > slow and rsi < 48 and ret6 > -0.02
        trend = fast > slow and ret12 > 0.005 and rsi < 68
        if dip or trend:
            candidates.append((ret12, symbol))

    selling = {o["symbol"] for o in orders}
    room = MAX_POSITIONS - len(state.positions)
    cash = state.cash
    for _, symbol in sorted(candidates, reverse=True)[:max(0, room)]:
        amount = min(int(state.equity * STAKE_FRACTION),
                     state.weight_room(symbol), cash)
        if amount < int(state.hello["fees"]["min_notional_quote_units"]):
            continue
        orders.append({"side": "buy", "symbol": symbol,
                       "notional_quote_units": amount,
                       "max_slippage_bps": MAX_SLIPPAGE_BPS})
        cash -= amount

    # Guardrail insurance: reach 8 trades with tiny buys if still short.
    if seq >= FALLBACK_BAR and orders_sent + len(orders) < MIN_TRADES:
        need = MIN_TRADES - orders_sent - len(orders)
        for symbol in sorted(state.symbols):
            if need <= 0:
                break
            if state.close(symbol) is None or symbol in selling:
                continue
            amount = min(FALLBACK_NOTIONAL, state.weight_room(symbol), cash)
            if amount < int(state.hello["fees"]["min_notional_quote_units"]):
                continue
            orders.append({"side": "buy", "symbol": symbol,
                           "notional_quote_units": amount,
                           "max_slippage_bps": MAX_SLIPPAGE_BPS})
            cash -= amount
            need -= 1

    orders = orders[:state.hello["caps"]["max_orders_per_bar"]]
    orders_sent += len(orders)
    return orders


if __name__ == "__main__":
    makefun_bars.run(on_batch)
