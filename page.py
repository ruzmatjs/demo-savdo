"""Demo bot sahifasi. Hamma grafik Python'da SVG qilib chiziladi: skript ishlamasa ham sahifa to'liq ko'rinadi.
Ko'rinishi tez/uslub.css da (tez demo sahifasi bilan umumiy), sahifaga shu yerda qo'shiladi."""
import json, math, os, re
from datetime import datetime
from html import escape as esc

BAR = 4 * 3600 * 1000; DAY = 86400000; DAYS = 62
def asset(n):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tez", n), encoding="utf-8") as f: return f.read()
dt = lambda t, f="%d.%m.%Y %H:%M": datetime.fromtimestamp(t / 1000).strftime(f)
def num(v, n=2):
    x = f"{abs(v):,.{n}f}"
    return ("−" if v < 0 and x.strip("0.,") else "") + x.replace(",", "\u00a0").replace(".", ",")
usd = lambda v, n=2: num(v, n) + "\u00a0$"
sg = lambda v: ("+" if v >= .005 else "") + usd(v)
pct = lambda v, n=1: ("+" if v * 100 >= .5 * 10 ** -n else "") + num(v * 100, n) + "%"
cls = lambda v: "up" if v >= .005 else "down" if v <= -.005 else ""      # pul
pcls = lambda v: "up" if v >= .0005 else "down" if v <= -.0005 else ""    # foiz
join = lambda x: " va ".join(x)

def ticks(lo, hi, n=4):
    raw = (hi - lo) / n; m = 10 ** math.floor(math.log10(raw)); st = next(x * m for x in (1, 2, 2.5, 5, 10) if x * m >= raw * .999)
    v = math.ceil(lo / st) * st; out = []
    while v <= hi: out.append(v); v += st
    return out, 0 if st >= 1 else 2

class Plot:
    """O'q, to'r va kursor uchun ma'lumot. Kompyuter va telefon uchun alohida o'lchamda chiziladi."""
    def __init__(s, W, H, t0, t1, lo, hi, label, right=62, log=False):
        s.W, s.H, s.t0, s.t1, s.R, s.T, s.B, s.log, s.label = W, H, t0, max(t1, t0 + 1), right, 10, 26, log, label
        s.f = math.log if log else (lambda v: v); s.lo, s.hi, s.o, s.tip, s.attr = s.f(lo), s.f(hi), [], [], ""
    def x(s, t): return 4 + (t - s.t0) / (s.t1 - s.t0) * (s.W - s.R - 8)
    def y(s, v): return s.T + (s.hi - s.f(v)) / (s.hi - s.lo) * (s.H - s.T - s.B)
    def add(s, x): s.o.append(x)
    def grid(s, vals, nd=0):
        for v in vals: s.add(f'<line class="g" x1="0" x2="{s.W-s.R}" y1="{s.y(v):.1f}" y2="{s.y(v):.1f}"/><text x="{s.W-s.R+6}" y="{s.y(v)+4:.1f}">{num(v, nd)}</text>')
    def dates(s, n, f="%d.%m"):
        prev = ""
        for i in range(n + 1):
            t = s.t0 + (s.t1 - s.t0) * i / n; tx = dt(t, f)
            if tx != prev: s.add(f'<text x="{s.x(t):.1f}" y="{s.H-7}" text-anchor="{"start" if i == 0 else "end" if i == n else "middle"}">{tx}</text>')
            prev = tx
    def line(s, pts, c): s.add(f'<path class="{c}" d="M' + "L".join(f"{s.x(t):.1f},{s.y(v):.1f}" for t, v in pts) + '"/>')
    def svg(s, c):
        tip = esc(json.dumps([[round(s.x(t), 1), x] for t, x in s.tip], ensure_ascii=False), quote=True)
        return (f'<svg class="{c}" viewBox="0 0 {s.W} {s.H}" role="img" aria-label="{esc(s.label)}" data-tip="{tip}" data-h="{s.H-s.B}"{s.attr}>' + "".join(s.o) + '<line class="hair" y1="0" y2="0" x1="-9" x2="-9"/></svg>')

def both(draw, wide, tall=300): return '<div class="plot">' + draw(wide, tall, "wide") + draw(360, 270, "slim") + "</div>"

def chart(c, days):
    n = days * 6; B = c["bars"]; V = B[-n:]; off = len(B) - len(V); q = c["pos"]
    top = [max(x[2] for x in B[max(0, i - 120):i] or [B[i]]) for i in range(off, len(B))]
    bot = [min(x[3] for x in B[max(0, i - 60):i] or [B[i]]) for i in range(off, len(B))]
    top[-1], bot[-1] = c["level"], c["exit"]                   # oxirgi nuqta: keyingi shamda amal qiladigan chegaralar
    lo = min(min(x[3] for x in V), min(bot), q["stop"] if q else 1e18); hi = max(max(x[2] for x in V), max(top)); pad = (hi - lo) * .07
    marks = [m for m in c["marks"] if m[0] >= V[0][0]]
    def draw(W, H, cl):
        p = Plot(W, H, V[0][0], V[-1][0] + BAR * (1 + days / 7), lo - pad, hi + pad, f"{c['name']} narxi, oxirgi {days} kun. Hozir {usd(c['price'])}, olish chegarasi {usd(c['level'])}, sotish chegarasi {usd(c['exit'])}")
        tv, nd = ticks(lo, hi); Y = p.y(c["price"]); p.grid(tv, nd); p.dates(5 if W > 400 else 3)
        pts = [(x[0] + BAR, x[4]) for x in V]; base = H - p.B
        p.add(f'<path class="area" d="M{p.x(pts[0][0]):.1f},{base}L' + "L".join(f"{p.x(t):.1f},{p.y(v):.1f}" for t, v in pts) + f'L{p.x(pts[-1][0]):.1f},{base}z"/>')
        for k, v in (("ent", top), ("ext", bot)): p.line([(x[0] + BAR, y) for x, y in zip(V, v)], k)
        p.line(pts, "s1")
        if q: p.add(f'<line class="stop" x1="0" x2="{W-p.R}" y1="{p.y(q["stop"]):.1f}" y2="{p.y(q["stop"]):.1f}"/><text x="4" y="{p.y(q["stop"])-5:.1f}">Stop {num(q["stop"], 0)}</text>')
        for t, buy, px in marks:
            X, m = p.x(t), p.y(px); d = 1 if buy else -1
            p.add(f'<path class="{"mb" if buy else "ms"}" d="M{X:.1f},{m+d*5:.1f}l-7,{d*12}h14z"/><text x="{X:.1f}" y="{m+(31 if buy else -22):.1f}" text-anchor="middle">{"Olindi" if buy else "Sotildi"}</text>')
        X = p.x(pts[-1][0])
        p.add(f'<g class="now"><path class="s1" d="M{X:.1f},{Y:.1f}V{Y:.1f}"/><circle class="d1" cx="{X:.1f}" cy="{Y:.1f}" r="5"/><rect class="tag" x="{W-p.R+2}" y="{Y-11:.1f}" width="{p.R-2}" height="22" rx="6"/><text class="tagt" x="{W-p.R+8}" y="{Y+4:.1f}">{num(c["price"], 0)}</text></g>')
        p.attr = f' data-coin="{c["name"]}" data-lo="{p.lo}" data-hi="{p.hi}" data-top="{p.T}" data-y="{Y:.1f}"'
        p.tip = [(x[0] + BAR, [dt(x[0] + BAR), f"Narx {usd(x[4])}", f"Olish chegarasi {usd(a)}", f"Sotish chegarasi {usd(z)}"]) for x, a, z in zip(V, top, bot)]
        return p.svg(cl)
    return both(draw, 560, 320)

def capital(D):
    C = D["curve"]; lim = D["capital"] * (1 - D["halt"])
    if len(C) < 2: return f'<p class="lead">Birinchi nuqta {dt(D["start"] + BAR)} dan keyin chiqadi.</p>'
    v = [x for c in C for x in c[1:]] + [lim]; pad = (max(v) - min(v)) * .06
    def draw(W, H, cl):
        p = Plot(W, H, C[0][0], C[-1][0], min(v) - pad, max(v) + pad, f"Bot kapitali {usd(D['eq'])}, ushlab turish {usd(C[-1][2])}")
        tv, nd = ticks(min(v), max(v)); p.grid(tv, nd); p.dates(6 if W > 400 else 3 if C[-1][0] - C[0][0] > 3 * DAY else 1, "%d.%m" if C[-1][0] - C[0][0] > 3 * DAY else "%d.%m %H:%M")
        p.add(f'<line class="stop" x1="0" x2="{W-p.R}" y1="{p.y(lim):.1f}" y2="{p.y(lim):.1f}"/><text x="4" y="{p.y(lim)-6:.1f}">Bot shu yerda toʻxtaydi: {usd(lim, 0)}</text>')
        p.line([(c[0], c[2]) for c in C], "s2"); p.line([(c[0], c[1]) for c in C], "s1")
        for k, i in (("d2", 2), ("d1", 1)): p.add(f'<circle class="{k}" cx="{p.x(C[-1][0]):.1f}" cy="{p.y(C[-1][i]):.1f}" r="4.5"/>')
        p.tip = [(c[0], [dt(c[0]), f"Bot {usd(c[1])}", f"Ushlab turish {usd(c[2])}"]) for c in C]; return p.svg(cl)
    return LEG + both(draw, 1060)
LEG = '<div class="leg"><span><i class="k"></i>Bot</span><span><i class="k s2b"></i>BTC va ETHʼni ushlab turish</span></div>'

def history(H):
    C = H["curve"]; v = [x for c in C for x in c[1:]]
    def draw(W, h, cl):
        p = Plot(W, h, C[0][0], C[-1][0], min(v) * .9, max(v) * 1.1, "2018-yildan beri tarixiy sinov, logarifmik shkala", log=True)
        p.grid([x for x in (100, 200, 500, 1000, 2000, 5000, 10000, 20000) if min(v) * .9 < x < max(v) * 1.1])
        ys = range(2018, 2028); ys = [y for y in ys if p.t0 <= datetime(y, 1, 2).timestamp() * 1000 <= p.t1]
        for y in ys[::1 if W > 400 else 2]: p.add(f'<text x="{p.x(datetime(y,1,2).timestamp()*1000):.1f}" y="{h-7}">{y}</text>')
        p.line([(c[0], c[2]) for c in C], "s2"); p.line([(c[0], c[1]) for c in C], "s1")
        p.tip = [(c[0], [dt(c[0], "%d.%m.%Y"), f"Bot qoidasi {usd(c[1], 0)}", f"Ushlab turish {usd(c[2], 0)}"]) for c in C]; return p.svg(cl)
    rows = "".join(f'<tr><td>{y}</td><td class="{pcls(a)}">{pct(a)}</td><td class="{pcls(h)}">{pct(h)}</td><td>{pct(-d)}</td></tr>' for y, a, h, d in reversed(H["years"]))
    return LEG.replace("Bot<", "Bot qoidasi<") + both(draw, 560, 380), f'<table><thead><tr><th>Yil</th><th>Bot qoidasi</th><th>Ushlab turish</th><th>Bot eng koʻp tushgani</th></tr></thead><tbody>{rows}</tbody></table>'

def star(f, R=92):
    """Sakkiz qirrali yulduz hoshiyasi, f qismi (0..1) toʻldirilgan."""
    P = [(100 + r * math.sin(i * math.pi / 8), 100 - r * math.cos(i * math.pi / 8)) for i in range(16) for r in [R if i % 2 == 0 else R * .7654]]
    d = "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in P) + "z"
    return f'<svg viewBox="0 0 200 200" aria-hidden="true"><path class="t" d="{d}"/><path class="p" d="{d}" pathLength="100" stroke-dasharray="{max(.01, min(1, f))*100:.1f} 100"/></svg>'

def coin(c, halted):
    q = c["pos"]; B = c["bars"]; ch = lambda n: c["price"] / B[-1 - n][4] - 1; n = c["name"]
    lo, hi = max(c["exit"], q["stop"]) if q else c["exit"], c["level"]; f = min(1, max(0, (c["price"] - lo) / (hi - lo)))
    if q: need = f'<div class="need sell"><b data-need="{n}">{pct(max(0, c["price"]/lo-1)).lstrip("+")}</b>tushsa, sotadi</div>'
    else: need = f'<div class="need"><b data-need="{n}">{pct(max(0, hi/c["price"]-1)).lstrip("+")}</b>oshsa, sotib oladi</div>'
    if c["order"]: need = f'<div class="need {"sell" if c["order"] == "exit" else ""}"><b>{"Sotadi" if c["order"] == "exit" else "Oladi"}</b>keyingi tekshiruvda</div>'
    elif halted: need = '<div class="need sell"><b>Toʻxtagan</b>yangi savdo ochmaydi</div>'
    F = [("24 soatda", pct(ch(6)), pcls(ch(6))), ("7 kunda", pct(ch(42)), pcls(ch(42))), ("30 kunda", pct(ch(180)), pcls(ch(180)))]
    own = ""
    if q:
        g = q["value"] - q["cost"]; own = "".join(f'<div><span>{a}</span><b class="{k}">{v}</b></div>' for a, v, k in
            [("Savdo natijasi", sg(g), cls(g)), ("Olingan narx", usd(q["px"]), ""), ("Stop narxi", usd(q["stop"]), ""), ("Savdodagi pul", usd(q["value"]), "")])
        own = f'<div class="facts">{own}</div>'
    facts = "".join(f'<div><span>{a}</span><b class="{k}">{v}</b></div>' for a, v, k in F)
    return f'''<section class="card"><div class="top"><div><h2>{NAMES.get(n, n)}</h2><div class="price" data-live="{n}">{usd(c["price"])}</div><small data-note="{n}">{dt(c["end"], "%d.%m, %H:%M")} dagi narx</small></div>{need}</div>
<div class="road" role="img" aria-label="Narx sotish va olish chegarasi orasining {f*100:.0f} foizida"><i data-road="{n}" data-lo="{lo}" data-hi="{hi}" data-pos="{int(bool(q))}" style="left:{f*100:.1f}%"></i></div>
<div class="ends"><span><b>{usd(lo)}</b>sotish chegarasi</span><span><b>{usd(hi)}</b>olish chegarasi</span></div>{own}
<div class="tabs"><input type="radio" name="r{n}" id="{n}7"><label for="{n}7">7 kun</label><input type="radio" name="r{n}" id="{n}30" checked><label for="{n}30">30 kun</label><div class="v v7">{chart(c, 7)}</div><div class="v v30">{chart(c, 30)}</div></div>
<div class="leg"><span><i class="k"></i>Narx</span><span><i class="k entb"></i>Olish chegarasi</span><span><i class="k extb"></i>Sotish chegarasi</span></div>
<div class="facts">{facts}</div></section>'''
NAMES = {"BTC": "Bitcoin (BTC)", "ETH": "Ethereum (ETH)"}

def plain(x):
    """Jurnal yozuvi sahifa uchun oddiyroq koʻrinishda."""
    for a, b in ((" | ", ", "), ("SIGNAL: olish,", "olish signali:"), ("SIGNAL: sotish,", "sotish signali:"), ("OLINDI", "olindi:"), ("SOTILDI", "sotildi:"), ("BOT TO'XTADI", "bot toʻxtadi"), ("cho'q", "choʻq")): x = x.replace(a, b)
    return re.sub(r"\d+\.\d+", lambda m: num(float(m[0])), x).replace("-", "−")

def say(D, ops):
    """Bot hozir nima qilayotgani, bitta-ikkita oddiy gapda."""
    C = D["coins"]; buy = [c["name"] for c in C if c["order"] and c["order"] != "exit"]; sell = [c["name"] for c in C if c["order"] == "exit"]
    if D["halted"]: return "Bot toʻxtagan: zarar belgilangan 10% chegaraga yetdi."
    if buy or sell: return "Keyingi tekshiruvda bot " + ", ".join(([join(buy) + " sotib oladi"] if buy else []) + ([join(sell) + " sotadi"] if sell else [])) + "."
    if ops:
        g = sum(c["pos"]["value"] - c["pos"]["cost"] for c in ops)
        return f'Botda hozir {join([c["name"] for c in ops])} bor. ' + (f"Ochiq savdo {usd(abs(g))} {'foydada' if g > 0 else 'zararda'}." if cls(g) else "Hozircha foyda ham, zarar ham yoʻq.")
    c = min(C, key=lambda c: c["level"] / c["price"]); up = c["level"] / c["price"] - 1
    return f'Bot kutyapti. Eng yaqini {c["name"]}: narxi yana {pct(max(0, up)).lstrip("+")} oshsa, sotib oladi.'

def build(D):
    H = D["history"]; T = D["trades"]; C = D["curve"]; ops = [c for c in D["coins"] if c["pos"]]
    chg = D["eq"] - D["capital"]; r = chg / D["capital"]; w = D["window"]; lim = D["capital"] * (1 - D["halt"])
    win = [t["pnl"] for t in T if t["pnl"] > 0]; pk = dd = 0
    for c in C: pk = max(pk, c[1]); dd = max(dd, 1 - c[1] / pk)
    el = max(0, D["end"] - D["start"]) / DAY; dayn = min(int(el) + 1, DAYS) if D["end"] >= D["start"] + BAR else 0
    st = ("bad", "Toʻxtagan") if D["halted"] else ("ok", "Ishlayapti")
    at = [[c["name"] for c in D["coins"] if (c["pos"] or not D["halted"]) and k == (2 if c["order"] == "exit" else 1 if c["pos"] or c["order"] else 0)] for k in range(3)]
    steps = "".join(f'<li class="{"on" if a else ""}"><h3>{t}</h3>{x}' + (f'<div class="chips">{"".join(f"<b>{n} hozir shu yerda</b>" for n in a)}</div>' if a else "") + "</li>" for a, (t, x) in zip(at, [
        ("1. Kutadi", "Narx oxirgi 20 kunning eng yuqori nuqtasidan oshishini kutadi."), ("2. Oladi va ushlab turadi", "Narx oʻsib borsa, hech narsa qilmaydi."), ("3. Sotadi", "Narx 10 kunlik eng past nuqtadan yoki stopdan tushsa, sotadi.")]))
    lo, hi = -.10, .32; pos = lambda v: (min(hi, max(lo, v)) - lo) / (hi - lo) * 100
    band = f'<div class="band"><u style="left:{pos(w[0]):.1f}%;width:{pos(w[1])-pos(w[0]):.1f}%"></u><i style="left:{pos(r):.1f}%"></i><span class="me" style="left:{min(88, max(12, pos(r))):.1f}%">Hozir {pct(r)}</span><span style="left:{pos(w[0]):.1f}%">{pct(w[0])}</span><span style="left:{pos(w[1]):.1f}%">{pct(w[1])}</span></div>'
    dm = lambda s: f"{s[8:]}.{s[5:7]}.{s[:4]}"
    row = lambda n, g, a, z: f'<div class="row"><b>{n}</b><b class="{cls(g)}">{sg(g)}</b><small>{a}</small><small>{z}</small></div>'
    rows = [row(c["name"] + ", ochiq", c["pos"]["value"] - c["pos"]["cost"], f'{dt(c["pos"]["t"], "%d.%m.%Y")} dan beri, {usd(c["pos"]["px"])} ga olingan', f'summa {usd(c["pos"]["cost"])}') for c in ops]
    rows += [row(f'{t["name"]}, {esc(plain(t["reason"]))}', t["pnl"], f'{dm(t["entry_date"])} – {dm(t["exit_date"])}, {usd(t["entry"])} dan {usd(t["exit"])} gacha', f'summa {usd(t["cost"])}') for t in reversed(T)]
    sums = f'<div class="facts"><div><span>Yopilgan savdolar</span><b>{len(T)}</b></div><div><span>Foydalisi</span><b>{len(win)} ta ({len(win)/len(T):.0%})</b></div><div><span>Yopilganlar natijasi</span><b class="{cls(sum(t["pnl"] for t in T))}">{sg(sum(t["pnl"] for t in T))}</b></div></div>' if T else ""
    trades = f'{sums}<div class="rows">{"".join(rows)}</div>' if rows else '<p class="lead">Hali savdo boʻlmadi, bu normal. Tarixiy sinovda ikkala coin boʻyicha oyiga oʻrtacha 1–2 ta savdo chiqqan.</p>'
    ev = "".join(f'<li><time>{dt(t)}</time><b>{s}</b> {esc(plain(x))}</li>' for t, s, x in reversed(D["events"][-6:])) or f'<li><time>{dt(D["start"])}</time>Demo {usd(D["capital"], 0)} virtual pul bilan boshlandi</li>'
    hs, ht = history(H) if H else ("", "")
    hist = f'<section class="card"><h2>Shu qoida oʻtmishda qanday ishlagan</h2><p class="lead">2018-yil boshida 1 000 $ bilan boshlangan hisob. Oʻtmishdagi natija kelajakka kafolat emas.</p><div class="two" style="margin-top:16px"><div>{hs}</div><div class="scroll">{ht}</div></div></section>' if H else ""
    chgt = f'<span class="chg {cls(chg)}">{sg(chg)} ({pct(r)}) boshidan beri</span>' if cls(chg) else '<span class="chg">Boshlangʻich summa, hali oʻzgarmagan</span>'
    body = f'''<header><div class="logo">{LOGO}<h1>Demo savdo</h1></div><nav aria-label="Sahifalar"><a href="./" aria-current="page">Asosiy demo</a><a href="tez/">Tez demo</a></nav><span class="pill {st[0]}" id="st" data-end="{D["end"]}" data-halt="{int(D["halted"])}">{st[1]}</span></header>
<section class="hero"><div><span class="mut">Virtual hisob</span><strong class="eq">{usd(D["eq"])}</strong>{chgt}<p class="say" id="say">{say(D, ops)}</p></div>
<div class="ring">{star(dayn / DAYS)}<b>{dayn}-kun</b><span>{DAYS} kunlik sinovdan<br>{dt(D["start"] + DAYS*DAY, "%d.%m.%Y")} gacha</span></div></section>
<section class="card"><h2>Bot qanday ishlaydi</h2><p class="lead">Pul virtual, narxlar haqiqiy. Keyingi tekshiruv: <b id="next" data-t="{D["end"] + BAR + 60000}">{dt(D["end"] + BAR + 60000)}</b></p><ol class="steps">{steps}</ol></section>
<div class="two">{"".join(coin(c, D["halted"]) for c in D["coins"])}</div>
<section class="card"><h2>Hisob qanday oʻzgardi</h2><p class="lead">Bot natijasi va shunchaki BTC bilan ETH olib qoʻyilgandagi natija.</p>{capital(D)}
<div class="facts f4"><div><span>Naqd pul</span><b>{usd(D["cash"])}</b></div><div><span>Savdodagi pul</span><b>{usd(D["eq"]-D["cash"])}</b></div><div><span>Eng katta pasayish</span><b>{pct(-dd)}</b></div><div><span>Toʻxtash chegarasigacha</span><b>{usd(max(0, D["eq"] - lim))}</b></div></div></section>
<div class="two"><section class="card"><h2>Savdolar</h2>{trades}</section><section class="card"><h2>Oxirgi voqealar</h2><ul class="ev">{ev}</ul></section></div>
<section class="card"><h2>Natija odatdagidekmi?</h2><p class="lead">Tarixiy sinovda 2 oylik natijalarning 90 foizi binafsha oraliqqa tushgan. Har 100 ta shunday davrdan 47 tasi zarar bilan tugagan.</p>{band}</section>{hist}
<footer><p>Narxlar Binanceʼning ochiq maʼlumotidan. Bot 4 soatlik narxlar bilan ishlaydi, sahifa kuniga bir necha marta yangilanadi. Savdo natijalaridan 0,1% komissiya va 0,05% sirpanish ayirilgan.</p></footer>'''
    return HTML.replace("@@CSS", asset("uslub.css").replace("url(onest.woff2)", "url(tez/onest.woff2)")).replace("@@TIP", asset("tip.js")).replace("@@BODY", body)

LOGO = '<svg viewBox="0 0 30 30" aria-hidden="true"><path fill="#f0b541" d="M15 1 19.1 5.1H24.9V10.9L29 15 24.9 19.1V24.9H19.1L15 29 10.9 24.9H5.1V19.1L1 15 5.1 10.9V5.1H10.9Z"/><path fill="none" stroke="#0a1130" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M9 18.5 13 14 16.5 17 21 11.5"/></svg>'

HTML = r"""<!DOCTYPE html><html lang="uz"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#0a1130"><meta http-equiv="refresh" content="600"><title>Demo savdo: BTC va ETH boti</title><style>@@CSS</style></head><body><main>@@BODY</main><div id="tip" hidden></div>
<script>@@TIP</script>
<script>
const $=q=>document.querySelector(q),all=q=>document.querySelectorAll(q),n=$("#next"),st=$("#st");
const num=(v,d)=>{const[a,b]=v.toFixed(d).split(".");return a.replace(/\B(?=(\d{3})+$)/g,"\u00a0")+(b?","+b:"")};
function tick(){const l=+n.dataset.t-Date.now();if(l>0){const m=Math.ceil(l/6e4);n.textContent=(m>=60?Math.floor(m/60)+" soat ":"")+m%60+" daqiqadan keyin"}else if(l>-432e5)n.textContent="yangilanishi kutilmoqda";else{n.textContent="kechikyapti";if(st.dataset.halt==="0"){st.className="pill bad";st.textContent="Bot kechikyapti"}}}
tick();setInterval(tick,2e4);
function put(c,p){
 $(`[data-live="${c}"]`).textContent=num(p,2)+"\u00a0$";$(`[data-note="${c}"]`).textContent="Hozirgi jonli narx";
 const r=$(`[data-road="${c}"]`),lo=+r.dataset.lo,hi=+r.dataset.hi,k=$(`[data-need="${c}"]`),f=Math.min(1,Math.max(0,(p-lo)/(hi-lo)))*100;
 r.style.left=f+"%";r.parentNode.setAttribute("aria-label",`Narx sotish va olish chegarasi orasining ${Math.round(f)} foizida`);
 if(k)k.textContent=num(Math.max(0,r.dataset.pos==="1"?p/lo-1:hi/p-1)*100,1)+"%";
 for(const s of all(`svg[data-coin="${c}"]`)){const d=s.dataset,y=Math.min(+d.h,Math.max(+d.top,+d.top+(d.hi-p)/(d.hi-d.lo)*(d.h-d.top))),g=s.querySelector(".now"),q=g.querySelector("path"),x=g.querySelector("circle").getAttribute("cx");
  q.setAttribute("d",`M${x},${d.y}V${y}`);g.querySelector("circle").setAttribute("cy",y);g.querySelector("rect").setAttribute("y",y-11);const t=g.querySelector("text");t.setAttribute("y",y+4);t.textContent=num(p,0)}}
async function live(){for(const e of all("[data-live]"))try{const r=await fetch("https://data-api.binance.vision/api/v3/ticker/price?symbol="+e.dataset.live+"USDT"),p=+(await r.json()).price;if(p>0)put(e.dataset.live,p)}catch{}
 if($("#say").textContent.startsWith("Bot kutyapti")){const[f,c]=[...all("[data-need]")].map(k=>[parseFloat(k.textContent.replace(",",".")),k.dataset.need]).sort((a,b)=>a[0]-b[0])[0];
  $("#say").textContent=f>0?`Bot kutyapti. Eng yaqini ${c}: narxi yana ${num(f,1)}% oshsa, sotib oladi.`:`Bot kutyapti. ${c} narxi olish chegarasidan oshdi, keyingi tekshiruvda ham shunday tursa, sotib oladi.`}}
live();setInterval(live,15e3);
</script></body></html>"""
