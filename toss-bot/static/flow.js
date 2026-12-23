// 큰손이 사는 종목 — 외국인·기관 순매수 순위 (api/flow, 밤마다 갱신)
(function () {
  if (!$("t-pick")) return;
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c])), sg = (v, d = 1) => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(d) + "%", col = v => v > 0 ? "up" : v < 0 ? "dn" : "";
  const won = v => { const a = Math.abs(v), s = v > 0 ? "+" : v < 0 ? "−" : ""; return s + (a >= 10000 ? (a / 10000).toFixed(1) + "조" : a >= 10 ? Math.round(a).toLocaleString("ko-KR") + "억" : a.toFixed(1) + "억"); };
  let D = null, who = "f", side = 1, n = 1, more = 0, busy = false; const N = ["하루", "5일", "20일"], W = {f: "외국인", o: "기관", b: "둘 다"};
  document.head.insertAdjacentHTML("beforeend", `<style>
#fl .fb{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 6px}#fl .seg2{display:flex;background:var(--bg);border-radius:10px;padding:3px}#fl .seg2 button{border:0;background:none;color:var(--sub);font:inherit;font-size:13.5px;font-weight:600;padding:8px 13px;border-radius:8px;cursor:pointer;white-space:nowrap}#fl .seg2 button.act{background:var(--card);color:var(--txt);box-shadow:0 1px 3px rgba(0,0,0,.12)}
#fl .fg{display:grid;grid-template-columns:minmax(0,1fr);column-gap:32px}#fl .fr{display:grid;grid-template-columns:22px minmax(0,1fr) auto;gap:2px 10px;align-items:center;padding:11px 0;border:0;border-bottom:1px solid var(--line);background:none;color:inherit;font:inherit;text-align:left;cursor:pointer;width:100%}
#fl .fr i{font-style:normal;color:var(--sub);font-size:13px;grid-row:1/3}#fl .fr b{font-size:15px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#fl .fr em{font-style:normal;font-weight:700;font-size:15px;text-align:right;font-variant-numeric:tabular-nums}#fl .fr span{color:var(--sub);font-size:13px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#fl .fr span:last-child{text-align:right}#fl .fr span.up{color:var(--up)}#fl .fr span.dn{color:var(--dn)}#fl .fm{width:100%;border:0;background:var(--bg);color:var(--txt);font:inherit;font-size:14px;font-weight:600;padding:12px;border-radius:12px;margin-top:12px;cursor:pointer}
@media(min-width:1024px){#fl .fg{grid-template-columns:minmax(0,1fr) minmax(0,1fr);grid-auto-flow:column;grid-template-rows:repeat(var(--h),auto)}}</style>`);
  const box = document.createElement("div"); box.className = "card w"; box.id = "fl"; const sc = $("sc"); sc ? sc.after(box) : $("t-pick").prepend(box);
  const val = r => who === "b" ? r.f[n] + r.o[n] : r[who][n];
  function draw() {
    if (!D || D.error || !D.rows.length) { box.innerHTML = `<h2>외국인·기관이 사는 종목</h2><div class="empty">${!D ? "불러오는 중…" : D.error ? "불러오지 못했습니다. 잠시 뒤 다시 열어 주세요." : "오늘 밤 자료가 모이면 나옵니다."}</div>`; return; }
    const R = D.rows.filter(r => who === "b" ? r.f[n] * side > 0 && r.o[n] * side > 0 : r[who][n] * side > 0).sort((a, b) => side * (val(b) - val(a))).slice(0, more ? 30 : 10);
    const st = r => { const k = who === "o" ? r.so : r.sf; return who !== "b" && k * side >= 3 ? `${Math.abs(k)}일째 ${k > 0 ? "사는 중" : "파는 중"}` : ""; };
    const seg = (k, o, v) => `<div class="seg2">${o.map(([a, b]) => `<button data-k="${k}" data-v="${a}" class="${String(a) === String(v) ? "act" : ""}">${b}</button>`).join("")}</div>`;
    box.innerHTML = `<h2>외국인·기관이 ${side > 0 ? "사는" : "파는"} 종목</h2><p class="s2" style="margin:0">산 금액에서 판 금액을 뺀 값입니다. ${esc(D.date)} 기준, 거래가 많은 ${D.n}종목.</p>
      <div class="fb">${seg("who", Object.entries(W), who)}${seg("side", [[1, "많이 산"], [-1, "많이 판"]], side)}${seg("n", N.map((x, i) => [i, x]), n)}</div>
      <div class="fg" style="--h:${Math.ceil(R.length / 2)}">${R.map((r, i) => `<button class="fr" data-code="${r.c}"><i>${i + 1}</i><b>${esc(r.n)}</b><em>${won(val(r))}</em><span>${st(r) || (who === "b" ? `외국인 ${won(r.f[n])} · 기관 ${won(r.o[n])}` : r.m)}</span><span class="${col(r.r[n])}">${N[n]} ${r.r[n] == null ? "-" : sg(r.r[n])}</span></button>`).join("") || `<div class="empty">해당하는 종목이 없습니다.</div>`}</div>
      ${!more && R.length === 10 ? `<button class="fm" data-more>더 보기</button>` : ""}<p class="s2" style="margin:12px 0 0">큰손이 샀다고 꼭 오르지는 않습니다. 이 순위대로 샀을 때의 성적은 아직 시험하지 못했습니다.</p>`;
  }
  async function load() { if (busy || D && !D.error) return; busy = true; try { const r = await fetch("api/flow"); if (!r.ok) throw 0; D = await r.json(); } catch (e) { D = {error: 1}; } busy = false; draw(); }
  box.onclick = e => { const b = e.target.closest("button"); if (!b) return; const d = b.dataset; if (d.k) { if (d.k === "who") who = d.v; else if (d.k === "side") side = +d.v; else n = +d.v; more = 0; draw(); } else if ("more" in d) { more = 1; draw(); } else if (d.code) openStock(d.code); };
  document.querySelector('nav button[data-t="pick"]').addEventListener("click", load); draw(); if ($("t-pick").classList.contains("act")) load();
})();