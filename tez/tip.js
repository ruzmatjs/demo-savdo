// Grafik ustida barmoq yoki sichqoncha yurganda oʻsha vaqtdagi qiymatlarni koʻrsatadi. Ikkala sahifada ishlaydi.
(() => {
  const tip = document.getElementById("tip"); let cur;
  const off = () => { if (!cur) return; tip.hidden = true; const h = cur.querySelector(".hair"); h.setAttribute("x1", -9); h.setAttribute("x2", -9); cur = null; };
  const show = ev => {
    const s = ev.target.closest?.("svg[data-tip]"); if (s !== cur) off(); if (!s) return;
    const d = JSON.parse(s.dataset.tip), b = s.getBoundingClientRect(), x = (ev.clientX - b.left) / b.width * s.viewBox.baseVal.width; if (!d.length) return;
    const k = d.reduce((a, p) => Math.abs(p[0] - x) < Math.abs(a[0] - x) ? p : a), h = s.querySelector(".hair"); cur = s;
    h.setAttribute("x1", k[0]); h.setAttribute("x2", k[0]); h.setAttribute("y2", s.dataset.h);
    tip.textContent = k[1].join("\n"); tip.hidden = false;
    tip.style.left = Math.max(4, Math.min(ev.clientX + 14, innerWidth - tip.offsetWidth - 12)) + scrollX + "px"; tip.style.top = ev.clientY + scrollY + 18 + "px";
  };
  document.addEventListener("pointermove", show); document.addEventListener("pointerdown", show); document.addEventListener("pointercancel", off); document.documentElement.addEventListener("pointerleave", off);
})();
