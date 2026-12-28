"""Does the same alarm go off on stablecoins that were fine?

  python compare.py                     counts the alarms, coin by coin, from the files in data/
  python compare.py fxUSD 2026-06-08    asks the blockchain again for that coin and day, and compares with the file

The alarm: selling 100,000 pays over 1.5% less per coin than selling 1,000 in the same block.
"""
import sys
from datetime import datetime, timedelta
from exit import SIZES, USDC, blocks_at, quotes, read, uniswap, word

ALARM = 150                             # basis points: 150 = 1.5%
START, END = "2026-04-20 00:00", "2026-06-25 00:00"
USDT = "dac17f958d2ee523a2206206994597c13d831ec7"
COINS = {"AUSD": ("00000000efe302beaa2b3e6e1b18d08d69a9012a", 6), "FIDD": ("7c135549504245b5eae64fc0e99fa5ebabb8e35d", 18),
         "fxUSD": ("085780639cc2cacd35e474e71f4d000e2405d8f6", 18), "NUSD": ("e556aba6fe6036275ec1f87eda296be72c811bce", 18),
         "USAT": ("07041776f5007aca2a54844f50503a18a72a8b68", 6)}


def curve(pool, coin_position):
    """A Curve pool numbers its two coins 0 and 1. We sell the coin and take the other one."""
    return lambda raw: {"to": "0x" + pool, "data": "0x5e0d443f" + word(coin_position) + word(1 - coin_position) + word(raw)}


# Every direct pool against USDC or USDT that held $500,000 or more on 1 June 2026.
POOLS = {"AUSD": [curve("e79c1c7e24755574438a26d5e062ad2626c04662", 1), lambda raw: uniswap(raw, COINS["AUSD"][0], USDC)],
         "FIDD": [curve("e47e8ced9d94aa43c922627782e29b41a93202af", 0), lambda raw: uniswap(raw, COINS["FIDD"][0], USDC),
                  curve("8273cb2cf9af3228fd14af25b5b1de2a9676c372", 0), lambda raw: uniswap(raw, COINS["FIDD"][0], USDT)],
         "fxUSD": [curve("5018be882dcce5e3f2f3b0913ae2096b9b3fb61f", 1)],
         "NUSD": [curve("7e19f0253a564e026c63eeaa9338d6dbddef3b09", 0)],
         "USAT": [curve("0bdb2c3af83ee1d3196fa64d3162e54624b5f6b0", 0)]}


def gap(row):
    """How much less each coin pays in a 100,000 sale than in a 1,000 sale, in basis points."""
    small, large = float(row["usdc_for_1000"]) / 1_000, float(row["usdc_for_100000"]) / 100_000
    return 10_000 * (1 - large / small)


def table():
    data = {"msUSD": read("exit_hourly.csv")}
    for row in read("compare_hourly.csv"):
        data.setdefault(row["coin"], []).append(row)
    print(f"{'coin':<7}{'hours':>7}{'alarms':>8}{'widest gap':>13}{'worst 100,000':>16}   first alarm")
    for coin, rows in data.items():
        rows = [r for r in rows if START <= r["time_utc"] < END]
        alarms = [r["time_utc"] for r in rows if gap(r) > ALARM]
        worst = min(float(r["usdc_for_100000"]) for r in rows) / 100_000
        print(f"{coin:<7}{len(rows):>7,}{len(alarms):>8}{max(map(gap, rows)):>9,.1f} bps{worst:>16.4f}   {alarms[0] if alarms else '-'}")
    later = [r for r in data["NUSD"] if r["time_utc"] >= END]
    first = next(r["time_utc"] for r in later if gap(r) > ALARM)
    quiet = sum(r["time_utc"] < first for r in later)
    print(f"\nNUSD afterwards: {quiet:,} more hours without an alarm. First alarm on {first}.")


def rebuild(coin, day):
    saved = {r["time_utc"]: r for r in read("compare_hourly.csv") if r["coin"] == coin}
    hours = [datetime.strptime(day, "%Y-%m-%d") + timedelta(hours=h) for h in range(24)]
    hours = [h for h in hours if h.strftime("%Y-%m-%d %H:%M") in saved]
    if not hours:
        raise SystemExit(f"The file has no {coin} rows for that day. It covers {min(saved)[:10]} to {max(saved)[:10]}.")
    pools, unit, same = POOLS[coin], 10 ** COINS[coin][1], 0
    paid = quotes([(pool(size * unit), block) for block in blocks_at(hours) for size in SIZES for pool in pools])
    for hour in hours:
        row, new = saved[hour.strftime("%Y-%m-%d %H:%M")], []
        for _ in SIZES:                 # the best pool for each size, never a mix of pools
            new.append(max(paid[:len(pools)]) / 10 ** 6)
            paid = paid[len(pools):]
        ok = all(f"{v:.2f}" == row[f"usdc_for_{s}"] for v, s in zip(new, SIZES))
        same += ok
        print(row["time_utc"], "  ".join(f"{s:,}: ${v / s:.4f}" for v, s in zip(new, SIZES)), "ok" if ok else "DIFFERENT")
    print(f"{same} of {len(hours)} hours match the file.")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] in COINS:
        rebuild(sys.argv[1], sys.argv[2])
    elif len(sys.argv) == 1:
        table()
    else:
        print(__doc__)
