# Data

Times are UTC. Amounts are whole tokens unless the column says `raw`. Everything comes from public Ethereum nodes. The scripts check these files against the blockchain, but they do not collect them again from zero.

**`exit_hourly.csv`**: one row per hour, 20 April to 24 June 2026 (1,584 rows). `usdc_for_100000` is what the two pools would have paid for 100,000 msUSD at that block, splitting the order in steps of 5%. `issuer_usdc` is the USDC in the issuer's custody wallet and its redemption contract, added together.

**`compare_hourly.csv`**: the same three sales for five other coins (9,081 rows). Each number is the best single pool, not a mix of pools. Mixing could only make the gap smaller, so this does not hide any alarm. NUSD continues until 13 August, the day its pool was emptied. From 11:13:59 that day the NUSD contract blocks the pool, so the last twelve rows are quotes nobody could have used.

**`trades.csv`**: every trade in the two msUSD pools, 7 June to 20 June 12:35 (794 rows, 599 transactions). A transaction that uses both pools has two rows or more. `first_in_block` is `yes` when nothing else touched that pool earlier in the same block, so the trade can be repeated from the block before. `is_bot` marks the operator of the two bots.

**`burns.csv`**: the 58 burns by the two bots, 16 to 20 June: borrowed, burned, redeemed, repaid, kept.

**`cash.csv`**: every USDC transfer in and out of the issuer's two accounts, 15 to 20 June (109 rows). A transfer from one account to the other appears twice, once in each. The transfers of a fraction of a cent come from addresses that imitate the redemption contract (address poisoning). They stay in so the balance closes exactly. The first redemption, for $1 on 15 June, was a test and is not one of the 58.

## Addresses

The issuer's four are on its own [list of contracts](https://mainstreet-finance.gitbook.io/mainstreet.finance/technical/key-addresses). The other names are mine and describe what the address does, not who owns it.

| What it is | Address |
|---|---|
| msUSD | [`0x4ba01f22827018b4772cd326c7627fb4956a7c00`](https://etherscan.io/address/0x4ba01f22827018b4772cd326c7627fb4956a7c00) |
| Issuer: custody wallet | [`0x6580adacc5dd7328eabde0d7af257535c08dccc4`](https://etherscan.io/address/0x6580adacc5dd7328eabde0d7af257535c08dccc4) |
| Issuer: redemption contract | [`0x70c0c12fbb3acfff8e48abf027436971cf2ade14`](https://etherscan.io/address/0x70c0c12fbb3acfff8e48abf027436971cf2ade14) |
| Issuer: custodian manager | [`0x4cc94169605069ddf82c815493cf6048f1935d0a`](https://etherscan.io/address/0x4cc94169605069ddf82c815493cf6048f1935d0a) |
| Funding address, owner unknown to me | [`0xc7125da07a7110049ecc68f43bf10de4d45ca84e`](https://etherscan.io/address/0xc7125da07a7110049ecc68f43bf10de4d45ca84e) |
| Bot 1 | [`0xc94a755bce57b88177636cf03035010461e73200`](https://etherscan.io/address/0xc94a755bce57b88177636cf03035010461e73200) |
| Bot 2 | [`0xc8f8fcf1a7780935b281a00e4e997284c06bece4`](https://etherscan.io/address/0xc8f8fcf1a7780935b281a00e4e997284c06bece4) |
| Runs both bots | [`0xce57c04483ea2ff43bb4a8412cd9350cf2c169bd`](https://etherscan.io/address/0xce57c04483ea2ff43bb4a8412cd9350cf2c169bd) |
| Uniswap V3 pool | [`0x536a65800167b07b9e5cabb9088b17df3f827fb2`](https://etherscan.io/address/0x536a65800167b07b9e5cabb9088b17df3f827fb2) |
| Balancer V3 pool | [`0x111ce2a60c30f6058a57d0dbae1a39a42d998826`](https://etherscan.io/address/0x111ce2a60c30f6058a57d0dbae1a39a42d998826) |

## How I chose the five coins

The rule was fixed before looking at any result: dollar stablecoins with between half and double msUSD's supply on Ethereum on 1 June 2026 (81.3 million, from DefiLlama), and at least one direct pool against USDC or USDT, on Curve or Uniswap V3, holding $500,000 or more that day. For each coin I used every pool that passed.

- **In:** AUSD, FIDD, fxUSD, NUSD, USAT.
- **Out, no direct pool found:** cUSD, flexUSD, rwaUSDi.
- **Out, direct pools under $30,000:** DOLA, frxUSD, IUSD, MNEE, pmUSD.
- **Out, already collapsed:** deUSD. Its pool held 696,302 deUSD and $70 of USDC, so there was no exit left to measure.

I did not search other venues, such as Uniswap V4.

USAT starts on 21 April at 15:00, when its pool received its first real deposit. Before that it held less than $1,000 of USDT and any sale would have set off the alarm.
