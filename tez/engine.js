// Tez demo: har 5 daqiqada bitta savdo yopiladi va oʻrniga yangisi ochiladi. Virtual pul, real narxlar.
// Shu fayl ham GitHub Actionsʼda (bot.js), ham sahifada (index.html) ishlaydi, shuning uchun hisob bir xil chiqadi.
//
// Boshida 5 ta coinda birdan 5 ta savdo ochiladi, keyin coinlar navbat bilan almashadi (har savdo ~25 daqiqa).
// Yoʻnalish: oxirgi 1 soatda boshqalardan kuchli 2 ta coin oʻsishga, kuchsiz 2 tasi tushishga,
// oʻrtadagisi oʻz yoʻnalishiga qarab. Tushishga savdo uchun qarz foizi (funding) hisobga olinmagan.
export const SYMS = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT"];
export const BAR = 5 * 60 * 1000, LOOK = 12;                        // 12 sham = 1 soat
export const P = { capital: 1000, size: 0.02, fee: 0.001, slip: 0.0005 };  // xarajat har tomonga
const API = "https://data-api.binance.vision/api/v3/", KEEP = 60, HOUR = 3600000;

export const unreal = (s, px) => s.pos.reduce((a, q) => a + q.dir * q.qty * (px[q.sym] - q.px), 0);
export const equity = (s, px) => s.cash + unreal(s, px);

export function directions(hist, flip = 1) {
  const r = Object.fromEntries(SYMS.map(k => [k, hist[k].at(-1) / hist[k][0] - 1]));
  const o = [...SYMS].sort((a, b) => r[b] - r[a]);
  return Object.fromEntries(o.map((k, i) => [k, flip * (i < 2 ? 1 : i > 2 ? -1 : r[k] >= 0 ? 1 : -1)]));
}
function charge(s, notional, p) { const c = notional * (p.fee + p.slip); s.cash -= c; s.costs += c; return c; }
function open(s, sym, dir, px, t, p) {
  const sum = equity(s, last(s)) * p.size, cost = charge(s, sum, p);
  s.pos.push({ sym, dir, qty: sum / px, px, t, sum, cost });
}
function close(s, q, px, t, p) {
  const gross = q.dir * q.qty * (px - q.px), cost = q.cost + charge(s, q.qty * px, p);
  s.cash += gross; s.gross += gross; s.n++; if (gross > cost) s.wins++;
  s.pos = s.pos.filter(x => x !== q);
  s.trades = [{ sym: q.sym, dir: q.dir, t0: q.t, t1: t, a: q.px, b: px, sum: q.sum, gross, cost }, ...s.trades].slice(0, KEEP);
}
export const last = s => Object.fromEntries(SYMS.map(k => [k, s.hist[k].at(-1)]));

/** hist: {coin: [13 ta yopilish narxi]}, t: oxirgi sham yopilgan vaqt */
export function init(hist, t, p = P, flip = 1) {
  const s = { start: t, t, cash: p.capital, gross: 0, costs: 0, n: 0, wins: 0, hist: structuredClone(hist), pos: [], trades: [], curve: [[t, p.capital]] };
  const d = directions(s.hist, flip);
  for (const k of SYMS) open(s, k, d[k], s.hist[k].at(-1), t, p);
  return s;
}
/** t da yopilgan sham narxlari px bilan bir qadam: navbatdagi coinning savdosi yopilib, yangisi ochiladi. */
export function step(s, t, px, p = P, flip = 1) {
  if (t <= s.t) return;
  const hour = Math.floor(t / HOUR) > Math.floor(s.t / HOUR);
  for (const k of SYMS) s.hist[k] = [...s.hist[k], px[k]].slice(-LOOK - 1);
  const k = SYMS[(t / BAR) % SYMS.length];
  for (const q of s.pos.filter(q => q.sym === k)) close(s, q, px[k], t, p);
  open(s, k, directions(s.hist, flip)[k], px[k], t, p);
  s.t = t;
  if (hour) s.curve.push([t, +equity(s, px).toFixed(2)]);
}

const get = async q => {
  const r = await fetch(API + q, { signal: AbortSignal.timeout(20000) });
  if (!r.ok) throw new Error("Binance javobi " + r.status);
  return r.json();
};
/** Barcha coinda bor yopilgan shamlar: [[yopilish vaqti, {coin: narx}], ...]. Keyingi shami bor sham yopilgan hisoblanadi. */
export async function bars(from) {
  const all = await Promise.all(SYMS.map(async k => {
    const r = await get(`klines?symbol=${k}&interval=5m&limit=1000&startTime=${from}`);
    return new Map(r.slice(0, -1).map(x => [x[0] + BAR, +x[4]]));
  }));
  return [...all[0].keys()].filter(t => all.every(m => m.has(t))).sort((a, b) => a - b)
    .map(t => [t, Object.fromEntries(SYMS.map((k, i) => [k, all[i].get(t)]))]);
}
export async function begin(now = Date.now()) {
  const b = (await bars(now - (LOOK + 6) * BAR)).slice(-LOOK - 1);
  if (b.length <= LOOK) throw new Error("narx yetarli emas");
  return init(Object.fromEntries(SYMS.map(k => [k, b.map(x => x[1][k])])), b.at(-1)[0]);
}
/** Holatni hozirgi vaqtgacha yetkazadi; oʻtkazib yuborilgan shamlar ham birma-bir hisoblanadi. */
export async function catchUp(s) {
  for (;;) {
    const b = await bars(s.t);
    for (const [t, px] of b) step(s, t, px);
    if (b.length < 900) return s;
  }
}
export async function prices() {
  const r = await get("ticker/price?symbols=" + encodeURIComponent(JSON.stringify(SYMS)));
  return Object.fromEntries(r.map(x => [x.symbol, +x.price]));
}
