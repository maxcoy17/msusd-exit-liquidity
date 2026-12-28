"""What would the pools have paid for your msUSD at a given moment?

  python exit.py "2026-06-08 21:00" 100000   one question: that minute (UTC), that amount
  python exit.py replay                      repeats every real trade in data/trades.csv and compares
  python exit.py hourly 2026-06-08           rebuilds that day and compares it with data/exit_hourly.csv

It asks the two pools that carried almost all msUSD trading on Ethereum, using the state of the
blockchain at that moment. It is a simulation: nothing is sent and nothing is sold.
"""
import csv, json, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

NODES = ["https://eth-mainnet.public.blastapi.io", "https://rpc.mevblocker.io"]
MSUSD, USDC = "4ba01f22827018b4772cd326c7627fb4956a7c00", "a0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
UNISWAP_QUOTER = "0x61ffe014ba17989e743c5f6cb21bf9697530b21e"
BALANCER_ROUTER = "0xae563e3f8219521950555f5962419c8919758ea2"
BALANCER_POOL = "111ce2a60c30f6058a57d0dbae1a39a42d998826"
ISSUER = ["6580adacc5dd7328eabde0d7af257535c08dccc4", "70c0c12fbb3acfff8e48abf027436971cf2ade14"]   # custody, redemption contract
STEPS = 20                              # an order is split between the pools in steps of 5%
SIZES = [1_000, 100_000, 1_000_000]     # a small holder, a desk, a fund


def read(name):
    """The rows of a file in data/, wherever you run the script from."""
    with open(Path(__file__).parent / "data" / name, encoding="utf8") as file:
        return list(csv.DictReader(file))


def word(value):
    """Ethereum reads every number or address as 64 hexadecimal digits."""
    return f"{value:064x}" if isinstance(value, int) else value.rjust(64, "0")


def uniswap(raw, sell=MSUSD, buy=USDC):
    return {"to": UNISWAP_QUOTER, "data": "0xc6a5026a" + word(sell) + word(buy) + word(raw) + word(100) + word(0)}


def balancer(raw, sell=MSUSD, buy=USDC):
    return {"from": "0x" + "0" * 40, "to": BALANCER_ROUTER, "data": "0x3ebc54e5" + word(BALANCER_POOL) + word(sell)
            + word(buy) + word(raw) + word(0) + word(192) + word(0)}


def post(node, body):
    request = urllib.request.Request(node, json.dumps(body).encode(),
                                     {"content-type": "application/json", "User-Agent": "Mozilla/5.0"})
    return json.loads(urllib.request.urlopen(request, timeout=8).read())


def ask_many(questions):
    """Send many read-only questions. Each is (method, params). An unanswered question is never treated as zero."""
    answers = {}

    def send(job):
        node, ids = job
        try:
            body = [{"jsonrpc": "2.0", "id": i, "method": questions[i][0], "params": questions[i][1]} for i in ids]
            found = []
            for r in post(NODES[node % 2], body):
                if r.get("result"):
                    found.append((r["id"], r["result"]))
                elif "revert" in json.dumps(r.get("error", "")).lower():
                    found.append((r["id"], None))        # the pool itself refused: it cannot fill that amount
            return found
        except Exception:
            time.sleep(2)
            return []

    for attempt in range(30):
        missing = [i for i in range(len(questions)) if i not in answers]
        if not missing:
            return [answers[i] for i in range(len(questions))]
        jobs = [(n + attempt, missing[k:k + 40]) for n, k in enumerate(range(0, len(missing), 40))]
        with ThreadPoolExecutor(5) as pool:
            for found in pool.map(send, jobs):
                answers.update(found)
    raise SystemExit("The public nodes did not answer. Wait a minute and try again.")


def quotes(calls):
    """Each call is (pool question, block). Returns raw units, or 0 if the pool said it cannot fill that amount."""
    replies = ask_many([("eth_call", [call, hex(block)]) for call, block in calls])
    return [int(r[2:66], 16) if r else 0 for r in replies]


def blocks_at(moments):
    """The last block at or before each moment. Blocks are 12 seconds apart, more when one is skipped."""
    stamps = [int(m.replace(tzinfo=timezone.utc).timestamp()) for m in moments]
    guess = [25_261_799 + (s - 1_780_790_400) // 12 for s in stamps]
    for _ in range(40):
        pairs = ask_many([("eth_getBlockByNumber", [hex(g + k), False]) for g in guess for k in (0, 1)])
        times = [int(b["timestamp"], 16) for b in pairs]
        done = True
        for i, s in enumerate(stamps):
            this, following = times[2 * i], times[2 * i + 1]
            if this > s:
                guess[i] -= (this - s + 11) // 12
                done = False
            elif following <= s:
                guess[i] += (s - following) // 12 + 1
                done = False
        if done:
            return guess
    raise SystemExit("Could not find the exact block.")


def best_exit(orders):
    """For each (amount, block): the most USDC the two pools would have paid together.
    An order up to 1,000 goes whole to the better pool. A larger one is split in steps of 5%.
    If a pool refuses its part, that split does not count: the order would not be sold whole."""
    calls, result, k = [], [], 0
    steps = [1 if amount <= 1_000 else STEPS for amount, _ in orders]
    for (amount, block), n in zip(orders, steps):
        for i in range(1, n + 1):
            part = amount * 10 ** 18 * i // n
            calls += [(uniswap(part), block), (balancer(part), block)]
    paid = quotes(calls)
    for n in steps:
        uni, bal = [0] + paid[k:k + 2 * n:2], [0] + paid[k + 1:k + 2 * n:2]
        whole = [uni[i] + bal[n - i] for i in range(n + 1) if (i == 0 or uni[i]) and (i == n or bal[n - i])]
        result.append(max(whole, default=0) / 10 ** 6)
        k += 2 * n
    return result


def issuer_cash(blocks):
    """USDC in the issuer's custody wallet and its redemption contract, added together, at each block."""
    questions = [("eth_call", [{"to": "0x" + USDC, "data": "0x70a08231" + word(who)}, hex(b)]) for b in blocks for who in ISSUER]
    found = [int(r, 16) / 10 ** 6 for r in ask_many(questions)]
    return [custody + contract for custody, contract in zip(found[::2], found[1::2])]


def replay():
    """Ask the pool about each real trade one block earlier. Does the simulation match what was really paid?"""
    rows = [r for r in read("trades.csv") if r["first_in_block"] == "yes"]
    calls = []
    for r in rows:
        ask = uniswap if r["pool"] == "Uniswap V3" else balancer
        selling = r["side"] == "sell"
        raw = int(r["raw_in"])
        calls.append((ask(raw) if selling else ask(raw, USDC, MSUSD), int(r["block"]) - 1))
    exact = close = 0
    for r, quoted in zip(rows, quotes(calls)):
        real = int(r["raw_out"])
        exact += quoted == real
        close += abs(quoted - real) <= real / 10_000
        if abs(quoted - real) > real / 10_000:
            print(f"{r['time_utc']} {r['pool']} {r['side']}: real {real}, simulated {quoted}  {r['tx']}")
    print(f"{len(rows)} real trades repeated. {exact} match to the last digit, {close} within 0.01%.")


def hourly(day):
    """Ask again for the 24 hours of one day. Any difference with the file is printed."""
    saved = {r["time_utc"]: r for r in read("exit_hourly.csv")}
    if f"{day} 00:00" not in saved:
        raise SystemExit("The file covers 2026-04-20 to 2026-06-24. Pick a day in between.")
    hours = [datetime.strptime(day, "%Y-%m-%d") + timedelta(hours=h) for h in range(24)]
    blocks, same = blocks_at(hours), 0
    paid, cash = best_exit([(size, block) for block in blocks for size in SIZES]), issuer_cash(blocks)
    for n, (hour, block) in enumerate(zip(hours, blocks)):
        row, new = saved[hour.strftime("%Y-%m-%d %H:%M")], paid[3 * n:3 * n + 3]
        ok = int(row["block"]) == block and all(f"{v:.2f}" == row[f"usdc_for_{s}"] for v, s in zip(new, SIZES))
        ok = ok and f"{cash[n]:.2f}" == row["issuer_usdc"]
        same += ok
        print(row["time_utc"], "  ".join(f"{s:,}: ${v / s:.4f}" for v, s in zip(new, SIZES)), f" issuer cash: ${cash[n]:,.0f}",
              "ok" if ok else "DIFFERENT")
    print(f"{same} of 24 hours match the file.")


if __name__ == "__main__":
    if sys.argv[1:] == ["replay"]:
        replay()
    elif len(sys.argv) == 3 and sys.argv[1] == "hourly":
        hourly(sys.argv[2])
    elif len(sys.argv) == 3:
        moment, amount = datetime.strptime(sys.argv[1], "%Y-%m-%d %H:%M"), int(sys.argv[2])
        block = blocks_at([moment])[0]
        usdc = best_exit([(amount, block)])[0]
        print(f"{sys.argv[1]} UTC (block {block}): {amount:,} msUSD would have paid {usdc:,.2f} USDC, or ${usdc / amount:.4f} each")
    else:
        print(__doc__)
