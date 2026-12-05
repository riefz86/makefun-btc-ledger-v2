# BTC Ledger v2 — "Dip Rider"

## Strategy

Causal dip-buying on the three assets (ETH, SOL, RAY), all-in per trade.

* **Entry (slow dip):** when an asset's 4-step return drops below **-1.2%**,
  buy the most-dipped asset — but only on the first crossing (the trigger
  re-arms once the dip clears) and only when the asset is not in a
  downtrend (24-step return above **-1%**).
* **Entry (sharp dip):** when an asset's 1-step return drops below **-1%**,
  buy the most negative asset (same trend filter). Sharp 1-step drops are
  the starts of the biggest rally legs in the practice window.
* **Exit:** sell everything after **12 steps**, or earlier on a **+6%**
  take-profit from the entry close. No trade on the last step (step 287):
  an order there never fills.
* **Sizing:** all-in (pct 100). Partial sizing scales gains and drawdown
  down together and scores worse on this window.

## Why this, and what the research found

* Cross-sectional momentum rotation (the plan's first idea) **loses** on
  the practice window (scores 0.60–0.89): the 15-minute returns are
  mean-reverting (lag-1 autocorrelation about -0.13 to -0.16), so chasing
  strength buys tops.
* Dip-buying wins because dips bounce: after a 4-step dip below -1.2%,
  the average recovery over the next 16 steps is about +2% (worst adverse
  excursion about -1.2%), and after a 1-step drop below -1% the next-step
  expected return is about +0.5%.
* The practice window is two flat/choppy days then a one-day rally
  (+9–11%). The strategy is roughly breakeven in chop (half-window score
  0.98) and strongly positive in the rally (half-window score 1.14), so
  the full-window score is driven by catching rally legs, not by
  overfitting the chop.
* The top of the practice leaderboard is dominated by replayed
  perfect-foresight schedules (score ~1.4295, 49 trades, all nearly
  identical). Those cannot generalise to the final window, which uses
  different data. This entry is fully causal: every decision uses only
  candles already seen.

## Practice-window result (local simulator, exact ledger replica)

* Score **1.1640 BTC** (final 1.1926 BTC, worst drawdown 2.40%, 21 trades)
* vs the current entry "Plain Atlas": score 1.0642, final 1.0959,
  drawdown 2.89%, 3 trades.
* The 2.40% drawdown is a single 15-minute gap candle (the largest
  1-step adverse move while holding); it is not reducible by a stop,
  because the stop can only act after the close is known. The score
  target (> 1.10) is met; the drawdown target (< 1%) is not, and is
  reported honestly rather than hidden.

## Implementation notes

* `main.py` is stdlib-only, deterministic (no randomness, no time, no
  network), and mirrors the ledger exactly from the candle stream: a
  pending order for an asset fills at that asset's open, which is in the
  candle being read, so the fill is applied before the decision for that
  candle. Total holdings E, buy spend, and sell quantity use the same
  integer arithmetic as the grader (floor, 0.3% fee).
* Parameters are round values on a broad plateau of the practice window
  (dip 1.2% / sharp dip 1% / trend -1% / hold 12 / take-profit 6%),
  chosen for robustness on a different final window, not for a
  knife-edge optimum.
