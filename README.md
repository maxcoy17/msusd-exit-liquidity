# Who kept msUSD's exit open?

On 16 June 2026 the two main msUSD pools on Ethereum held $1.4 million of USDC. Over the next four days they took $8.6 million of net sales, and selling 100,000 msUSD still paid about $1 each almost the whole time.

**The issuer was paying for it.** Two bots bought $8.02 million of msUSD in those pools and redeemed it at $1, with cash the issuer had just sent. On 20 June at 12:34 UTC the last redemption left $290 in the contract. By 15:00, selling 100,000 paid $0.37 each.

![Top: what each msUSD would have paid for sales of 1,000, 100,000 and 1,000,000. Bottom: what the issuer's contract had paid to the two bots](chart.svg)

This is Main Street's msUSD, not Metronome's coin with the same ticker.

## Why I looked

Webacy's [post-mortem](https://www.webacy.com/blog/msusd-anatomy-of-a-stablecoin-that-was-built-to-lose-a-run) calls exit liquidity "the binding metric". It measures that for msY, the collateral, and leaves a question open: did the issuer's $8 million settle on-chain, and where did it go? I wanted to see the exit of msUSD itself, hour by hour, and then follow that money.

## What you could sell

For every hour from 20 April to 24 June I asked the two pools what they would have paid for 1,000, 100,000 and 1,000,000 msUSD. To test the method, I repeated 640 real trades using the block before each one. 626 match to the last digit, and all 640 are within 0.01%.

| Paid per coin, by hour (UTC) | Selling 1,000 | Selling 100,000 | Selling 1,000,000 |
|---|---:|---:|---:|
| 8 June, 16:00 | $0.999 | $0.999 | $0.644 |
| 8 June, 23:00 | $0.953 | $0.470 | $0.049 |
| 9 June, 00:00 | $1.000 | $0.999 | $0.685 |
| 19 June, 17:00 | $0.992 | $0.968 | $0.129 |
| 20 June, 12:00 | $1.000 | $1.000 | $0.717 |
| 20 June, 15:00 | $0.915 | $0.366 | $0.040 |

The price on a screen is the price of a small sale. Here it hid two things.

**Who had sold just before you.** On 8 June one wallet sold 518,705 msUSD, 0.6% of the supply, between 16:58 and 20:18 ([its last sale](https://etherscan.io/tx/0xed596ca1119bb2b5640fc0b72d6b3b35fb18aba6910f4f63adb9bcd5af37a2e3)). At 23:00 a small sale still paid 95 cents. A sale of 100,000 paid 47. Then another wallet bought $700,000 in fourteen minutes, and the price was back at $1.

**Your size.** From 16 June at 10:00 until the collapse, 100,000 paid $0.99 or more in 94 of 99 hourly checks. 1,000,000 did not in any of them.

## Where the $8 million went

1. **Custody.** From 15 to 19 June, [one address](https://etherscan.io/address/0xc7125da07a7110049ecc68f43bf10de4d45ca84e) sent $8.0 million to the issuer's [custody wallet](https://etherscan.io/address/0x6580adacc5dd7328eabde0d7af257535c08dccc4) in four transfers.
2. **Redemption contract.** Custody sent [the contract](https://etherscan.io/address/0x70c0c12fbb3acfff8e48abf027436971cf2ade14) $9.02 million. $1.0 million of that came back and was sent again.
3. **Two bots, run from one address.** The contract paid them $8.02 million in 58 burns. Each time they borrowed USDC, bought msUSD in a pool, redeemed it at $1 and repaid the loan, all in one transaction ([the first one](https://etherscan.io/tx/0xafa0874141e6098eaaf5f67fecfd30da353a175c9564e79b32db31dd4729d685)). They kept $2,239 in total, before gas.
4. **The sellers.** The USDC the bots spent stayed in the pools, and people selling msUSD took it out. In those four days 49 wallets sold more than they bought. The largest sold 2.5 million.

Both of the issuer's accounts close exactly: opening balance, plus what came in, minus what went out, equals the closing balance. It is the reconciliation a middle office does every day, only on a blockchain.

On 20 June at 20:33 Main Street [said](https://x.com/Main_St_Finance/status/2068432169140400252) it had "already transferred" more than $8 million to the minter. I read that as this same money. If I am right, it arrived before the collapse, not after. The last transfer was at 11:46, and I found nothing but dust going in from then until 10 July.

19 June shows the link best. At 16:22 one wallet sold 204,351 msUSD in [one transaction](https://etherscan.io/tx/0x4b827cd16a1c6698e79a0b95dec6b74e2bfcd00a31e518f8e677f365032da3c3). The issuer had $3.0 million in custody, but only $1,010 in the contract. For almost five hours, 100,000 paid between $0.97 and $0.99. At 21:05 the issuer moved $999,000 across, by 21:27 the bots had bought 521,210 msUSD, and at 22:00 the exit was back at $0.9995.

This also changes how I read the 58 burns. Webacy's [redemption post](https://www.webacy.com/blog/msusd-depeg-redemption-velocity-risk) found the two wallets and describes informed redemptions ahead of a break. But they held msUSD only for the length of one transaction. If someone was leaving early, I would look at the sellers.

## Would an alarm have helped?

Webacy's [methodology](https://docs.webacy.com/scoring-methodology) raises a `liquidity_crisis` flag when slippage passes 150 basis points. The page does not say for what trade size, so this is my version: the alarm goes off when each coin pays over 1.5% less in a 100,000 sale than in a 1,000 sale.

On msUSD it was silent for seven weeks, with a widest gap of 2.4 basis points before 7 June. It went off for three hours on 8 June, two hours on 19 June, and again on 20 June at 14:00.

An alarm that always rings is useless, so I ran it on the dollar stablecoins of similar size that had a real pool against USDC or USDT. There were five.

| Coin | Hours checked | Alarms | Widest gap (alarm at 150) |
|---|---:|---:|---:|
| AUSD | 1,584 | 0 | 0.2 bps |
| FIDD | 1,584 | 0 | 3.0 bps |
| fxUSD | 1,584 | 0 | 0.6 bps |
| NUSD | 1,584 | 0 | 34.1 bps |
| USAT | 1,545 | 0 | 1.2 bps |

**Then one of the five failed, and the alarm gave no warning.** On 13 August Neutrl, the issuer of NUSD, [paused redemptions](https://x.com/neutrl_labs/status/2087863440136147224) because of a problem with its reserves. The alarm had been silent for 1,188 more hours. The pool was emptied in [one transaction](https://etherscan.io/tx/0xd5b81165df38965fe714f87ea20cddf103e1c3e5c786ba66cb42bd48562defe8) at 11:12, fourteen minutes before the announcement.

So this alarm sees holders leaving. It does not see a hole in the reserves.

## What I would have told a desk

- **Size the position by the exit, not by the price.** Hold no more than the pools would take above $0.99.
- **Ask who is behind the depth.** From 2 to 15 June the issuer's two accounts held $24,000 between them, for 81 million coins. After that, the exit lasted as long as the top-ups did.
- **When the price returns to $1, keep the limit.** One buyer brought it back on 8 June, and one buyer can leave.
- **What would change my mind:** depth from several independent providers, or a redemption route we can use ourselves.

None of this gave a date. After 8 June, 100,000 could be sold above $0.99 at every hourly check for more than ten days. And low cash was not an alarm by itself: it had happened before, for shorter periods, and nothing broke.

## What I could not verify

- Who owns these wallets, or why they traded.
- Where the $8.0 million came from before it reached custody.
- Other routes. This covers one Uniswap V3 pool and one Balancer V3 pool on Ethereum. msUSD also existed on Sonic.
- A real false-alarm rate. Five coins and two failures are too few, and I chose msUSD because it failed.

The hourly prices are simulations: what the pools would have paid at that block, before gas, counting 1 USDC as $1. The largest real sale in the data is 470,527 msUSD, so the 1,000,000 line is the least tested.

## Check it yourself

You need Python 3 and nothing else. The scripts only read public data.

| Command | What it does |
|---|---|
| `python exit.py "2026-06-08 23:00" 100000` | one moment, one size |
| `python exit.py replay` | repeats the 640 real trades |
| `python exit.py hourly 2026-06-19` | rebuilds one day and compares it with the file |
| `python follow.py cash` | closes the issuer's two accounts and shows who was paid |
| `python follow.py all` | checks the 58 burns |
| `python follow.py TRANSACTION` | shows who paid whom in any transaction linked here |
| `python compare.py` | counts the alarms, coin by coin |
| `python compare.py NUSD 2026-08-13` | rebuilds one day of another coin |
| `python chart.py` | draws the chart |

The columns, the addresses and how I chose the five coins are in [data/README.md](data/README.md).

## Credits

[Webacy](https://www.webacy.com/blog/msusd-depeg-redemption-velocity-risk) found the two wallets. [ACai](https://r.xyz/blog/mainstreet-project-autopsy-report-msusd-and-msy-token-depeg-incident) had already described the contracts on the issuer's whitelist as flash-loan arbitrage bots, on 6 July 2026.

Andres Ramirez, December 2026
