// 눈여겨볼 공시 — 발굴 화면. 과거에 그 뒤 주가가 뚜렷하게 달랐던 공시만 (api/notable)
(function () {
  if (!$("t-pick")) return; let D = null, busy = false;
  const box = document.createElement("div"); box.className = "card w"; box.id = "nt"; const at = $("fl") || $("sc"); at ? at.before(box) : $("t-pick").prepend(box);
  document.head.insertAdjacentHTML("beforeend", `<style>#nt h3{font-size:15px;margin:20px 0 2px}:is(#nt,#nt-bb) .ng{display:grid;grid-template-columns:1fr;column-gap:32px}@media (min-width:900px){:is(#nt,#nt-bb) .ng{grid-template-columns:1fr 1fr}}:is(#nt,#nt-bb) .ntr{display:flex;align-items:center;gap:12px;border-bottom:1px solid var(--line);min-width:0}:is(#nt,#nt-bb) .ntr button{flex:1;min-width:0;border:0;background:none;color:var(--txt);font:inherit;text-align:left;padding:12px 0;cursor:pointer}:is(#nt,#nt-bb) .ntr b{font-size:15.5px}:is(#nt,#nt-bb) .ntr span{display:block;color:var(--sub);font-size:13.5px;margin-top:2px}:is(#nt,#nt-bb) .ntr a{color:var(--sub);font-size:13px;white-space:nowrap;padding:12px 0}</style>`);
  const dd = d => `${+d.slice(5, 7)}월 ${+d.slice(8)}일`, row = (x, s) => `<div class="ntr"><button data-code="${esc(x.c)}"><b>${esc(x.n)}</b><span>${s}</span></button>${x.u ? `<a href="${esc(x.u)}" target="_blank" rel="noopener">${dd(x.d)} 원문</a>` : `<a>${dd(x.d)}</a>`}</div>`;
  // 조회용: 자사주 취득 공시를 날짜순으로만 (평가·고르기 없음)
  let all = false;
  function facts(L) {
    let b = $("nt-bb"); if (!b) { b = document.createElement("div"); b.className = "card w"; b.id = "nt-bb"; box.before(b); b.onclick = e => { const c = e.target.closest("[data-code]"); if (c) openStock(c.dataset.code); else if (e.target.closest("[data-all]")) { all = !all; facts(L); } }; }
    b.innerHTML = `<h2>자사주 취득 공시</h2><p class="s2" style="margin:0">최근 30일 동안 자기 주식을 사기로 한 회사를 공시가 나온 순서대로 보여 줍니다. 추천이 아닙니다.</p>${L.length ? `<div class="ng">${(all ? L : L.slice(0, 10)).map(x => row(x, esc([x.m, x.k].filter(Boolean).join(" · ")))).join("")}</div>${L.length > 10 ? `<button class="more" data-all>${all ? "접기" : `${L.length}건 모두 보기`}</button>` : ""}` : `<div class="empty">최근 30일 동안 나온 공시가 없습니다.</div>`}`;
  }
  function draw() {
    if (!D) { box.innerHTML = `<h2>눈여겨볼 공시</h2><div class="empty">불러오는 중…</div>`; return; } if (D.error) { box.innerHTML = `<h2>눈여겨볼 공시</h2><div class="empty">불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.</div>`; return; }
    const A = (D.buy || []).filter(x => x.g), B = (D.buy || []).filter(x => !x.g), S = D.say || {}, g = L => `<div class="ng">${L}</div>`;
    if (!D.buy) facts(D.bb || []);
    box.innerHTML = `<h2>눈여겨볼 공시</h2><p class="s2" style="margin:0">${dd(D.from)}부터 나온 코스피 공시 가운데, 과거에 그 뒤 주가가 뚜렷하게 달랐던 것만 골랐습니다.</p>
      ${D.buy ? `<h3>자기 주식을 사기로 한 회사</h3><p class="s2" style="margin:0">${esc(S.a)}</p>${A.length ? g(A.map(x => row(x, esc(x.w))).join("")) : `<div class="empty">이번에는 없습니다.</div>`}
      ${B.length ? `<h3>자기 주식을 사지만 효과가 작았던 쪽</h3><p class="s2" style="margin:0">${esc(S.b)}</p>${g(B.map(x => row(x, esc(x.w))).join(""))}` : ""}` : ""}
      ${D.bad.length ? `<h3>조심할 공시</h3><p class="s2" style="margin:0">이런 공시 뒤에는 10거래일 동안 평균보다 1~9% 못했습니다. 회사 이름을 누르면 종류마다 다른 숫자를 볼 수 있습니다.</p>${g(D.bad.slice(0, 16).map(x => row(x, esc(x.k))).join(""))}` : ""}
      <p class="s2" style="margin:14px 0 0;font-size:13px">평균이라서 절반 가까이는 반대로 움직였습니다.${D.buy ? " " + esc(S.foot) : ""}</p>`;
  }
  async function load() { if (busy || D && !D.error) return; busy = true; try { const r = await fetch("api/notable", {signal: AbortSignal.timeout(30000)}); if (!r.ok) throw 0; D = await r.json(); } catch (e) { D = {error: 1}; } busy = false; draw(); }
  box.onclick = e => { const b = e.target.closest("[data-code]"); if (b) openStock(b.dataset.code); };
  document.addEventListener("pick-open", load); draw(); if ($("t-pick").classList.contains("act")) load();
})();