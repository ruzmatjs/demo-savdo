"""Botni o'tmishdagi narxlarda sinash (demo papkasiga tegmaydi)."""
import json, os, tempfile
import backtest as b, bot
full = {s: [list(x) for x in b.load(s)] for s in b.SYMS}
bot.DIR = tempfile.mkdtemp()
rd = lambda n: open(os.path.join(bot.DIR, n), encoding="utf-8").read()
now = [0]
def fake(s, start=0): return [[r[0], *map(str, r[1:])] for r in full[s] if r[0] >= start and r[0] + bot.BAR <= now[0]]
bot.fetch = fake
for y, m in ((2020, 10), (2022, 4), (2026, 7)):
    for f in os.listdir(bot.DIR): os.remove(os.path.join(bot.DIR, f))
    t0 = b.ms(y, m); cfg = dict(start=t0, rules=bot.RULES); prev = ""; n = 0
    for i in [0, 1, 2, 3, *range(9, 1000, 5)]:                    # orasida "kompyuter o'chiq" uzilishlar bilan
        now[0] = t0 + i * bot.BAR; bot.report(cfg, bot.update(t0)); n += 1
        j = rd("jurnal.txt"); j = "" if j.startswith("Hali") else j
        assert j.startswith(prev), "jurnal orqaga o'zgardi"; prev = j
    end = json.loads(rd("BTCUSDT.json"))[-1][0] + 1
    ref = b.run({s: full[s] for s in full}, t0, end, close_end=False, **bot.RULES)
    assert f"{ref['curve'][-1][1]:.2f} $**" in rd("holat.md"); assert len(rd("savdolar.csv").splitlines()) - 1 == len(ref["trades"])
    print(y, m, "OK:", n, "tekshiruv,", len(ref["trades"]), "savdo, kapital", round(ref["curve"][-1][1], 2))
# 10% chegara: qattiq xavf bilan sun'iy sinov
r = b.run(full, b.ms(2018), b.ms(2020), close_end=False, **{**bot.RULES, "risk": .05})
assert r["halted"] and not r["pos"] and not [e for e in r["events"] if e[0] > r["halted"] + bot.BAR and "OLINDI" in e[2]]
print("10% chegara OK:", b.day(r["halted"]))
print(prev[-700:]); print(rd("holat.md"))

# sahifa namunasi: ochiq savdo bor payt
import shutil
for f in os.listdir(bot.DIR): os.remove(os.path.join(bot.DIR, f))
t0 = b.ms(2026, 7); now[0] = b.ms(2026, 9, 1); bot.report(dict(start=t0, rules=bot.RULES), bot.update(t0))
os.makedirs("sinov", exist_ok=True); shutil.copy(os.path.join(bot.DIR, "sahifa.html"), "sinov/sahifa_namuna.html")
