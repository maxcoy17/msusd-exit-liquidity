"""Draws chart.svg from data/exit_hourly.csv and data/burns.csv.   python chart.py"""
from datetime import datetime
from pathlib import Path
from exit import read

FROM, TO = "2026-06-07 00:00", "2026-06-22 00:00"
LINES = [("usdc_for_1000", 1_000, "1,000 msUSD", "#257de0"),
         ("usdc_for_100000", 100_000, "100,000 msUSD", "#f47230"),
         ("usdc_for_1000000", 1_000_000, "1,000,000 msUSD", "#00b894")]
W, H, LEFT, RIGHT = 960, 640, 58, 28
PRICE, PAID = (100, 420), (490, 590)      # top and bottom of each panel, in pixels
INK, SOFT, GRID = "#191919", "#666666", "#e6e6e6"

when = lambda s: datetime.strptime(s, "%Y-%m-%d %H:%M")
start, span = when(FROM), (when(TO) - when(FROM)).total_seconds()
x = lambda s: LEFT + (when(s) - start).total_seconds() / span * (W - LEFT - RIGHT)
price = lambda p: PRICE[0] + (1.05 - p) / 1.05 * (PRICE[1] - PRICE[0])
paid = lambda m: PAID[1] - m / 9 * (PAID[1] - PAID[0])
text = lambda px, py, s, size=13, fill=SOFT, more="": f'<text x="{px:.1f}" y="{py:.1f}" font-size="{size}" fill="{fill}" {more}>{s}</text>'
line = lambda x1, y1, x2, y2, color=GRID, more="": f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" {more}/>'

hours = [r for r in read("exit_hourly.csv") if FROM <= r["time_utc"] <= TO]
burns = read("burns.csv")
last_burn = burns[-1]["time_utc"]

out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Segoe UI, Helvetica, Arial, sans-serif" role="img" '
       'aria-label="Top: USDC received per msUSD for three order sizes, hourly, 7 to 21 June 2026. '
       'Bottom: USDC the redemption contract had paid to two bots, which stops at 8.02 million on 20 June.">',
       f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
       text(22, 28, "What each msUSD would have paid, by size of the sale", 19, INK, 'font-weight="600"'),
       text(22, 49, "USDC received per msUSD in the two main Ethereum pools, every hour, June 2026 (UTC)")]
for n, (_, _, label, color) in enumerate(LINES):
    out += [line(22 + n * 160, 72, 44 + n * 160, 72, color, 'stroke-width="3" stroke-linecap="round"'), text(51 + n * 160, 77, label, 13, INK)]
for p in (0, 0.25, 0.5, 0.75, 1):
    out += [line(LEFT, price(p), W - RIGHT, price(p)), text(LEFT - 8, price(p) + 4, f"${p:.2f}", 12, SOFT, 'text-anchor="end"')]
out.append(text(22, PAID[0] - 20, "USDC the issuer's redemption contract had paid to the two bots, running total", 14, INK, 'font-weight="600"'))
for m in (0, 4, 8):
    out += [line(LEFT, paid(m), W - RIGHT, paid(m)), text(LEFT - 8, paid(m) + 4, f"${m}M" if m else "0", 12, SOFT, 'text-anchor="end"')]
for day in range(7, 23, 2):
    out.append(text(x(f"2026-06-{day:02d} 00:00"), PAID[1] + 22, f"{day} June", 12, SOFT, 'text-anchor="middle"'))

out.append(line(x(last_burn), PRICE[0], x(last_burn), PAID[1], INK, 'stroke-dasharray="3 4"'))
for column, size, _, color in reversed(LINES):
    path = " ".join(f"{x(r['time_utc']):.1f},{price(float(r[column]) / size):.1f}" for r in hours)
    out.append(f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')

total, steps = 0, [(x(FROM), paid(0))]
for b in burns:
    steps.append((x(b["time_utc"]), paid(total / 1e6)))
    total += float(b["redeemed"])
    steps.append((x(b["time_utc"]), paid(total / 1e6)))
steps.append((x(TO), paid(total / 1e6)))
path = " ".join(f"{a:.1f},{b:.1f}" for a, b in steps)
out += [f'<polygon points="{path} {x(TO):.1f},{paid(0):.1f}" fill="#6a4ce2" fill-opacity="0.12"/>',
        f'<polyline points="{path}" fill="none" stroke="#6a4ce2" stroke-width="2" stroke-linejoin="round"/>']

for moment, p, side, title, detail in [("2026-06-09 00:00", 0.13, "start", "8 June", "one wallet sells 518,705"),
                                       ("2026-06-19 14:00", 0.13, "end", "19 June", "one wallet sells 204,351"),
                                       (last_burn, 0.72, "start", "20 June, 12:34", "last payment")]:
    px = x(moment) + (12 if side == "start" else -12)
    out += [text(px, price(p), title, 13, INK, f'font-weight="600" text-anchor="{side}"'), text(px, price(p) + 17, detail, 12, SOFT, f'text-anchor="{side}"')]
out.append(text(x("2026-06-16 00:00") - 12, paid(5.6), "$8.02 million in 58 payments", 12, SOFT, 'text-anchor="end"'))
(Path(__file__).parent / "chart.svg").write_bytes(("\n".join(out + ["</svg>"]) + "\n").encode())
print(f"chart.svg written: {len(hours)} hours, {len(burns)} burns, {total:,.2f} USDC")
