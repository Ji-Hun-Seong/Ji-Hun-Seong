// 분야 신호 — 어느 분야가 왜 움직이나 · 예전엔 그 뒤 어떻게 됐나 · 지난 공시/뉴스 찾기
(function () {
  const CSS = `
@media(min-width:1100px){.sgl{display:grid;grid-template-columns:1fr 1fr;gap:0 28px;grid-auto-flow:dense}.sgd{grid-column:1/-1}}.sgl>*{min-width:0}.sgr{display:block;width:100%;background:none;border:0;color:var(--txt);text-align:left;padding:13px 6px;border-radius:12px;cursor:pointer}.sgr:hover{background:var(--bg)}
.sgr .a{display:flex;align-items:center;gap:8px}.sgr .a b{font-size:15.5px;letter-spacing:-.02em}.sgr .a em{margin-left:auto;font-style:normal;font-weight:700;font-variant-numeric:tabular-nums;font-size:15.5px}.sgr .hot{font-size:11.5px;font-weight:700;color:#fff;background:#d9480f;border-radius:6px;padding:3px 7px}
.sgr .w{color:var(--sub);font-size:13.5px;line-height:1.55;margin-top:4px;overflow:hidden;text-overflow:ellipsis;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.sgd{padding:4px 6px 20px;border-bottom:1px solid var(--line)}.sgd h3{font-size:14px;margin:18px 0 8px}.sgd .n{display:block;font-size:14.5px;line-height:1.5;color:var(--txt);text-decoration:none;padding:8px 0;border-bottom:1px solid var(--line)}.sgd .n span{display:block;font-size:12.5px;color:var(--sub);margin-top:2px}
.sgs{display:grid;grid-template-columns:repeat(auto-fill,minmax(148px,1fr));gap:4px 12px}.sgs button{display:flex;justify-content:space-between;gap:8px;background:none;border:0;color:var(--txt);font-size:14px;padding:8px 4px;border-radius:8px;cursor:pointer;min-width:0}.sgs button:hover{background:var(--bg)}.sgs span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sgt{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}.sgt th{font-size:12.5px;color:var(--sub);font-weight:500;text-align:right;padding:6px 4px}.sgt td{text-align:right;padding:8px 4px;border-top:1px solid var(--line)}.sgt th:first-child,.sgt td:first-child{text-align:left}
#hm-g{min-width:0;max-width:100%;overflow:hidden;contain:inline-size}.sgc{display:flex;gap:10px;overflow-x:auto;scrollbar-width:none;margin:0 -20px;padding:2px 20px}.sgc::-webkit-scrollbar{display:none}.sgc button{flex:0 0 168px;background:var(--bg);border:0;border-radius:14px;padding:14px;text-align:left;color:var(--txt);cursor:pointer}.sgc b{display:block;font-size:14.5px}.sgc em{display:block;font-style:normal;font-size:20px;font-weight:700;margin:5px 0;font-variant-numeric:tabular-nums}.sgc span{font-size:12.5px;color:var(--sub);line-height:1.45;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.fdq{display:flex;gap:8px;margin-bottom:10px}.fdq input{flex:1;min-width:0;height:46px;border:0;border-radius:12px;background:var(--bg);color:var(--txt);font-size:16px;padding:0 14px}`;
  document.head.insertAdjacentHTML("beforeend", `<style>${CSS}</style>`);
  const get = async u => { const c = new AbortController(), t = setTimeout(() => c.abort(), 25000); try { return await (await fetch(u, {cache: "no-store", signal: c.signal})).json(); } finally { clearTimeout(t); } };
  const sg = (v, d = 1) => v == null ? "-" : (v > 0 ? "+" : "") + Number(v).toFixed(d) + "%", col = v => v > 0 ? "up" : v < 0 ? "dn" : "mut", dt = s => `${s.slice(0, 4)}.${+s.slice(4, 6)}.${+s.slice(6)}`, safe = u => /^https?:\/\//.test(u || "") ? esc(u) : "";
  const home = document.createElement("div"); home.className = "card w"; home.id = "hm-g"; ($("hm-s") || $("hm-m")).before(home); home.innerHTML = `<h2>지금 움직이는 분야</h2><div class="empty">불러오는 중…</div>`;
  const box = document.createElement("div"); box.className = "card"; box.id = "sg"; $("n-live").before(box); box.innerHTML = home.innerHTML;
  const fd = document.createElement("div"); fd.className = "card"; $("r-head").before(fd);
  let D0 = null, open = null, all = false, tm = 0;
  const lead = x => x.st.slice(0, 2).map(s => `${s[1]} ${sg(s[2])}`).join(", ");
  const wide = x => x.avg > 1 && x.md < x.avg / 3 ? "몇 종목만 크게 오름" : `${x.n}개 중 ${x.up}개 오름`;
  const why = x => x.list[0] ? esc(x.list[0].t) : `${wide(x)} · ${esc(lead(x))}`;
  const day = s => { const n = new Date(Date.now() + 9 * 36e5).toISOString().slice(0, 10); return s.slice(0, 10) === n ? `오늘 ${s.slice(11, 16)}` : `${+s.slice(5, 7)}월 ${+s.slice(8, 10)}일 기준`; };
  function draw() {
    const d = D0; if (!d) return; const T = d.items, H = [...T.filter(x => x.hot), ...T.filter(x => !x.hot)];
    home.innerHTML = `<button class="lk" data-sg-all>지금 움직이는 분야</button><div class="sgc">${H.slice(0, 8).map(x => `<button data-sg="${esc(x.t)}"><b>${esc(x.t)}</b><em class="${col(x.avg)}">${sg(x.avg)}</em><span>${why(x)}</span></button>`).join("")}</div>`;
    const L = all ? H : H.slice(0, 10);
    box.innerHTML = `<h2>지금 움직이는 분야 <span class="tiny mut">${esc(day(d.at))} · 시장 평균 ${sg(d.mkt)}</span></h2><p class="s2" style="margin:0 0 8px">분야에 든 종목들의 하루 등락 평균입니다. 눌러서 까닭과 예전 기록을 보세요.</p><div class="sgl">${L.map(x => `<button class="sgr" data-t2="${esc(x.t)}" aria-expanded="${open === x.t}"><div class="a"><b>${esc(x.t)}</b>${x.hot ? `<span class="hot">불붙음</span>` : ""}<em class="${col(x.avg)}">${sg(x.avg)}</em></div><div class="w">${why(x)}</div></button>${open === x.t ? det(x, d) : ""}`).join("")}</div>${H.length > 10 ? `<button class="more" id="sg-m">${all ? "줄이기" : `${H.length}개 분야 모두 보기`}</button>` : ""}`;
  }
  function det(x, d) {
    const s = d.sum, r = (n, k) => `<tr><td>${n}</td>${s[k].all.map(v => `<td class="${col(v.avg)}">${sg(v.avg)}</td>`).join("")}</tr>`;
    return `<div class="sgd">${x.list.length ? `<h3>하루 사이 나온 소식</h3>${x.list.map(n => `<a class="n" ${safe(n.u) ? `href="${safe(n.u)}" target="_blank" rel="noopener"` : ""}>${esc(n.t)}<span>${esc(n.s || "")} · ${esc(n.at.slice(11, 16))}</span></a>`).join("")}` : `<h3>하루 사이 나온 소식</h3><p class="s2" style="margin:0">이 분야 이름이 든 뉴스는 아직 없습니다.</p>`}
      <h3>이 분야의 종목 ${x.n}개 <span class="tiny mut">${wide(x)}</span></h3><div class="sgs">${x.st.slice(0, 14).map(q => `<button data-code="${q[0]}"><span>${esc(q[1])}</span><b class="${col(q[2])}">${sg(q[2])}</b></button>`).join("")}</div>
      <h3>예전에 분야가 불붙은 다음 날 아침에 샀다면</h3><table class="sgt"><tr><th>시장보다</th><th>1일 뒤</th><th>5일 뒤</th><th>10일 뒤</th><th>20일 뒤</th></tr>${r("가장 많이 오른 3종목", "top")}${r("덜 오른 종목", "lag")}</table>
      <p class="s2">${dt(d.from)}~${dt(d.to)} 모든 분야 ${s.all.all[0].n}번의 평균이고 수수료 0.35%를 뺐습니다. ${d.say || ""}</p>
      ${x.past.length ? `<h3>${esc(x.t)} 분야가 불붙었던 날 (모두 ${x.np}번)</h3><table class="sgt"><tr><th>날짜와 앞장선 종목</th><th>그날</th><th>5일 뒤</th><th>20일 뒤</th></tr>${x.past.map(e => `<tr><td>${dt(e.d)}<div class="tiny mut">${e.lead.map(l => esc(l[1])).join(", ")}</div></td><td class="${col(e.ex)}">${sg(e.ex)}</td><td class="${col(e.all[1])}">${sg(e.all[1])}</td><td class="${col(e.all[3])}">${sg(e.all[3])}</td></tr>`).join("")}</table><p class="s2">시장 평균보다 얼마나 더 오르고 내렸는지입니다.</p>` : ""}</div>`;
  }
  async function load() {
    if (document.hidden || !($("t-home").classList.contains("act") || $("t-scan").classList.contains("act")) || Date.now() - tm < 55000) return; tm = Date.now();
    try { const d = await get("api/sector"); if (d.error || !d.items) throw 0; D0 = d; draw(); } catch (e) { tm = Date.now() - 40000; if (!D0) [home, box].forEach(b => b.innerHTML = `<h2>지금 움직이는 분야</h2><div class="empty">시세를 받지 못했습니다. 잠시 뒤 다시 불러옵니다.</div>`); }
  }
  const go = t => { open = t; document.querySelector('nav button[data-t="scan"]').click(); draw(); const b = [...box.querySelectorAll("[data-t2]")].find(x => x.dataset.t2 === t); if (!b && t) { all = true; draw(); } setTimeout(() => { const y = [...box.querySelectorAll("[data-t2]")].find(x => x.dataset.t2 === t); y && y.scrollIntoView({block: "start"}); }, 30); };
  home.onclick = e => { const b = e.target.closest("[data-sg]"); if (b) go(b.dataset.sg); else if (e.target.closest("[data-sg-all]")) go(null); };
  box.onclick = e => { const s = e.target.closest("[data-code]"), t = e.target.closest("[data-t2]"); if (s) openStock(s.dataset.code); else if (t) { open = open === t.dataset.t2 ? null : t.dataset.t2; draw(); } else if (e.target.id === "sg-m") { all = !all; draw(); } };
  document.querySelector("nav").addEventListener("click", () => setTimeout(load, 50)); setInterval(load, 15000); document.addEventListener("visibilitychange", load); load();
  // ── 지난 공시·뉴스 찾기 ──
  fd.innerHTML = `<h2>지난 소식 찾기</h2><p class="s2" style="margin:0 0 12px">2014년부터 쌓인 공시와 소식 제목에서 찾습니다. 낱말을 띄어 쓰면 모두 든 것만 나옵니다.</p><form class="fdq"><input type="search" placeholder="예: 유상증자 결정, 자기주식 소각" aria-label="지난 소식 찾기"><button class="thbtn" style="background:var(--ink);color:var(--ink-fg);border-radius:12px;padding:0 18px">찾기</button></form><div id="fd-o"></div>`;
  fd.querySelector("form").onsubmit = async e => { e.preventDefault(); const q = fd.querySelector("input").value.trim(), o = $("fd-o"); if (q.length < 2) { o.innerHTML = `<div class="empty">두 글자 이상 적어 주세요.</div>`; return; } o.innerHTML = `<div class="empty">찾는 중…</div>`;
    try { const d = await get("api/find?n=40&s=" + encodeURIComponent(q)); o.innerHTML = d.items.length ? d.items.map(x => `<div class="sgd" style="padding:0;border:0"><a class="n" ${safe(x.u) ? `href="${safe(x.u)}" target="_blank" rel="noopener"` : ""}>${x.name ? `<b>${esc(x.name)}</b> ` : ""}${esc(x.t.replace(/\s+/g, " "))}<span>${esc(x.at.replace("T", " "))} · ${esc(x.src || x.kind)}</span></a></div>`).join("") : `<div class="empty">‘${esc(q)}’이(가) 든 제목이 없습니다. 더 짧은 낱말로 찾아보세요.</div>`; } catch (er) { o.innerHTML = `<div class="empty">찾지 못했습니다. 다시 눌러 주세요.</div>`; } };
})();
