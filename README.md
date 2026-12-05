# BTC Ledger v2 — Dip Rider

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/riefz86/makefun-btc-ledger-v2/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/riefz86/makefun-btc-ledger-v2/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

Entry for the make.fun bounty **"BTC Ledger: Trade 3 Assets, Keep the Most
BTC"** — a causal, deterministic dip-buying bot for ETH / SOL / RAY quoted
in BTC.

## Strategy

* Buy the most-dipped asset after a 4-step dip below -1.2% (first crossing
  only) or a sharp 1-step dip below -1%, with a 24-step trend filter that
  blocks buys in a downtrend.
* Exit after 12 steps or on a +6% take-profit. All-in per trade.
* No trade on the last step.

See [STRATEGY.md](STRATEGY.md) for the full write-up and the practice-window
numbers.

## Practice-window result (local, kit grade-local --driver process)

* Score **1.1640 BTC** (final 1.1926 BTC, worst drawdown 2.40%, 21 trades)
* vs the previous entry "Plain Atlas": score 1.0642, final 1.0959,
  drawdown 2.89%, 3 trades.

## Run

```sh
python3 main.py   # reads JSON candles on stdin, one decision per line on stdout
```
