// 종목 첫 화면 (PC): 많이 찾는 · 해외 · 많이 오른 · 많이 내린 종목을 한 화면에. 좁은 화면은 원래 목록 그대로
(function () {
  if (typeof cHome !== "function") return; const wide = matchMedia("(min-width:1024px)"), old = cHome, H = {};
  const K = [["search", "많이 찾는 종목"], ["us", "해외 인기 종목"], ["up", "많이 오른 종목"], ["down", "많이 내린 종목"]];
  document.head.insertAdjacentHTML("beforeend", `<style>#c-home.sh4{display:grid;grid-template-columns:1fr 1fr;gap:12px;background:none;box-shadow:none;border:0;padding:0}#c-home.sh4 .card{margin:0}#c-home.sh4 .hh{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px}#c-home.sh4 h2{margin:0}
.shr{display:grid;grid-template-columns:20px minmax(0,1fr) auto 68px;gap:12px;align-items:baseline;width:100%;border:0;background:none;color:inherit;font:inherit;font-size:14.5px;text-align:left;padding:10px 8px;margin:0 -8px;box-sizing:content-box;border-radius:10px;cursor:pointer;font-variant-numeric:tabular-nums}.shr:hover{background:var(--bg)}.shr em{font-style:normal;color:var(--sub);font-size:13px}.shr b{font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.shr i{font-style:normal;text-align:right}</style>`);
  const px = x => x.px == null ? "" : x.us ? "$" + fmtN(x.px, 2) : fmtN(x.px) + "원", ch = v => v == null ? "" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(1)}%`;
  function part(k) {
    const b = document.querySelector(`#c-home [data-sh="${k}"]`), d = H[k]; if (!b) return; if (!d) { b.innerHTML = `<div class="empty">불러오는 중…</div>`; return; }
    if (!d.items) { b.innerHTML = `<div class="empty">지금 순위를 받지 못했습니다.</div>`; return; }
    b.previousElementSibling.lastElementChild.textContent = d.at ? d.at + " 기준" : "";
    b.innerHTML = d.items.map((x, i) => `<button class="shr" data-code="${esc(x.code)}" data-us="${x.us ? 1 : 0}"><em>${i + 1}</em><b>${esc(x.name)}</b><span>${px(x)}</span><i class="${x.chg > 0 ? "up" : x.chg < 0 ? "dn" : ""}">${ch(x.chg)}</i></button>`).join("");
  }
  const load = () => K.forEach(async ([k]) => { try { const d = await (await fetch("api/hot?k=" + k, {cache: "no-store"})).json(); if (d.items || !H[k]) H[k] = d; } catch (e) { H[k] = H[k] || {}; } part(k); });
  window.cHome = function () {
    if (!wide.matches) return old(); SD.prev = null; SD.req = (SD.req || 0) + 1; cq.value = "";
    $("c-out").innerHTML = `<div class="card sh4" id="c-home">${K.map(([k, t]) => `<div class="card"><div class="hh"><h2>${t}</h2><span class="tiny mut"></span></div><div data-sh="${k}"></div></div>`).join("")}</div>`;
    K.forEach(([k]) => part(k)); load();
  };
  $("c-out").addEventListener("click", e => { const b = e.target.closest(".shr"); if (b) openStock(b.dataset.code, {us: b.dataset.us === "1"}); });
  wide.addEventListener("change", () => { if ($("c-home")) window.cHome(); });
  setInterval(() => { if (document.querySelector("#c-home.sh4") && $("t-chart").classList.contains("act") && !document.hidden) load(); }, 60000);
  if ($("c-home") && wide.matches) window.cHome();
})();