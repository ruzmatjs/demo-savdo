"""Demo bot: virtual pul, real narxlar. Birjaga ulanmaydi, order yubormaydi, API kalit so'ramaydi.

python bot.py         - doimiy ishlaydi, har 4 soatlik sham yopilgach tekshiradi
python bot.py once    - bir marta tekshirib chiqadi

Har safar demo boshidan beri barcha shamlar backtest.py dagi qoidalar bilan qayta hisoblanadi,
shuning uchun kompyuter o'chiq turgan vaqt ham o'z-o'zidan to'ldiriladi.
"""
import csv, json, os, sys, time
from datetime import datetime
import backtest as b
import page
from download import fetch

BAR = 4 * 3600 * 1000
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo")
RULES = {**b.P, "halt": 0.10}
when = lambda t: datetime.fromtimestamp(t / 1000).strftime("%Y-%m-%d %H:%M")

def write(name, text):
    path = os.path.join(DIR, name)
    with open(path + ".tmp", "w", encoding="utf-8", newline="") as f: f.write(text)
    os.replace(path + ".tmp", path)

def config():
    path = os.path.join(DIR, "sozlama.json")
    if not os.path.exists(path):
        os.makedirs(DIR, exist_ok=True)
        start = (int(time.time() * 1000) // BAR + 1) * BAR      # keyingi yangi shamdan boshlanadi
        write("sozlama.json", json.dumps(dict(start=start, rules=RULES), indent=1))
    with open(path, encoding="utf-8") as f: return json.load(f)

def update(start):
    """Saqlangan shamlarga faqat yangi yopilganlarini qo'shadi."""
    data = {}
    for s in b.SYMS:
        path = os.path.join(DIR, s + ".json"); old = []
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f: old = json.load(f)
        new = fetch(s, old[-1][0] + 1 if old else start - 300 * BAR)
        rows = old + [[r[0], *map(float, r[1:5])] for r in new]
        if new: write(s + ".json", json.dumps(rows))
        data[s] = rows
    end = min(data[s][-1][0] for s in data)                     # ikkala coin bir xil shamgacha
    return {s: [r for r in data[s] if r[0] <= end] for s in data}

def history():
    """Tarixiy sinov (bir marta hisoblanib, tarix.json ga saqlanadi)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "tarix.json")
    if not os.path.exists(path):
        try: full = {s: b.load(s) for s in b.SYMS}
        except OSError: return None
        c, h = b.run(full, b.ms(2018), b.ms(2100))["curve"], dict(b.hold(full, b.ms(2018), b.ms(2100))["curve"]); ys = []
        for y in range(2018, 2027):
            a, z = b.stats(b.run(full, b.ms(y), b.ms(y + 1))), b.stats(b.hold(full, b.ms(y), b.ms(y + 1))); ys.append((y, a["ret"], z["ret"], a["dd"]))
        with open(path, "w") as f: json.dump(dict(curve=[(t, round(e, 1), round(h[t], 1)) for t, e in c[::42] + c[-1:] if t in h], years=ys), f)
    with open(path) as f: return json.load(f)

def report(cfg, data):
    p, t0 = cfg["rules"], cfg["start"]
    r = b.run(data, t0, b.ms(2100), close_end=False, **p)
    eq = r["curve"][-1][1] if r["curve"] else p["start"]
    end = data[b.SYMS[0]][-1][0] + BAR
    L = ["# Demo bot holati", "", f"- Narxlar shu vaqtgacha: {when(end)}", f"- Demo boshlangan: {when(t0)}",
         f"- Virtual kapital: **{eq:.2f} $** ({eq / p['start'] - 1:+.2%})", f"- Naqd: {r['cash']:.2f} $",
         f"- Yopilgan savdolar: {len(r['trades'])}",
         f"- Holat: {'TO`XTAGAN (10% zarar chegarasi)' if r['halted'] else 'ishlayapti'}", "", "## Coinlar", ""]
    for s in b.SYMS:
        bars = data[s]; c = bars[-1][4]; q = r["pos"].get(s); o = r["order"].get(s)
        if q: L.append(f"- **{s}** {c:.2f} $: ochiq savdo, kirish {q['px']:.2f} $, stop {q['stop']:.2f} $, hozirgi qiymati {q['qty'] * c:.2f} $")
        else:
            top = max(x[2] for x in bars[-p["entry"]:])
            L.append(f"- **{s}** {c:.2f} $: savdo yo'q, {top:.2f} $ dan tepada yopilsa oladi ({top / c - 1:+.1%})")
        if o: L.append("  - keyingi shamda " + ("sotadi" if o == "exit" else "oladi"))
    write("holat.md", "\n".join(L) + "\n")
    write("jurnal.txt", "".join(f"{when(t)}  {s}  {x}\n" for t, s, x in r["events"]) or "Hali savdo yoki signal yo'q.\n")
    head = ["symbol", "entry_date", "exit_date", "entry", "exit", "cost", "pnl", "reason"]
    write("savdolar.csv", "\n".join(",".join(str(x[h]) for h in head) for x in [dict(zip(head, head)), *r["trades"]]) + "\n")
    name = lambda s: s.replace("USDT", "")
    held = {t: e for t, e in b.hold(data, t0, b.ms(2100))["curve"]} if r["curve"] else {}
    def info(s):
        B, q = data[s], r["pos"].get(s); atr = sum(max(x[2] - x[3], abs(x[2] - y[4]), abs(x[3] - y[4])) for y, x in zip(B[-85:], B[-84:])) / 84
        marks = [(t, "OLINDI" in x, float(x.split()[1])) for t, k, x in r["events"] if k == s and x.startswith(("OLINDI", "SOTILDI"))]
        return dict(name=name(s), price=B[-1][4], end=end, bars=B[-300:], marks=marks, order=r["order"].get(s), vol=atr * 6 ** .5 / B[-1][4],
                    level=max(x[2] for x in B[-p["entry"]:]), exit=min(x[3] for x in B[-p["exit"]:]),
                    pos=q and dict(px=q["px"], stop=q["stop"], cost=q["cost"], t=q["t"], value=q["qty"] * B[-1][4]))
    write("sahifa.html", page.build(dict(
        start=t0, end=end, capital=p["start"], halt=p["halt"], halted=bool(r["halted"]), eq=eq, cash=r["cash"], window=(-.046, .265), history=history(),
        curve=[(t0, p["start"], p["start"])] + [(t + BAR, round(e, 2), round(held[t], 2)) for t, e in r["curve"] if t in held] if r["curve"] else [],
        trades=[{**x, "name": name(x["symbol"])} for x in r["trades"]], events=[(t, name(s), x) for t, s, x in r["events"]],
        coins=[info(s) for s in b.SYMS])))
    return f"kapital {eq:.2f} $, ochiq savdo {len(r['pos'])}, yopilgan {len(r['trades'])}, narxlar {when(end)} gacha"

def main(once):
    cfg = config()
    while True:
        try:
            print(when(time.time() * 1000), report(cfg, update(cfg["start"])), flush=True)
            nxt = (time.time() * 1000 // BAR + 1) * BAR / 1000 + 60
        except (OSError, ValueError) as e:                      # internet yoki API xatosi: 5 daqiqadan keyin qayta
            print(when(time.time() * 1000), "XATO, qayta urinaman:", repr(e), flush=True)
            if once: sys.exit(1)
            nxt = time.time() + 300
        if once: return
        while time.time() < nxt: time.sleep(min(60, max(1, nxt - time.time())))  # uyqudan keyin ham kechikmaydi

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main("once" in sys.argv[1:])
