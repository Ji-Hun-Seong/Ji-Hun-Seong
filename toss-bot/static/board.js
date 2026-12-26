// 🔎 발굴 종목 표 — PC(1024px 이상)에서 '대가'와 '필터'를 한 화면으로. 휴대폰은 기존 화면 그대로
// 빠르게 보이는 방법: ① 지난번 목록을 브라우저에 두고 바로 그림 ② 뒤에서 새 목록 확인(안 바뀌었으면 304) ③ 시세만 따로 받아 칸만 바꿈
(function () {
  const MQ = matchMedia("(min-width:1024px)"), D = {}, PX = {}, CH = 80;
  const S = {m: "kr", p: "value", c: [], sz: "all", ind: "", q: "", s: "", asc: false};
  const get = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch (e) { return d; } };
  const put = (k, v) => { try { localStorage.setItem(k, typeof v === "string" ? v : JSON.stringify(v)); } catch (e) {} };
  Object.assign(S, get("bd-s", {}), {q: ""});
  const save = () => put("bd-s", S);
  const el = id => document.getElementById(id);
  const nv = (v, d) => v == null ? `<i>-</i>` : Number(v).toLocaleString("ko-KR", {minimumFractionDigits: d, maximumFractionDigits: d});
  const mc = v => v == null ? `<i>-</i>` : v >= 10000 ? (v / 10000).toFixed(1) + "조" : Math.round(v).toLocaleString("ko-KR") + "억";
  const GN = {core: ["g", "핵심"], sat: ["y", "위성"], watch: ["", "관찰"], no: ["r", "부적합"]};
  const px = x => (PX[S.m] || {px: {}}).px[x.c] || [];
  const sc = x => S.p === "growth" ? x.growth : S.p === "value" ? x.value : x.total;
  const gr = x => S.p === "growth" ? x.vgrade && x.ggrade : S.p === "value" ? x.vgrade : x.grade;
  const chg = v => v == null ? `<i>-</i>` : `<span class="${v > 0 ? "up" : v < 0 ? "dn" : ""}">${v > 0 ? "+" : ""}${v.toFixed(2)}%</span>`;
  // [키, 제목, 값, 표시, 처음 누르면 낮은 순?, 좁은 화면에서 숨기는 순서]
  const COL = {
    sc: ["점수", sc, x => sc(x) == null ? `<i>-</i>` : `<b>${Math.round(sc(x))}</b>`],
    gr: ["등급", x => ({core: 3, sat: 2, watch: 1})[gr(x)] || 0, x => { const g = GN[gr(x)]; return g ? `<span class="tag ${g[0]}">${g[1]}</span>` : `<i>-</i>`; }],
    px: ["현재가", x => px(x)[0], x => px(x)[0] == null ? `<i>-</i>` : nv(px(x)[0], 0) + "원"],
    chg: ["등락률", x => px(x)[1], x => chg(px(x)[1])],
    mc: ["시가총액", x => x.mc, x => mc(x.mc)],
    per: ["PER", x => x.per, x => nv(x.per, 1), 1], pbr: ["PBR", x => x.pbr, x => nv(x.pbr, 2), 1],
    roe: ["ROE", x => x.fin.roe, x => pc(x.fin.roe), 0, "w1"], dy: ["배당", x => x.dy, x => pc(x.dy)],
    rev_g: ["매출 증가", x => x.fin.rev_g, x => pc(x.fin.rev_g), 0, "w1"]};
  const pc = v => v == null ? `<i>-</i>` : nv(v, 1) + "%";
  const val = (x, k) => k in x ? x[k] : x.fin[k];
  function cols() {
    const b = ["sc", "gr", ...(S.m === "kr" ? ["px", "chg"] : []), "mc", "per", "pbr", "roe", "dy", "rev_g"];
    S.c.forEach(([k]) => { if (!b.includes(k)) b.push(k); });
    return b;
  }
  const col = k => COL[k] || [SCR_U[k][1].replace(/ \(.*\)/, ""), x => val(x, k), x => val(x, k) == null ? `<i>-</i>` : scrFmt(k, val(x, k)), ["psr", "dr"].includes(k) ? 1 : 0];

  // 서버가 보낸 배열 → 기존 채점 규칙(heroRules)이 읽는 모양으로
  function parse(t) {
    const d = JSON.parse(t), C = Object.fromEntries(d.cols.map((k, i) => [k, i])), F = ["roe", "roe3", "opm", "npm", "dr", "cr", "payout", "rev_g", "op_g", "ni_g", "eg", "streak", "psr", "fcfy"];
    d.items = d.rows.map(r => { const g = k => r[C[k]], fin = {}; F.forEach(k => fin[k] = g(k));
      return {c: g("c"), n: g("n"), ind: g("ind") || "", mc: g("mc"), per: g("per"), pbr: g("pbr"), dy: g("dy"), fin, total: g("total"), value: g("value"), growth: g("growth"),
        style: g("style"), grade: g("grade"), vgrade: g("vg"), ggrade: g("gg"), heroes: {buffett: g("buf"), lynch: g("lyn")}, steady: {ok: g("ok"), rev5: g("rev5")},
        lynch_cat: g("cat"), why: g("why"), bad: g("bad"), held: g("held"), mcap_eok: g("mc"), scored: g("total") != null}; });
    delete d.rows; return d;
  }
  async function load(m) {
    const k = "bd-" + m;
    if (!D[m]) { const t = (() => { try { return localStorage.getItem(k); } catch (e) { return null; } })(); if (t) try { D[m] = parse(t); D[m].t = 0; D[m].raw = t; } catch (e) {} }
    if (D[m] && Date.now() - D[m].t < 60000) return;
    const r = await fetch("api/board?m=" + m, {cache: "no-cache"}); if (!r.ok) throw new Error("서버 응답 " + r.status);
    const t = await r.text(); if (t[0] !== "{" || t.startsWith('{"error"')) throw new Error("목록을 만들지 못했어요");
    if (D[m] && D[m].raw === t) { D[m].t = Date.now(); return; }
    D[m] = parse(t); D[m].raw = t; D[m].t = Date.now(); if (t.length < 600000) put(k, t);
    return true;
  }
  async function loadPx() {
    if (S.m !== "kr") return;
    if (!PX.kr) PX.kr = get("bd-px", null) || undefined;
    if (PX.kr && PX.kr.t && Date.now() - PX.kr.t < 15000) return;
    const d = await (await fetch("api/board-px?m=kr", {cache: "no-store"})).json();
    if (d.px) { PX.kr = {...d, t: Date.now()}; put("bd-px", d); return true; }
  }

  let list = [], shown = 0;
  const rules = () => heroRules(S.m);
  function pick() {
    const R = rules(), act = S.c.filter(c => c[2] !== "" && !isNaN(+c[2])), q = S.q.trim().toLowerCase();
    const inP = S.p === "value" ? x => x.scored && R.isV(x) : S.p === "growth" ? x => x.scored && R.isG(x) : () => true;
    const ok = (x, [k, o, v]) => { const a = val(x, k); if (a == null) return false; v = +v; return o === "lt" ? a < v : o === "le" ? a <= v : o === "ge" ? a >= v : a > v; };
    list = D[S.m].items.filter(x => inP(x) && (S.sz === "all" || x.mc == null || (S.sz === "big" ? x.mc >= 100000 : x.mc < 100000)) && (!S.ind || x.ind === S.ind)
      && act.every(c => ok(x, c)) && (!q || x.n.toLowerCase().includes(q) || x.c.toLowerCase().includes(q)));
    if (S.s !== "n" && !cols().includes(S.s)) { S.s = "sc"; S.asc = false; }
    const f = S.s === "n" ? null : col(S.s)[1], g = S.asc ? 1 : -1;
    list.sort(f ? (a, b) => { const u = f(a), v = f(b); return u == null ? (v == null ? 0 : 1) : v == null ? -1 : (u - v) * g || (b.mc || 0) - (a.mc || 0); } : (a, b) => a.n.localeCompare(b.n, "ko") * g);
  }
  const tr = (x, i, C) => `<tr data-i="${i}"><td class="no">${i + 1}</td><td class="nm" data-sc="${esc(x.c)}" data-us="${S.m === "kr" ? 0 : 1}" tabindex="0"><b>${esc(x.n)}</b>${x.held ? `<em title="내 계좌에 있음">보유</em>` : ""}<small>${esc(x.ind)}</small></td>${C.map(k => `<td class="${col(k)[4] || ""}" data-k="${k}">${col(k)[2](x)}</td>`).join("")}${S.m === "kr" && window.UI && UI.line ? UI.line(x) : `<td class="why w2">${esc((x.why || "").replace(/^[①-⑳]\s*/, ""))}</td>`}</tr>`;
  function more() {
    const C = cols(), b = el("bd-b"); if (!b || shown >= list.length) return;
    b.insertAdjacentHTML("beforeend", list.slice(shown, shown + CH).map((x, i) => tr(x, shown + i, C)).join("")); shown = Math.min(list.length, shown + CH);
  }
  function table() {
    if (!el("bd-t") || !D[S.m]) return;
    pick();
    const C = cols(), h = (k, l, c) => `<th class="${c || ""}" aria-sort="${S.s === k ? (S.asc ? "ascending" : "descending") : "none"}"><button data-s="${k}">${esc(l)}<span>${S.s === k ? (S.asc ? "↑" : "↓") : ""}</span></button></th>`;
    el("bd-t").innerHTML = `<thead><tr><th class="no"></th>${h("n", "종목", "nm")}${C.map(k => h(k, col(k)[0], col(k)[4])).join("")}<th class="why ${S.m === "kr" ? "" : "w2"}">${S.m === "kr" ? "한 줄 요약" : "고른 이유"}</th></tr></thead><tbody id="bd-b"></tbody>`;
    shown = 0; more();
    el("bd-n").textContent = `${fmtN(list.length)}개`;
    el("bd-e").textContent = list.length ? "" : "조건에 맞는 종목이 없어요. 조건을 하나 지워 보세요.";
  }
  function stamp() {
    const d = D[S.m], p = PX[S.m]; if (!el("bd-at") || !d) return;
    el("bd-at").textContent = `전체 ${fmtN(d.items.length)}개 중` + (S.m === "kr" ? (p ? ` · 시세 ${p.at.slice(5, 10).replace("-", "/")} ${p.at.slice(11)}` : " · 시세 받는 중") : " · 해외는 시세 없이 재무만");
  }
  function cells() {
    stamp(); const b = el("bd-b"); if (!b) return;
    if (S.s === "px" || S.s === "chg") return table();
    b.querySelectorAll('td[data-k="px"],td[data-k="chg"]').forEach(t => { const h = COL[t.dataset.k][2](list[t.parentNode.dataset.i]); if (t.innerHTML !== h) t.innerHTML = h; });
  }

  const PRE = () => [["value", "가치주"], ["growth", "성장주"], ["all", "전체"]];
  function bar() {
    const d = D[S.m]; if (!d || !el("bd-p")) return;
    const R = rules(), n = {value: d.items.filter(x => x.scored && R.isV(x)).length, growth: d.items.filter(x => x.scored && R.isG(x) && (S.p === "growth" && S.sz !== "mid" || x.mc == null || x.mc < 100000)).length, all: d.items.length};
    const same = c => JSON.stringify(c) === JSON.stringify(S.c) && S.p === "all";
    el("bd-p").innerHTML = PRE().map(([k, l]) => `<button data-p="${k}" class="${S.p === k && !(k === "all" && S.c.length) ? "on" : ""}">${l} <small>${n[k]}</small></button>`).join("")
      + SCR_P.map((p, i) => `<button data-q="${i}" class="${same(p[1]) ? "on" : ""}">${esc(p[0])}</button>`).join("")
      + SCR.saved.map((p, i) => `<span><button data-w="${i}" class="${same(p[1]) ? "on" : ""}">${esc(p[0])}</button><button data-x="${i}" aria-label="${esc(p[0])} 지우기">×</button></span>`).join("");
    const inds = {}; d.items.forEach(x => { if (x.ind) inds[x.ind] = (inds[x.ind] || 0) + 1; });
    el("bd-f").innerHTML = `<select id="bd-m" aria-label="나라">${HMKT.map(([k, l]) => `<option value="${k}"${k === S.m ? " selected" : ""}>${l.replace(/^\S+\s/, "")}</option>`).join("")}</select>
      <select id="bd-z" class="${S.sz !== "all" ? "on" : ""}" aria-label="시가총액">${[["all", "시가총액 전체"], ["big", "10조 이상"], ["mid", "10조 미만"]].map(([k, l]) => `<option value="${k}"${k === S.sz ? " selected" : ""}>${l}</option>`).join("")}</select>
      <select id="bd-i" class="${S.ind ? "on" : ""}" aria-label="업종"><option value="">업종 전체</option>${Object.entries(inds).sort((a, b) => b[1] - a[1]).map(([k, v]) => `<option value="${esc(k)}"${k === S.ind ? " selected" : ""}>${esc(k)} (${v})</option>`).join("")}</select>
      ${S.c.map(([k, o, v], i) => `<button class="on" data-c="${i}">${esc(SCR_U[k][1].replace(/ \(.*\)/, ""))} ${v === "" ? "값 입력" : esc(String(v)) + SCR_U[k][2] + " " + SCR_O[o]}</button>`).join("")}
      <button data-add="1">+ 조건</button>${S.c.length ? `<button class="tx" data-keep="1">저장</button>` : ""}${S.c.length || S.ind || S.sz !== "all" ? `<button class="tx" data-clear="1">조건 지우기</button>` : ""}`;
    const C = R.condOf(S.p); el("bd-r").hidden = !C;
    if (C) { let L = d.items.filter(x => x.scored); el("bd-rl").innerHTML = C.map(([l, f]) => { L = L.filter(f); return `<li>${l.replace(/<a [^>]*>.*?<\/a>/g, "")} <b>${L.length}개 남음</b></li>`; }).join(""); el("bd-rs").textContent = `${S.p === "value" ? "가치주" : "성장주"}는 어떻게 골랐나요? 조건 ${C.length}개`; }
  }
  function all() { save(); bar(); table(); stamp(); }
  function pop(i, at) {
    const p = el("bd-o"), c = S.c[i]; if (!c) return;
    p.innerHTML = `<select id="bo-k" aria-label="항목">${scrMetric(c[0])}</select><div><input id="bo-v" type="number" step="any" inputmode="decimal" aria-label="값" placeholder="값" value="${esc(String(c[2]))}"><select id="bo-o" aria-label="조건">${scrOpts(SCR_O, c[1])}</select></div><div><button data-del="1">지우기</button><button data-ok="1" class="on">완료</button></div>`;
    const r = at.getBoundingClientRect(), w = el("bd").getBoundingClientRect(); p.style.left = Math.min(r.left - w.left, w.width - 270) + "px"; p.style.top = r.bottom - w.top + 6 + "px"; p.hidden = false;
    const up = () => { c[0] = el("bo-k").value; c[1] = el("bo-o").value; c[2] = el("bo-v").value; if (S.p !== "value" && S.p !== "growth") S.p = "all"; save(); bar(); table(); };
    el("bo-k").onchange = el("bo-o").onchange = up; el("bo-v").oninput = up;
    el("bo-v").onkeydown = e => { if (e.key === "Enter" || e.key === "Escape") close(); };
    p.onclick = e => { if (e.target.dataset.del) { S.c.splice(i, 1); close(); } else if (e.target.dataset.ok) close(); };
    el("bo-v").focus();
  }
  function close() { const p = el("bd-o"); if (!p || p.hidden) return; p.hidden = true; S.c = S.c.filter(c => c[2] !== ""); all(); }

  function shell() {
    el("p-out").innerHTML = `<div id="bd"><div class="bd-h"><h2><span id="bd-n">종목</span></h2><span id="bd-at"></span><input id="bd-q" type="search" placeholder="이 목록에서 찾기" aria-label="이 목록에서 찾기" autocomplete="off"></div>
      <div class="bd-c" id="bd-p"></div><div class="bd-c" id="bd-f"></div><details id="bd-r" hidden><summary id="bd-rs"></summary><ol id="bd-rl"></ol></details>
      <div id="bd-o" hidden></div><table id="bd-t"></table><div id="bd-e" class="empty">불러오는 중…</div>
      <p class="tiny mut">종목을 누르면 차트·수급·재무·공시가 열려요. 등락률은 거래소 전일 종가 기준, PER·PBR이 비어 있으면 적자나 자본잠식이에요. 투자 권유가 아니에요.</p></div>`;
    el("bd-q").oninput = e => { S.q = e.target.value; table(); };
    const B = el("bd");
    B.addEventListener("change", e => { const v = e.target.value;
      if (e.target.id === "bd-m") { S.m = v; S.ind = ""; S.s = "sc"; S.asc = false; save(); show(true); }
      if (e.target.id === "bd-z") { S.sz = v; all(); } if (e.target.id === "bd-i") { S.ind = v; all(); } });
    B.addEventListener("click", async e => {
      const b = e.target.closest("button"), t = b && b.dataset;
      if (!e.target.closest("#bd-o") && !(t && t.c)) close();
      if (t) {
        if (t.s) { if (S.s === t.s) S.asc = !S.asc; else { S.s = t.s; S.asc = t.s === "n" || !!(COL[t.s] || col(t.s))[3]; } save(); return table(); }
        if (t.p) { S.p = t.p; if (t.p === "all") S.c = []; S.s = "sc"; S.asc = false; S.sz = t.p === "growth" ? "mid" : "all"; return all(); }
        const use = c => { S.p = "all"; S.c = JSON.parse(JSON.stringify(c)); S.sz = "all"; S.s = c[0][0]; S.asc = !!col(S.s)[3]; all(); };
        if (t.q) return use(SCR_P[t.q][1]); if (t.w) return use(SCR.saved[t.w][1]);
        if (t.x) { SCR.saved.splice(+t.x, 1); scrSave(); return bar(); }
        if (t.c) return pop(+t.c, b);
        if (t.add) { const k = (SCR_M.find(x => !S.c.some(c => c[0] === x[0])) || SCR_M[0])[0]; S.c.push([k, ["per", "pbr", "psr", "dr", "payout"].includes(k) ? "le" : "ge", ""]); bar(); return pop(S.c.length - 1, B.querySelector(`[data-c="${S.c.length - 1}"]`)); }
        if (t.clear) { S.c = []; S.ind = ""; S.sz = "all"; return all(); }
        if (t.keep) { const n = (await askText("이 조건의 이름", "내 필터", {ok: "저장"}) || "").trim(); if (!n) return; SCR.saved = SCR.saved.filter(x => x[0] !== n).concat([[n, JSON.parse(JSON.stringify(S.c))]]); scrSave(); return bar(); }
        return;
      }
      open(e.target.closest("tbody tr"));
    });
    B.addEventListener("keydown", e => { if (e.key === "Enter" && e.target.matches("td.nm")) open(e.target.parentNode); });
  }
  let top = 0;
  function open(r) { if (!r) return; const x = list[r.dataset.i]; top = scrollY; openStock(x.c, {us: S.m !== "kr", ctx: {kind: "hero", item: x}}); }

  async function show(keep) {
    if (!el("bd")) shell(); else if (!keep) scrollTo(0, top);          // 종목을 보고 돌아오면 보던 자리 그대로
    const m = S.m, busy = load(m), p = loadPx();                      // 둘 다 바로 시작 (기억해 둔 목록은 이 순간 D 에 들어옴)
    if (D[m]) { bar(); table(); stamp(); if (!keep) scrollTo(0, top); }
    else { el("bd-t").innerHTML = ""; el("bd-e").textContent = "불러오는 중…"; }
    try { if (await busy && m === S.m || !shown && D[m]) { bar(); table(); stamp(); } } catch (e) { if (!D[m] && el("bd-e")) el("bd-e").textContent = "불러오기 실패: " + e.message; }
    try { if (await p && m === S.m) cells(); } catch (e) { console.warn("시세", e); }
  }
  const live = () => MQ.matches && el("bd") && document.getElementById("t-pick").classList.contains("act") && !document.hidden;
  addEventListener("scroll", () => { if (live() && innerHeight + scrollY > document.documentElement.scrollHeight - 900) more(); }, {passive: true});
  setInterval(() => { if (live()) loadPx().then(ok => ok && cells()).catch(() => {}); }, 20000);
  document.addEventListener("click", e => { if (el("bd-o") && !el("bd-o").hidden && !e.target.closest("#bd") && document.contains(e.target)) close(); });
  MQ.addEventListener("change", () => { if (document.getElementById("t-pick").classList.contains("act")) { el("p-out").innerHTML = ""; pLoad(); } });
  window.BD = {redraw: () => { if (live()) table(); }, on: k => MQ.matches && (k === "hero" || k === "screen"), show, warm: () => { if (MQ.matches) { load(S.m).catch(() => {}); loadPx().catch(() => {}); } }};
})();
