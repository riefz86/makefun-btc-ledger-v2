#!/usr/bin/env python3
"""BTC Ledger v2 — dip-buying bot (make.fun).

Strategy (causal, deterministic, no network, stdlib only):
  * Buy the most-dipped of ETH / SOL / RAY after a dip, all-in (pct 100).
  * Two entry triggers: a 4-step dip below -1.2% (first crossing only, armed)
    and a sharp 1-step dip below -1% (the sharp drops that precede the big
    legs of a rally).
  * A 24-step trend filter blocks dip buys while the asset is in a downtrend
    (24-step return below -1%).
  * Exit after 12 steps, or earlier on a +6% take-profit from the entry.
  * No trade on the last step (an order there never fills).

The bot mirrors the ledger exactly from the candle stream: a pending order
for an asset fills at that asset's open, and the open is in the candle the
bot is reading, so the fill is applied before the decision for that candle.
Total holdings E is balance + positions valued at the latest closes, the
same definition the grader uses. Buy spend and sell quantity are computed
with the same integer arithmetic as the grader (floor, 0.3% fee).
"""

import json
import sys

ASSETS = ("ETH", "SOL", "RAY")
PBTC = 10 ** 12
FEE_KEEP_NUM = 9970          # 0.3% fee per trade: keep 99.7%
FEE_KEEP_DEN = 10000
LAST_STEP = 287              # 288 steps; an order on the last step never fills

# Strategy parameters — round values, chosen on a broad plateau of the
# practice window (not knife-edge thresholds), so they should survive a
# different final window.
DIP_WINDOW = 4               # slow dip trigger window, in steps
DIP_THRESHOLD = 0.012        # 4-step return below -1.2% counts as a dip
SHARP_DIP_THRESHOLD = 0.01   # 1-step return below -1% counts as a sharp dip
TREND_WINDOW = 24            # trend filter window, in steps
TREND_MIN = -0.01            # block dip buys when 24-step return < -1%
MAX_HOLD = 12                # exit after this many steps in a position
TAKE_PROFIT = 0.06           # exit when the position gains +6% from entry


def value(qty, price):
    """Value of qty units at price pBTC/unit, in pBTC (integer floor)."""
    return qty * price // PBTC


def after_fee(amount):
    """Amount left after the 0.3% trade fee (integer floor)."""
    return amount * FEE_KEEP_NUM // FEE_KEEP_DEN


class Ledger:
    """Exact mirror of the grader ledger, driven by the candle stream."""

    def __init__(self):
        self.balance = PBTC          # start: 1 BTC
        self.qty = {a: 0 for a in ASSETS}
        self.pending = []            # {"asset", "side", "spend"|"qty"}
        self.latest = {a: 0 for a in ASSETS}
        self.hist = {a: [] for a in ASSETS}   # per asset: list of (open, close)

    def apply_fill(self, asset, candle):
        """Apply a pending order for this asset at this candle's open.

        Called before deciding for the candle, so the mirror matches the
        grader, which fills pending orders at the step's opens first.
        """
        for order in list(self.pending):
            if order["asset"] != asset:
                continue
            self.pending.remove(order)
            open_ = candle["open"]
            if order["side"] == "buy":
                spend = order["spend"]
                if spend <= self.balance:
                    q = after_fee(spend) * PBTC // open_
                    if q > 0:
                        self.qty[asset] += q
                        self.balance -= spend
            else:  # sell
                q = min(order["qty"], self.qty[asset])
                if q > 0:
                    proceeds = after_fee(value(q, open_))
                    self.qty[asset] -= q
                    self.balance += proceeds

    def equity(self):
        """Total holdings E: BTC balance + positions at latest closes."""
        total = self.balance
        for a in ASSETS:
            if self.qty[a]:
                total += value(self.qty[a], self.latest[a])
        return total

    def held_asset(self):
        """The asset currently held (any nonzero position), else None."""
        for a in ASSETS:
            if self.qty[a] > 0:
                return a
        return None

    def has_pending_buy(self):
        return any(o["side"] == "buy" for o in self.pending)


def rets(hist, n):
    """Return over the last n steps for one asset's (open, close) history.

    Uses the latest close vs the close n steps ago; None when the history
    is too short.
    """
    h = hist
    if len(h) <= n:
        return None
    return h[-1][1] / h[-n - 1][1] - 1.0


class DipBot:
    """Dip-buying strategy: armed 4-step dip + sharp 1-step dip entries,
    trend filter, 12-step hold, +6% take-profit."""

    def __init__(self, ledger):
        self.led = ledger
        self.step = 0
        self.armed = {a: True for a in ASSETS}
        self.entry_step = None
        self.entry_close = None

    def decide(self, asset, candle):
        led = self.led
        # Update latest close and history before deciding (the grader does
        # the same: the candle's close is the latest when we answer it).
        led.latest[asset] = candle["close"]
        led.hist[asset].append((candle["open"], candle["close"]))
        # Fill any pending order for this asset at this candle's open.
        led.apply_fill(asset, candle)

        if self.step >= LAST_STEP:
            return {"action": "hold"}

        held = led.held_asset()
        if held is not None:
            if asset != held:
                return {"action": "hold"}
            # We are holding this asset: exit on take-profit or max hold.
            entry = self.entry_close if self.entry_close else candle["close"]
            gain = candle["close"] / entry - 1.0
            if gain >= TAKE_PROFIT:
                return self._sell()
            if self.entry_step is not None and self.step - self.entry_step >= MAX_HOLD:
                return self._sell()
            return {"action": "hold"}

        if led.has_pending_buy():
            return {"action": "hold"}

        # Re-arm the slow dip trigger once the dip has cleared.
        r4 = rets(led.hist[asset], DIP_WINDOW)
        if r4 is not None and r4 > -DIP_THRESHOLD / 2:
            self.armed[asset] = True

        # Slow dip entry: 4-step dip, first crossing only, most dipped
        # asset, and not in a downtrend on the 24-step window.
        if r4 is not None and r4 < -DIP_THRESHOLD and self.armed[asset]:
            all_r4 = {a: rets(led.hist[a], DIP_WINDOW) for a in ASSETS}
            if all(v is not None for v in all_r4.values()):
                worst = min(all_r4, key=all_r4.get)
                if worst == asset and self._trend_ok(asset):
                    self.armed[asset] = False
                    return self._buy(asset, candle)

        # Sharp dip entry: 1-step drop, most negative asset, trend filter.
        r1 = rets(led.hist[asset], 1)
        if r1 is not None and r1 < -SHARP_DIP_THRESHOLD:
            all_r1 = {a: rets(led.hist[a], 1) for a in ASSETS}
            if all(v is not None for v in all_r1.values()):
                worst = min(all_r1, key=all_r1.get)
                if worst == asset and self._trend_ok(asset):
                    return self._buy(asset, candle)

        return {"action": "hold"}

    def _trend_ok(self, asset):
        """Trend filter: block when the 24-step return is below -1%.

        Unknown (too little history) counts as OK.
        """
        rf = rets(self.led.hist[asset], TREND_WINDOW)
        return rf is None or rf >= TREND_MIN

    def _buy(self, asset, candle):
        """All-in buy: spend = total holdings E (pct 100)."""
        spend = self.led.equity()
        if spend <= 0:
            return {"action": "hold"}
        self.led.pending.append({"asset": asset, "side": "buy", "spend": spend})
        self.entry_step = self.step
        self.entry_close = candle["close"]
        return {"action": "buy", "pct": 100}

    def _sell(self):
        """Sell everything held (pct 100 of total holdings)."""
        held = self.led.held_asset()
        if held is None:
            return {"action": "hold"}
        equity = self.led.equity()
        close = self.led.latest[held]
        q = equity * PBTC // close if close else 0
        q = min(q, self.led.qty[held])
        if q <= 0:
            return {"action": "hold"}
        self.led.pending.append({"asset": held, "side": "sell", "qty": q})
        # NOTE: entry_step / entry_close are deliberately NOT reset here.
        # After a full sell only a dust remainder can be left; the stale
        # entry still satisfies the max-hold test, so the bot issues one
        # more sell that clears the dust and only then is flat again.
        return {"action": "sell", "pct": 100}


def main():
    ledger = Ledger()
    bot = DipBot(ledger)
    t_first = None
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        candle = json.loads(line)
        asset = candle["asset"]
        # Step index from the candle close time (15-minute steps). Using
        # the timestamp, not a candle count, so a missing candle for one
        # asset cannot shift the step count for the others.
        t = int(candle["t"])
        if t_first is None:
            t_first = t
        bot.step = (t - t_first) // 900000
        decision = bot.decide(asset, {
            "open": int(candle["open"]),
            "close": int(candle["close"]),
        })
        sys.stdout.write(json.dumps(decision) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
