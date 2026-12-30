// node --test tez/test.js   (internet kerak emas)
import test from "node:test";
import assert from "node:assert/strict";
import * as e from "./engine.js";
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-6, `${a} != ${b}`);
const T = e.BAR * 5_000_000;
function world(n, seed = 7) {                                   // tasodifiy, lekin har safar bir xil narxlar
  let x = seed; const rnd = () => (x = (x * 48271) % 2147483647) / 2147483647 - 0.5;
  const px = Object.fromEntries(e.SYMS.map((k, i) => [k, 100 * (i + 1)])), out = [];
  for (let i = 0; i < n; i++) { for (const k of e.SYMS) px[k] *= 1 + rnd() * 0.006; out.push([T + i * e.BAR, { ...px }]); }
  return out;
}
const W = world(700), first = () => e.init(Object.fromEntries(e.SYMS.map(k => [k, W.slice(0, 13).map(x => x[1][k])])), W[12][0]);

test("boshida 5 ta savdo, ikki yoʻnalishda", () => {
  const s = first();
  assert.deepEqual(new Set(s.pos.map(q => q.sym)), new Set(e.SYMS));
  const long = s.pos.filter(q => q.dir > 0).length; assert.ok(long === 2 || long === 3);
});
test("har shamda bitta savdo yopiladi, bittasi ochiladi, hisob toʻgʻri", () => {
  const s = first();
  let gross = 0, costs = 0;
  for (const [t, px] of W.slice(13)) {
    const n = s.n; e.step(s, t, px);
    assert.equal(s.n, n + 1); assert.equal(s.pos.length, 5); assert.equal(new Set(s.pos.map(q => q.sym)).size, 5);
    const x = s.trades[0]; gross += x.gross; costs += x.cost;
    near(x.gross, x.dir * x.sum * (x.b / x.a - 1));
    near(e.equity(s, px), 1000 + gross - costs - s.pos.reduce((a, q) => a + q.cost, 0) + e.unreal(s, px));
  }
  near(s.gross, gross);
  assert.equal(s.trades.length, 60);
});
test("tushishga savdo narx tushganda foyda beradi", () => {
  const s = first(), q = s.pos.find(q => q.dir < 0), px = e.last(s);
  px[q.sym] *= 0.9; near(e.unreal(s, px), q.sum * 0.1);
});
test("uzilib davom etish bir yoʻla hisoblash bilan bir xil, eski sham taʼsir qilmaydi", () => {
  const a = first(); for (const [t, px] of W.slice(13)) e.step(a, t, px);
  let b = first();
  W.slice(13).forEach(([t, px], i) => { e.step(b, t, px); e.step(b, t, px); if (i % 37 === 0) b = JSON.parse(JSON.stringify(b)); });
  assert.deepEqual(b, a);
});
test("yopilmagan sham olinmaydi, uzilgan vaqt toʻliq toʻldiriladi", async () => {
  const w = world(2300), real = globalThis.fetch;
  globalThis.fetch = async u => {
    const q = new URL(u).searchParams, k = q.get("symbol"), from = +q.get("startTime");
    const r = w.filter(x => x[0] - e.BAR >= from).slice(0, +q.get("limit")).map(x => [x[0] - e.BAR, "0", "0", "0", String(x[1][k])]);
    return { ok: true, json: async () => r };
  };
  try {
    const s = first(); await e.catchUp(s);
    assert.equal(s.t, w.at(-2)[0]); assert.equal(s.n, w.length - 1 - 13);
  } finally { globalThis.fetch = real; }
});
