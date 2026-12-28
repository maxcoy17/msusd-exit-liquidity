"""Follow the issuer's cash: from its custody wallet, to the redemption contract, to the bots, to the sellers.

  python follow.py cash          opening balance + in - out = closing balance, for both issuer accounts
  python follow.py all           re-checks the 58 burns in data/burns.csv against the blockchain
  python follow.py TRANSACTION   shows the USDC and msUSD movements in any transaction, with names

Uses only Python's standard library and free public Ethereum nodes. It never sends anything.
"""
import json, sys, time, urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from exit import read

NODES = ["https://rpc.mevblocker.io", "https://eth-mainnet.public.blastapi.io", "https://cloudflare-eth.com"]
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"   # "a token moved"
TOKENS = {"0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": ("USDC", 6),
          "0x4ba01f22827018b4772cd326c7627fb4956a7c00": ("msUSD", 18)}
NAMES = {"0xba12222222228d8ba445958a75a0704d566bf2c8": "Balancer (lends the flash loan)",
         "0xba1333333333a1ba1108e8412f11850a5c319ba9": "Balancer V3 pool",
         "0x536a65800167b07b9e5cabb9088b17df3f827fb2": "Uniswap V3 pool",
         "0x70c0c12fbb3acfff8e48abf027436971cf2ade14": "Main Street redemption contract",
         "0x6580adacc5dd7328eabde0d7af257535c08dccc4": "Main Street custody multisig",
         "0xc94a755bce57b88177636cf03035010461e73200": "BOT 1",
         "0xc8f8fcf1a7780935b281a00e4e997284c06bece4": "BOT 2",
         "0x0000000000000000000000000000000000000000": "burned"}
BOTS = [a for a, n in NAMES.items() if n.startswith("BOT")]
POOLS = [a for a, n in NAMES.items() if n.endswith("pool")]
FLASH_LOAN = "0x0d7d75e0"   # first digits of the event Balancer writes when it makes a flash loan
LENDER, REDEMPTION = "0xba12222222228d8ba445958a75a0704d566bf2c8", "0x70c0c12fbb3acfff8e48abf027436971cf2ade14"
CUSTODY, UNISWAP_POOL = "0x6580adacc5dd7328eabde0d7af257535c08dccc4", "0x536a65800167b07b9e5cabb9088b17df3f827fb2"
BALANCER_VAULT, BALANCER_POOL = "0xba1333333333a1ba1108e8412f11850a5c319ba9", "0x111ce2a60c30f6058a57d0dbae1a39a42d998826"


def ask(method, params):
    """Send one read-only question to a node. If it fails, try the next node."""
    for attempt in range(9):
        try:
            body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
            request = urllib.request.Request(NODES[attempt % 3], body,
                                             {"content-type": "application/json", "User-Agent": "Mozilla/5.0"})
            answer = json.loads(urllib.request.urlopen(request, timeout=8).read()).get("result")
            if answer is not None:
                return answer
        except Exception:
            pass
        time.sleep(0.5 * (attempt + 1))
    raise SystemExit("The public nodes did not answer. Wait a minute and try again.")


def receipt(tx):
    return ask("eth_getTransactionReceipt", [tx])


def movements(logs):
    """List of (token, amount, from, to) in the order they happened."""
    out = []
    for log in logs:
        if log["topics"] and log["topics"][0] == TRANSFER and log["address"] in TOKENS:
            token, decimals = TOKENS[log["address"]]
            sender, receiver = ("0x" + t[-40:] for t in log["topics"][1:3])
            out.append((token, int(log["data"], 16) / 10 ** decimals, sender, receiver))
    return out


def summary(moves):
    """What the bot borrowed, burned, got back and kept."""
    bot = next(a for m in moves for a in m[2:] if a in BOTS)
    add = lambda token, sender=None, receiver=None: sum(
        v for t, v, x, y in moves if t == token and sender in (x, None) and receiver in (y, None))
    return {"bot": NAMES[bot], "borrowed": add("USDC", LENDER, bot), "burned": add("msUSD", bot, "0x" + "0" * 40),
            "redeemed": add("USDC", REDEMPTION, bot), "repaid": add("USDC", bot, LENDER),
            "spent": sum(add("USDC", bot, p) for p in POOLS), "bought": sum(add("msUSD", p, bot) for p in POOLS),
            "kept": add("USDC", None, bot) - add("USDC", bot, None)}


def show(tx):
    moves = movements(receipt(tx)["logs"])
    print()
    for i, (token, amount, sender, receiver) in enumerate(moves, 1):
        print(f"{i}. {amount:>14,.2f} {token:<6} {NAMES.get(sender, sender)}  ->  {NAMES.get(receiver, receiver)}")
    if any(a in BOTS for m in moves for a in m[2:]):
        print("\n" + "\n".join(f"{k:>9}: {v if isinstance(v, str) else format(v, ',.2f')}" for k, v in summary(moves).items()))


def problems(row, data):
    """Every step of the story must be there. Returns the steps that are missing or do not match."""
    s = summary(movements(data["logs"]))
    same = lambda x, y: abs(x - y) < 0.01 and x > 0
    steps = {"transaction failed": data["status"] == "0x1",
             "no flash loan event": any(l["address"] == LENDER and l["topics"][0].startswith(FLASH_LOAN) for l in data["logs"]),
             "wrong bot": s["bot"] == row["bot"],
             "loan differs from file": same(s["borrowed"], float(row["borrowed"])),
             "loan not repaid": same(s["borrowed"], s["repaid"]),
             "loan not spent in a pool": same(s["borrowed"], s["spent"]),
             "bought and burned differ": same(s["bought"], s["burned"]),
             "burned and redeemed differ": same(s["burned"], s["redeemed"]),
             "burn differs from file": same(s["burned"], float(row["burned"]))}
    return s, [name for name, ok in steps.items() if not ok]


def check_all():
    rows = read("burns.csv")
    with ThreadPoolExecutor(5) as pool:
        receipts = list(pool.map(receipt, [row["tx"] for row in rows]))
    bad = kept = burned = 0
    for n, (row, data) in enumerate(zip(rows, receipts), 1):
        s, wrong = problems(row, data)
        bad, kept, burned = bad + bool(wrong), kept + s["kept"], burned + s["burned"]
        print(f"{n:>2}/{len(rows)} {row['time_utc']}  burned {s['burned']:>12,.2f}  kept {s['kept']:>7,.2f}  {', '.join(wrong) or 'ok'}")
    print(f"\n{len(rows) - bad} of {len(rows)} pass all 9 checks. {len({r['tx'] for r in rows})} different transactions.")
    print(f"Burned {burned:,.2f} msUSD. The two bots kept {kept:,.2f} USDC before gas.")


def usdc_balance(address, block):
    usdc = next(a for a, (name, _) in TOKENS.items() if name == "USDC")
    return Decimal(int(ask("eth_call", [{"to": usdc, "data": "0x70a08231" + address[2:].rjust(64, "0")}, hex(block)]), 16)) / 10 ** 6


def balancer_usdc(block):
    """Balancer keeps the coins of every pool in one vault, so we ask the vault what belongs to this pool."""
    reply = ask("eth_call", [{"to": BALANCER_VAULT, "data": "0x67e0e076" + BALANCER_POOL[2:].rjust(64, "0")}, hex(block)])
    return Decimal(int(reply[-4 * 64:-3 * 64], 16)) / 10 ** 6


def close_cash():
    """The same check a middle office does: does the money that moved explain the change in the balance?"""
    everything = read("cash.csv")
    for account, address in (("custody", CUSTODY), ("redemption contract", REDEMPTION)):
        rows = [r for r in everything if r["account"] == account]
        opening, closing = usdc_balance(address, int(rows[0]["block"]) - 1), usdc_balance(address, int(rows[-1]["block"]))
        came_in, went_out = (sum(Decimal(r[k]) for r in rows) for k in ("usdc_in", "usdc_out"))
        print(f"{account.upper()}, {rows[0]['time_utc']} to {rows[-1]['time_utc']} UTC")
        print(f"  opening {opening:>20,.6f}\n  + in    {came_in:>20,.6f}\n  - out   {went_out:>20,.6f}")
        print(f"  =       {opening + came_in - went_out:>20,.6f}\n  closing {closing:>20,.6f}")
        print(f"  differ. {opening + came_in - went_out - closing:>20,.6f}\n")
        for column, title in (("usdc_in", "received from"), ("usdc_out", "paid to")):
            total = defaultdict(Decimal)
            for r in rows:
                total[r["counterparty"]] += Decimal(r[column])
            for name, amount in sorted(total.items(), key=lambda item: -item[1]):
                if amount:
                    print(f"  {title} {name:<32}{amount:>18,.2f}")
        print()
    sellers(everything)


def sellers(everything):
    """The other side of the bots' purchases. From the issuer's first transfer to the redemption contract until the last burn."""
    first = next(r for r in everything if r["account"] == "redemption contract" and r["counterparty"] == "custody")
    last = [r for r in everything if r["counterparty"].startswith("BOT")][-1]
    start, end = int(first["block"]), int(last["block"])
    sold, bots = defaultdict(Decimal), Decimal(0)
    for t in read("trades.csv"):
        if start <= int(t["block"]) <= end:
            amount = Decimal(t["msusd"]) * (1 if t["side"] == "sell" else -1)
            if t["is_bot"] == "yes":
                bots -= amount
            else:
                sold[t["wallet"]] += amount
    print(f"THE TWO POOLS, {first['time_utc']} to {last['time_utc']} UTC")
    print(f"  USDC in both pools at the start {usdc_balance(UNISWAP_POOL, start) + balancer_usdc(start):>16,.2f}")
    print(f"  USDC in both pools at the end   {usdc_balance(UNISWAP_POOL, end) + balancer_usdc(end):>16,.2f}")
    print(f"  msUSD everybody else sold       {sum(sold.values()):>16,.2f}   sales minus purchases")
    print(f"  msUSD the bots bought           {bots:>16,.2f}")
    print(f"  {sum(v > 1 for v in sold.values())} wallets sold over 1 msUSD more than they bought. The largest: {max(sold.values()):,.0f}.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
    elif sys.argv[1] == "all":
        check_all()
    elif sys.argv[1] == "cash":
        close_cash()
    else:
        show(sys.argv[1])
