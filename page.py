"""Demo bot sahifasi. Hamma grafik Python'da SVG qilib chiziladi: skript ishlamasa ham sahifa to'liq ko'rinadi."""
import json, math, re
from datetime import datetime
from html import escape as esc

BAR = 4 * 3600 * 1000; DAY = 86400000
dt = lambda t, f="%d.%m.%Y %H:%M": datetime.fromtimestamp(t / 1000).strftime(f)
def num(v, n=2): return f"{v:,.{n}f}".replace(",", " ").replace("-", "−")
usd = lambda v, n=2: num(v, n) + " $"
sg = lambda v: ("+" if v > 0 else "") + usd(v)
pct = lambda v, n=1: ("+" if v > 0 else "") + num(v * 100, n) + "%"
cls = lambda v: "up" if v > 1e-9 else "down" if v < -1e-9 else ""

def ticks(lo, hi, n=4):
    raw = (hi - lo) / n; m = 10 ** math.floor(math.log10(raw)); st = next(x * m for x in (1, 2, 2.5, 5, 10) if x * m >= raw * .999)
    v = math.ceil(lo / st) * st; out = []
    while v <= hi: out.append(v); v += st
    return out, 0 if st >= 1 else 2

class Plot:
    """O'q, to'r va kursor uchun ma'lumot. Kompyuter va telefon uchun alohida o'lchamda chiziladi."""
    def __init__(s, W, H, t0, t1, lo, hi, label, right=62, log=False):
        s.W, s.H, s.t0, s.t1, s.R, s.T, s.B, s.log, s.label = W, H, t0, max(t1, t0 + 1), right, 10, 26, log, label
        s.f = math.log if log else (lambda v: v); s.lo, s.hi, s.o, s.tip = s.f(lo), s.f(hi), [], []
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
        return (f'<svg class="{c}" viewBox="0 0 {s.W} {s.H}" role="img" aria-label="{esc(s.label)}" data-tip="{tip}" data-h="{s.H-s.B}">' + "".join(s.o) + '<line class="hair" y1="0" y2="0" x1="-9" x2="-9"/></svg>')

def both(draw, wide, tall=300): return draw(wide, tall, "wide") + draw(360, 270, "slim")

def candles(c, days):
    n = days * 6; B = c["bars"]; V = B[-n:]; off = len(B) - len(V); q = c["pos"]
    top = [max(x[2] for x in B[max(0, i - 120):i] or [B[i]]) for i in range(off, len(B))]
    bot = [min(x[3] for x in B[max(0, i - 60):i] or [B[i]]) for i in range(off, len(B))]
    lo = min(min(x[3] for x in V), min(bot), q["stop"] if q else 1e18); hi = max(max(x[2] for x in V), max(top)); pad = (hi - lo) * .05
    marks = [m for m in c["marks"] if m[0] >= V[0][0]]
    def draw(W, H, cl):
        p = Plot(W, H, V[0][0], V[-1][0] + BAR, lo - pad, hi + pad, f"{c['name']} narxi, oxirgi {days} kun. Hozir {usd(c['price'])}")
        tv, nd = ticks(lo, hi); p.grid(tv, nd); p.dates(5 if W > 400 else 3)
        w = max(1.2, (W - p.R) / len(V) * .62)
        for k, v in (("ent", top), ("ext", bot)): p.line([(x[0] + BAR / 2, y) for x, y in zip(V, v)], k)
        for t, o, h, l, e in V:
            X = p.x(t + BAR / 2); u = e >= o; a, z = p.y(max(o, e)), p.y(min(o, e))
            p.add(f'<g class="{"cu" if u else "cd"}"><line x1="{X:.1f}" x2="{X:.1f}" y1="{p.y(h):.1f}" y2="{p.y(l):.1f}"/><rect x="{X-w/2:.1f}" y="{a:.1f}" width="{w:.1f}" height="{max(1, z-a):.1f}"/></g>')
        if q: p.add(f'<line class="stop" x1="0" x2="{W-p.R}" y1="{p.y(q["stop"]):.1f}" y2="{p.y(q["stop"]):.1f}"/><text x="4" y="{p.y(q["stop"])-5:.1f}">Stop {num(q["stop"])}</text>')
        for t, buy, px in marks:
            X, Y = p.x(t + BAR / 2), p.y(px); d = 1 if buy else -1
            p.add(f'<path class="{"mb" if buy else "ms"}" d="M{X:.1f},{Y+d*5:.1f}l-7,{d*12}h14z"/><text x="{X:.1f}" y="{Y+(31 if buy else -22):.1f}" text-anchor="middle">{"Olindi" if buy else "Sotildi"}</text>')
        Y = p.y(c["price"]); p.add(f'<rect class="tag" x="{W-p.R+2}" y="{Y-10:.1f}" width="{p.R-2}" height="20" rx="4"/><text class="tagt" x="{W-p.R+7}" y="{Y+4:.1f}">{num(c["price"], 0)}</text>')
        p.tip = [(x[0] + BAR / 2, [dt(x[0]), f"Ochilish {num(x[1])}", f"Eng yuqori {num(x[2])}", f"Eng past {num(x[3])}", f"Yopilish {num(x[4])}", f"Olish chegarasi {num(a)}", f"Sotish chegarasi {num(z)}"]) for x, a, z in zip(V, top, bot)]
        return p.svg(cl)
    return both(draw, 540)

def capital(D):
    C = D["curve"]; lim = D["capital"] * (1 - D["halt"])
    if len(C) < 2: return f'<p class="mut">Birinchi nuqta {dt(D["start"] + BAR)} dan keyin chiqadi. Ungacha pastdagi tarixiy sinovga qarab turishingiz mumkin.</p>'
    v = [x for c in C for x in c[1:]] + [lim]; pad = (max(v) - min(v)) * .06
    def draw(W, H, cl):
        p = Plot(W, H, C[0][0], C[-1][0], min(v) - pad, max(v) + pad, f"Bot kapitali {usd(D['eq'])}, ushlab turish {usd(C[-1][2])}")
        tv, nd = ticks(min(v), max(v)); p.grid(tv, nd); p.dates(6 if W > 400 else 3, "%d.%m" if C[-1][0] - C[0][0] > 3 * DAY else "%d.%m %H:%M")
        p.add(f'<line class="stop" x1="0" x2="{W-p.R}" y1="{p.y(lim):.1f}" y2="{p.y(lim):.1f}"/><text x="4" y="{p.y(lim)-6:.1f}">Toʻxtash chegarasi {num(lim, 0)}</text>')
        p.line([(c[0], c[2]) for c in C], "s2"); p.line([(c[0], c[1]) for c in C], "s1")
        for k, i in (("d2", 2), ("d1", 1)): p.add(f'<circle class="{k}" cx="{p.x(C[-1][0]):.1f}" cy="{p.y(C[-1][i]):.1f}" r="4.5"/>')
        p.tip = [(c[0], [dt(c[0]), f"Bot {usd(c[1])}", f"Ushlab turish {usd(c[2])}"]) for c in C]; return p.svg(cl)
    return LEG + both(draw, 1100)
LEG = '<div class="leg"><span><i class="k s1b"></i>Bot</span><span><i class="k s2b"></i>BTC va ETHʼni ushlab turish</span></div>'

def history(H):
    C = H["curve"]; v = [x for c in C for x in c[1:]]
    def draw(W, h, cl):
        p = Plot(W, h, C[0][0], C[-1][0], min(v) * .9, max(v) * 1.1, "2018-yildan beri tarixiy sinov, logarifmik shkala", log=True)
        p.grid([x for x in (100, 200, 500, 1000, 2000, 5000, 10000, 20000) if min(v) * .9 < x < max(v) * 1.1])
        ys = range(2018, 2028); ys = [y for y in ys if p.t0 <= datetime(y, 1, 2).timestamp() * 1000 <= p.t1]
        for y in ys[::1 if W > 400 else 2]: p.add(f'<text x="{p.x(datetime(y,1,2).timestamp()*1000):.1f}" y="{h-7}">{y}</text>')
        p.line([(c[0], c[2]) for c in C], "s2"); p.line([(c[0], c[1]) for c in C], "s1")
        p.tip = [(c[0], [dt(c[0], "%d.%m.%Y"), f"Bot qoidasi {usd(c[1], 0)}", f"Ushlab turish {usd(c[2], 0)}"]) for c in C]; return p.svg(cl)
    rows = "".join(f'<tr><td>{y}</td><td class="{cls(a)}">{pct(a)}</td><td class="{cls(h)}">{pct(h)}</td><td>{pct(-d)}</td></tr>' for y, a, h, d in reversed(H["years"]))
    return LEG.replace("Bot<", "Bot qoidasi<") + both(draw, 700) , f'<table><thead><tr><th>Yil</th><th>Bot qoidasi</th><th>Ushlab turish</th><th>Botning eng katta pasayishi</th></tr></thead><tbody>{rows}</tbody></table>'

def coin(c):
    q = c["pos"]; B = c["bars"]; ch = lambda n: c["price"] / B[-1 - n][4] - 1
    lo, hi = c["exit"], c["level"]; f = min(1, max(0, (c["price"] - lo) / (hi - lo)))
    state = "Keyingi shamda sotadi" if c["order"] == "exit" else "Keyingi shamda sotib oladi" if c["order"] else "Savdo ochiq" if q else "Signal kutilmoqda"
    F = [("24 soat", pct(ch(6)), cls(ch(6))), ("7 kun", pct(ch(42)), cls(ch(42))), ("30 kun", pct(ch(180)), cls(ch(180))), ("Kunlik tebranish", pct(c["vol"]).lstrip("+"), "")]
    if q:
        g = q["value"] - q["cost"]; F += [("Kirish narxi", usd(q["px"]), ""), ("Stop narxi", usd(q["stop"]), ""), ("Savdo qiymati", usd(q["value"]), ""), ("Hozirgi natija", sg(g), cls(g))]
    facts = "".join(f'<div><span>{a}</span><b class="{k}">{v}</b></div>' for a, v, k in F); n = c["name"]
    return f'''<section class="card"><div class="top"><div><h2>{n} <small>/ USDT</small></h2><div class="price" data-live="{n}">{usd(c["price"])}</div><small class="mut" data-note="{n}">{dt(c["end"])} dagi narx</small></div><span class="pill {"on" if q else ""}">{state}</span></div>
<div class="tabs"><input type="radio" name="r{n}" id="{n}7"><label for="{n}7">7 kun</label><input type="radio" name="r{n}" id="{n}30" checked><label for="{n}30">30 kun</label><div class="v v7">{candles(c, 7)}</div><div class="v v30">{candles(c, 30)}</div></div>
<div class="leg"><span><i class="k entb"></i>Shundan oshsa oladi</span><span><i class="k extb"></i>Shundan tushsa sotadi</span></div>
<div class="gauge"><div class="gl"><span>{usd(lo)}<br><small>sotish chegarasi</small></span><span class="r">{usd(hi)}<br><small>olish chegarasi</small></span></div><div class="bar"><i style="left:{f*100:.1f}%"></i></div><p>{"Narx sotish chegarasidan " + pct(c["price"]/lo-1).lstrip("+") + " yuqorida." if q else "Sotib olish uchun narx yana " + pct(hi/c["price"]-1).lstrip("+") + " oʻsishi kerak." if hi > c["price"] else "Narx olish chegarasidan oshgan."}</p></div>
<div class="facts">{facts}</div></section>'''

def build(D):
    H = D["history"]; T = D["trades"]; C = D["curve"]; ops = [c for c in D["coins"] if c["pos"]]
    opl = sum(c["pos"]["value"] - c["pos"]["cost"] for c in ops); cpl = sum(t["pnl"] for t in T); chg = D["eq"] - D["capital"]
    win = [t["pnl"] for t in T if t["pnl"] > 0]; los = -sum(t["pnl"] for t in T if t["pnl"] <= 0); pk = dd = 0
    for c in C: pk = max(pk, c[1]); dd = max(dd, 1 - c[1] / pk)
    lim = D["capital"] * (1 - D["halt"]); el = max(0, D["end"] - D["start"]) / DAY; w = D["window"]; r = chg / D["capital"]
    st = ("bad", "Toʻxtagan: zarar chegarasiga yetdi") if D["halted"] else ("ok", "Ishlayapti")
    kp = [("Ochiq savdolar", str(len(ops)), sg(opl) if ops else "hozircha yoʻq", cls(opl)), ("Yopilgan savdolar", str(len(T)), sg(cpl) if T else "hozircha yoʻq", cls(cpl)),
          ("Foydali savdolar", f"{len(win)/len(T):.0%}" if T else "—", f"{len(win)} / {len(T)}" if T else "tarixda 36%", ""),
          ("Foyda / zarar nisbati", num(sum(win) / los) if los else "—", "1 dan katta boʻlsa, foydada", ""),
          ("Eng katta pasayish", pct(-dd) if C else "—", "tarixda −18.6%", ""), ("Toʻxtashgacha", usd(max(0, D["eq"] - lim), 0), f"{num(lim, 0)} $ da toʻxtaydi", "")]
    kpis = "".join(f'<div class="card kpi"><span>{a}</span><b>{v}</b><small class="{k or "mut"}">{x}</small></div>' for a, v, x, k in kp)
    lo, hi = -.10, .30; pos = lambda v: (min(hi, max(lo, v)) - lo) / (hi - lo) * 100
    band = f'''<div class="band"><div class="bar"><u style="left:{pos(w[0]):.1f}%;width:{pos(w[1])-pos(w[0]):.1f}%"></u><i style="left:{pos(r):.1f}%"></i></div><div class="bl"><span style="left:{pos(w[0]):.1f}%">{pct(w[0])}</span><span style="left:{pos(w[1]):.1f}%">{pct(w[1])}</span></div></div>'''
    dm = lambda s: f"{s[8:]}.{s[5:7]}.{s[:4]}"
    rows = [f'<tr><td>{c["name"]}</td><td class="{cls(c["pos"]["value"]-c["pos"]["cost"])}">{sg(c["pos"]["value"]-c["pos"]["cost"])}</td><td>{dt(c["pos"]["t"], "%d.%m.%Y")}</td><td>ochiq</td><td>{usd(c["pos"]["px"])}</td><td>—</td><td>{usd(c["pos"]["cost"])}</td><td>—</td></tr>' for c in ops]
    rows += [f'<tr><td>{t["name"]}</td><td class="{cls(t["pnl"])}">{sg(t["pnl"])}</td><td>{dm(t["entry_date"])}</td><td>{dm(t["exit_date"])}</td><td>{usd(t["entry"])}</td><td>{usd(t["exit"])}</td><td>{usd(t["cost"])}</td><td>{esc(t["reason"])}</td></tr>' for t in reversed(T)]
    trades = f'<div class="scroll"><table><thead><tr><th>Coin</th><th>Natija</th><th>Olindi</th><th>Sotildi</th><th>Kirish</th><th>Chiqish</th><th>Summa</th><th>Sabab</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>' if rows else '<p class="mut">Hali savdo yoʻq. Tarixda ikkala coin boʻyicha oyiga oʻrtacha 1–2 ta savdo boʻlgan.</p>'
    ev = "".join(f'<li><time>{dt(t)}</time><b>{s}</b> {esc(x)}</li>' for t, s, x in reversed(D["events"][-6:])) or f'<li><time>{dt(D["start"])}</time>Demo hisobi 1 000 $ bilan boshlanadi</li>'
    hs, ht = history(H) if H else ("", "")
    hist = f'<section class="card"><h2>Shu qoidaning tarixiy sinovi</h2><p class="mut">2018-yil boshida 1 000 $ bilan boshlangan hisob. Bu oʻtmishdagi narxlardagi sinov, sizning demo hisobingiz emas.</p><div class="two"><div>{hs}</div><div class="scroll">{ht}</div></div></section>' if H else ""
    return HTML.replace("@@CSS", CSS).replace("@@BODY", f'''<header><div><h1>Kripto demo bot</h1><p class="mut">Virtual pul, real narxlar. Qoida: 20 kunlik choʻqqida olish, 10 kunlik eng pastda sotish. <a href="tez/">Tez demo: har 5 daqiqada savdo</a></p></div><span class="pill {st[0]}" id="st" data-end="{D["end"]}" data-halt="{int(D["halted"])}">{st[1]}</span></header>
<section class="hero"><div class="card main"><span class="mut">Virtual kapital</span><strong>{usd(D["eq"])}</strong><b class="{cls(chg)}">{sg(chg)} ({pct(r)}) boshidan beri</b><div class="facts"><div><span>Naqd</span><b>{usd(D["cash"])}</b></div><div><span>Savdoda</span><b>{usd(D["eq"]-D["cash"])}</b></div></div></div>
<div class="card"><h2>Demo muddati</h2><div class="big">{min(int(el) + 1, 62) if D["end"] >= D["start"] + BAR else 0}<small> / 62 kun</small></div><div class="bar fill"><u style="width:{min(100, el/62*100):.1f}%"></u></div><p class="mut">{dt(D["start"])} dan {dt(D["start"] + 62*DAY, "%d.%m.%Y")} gacha</p><p>Keyingi tekshiruv: <b id="next" data-t="{D["end"] + BAR + 60000}">{dt(D["end"] + BAR + 60000)}</b></p></div>
<div class="card"><h2>Natija odatdagidekmi?</h2><p class="mut">Tarixda 2 oylik natijalarning 90 foizi rangli oraliqqa tushgan. Oq belgi – demo natijasi.</p>{band}<p>2 oylik davrlarning 47 foizi zarar bilan tugagan.</p></div></section>
<section class="kpis">{kpis}</section><div class="two">{"".join(coin(c) for c in D["coins"])}</div>
<section class="card"><h2>Demo kapitali</h2>{capital(D)}</section><div class="two t2"><section class="card"><h2>Savdolar</h2>{trades}</section><section class="card"><h2>Oxirgi voqealar</h2><ul>{ev}</ul></section></div>{hist}
<footer class="mut">Narxlar Binanceʼning ochiq maʼlumotidan. Bot 4 soatlik shamlar bilan ishlaydi, sahifa kuniga bir necha marta yangilanadi. Komissiya 0.1% va slippage 0.05% hisobga olingan.</footer>''')

CSS = """:root{color-scheme:dark;--bg:#0b0e13;--card:#141921;--ln:#252d39;--ink:#eef1f5;--ink2:#98a3b3;--s1:#338ced;--s2:#e76624;--up:#1fb866;--dn:#ef5a5b;--ent:#d28e05;--ext:#9887ef}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1240px;margin:auto;padding:24px 16px 40px;display:grid;grid-template-columns:minmax(0,1fr);gap:16px}
h1{font-size:24px;margin:0}h2{font-size:16px;margin:0 0 6px}h2 small{color:var(--ink2);font-weight:400}p{margin:4px 0}small{font-size:13px;font-weight:400}.mut{color:var(--ink2)}a{color:#7db7f5}.up{color:var(--up)}.down{color:var(--dn)}
header,.top{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap}.card{background:var(--card);border:1px solid var(--ln);border-radius:12px;padding:18px;min-width:0}
.pill{border:1px solid var(--ln);border-radius:99px;padding:4px 12px;font-size:13px;white-space:nowrap}.pill.ok::before,.pill.on::before,.pill.bad::before{content:"●";color:var(--up);margin-right:6px}.pill.bad{border-color:var(--dn);white-space:normal;border-radius:12px}.pill.bad::before{color:var(--dn)}
.hero{display:grid;grid-template-columns:1.3fr 1fr 1.1fr;gap:16px}.main strong{display:block;font-size:48px;line-height:1.15;font-weight:650}.big{font-size:32px;font-weight:600}.big small{color:var(--ink2);font-size:16px}
.kpis{display:grid;grid-template-columns:repeat(6,1fr);gap:12px}.kpi{padding:14px}.kpi span,.facts span{display:block;color:var(--ink2);font-size:13px}.kpi b{display:block;font-size:22px}
.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.t2{grid-template-columns:minmax(0,1.6fr) minmax(0,1fr)}.price{font-size:30px;font-weight:650;line-height:1.2}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(105px,1fr));gap:10px;margin-top:14px;border-top:1px solid var(--ln);padding-top:12px}
.bar{position:relative;height:8px;border-radius:4px;background:#2a3442;margin:10px 0}.bar i{position:absolute;top:-5px;width:4px;height:18px;margin-left:-2px;border-radius:2px;background:#fff;box-shadow:0 0 0 2px var(--card)}.bar u{position:absolute;top:0;height:8px;border-radius:4px;background:var(--s1)}
.band{margin:16px 0 10px}.bl{position:relative;height:20px;font-size:13px;color:var(--ink2)}.bl span{position:absolute;transform:translateX(-50%);white-space:nowrap}
.gauge{margin-top:12px}.gl{display:flex;justify-content:space-between;font-size:14px}.gl small{color:var(--ink2)}.r{text-align:right}
.tabs{margin-top:12px;position:relative}.tabs input{position:absolute;opacity:0}.tabs label{display:inline-block;padding:3px 12px;border-radius:8px;color:var(--ink2);cursor:pointer;font-size:13px;margin-bottom:8px}.tabs input:checked+label{background:#2a3442;color:var(--ink)}.tabs input:focus-visible+label{outline:2px solid var(--s1)}
.v{display:none}.tabs input:nth-of-type(1):checked~.v7,.tabs input:nth-of-type(2):checked~.v30{display:block}
svg{display:block;width:100%;height:auto;touch-action:pan-y}.slim{display:none}svg text{fill:var(--ink2);font-size:12px;font-variant-numeric:tabular-nums}.g{stroke:var(--ln)}path.s1,path.s2,.ent,.ext{fill:none;stroke-width:2;stroke-linejoin:round}.s1{stroke:var(--s1)}.s2{stroke:var(--s2)}.ent{stroke:var(--ent)}.ext{stroke:var(--ext)}path.ent,path.ext{stroke-width:1.5}
.cu line,.cu rect{stroke:var(--up)}.cu rect{fill:var(--card)}.cd line{stroke:var(--dn)}.cd rect{fill:var(--dn)}.stop{stroke:var(--ink2);stroke-width:1.5;stroke-dasharray:6 4}.mb,.ms{stroke:var(--card);stroke-width:2;fill:#fff}.tag{fill:#2a3442}svg text.tagt{fill:#fff;font-weight:600}.hair{stroke:var(--ink2)}.d1{fill:var(--s1)}.d2{fill:var(--s2)}
.leg{display:flex;flex-wrap:wrap;gap:4px 18px;color:var(--ink2);font-size:13px;margin:6px 0}.k{display:inline-block;width:16px;height:3px;vertical-align:middle;margin-right:6px}.s1b{background:var(--s1)}.s2b{background:var(--s2)}.entb{background:var(--ent)}.extb{background:var(--ext)}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}th,td{padding:7px 10px;text-align:right;border-top:1px solid var(--ln);white-space:nowrap}th{color:var(--ink2);font-weight:500;border:0}th:first-child,td:first-child{text-align:left}
ul{list-style:none;margin:0;padding:0}li{padding:8px 0;border-top:1px solid var(--ln);font-size:14px}li:first-child{border:0}time{display:block;color:var(--ink2);font-size:13px}
#tip{position:absolute;pointer-events:none;background:#0b0e13;border:1px solid #3a4657;border-radius:8px;padding:8px 10px;font-size:13px;white-space:pre;z-index:9}footer{font-size:13px}
@media(max-width:1000px){.hero{grid-template-columns:1fr}.kpis{grid-template-columns:repeat(3,1fr)}.two,.t2{grid-template-columns:minmax(0,1fr)}}@media(max-width:560px){.wide{display:none}.slim{display:block}.kpis{grid-template-columns:repeat(2,1fr)}.main strong{font-size:40px}.card{padding:14px}}"""

HTML = r"""<!DOCTYPE html><html lang="uz"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="600"><title>Kripto demo bot</title><style>@@CSS</style></head><body><main>@@BODY</main><div id="tip" hidden></div>
<script>
const tip=document.getElementById("tip");
document.querySelectorAll("svg[data-tip]").forEach(s=>{const d=JSON.parse(s.dataset.tip),h=s.querySelector(".hair");if(!d.length)return;
 s.onpointermove=e=>{const b=s.getBoundingClientRect(),x=(e.clientX-b.left)/b.width*s.viewBox.baseVal.width;let k=d[0];for(const p of d)if(Math.abs(p[0]-x)<Math.abs(k[0]-x))k=p;
  h.setAttribute("x1",k[0]);h.setAttribute("x2",k[0]);h.setAttribute("y2",s.dataset.h);tip.textContent=k[1].join("\n");tip.hidden=false;tip.style.left=Math.max(4,Math.min(e.clientX+14,innerWidth-tip.offsetWidth-20))+scrollX+"px";tip.style.top=e.clientY+scrollY+18+"px"};
 s.onpointerleave=()=>{tip.hidden=true;h.setAttribute("x1",-9);h.setAttribute("x2",-9)}});
const n=document.getElementById("next"),st=document.getElementById("st");
function tick(){const l=+n.dataset.t-Date.now();if(l>0){const m=Math.ceil(l/6e4);n.textContent=(m>=60?Math.floor(m/60)+" soat ":"")+m%60+" daqiqadan keyin"}else if(l>-432e5)n.textContent="yangilanishi kutilmoqda";else{n.textContent="kechikyapti";if(st.dataset.halt==="0"){st.className="pill bad";st.textContent="Bot kechikyapti: oxirgi yangilanish oʻtib ketgan"}}}
tick();setInterval(tick,2e4);
async function live(){for(const e of document.querySelectorAll("[data-live]"))try{const r=await fetch("https://data-api.binance.vision/api/v3/ticker/price?symbol="+e.dataset.live+"USDT"),p=+(await r.json()).price;if(!(p>0))continue;e.textContent=p.toFixed(2).replace(/\B(?=(\d{3})+(?!\d))/g," ")+" $";document.querySelector(`[data-note="${e.dataset.live}"]`).textContent="● jonli narx"}catch{}}
live();setInterval(live,15e3);
</script></body></html>"""
