// 장 시작 전에 볼 것 — 거래일 0시~9시에만 홈 맨 위에. 밤사이 미국 + 예전엔 어땠나 + 어제 큰손·분야 + 오늘 일정
(function () {
  const H = $("hm"); if (!H) return; const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c])), sg = (v, d = 1) => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(d) + "%", col = v => v > 0 ? "up" : v < 0 ? "dn" : "";
  // 2010~2026년, 나스닥이 그만큼 움직인 다음 날 코스피: [이 값부터, 말, 날 수, 시작 평균, 오른 값으로 시작 %, 시작 뒤 더 오른 %]
  const P = [[2, "2% 넘게 오른", 182, 1.19, 95, 39], [1, "1~2% 오른", 507, .65, 91, 42], [0, "1% 안쪽으로 오른", 1482, .25, 75, 47], [-1, "1% 안쪽으로 내린", 1109, -.06, 43, 50], [-2, "1~2% 내린", 376, -.62, 14, 58], [-99, "2% 넘게 내린", 219, -1.27, 8, 55]];
  const k = new Date(Date.now() + 324e5), hr = k.getUTCHours() + k.getUTCMinutes() / 60, wd = k.getUTCDay(), day = k.toISOString().slice(0, 10), pd = new Date(+k - 864e5 * (wd === 1 ? 3 : 1)).toISOString().slice(0, 10), E = window.cal_ || [];
  const shut = (d, w) => E.some(e => e.d === d && e.k === "휴장" && e.t.includes(w) && e.t.includes("쉼")), force = location.hash === "#brief";
  if (!force && (hr >= 9 || !wd || wd === 6 || shut(day, "한국"))) return;
  document.head.insertAdjacentHTML("beforeend", `<style>
#hm-z{order:0}#hm-z .z3{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:14px 0 4px}#hm-z .z3 span{display:block;color:var(--sub);font-size:13px}#hm-z .z3 b{font-size:21px;letter-spacing:-.03em;font-variant-numeric:tabular-nums}
#hm-z .zp{background:var(--bg);border-radius:12px;padding:14px 16px;margin:14px 0 4px;font-size:15px;line-height:1.6}#hm-z .zp b{font-weight:750}#hm-z .zp small{display:block;color:var(--sub);font-size:13px;margin-top:4px}
#hm-z dl{display:grid;grid-template-columns:auto minmax(0,1fr);gap:10px 16px;margin:16px 0 0;font-size:15px;line-height:1.5}#hm-z dt{color:var(--sub);font-size:13.5px;padding-top:1px;white-space:nowrap}#hm-z dd{margin:0}@media(max-width:600px){#hm-z dt{white-space:normal;width:92px;word-break:keep-all}}#hm-z dd button{border:0;background:none;color:inherit;font:inherit;font-weight:650;padding:0;cursor:pointer}</style>`);
  const z = document.createElement("div"); z.className = "card w"; z.id = "hm-z"; z.innerHTML = `<h2>장 시작 전에 볼 것</h2><div class="empty">불러오는 중…</div>`; (H.querySelector(".hL") || H).prepend(z);
  const J = async u => { try { const r = await fetch(u); return r.ok ? await r.json() : null; } catch (e) { return null; } };
  async function go() {
    const [T, S, F] = await Promise.all([J("api/ticker"), J("api/sector"), J("api/flow")]), g = q => ((T || {}).items || []).find(x => x.k === q), n = g(".IXIC"), closed = shut(pd, "미국"), dst = +new Intl.DateTimeFormat("en", {timeZone: "America/New_York", hour: "numeric", hourCycle: "h23"}).format(new Date()) - k.getUTCHours(), end = (dst + 24) % 24 === 11 ? 5 : 6, live = wd !== 1 && hr < end;
    let h = `<h2>장 시작 전에 볼 것</h2>`;
    if (closed) h += `<p class="s2">밤사이 미국 증시는 쉬었습니다.</p>`;
    else if (n) { const p = P.find(x => n.r >= x[0]) || P[5];
      h += `<div class="z3">${[["나스닥", n], ["S&P 500", g(".INX")], ["반도체", g(".SOX")]].map(([a, x]) => x ? `<div><span>${a}</span><b class="${col(x.r)}">${sg(x.r)}</b></div>` : "").join("")}</div>
        <div class="zp">나스닥이 ${p[1]} 다음 날 코스피가 오른 값으로 시작한 날은 <b>${p[4]}%</b>, 시작한 뒤에 더 오른 날은 <b>${p[5]}%</b>였습니다.${p[0] >= 1 ? " 아침에 따라 사면 이미 늦은 날이 많았습니다." : p[0] <= -2 ? " 크게 내려 시작한 뒤에는 조금 되오른 날이 더 많았습니다." : ""}<small>2010~2026년 ${p[2].toLocaleString("ko-KR")}일 평균, 시작 값 ${sg(p[3])}.${live ? " 미국 장이 아직 열려 있어 바뀔 수 있습니다." : ""}</small></div>`; }
    const D = [], q = s => `<button data-code="${s.c}">${esc(s.n)}</button>`;
    if (F && F.rows && F.rows.length) { const R = F.rows.filter(r => r.f[0] > 0 && r.o[0] > 0).sort((a, b) => b.f[0] + b.o[0] - a.f[0] - a.o[0]).slice(0, 4); if (R.length) D.push(["외국인·기관이 함께 산 종목", R.map(q).join(", ")]); }
    if (S && S.items) { const R = S.items.filter(x => x.ex > 1).slice(0, 3); if (R.length) D.push(["어제 오른 분야", R.map(x => `<button data-sig>${esc(x.t)}</button> <span class="${col(x.avg)}">${sg(x.avg)}</span>`).join(", ")]); }
    const C = E.filter(e => e.d === day); if (C.length) D.push(["오늘 일정", C.map(e => esc(e.t)).join(", ")]);
    z.innerHTML = h + (D.length ? `<dl>${D.map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join("")}</dl>` : ""); if (!n && !D.length) z.remove();
  }
  z.onclick = e => { const c = e.target.closest("[data-code]"); if (c) openStock(c.dataset.code); else if (e.target.closest("[data-sig]")) $("hm-g") && $("hm-g").querySelector("button,[role=button],.card")?.click(); };
  go(); setInterval(() => { if (!document.hidden && $("hm-z")) go(); }, 300000);
})();