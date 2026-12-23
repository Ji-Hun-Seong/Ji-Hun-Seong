// 눈여겨볼 공시 — 발굴 화면. 과거에 그 뒤 주가가 뚜렷하게 달랐던 공시만 (api/notable)
(function () {
  if (!$("t-pick")) return; let D = null, busy = false;
  const box = document.createElement("div"); box.className = "card w"; box.id = "nt"; const at = $("fl") || $("sc"); at ? at.before(box) : $("t-pick").prepend(box);
  document.head.insertAdjacentHTML("beforeend", `<style>#nt h3{font-size:15px;margin:20px 0 2px}#nt .ng{display:grid;grid-template-columns:1fr;column-gap:32px}@media (min-width:900px){#nt .ng{grid-template-columns:1fr 1fr}}#nt .ntr{display:flex;align-items:center;gap:12px;border-bottom:1px solid var(--line);min-width:0}#nt .ntr button{flex:1;min-width:0;border:0;background:none;color:var(--txt);font:inherit;text-align:left;padding:12px 0;cursor:pointer}#nt .ntr b{font-size:15.5px}#nt .ntr span{display:block;color:var(--sub);font-size:13.5px;margin-top:2px}#nt .ntr a{color:var(--sub);font-size:13px;white-space:nowrap;padding:12px 0}</style>`);
  const dd = d => `${+d.slice(5, 7)}월 ${+d.slice(8)}일`, row = (x, s) => `<div class="ntr"><button data-code="${esc(x.c)}"><b>${esc(x.n)}</b><span>${s}</span></button>${x.u ? `<a href="${esc(x.u)}" target="_blank" rel="noopener">${dd(x.d)} 원문</a>` : `<a>${dd(x.d)}</a>`}</div>`;
  const why = x => [x.hi != null && x.hi <= 70 ? `1년 최고가의 ${Math.round(x.hi)}%까지 내려옴` : "", x.again ? "1년 안에 또 매입" : "", x.cap >= 50000 ? "시가총액 5조원 이상" : ""].filter(Boolean).join(", ") || "처음 매입하고 주가도 높은 편";
  function draw() {
    if (!D) { box.innerHTML = `<h2>눈여겨볼 공시</h2><div class="empty">불러오는 중…</div>`; return; } if (D.error) { box.innerHTML = `<h2>눈여겨볼 공시</h2><div class="empty">불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.</div>`; return; }
    const A = D.buy.filter(x => x.g), B = D.buy.filter(x => !x.g), g = L => `<div class="ng">${L}</div>`;
    box.innerHTML = `<h2>눈여겨볼 공시</h2><p class="s2" style="margin:0">${dd(D.from)}부터 나온 코스피 공시 가운데, 과거에 그 뒤 주가가 뚜렷하게 달랐던 것만 골랐습니다.</p>
      <h3>자기 주식을 사기로 한 회사</h3><p class="s2" style="margin:0">많이 빠졌거나 1년 안에 또 사는 회사입니다. 과거에는 10거래일 동안 평균보다 2.1%(2014~2020년), 2.7%(2021~2026년) 더 올랐습니다.</p>${A.length ? g(A.map(x => row(x, why(x))).join("")) : `<div class="empty">이번에는 없습니다.</div>`}
      ${B.length ? `<h3>자기 주식을 사지만 효과가 작았던 쪽</h3><p class="s2" style="margin:0">시가총액이 5조원을 넘거나, 처음 사면서 주가도 많이 빠지지 않은 회사는 평균과 비슷하거나 못했습니다.</p>${g(B.map(x => row(x, why(x))).join(""))}` : ""}
      ${D.bad.length ? `<h3>조심할 공시</h3><p class="s2" style="margin:0">이런 공시 뒤에는 10거래일 동안 평균보다 1~9% 못했습니다. 회사 이름을 누르면 종류마다 다른 숫자를 볼 수 있습니다.</p>${g(D.bad.slice(0, 16).map(x => row(x, esc(x.k))).join(""))}` : ""}
      <p class="s2" style="margin:14px 0 0;font-size:13px">평균이라서 절반 가까이는 반대로 움직였습니다. 살 양이 시가총액의 1%도 안 되면 효과가 없었으니 원문에서 금액을 확인하세요.</p>`;
  }
  async function load() { if (busy || D && !D.error) return; busy = true; try { const r = await fetch("api/notable"); if (!r.ok) throw 0; D = await r.json(); } catch (e) { D = {error: 1}; } busy = false; draw(); }
  box.onclick = e => { const b = e.target.closest("[data-code]"); if (b) openStock(b.dataset.code); };
  document.querySelector('nav button[data-t="pick"]').addEventListener("click", load); draw(); if ($("t-pick").classList.contains("act")) load();
})();