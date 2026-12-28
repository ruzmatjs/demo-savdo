"""Backtest natijasini tekshirish. Ishlatish: python checks.py lookahead|delay|top|random|source"""
import sys, json, random, urllib.request
import backtest as b
data = {s: b.load(s) for s in b.SYMS}
A, Z = b.ms(2018), b.ms(2100)
_sig = b.signals; _c = {}
def cached(bars, p):
    k = (id(bars), p["entry"], p["exit"], p["atr"])
    if k not in _c: _c[k] = _sig(bars, p)
    return _c[k]
b.signals = cached
key = lambda x: (x["symbol"], x["entry_date"], x["exit_date"], x["entry"], x["exit"], x["pnl"])

def lookahead():
    b.signals = _sig  # keshsiz: id() qayta ishlatilishi natijani buzadi
    full = b.run(data, A, Z)
    for y, m in ((2020, 5), (2022, 2), (2024, 8), (2026, 3)):
        T = b.ms(y, m)
        cut = b.run({s: [x for x in data[s] if x[0] < T] for s in data}, A, Z)
        got = [key(x) for x in cut["trades"] if x["reason"] != "davr oxiri"]
        print("lookahead", b.day(T), "savdolar bir xil:", got == [key(x) for x in full["trades"]][:len(got)], len(got),
              "kapital bir xil:", cut["curve"][:-1] == full["curve"][:len(cut["curve"]) - 1])

def delay():
    for d in (1, 3, 6):
        def late(bars, p, d=d):
            g = cached(bars, p); t = [x[0] for x in bars]
            return {t[i]: g[t[i - d]] for i in range(d, len(t)) if t[i - d] in g}
        b.signals = late; b.line(f"Signal {d*4} soat kech", b.run(data, A, Z)); b.signals = cached

def top():
    r = b.run(data, A, Z); tr = sorted(r["trades"], key=lambda x: -x["pnl"]); tot = sum(x["pnl"] for x in tr)
    print("jami foyda", round(tot), "| eng yaxshi 5 ta", round(sum(x["pnl"] for x in tr[:5])), "| 10 ta", round(sum(x["pnl"] for x in tr[:10])))
    for x in tr[:5]: print("  ", x)
    run = worst = 0
    for x in r["trades"]: run = run + 1 if x["pnl"] <= 0 else 0; worst = max(worst, run)
    print("ketma-ket zarar:", worst, "| stop bilan yopilgan:", sum(x["reason"] == "stop" for x in tr))
    pk, first = 0, None
    for t, e in r["curve"]:
        pk = max(pk, e)
        if not first and e <= pk * .9: first = b.day(t)
    print("cho'qqidan 10% pasayish birinchi marta:", first, "| eng past kapital:", round(min(e for _, e in r["curve"])))

def rnd():
    real = b.stats(b.run(data, A, Z)); res = []
    n = {s: len([x for x in b.run(data, A, Z)["trades"] if x["symbol"] == s]) for s in data}
    for seed in range(60):
        R = random.Random(seed)
        def rs(bars, p):
            g = cached(bars, p); s = next(k for k in data if data[k] is bars)
            pr = n[s] / (len(g) * .8)
            return {t: (R.random() < pr, v[1], v[2]) for t, v in g.items()}
        b.signals = rs; x = b.stats(b.run(data, A, Z)); res.append((x["cagr"], x["n"]))
    b.signals = cached; c = sorted(x[0] for x in res)
    print(f"tasodifiy kirish x60: mediana yillik {c[30]:.1%}, eng yaxshi {c[-1]:.1%}, o'rtacha savdo {sum(x[1] for x in res)/60:.0f}; strategiyadan yaxshi: {sum(x > real['cagr'] for x in c)}/60")

def source():
    for s, k in (("BTCUSDT", "btcusd"), ("ETHUSDT", "ethusd")):
        d = {x[0]: x[4] for x in data[s]}; diffs = []
        for y in (2018, 2020, 2022, 2024, 2026):
            u = f"https://www.bitstamp.net/api/v2/ohlc/{k}/?step=14400&limit=1000&start={b.ms(y, 3)//1000}"
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as f:
                diffs += [abs(float(c["close"]) / d[t] - 1) for c in json.load(f)["data"]["ohlc"] if (t := int(c["timestamp"]) * 1000) in d]
        diffs.sort(); print("Bitstamp bilan farq", s, "sham:", len(diffs), f"mediana {diffs[len(diffs)//2]:.2%}, 99% {diffs[len(diffs)*99//100]:.2%}, eng katta {diffs[-1]:.2%}")

dict(lookahead=lookahead, delay=delay, top=top, random=rnd, source=source)[sys.argv[1]]()
