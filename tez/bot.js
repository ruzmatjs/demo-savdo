// node tez/bot.js            - holatni demo/tez.json da yangilaydi (birinchi marta: 5 ta savdo ochadi)
// node tez/bot.js sinov 60   - oxirgi 60 kun narxlarida sinaydi, hech narsa yozmaydi
import fs from "node:fs";
import * as e from "./engine.js";
const FILE = new URL("../demo/tez.json", import.meta.url);

if (process.argv[2] === "sinov") {
  const days = +process.argv[3] || 60, all = [];
  for (let t = Math.floor(Date.now() / e.BAR) * e.BAR - days * 86400000; ;) {
    const b = await e.bars(t); all.push(...b);
    if (b.length < 900) break;
    t = b.at(-1)[0];
  }
  const H = Object.fromEntries(e.SYMS.map(k => [k, all.slice(0, e.LOOK + 1).map(x => x[1][k])]));
  const run = (name, p, flip) => {
    const s = e.init(H, all[e.LOOK][0], p, flip);
    let long = 0, both = 0, n = 0;
    for (const [t, px] of all.slice(e.LOOK + 1)) { e.step(s, t, px, p, flip); const l = s.pos.filter(q => q.dir > 0).length; long += l / 5; both += l > 0 && l < 5; n++; }
    const eq = e.equity(s, e.last(s));
    console.log(`${name}: ${eq.toFixed(0)}$ | narxdan ${s.gross.toFixed(1)}$ | xarajat ${s.costs.toFixed(1)}$ | savdo ${s.n} | yutuq ${(100 * s.wins / s.n).toFixed(0)}% | oʻsishga ${(100 * long / n).toFixed(0)}% | ikki yoʻnalish birga ${(100 * both / n).toFixed(0)}%`);
  };
  console.log(`${days} kun, ${all.length} sham, ${new Date(all[0][0]).toISOString()} - ${new Date(all.at(-1)[0]).toISOString()}`);
  run("Qoida", e.P, 1);
  run("Qoida, xarajatsiz", { ...e.P, fee: 0, slip: 0 }, 1);
  run("Teskari yoʻnalish", e.P, -1);
  run("Teskari, xarajatsiz", { ...e.P, fee: 0, slip: 0 }, -1);
  run("Savdo hajmi 20%", { ...e.P, size: 0.2 }, 1);
} else {
  const s = fs.existsSync(FILE) ? await e.catchUp(JSON.parse(fs.readFileSync(FILE, "utf8"))) : await e.begin();
  fs.writeFileSync(FILE, JSON.stringify(s));
  console.log(`tez demo: ${e.equity(s, e.last(s)).toFixed(2)} $, yopilgan ${s.n}, ochiq ${s.pos.length}, ${new Date(s.t).toISOString()} gacha`);
}
