"""Trend strategiyasi (Donchian breakout) backtesti. Faqat spot, leveragesiz.

Kirish : sham oldingi 20 kunlik eng yuqori narxdan tepada yopilsa -> keyingi sham ochilishida sotib olish
Chiqish: sham oldingi 10 kunlik eng past narxdan pastda yopilsa -> keyingi sham ochilishida sotish,
         yoki narx stopga (kirish - 3*ATR) tegsa
Hajm   : stop ishlasa kapitalning ~1 foizi yo'qoladi; bitta coinga kapitalning ko'pi bilan 50 foizi
"""
import csv, math
from datetime import datetime, timezone

SYMS = ("BTCUSDT", "ETHUSDT")
P = dict(entry=120, exit=60, atr=84, k=3.0, risk=0.01, cap=0.5, fee=0.001, slip=0.0005, start=1000.0, halt=None)
YEAR = 365.25 * 86400e3

def ms(y, m=1, d=1): return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp() * 1000)
def day(t): return datetime.fromtimestamp(t / 1000, timezone.utc).strftime("%Y-%m-%d")

def load(s):
    with open(f"data/{s}_4h.csv") as f:
        return [(int(r["time"]), *(float(r[c]) for c in ("open", "high", "low", "close"))) for r in csv.DictReader(f)]

def signals(bars, p):
    """Har bir sham uchun faqat o'sha sham yopilganda ma'lum bo'lgan qiymatlar."""
    out, trs = {}, []
    warm = max(p["entry"], p["exit"], p["atr"])
    for i, (t, o, h, l, c) in enumerate(bars):
        pc = bars[i - 1][4] if i else c
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
        if i < warm: continue
        out[t] = (c > max(b[2] for b in bars[i - p["entry"]:i]),
                  c < min(b[3] for b in bars[i - p["exit"]:i]),
                  sum(trs[i - p["atr"] + 1:i + 1]) / p["atr"])
    return out

def run(data, t0, t1, close_end=True, **kw):
    p = {**P, **kw}
    sig = {s: signals(data[s], p) for s in data}
    bars = {s: {b[0]: b for b in data[s]} for s in data}
    times = sorted({t for s in data for t in bars[s] if t0 <= t < t1})
    cash, pos, order, last = p["start"], {}, {}, {}
    curve, trades, expo, halted, events = [], [], 0.0, None, []
    say = lambda t, s, text: events.append((t, s, text))
    BAR = 4 * 3600 * 1000
    def sell(s, px, t, why):
        nonlocal cash
        q = pos.pop(s); got = q["qty"] * px * (1 - p["slip"]) * (1 - p["fee"])
        cash += got
        trades.append(dict(symbol=s, entry_date=day(q["t"]), exit_date=day(t), entry=round(q["px"], 2), exit=round(px * (1 - p["slip"]), 2),
                           cost=round(q["cost"], 2), pnl=round(got - q["cost"], 2), reason=why))
        say(t, s, f"SOTILDI {px * (1 - p['slip']):.2f} $ | sabab: {why} | natija {got - q['cost']:+.2f} $")
    for t in times:
        now = [s for s in data if t in bars[s]]
        for s in now:                                   # 1) oldingi sham signali ochilishda bajariladi
            o = bars[s][t][1]; act = order.pop(s, None)
            if act == "exit" and s in pos: sell(s, o, t, "trend tugadi")
            elif act and act != "exit" and s not in pos and not halted:
                eq = cash + sum(q["qty"] * last[x] for x, q in pos.items())
                px = o * (1 + p["slip"]); dist = p["k"] * act
                cost = min(eq * p["risk"] / dist * px, eq * p["cap"], cash)
                if cost > 10 and dist < px:
                    cash -= cost
                    pos[s] = dict(qty=cost * (1 - p["fee"]) / px, px=px, stop=px - dist, cost=cost, t=t)
                    say(t, s, f"OLINDI {px:.2f} $ | summa {cost:.2f} $ | stop {px - dist:.2f} $ | sabab: 20 kunlik cho'qqi yangilandi")
        for s in now:                                   # 2) stop; gap bo'lsa ochilish narxida
            _, o, h, l, c = bars[s][t]
            if s in pos and l <= pos[s]["stop"]: sell(s, min(o, pos[s]["stop"]), t, "stop")
            last[s] = c
        for s in now:                                   # 3) yopilishda yangi signal
            g = sig[s].get(t)
            if g and s in pos and g[1]:
                order[s] = "exit"; say(t + BAR, s, f"SIGNAL: sotish, {last[s]:.2f} $ 10 kunlik eng past narxdan tushdi")
            elif g and s not in pos and g[0] and not halted:
                order[s] = g[2]; say(t + BAR, s, f"SIGNAL: olish, {last[s]:.2f} $ 20 kunlik cho'qqidan oshdi")
        held = sum(q["qty"] * last[s] for s, q in pos.items()); eq = cash + held
        curve.append((t, eq)); expo += held / eq
        if p["halt"] and not halted and eq <= p["start"] * (1 - p["halt"]):
            halted = t; say(t + BAR, "HAMMASI", f"BOT TO'XTADI: kapital {eq:.2f} $, zarar chegarasiga yetdi")
            for s in list(pos): order[s] = "exit"
    if close_end:
        for s in list(pos): sell(s, last[s], times[-1], "davr oxiri")
        curve[-1] = (times[-1], cash)
    return dict(curve=curve, trades=trades, expo=expo / max(len(times), 1), halted=halted,
                events=events, pos=pos, order=order, cash=cash, last=last)

def hold(data, t0, t1, frac=1.0):
    """50/50 sotib olib ushlab turish; frac<1 bo'lsa qolgani naqd turadi."""
    B = {s: {b[0]: b for b in data[s] if t0 <= b[0] < t1} for s in data}
    times = sorted(set.intersection(*(set(B[s]) for s in B)))
    c = (1 - P["fee"]) * (1 - P["slip"]); each = P["start"] * frac / len(B)
    q = {s: each * c / B[s][times[0]][1] for s in B}
    cur = [(t, P["start"] * (1 - frac) + sum(q[s] * B[s][t][4] for s in B)) for t in times]
    return dict(curve=cur, trades=[], expo=frac)

def stats(r):
    c = r["curve"]; peak, dd = P["start"], 0
    for _, e in c: peak = max(peak, e); dd = max(dd, 1 - e / peak)
    yrs = (c[-1][0] - c[0][0]) / YEAR; tot = c[-1][1] / P["start"]
    w = [x["pnl"] for x in r["trades"] if x["pnl"] > 0]; l = [-x["pnl"] for x in r["trades"] if x["pnl"] <= 0]
    n = len(w) + len(l)
    return dict(final=c[-1][1], ret=tot - 1, cagr=tot ** (1 / yrs) - 1, dd=dd, n=n, win=len(w) / n if n else 0,
                pf=sum(w) / sum(l) if l else math.nan, expo=r["expo"])

def line(name, r):
    s = stats(r)
    print(f"{name:<30} {s['final']:>9.0f}$ jami {s['ret']:>8.1%} yillik {s['cagr']:>7.1%} maxDD {s['dd']:>6.1%} savdo {s['n']:>4} yutuq {s['win']:>4.0%} PF {s['pf']:>5.2f} bozorda {s['expo']:>4.0%}")

if __name__ == "__main__":
    data = {s: load(s) for s in SYMS}
    for s in SYMS:
        ts = [b[0] for b in data[s]]
        gaps = sum(b - a > 14400000 for a, b in zip(ts, ts[1:]))
        bad = sum(not (b[3] <= min(b[1], b[4]) and b[2] >= max(b[1], b[4]) and b[3] > 0) for b in data[s])
        print(s, day(ts[0]), day(ts[-1]), "sham:", len(ts), "uzilish:", gaps, "takror:", len(ts) - len(set(ts)), "buzuq:", bad)
    A, Z = ms(2018), ms(2100)
    print("\n-- Butun davr (2018 dan)")
    full = run(data, A, Z)
    line("Strategiya", full); line("Strategiya + 10% to'xtash", h := run(data, A, Z, halt=0.10))
    print("   to'xtash ishladi:", day(h["halted"]) if h["halted"] else "yo'q")
    line("Ushlab turish 50/50", hold(data, A, Z)); line("Ushlab turish, teng ulush", hold(data, A, Z, full["expo"]))
    line("Strategiya, xarajatsiz", run(data, A, Z, fee=0, slip=0)); line("Strategiya, 2x xarajat", run(data, A, Z, fee=.002, slip=.001))
    for s in SYMS: line("Faqat " + s, run({s: data[s]}, A, Z))
    print("\n-- Yillar (har yil 1000$ dan)")
    for y in range(2018, 2027):
        line(f"{y} strategiya", run(data, ms(y), ms(y + 1))); line(f"{y} ushlab turish", hold(data, ms(y), ms(y + 1)))
    print("\n-- Parametr sezgirligi (kirish/chiqish kun, stop ATR)")
    for e, x in ((10, 5), (20, 10), (30, 15), (40, 20), (55, 20)):
        for k in (2, 3, 4): line(f"{e}/{x} kun, {k} ATR", run(data, A, Z, entry=e * 6, exit=x * 6, k=k))
    with open("trades.csv", "w", newline="") as f:
        w = csv.DictWriter(f, full["trades"][0]); w.writeheader(); w.writerows(full["trades"])
    # oxirgi 2 oylik oynalar: demo davrida nima kutish mumkin
    c = full["curve"]; n = 60 * 6
    r = sorted(c[i + n][1] / c[i][1] - 1 for i in range(0, len(c) - n, 6))
    print(f"\n2 oylik oynalar: minus {sum(x < 0 for x in r)/len(r):.0%}, 5% {r[len(r)//20]:.1%}, mediana {r[len(r)//2]:.1%}, 95% {r[-len(r)//20]:.1%}")
