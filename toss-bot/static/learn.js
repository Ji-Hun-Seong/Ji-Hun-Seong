// 배움 — 금융 백과 · 재무제표 실험 · 계산기 · 퀴즈 · 전문 백과 연결
(function () {
  const CSS = `
#t-learn .card h2{margin-bottom:10px}
.lh{padding:26px 22px!important;background:linear-gradient(135deg,color-mix(in srgb,#f2c230 24%,var(--card)),var(--card) 62%)!important}
.lh h1{font-size:25px;font-weight:800;letter-spacing:-.04em;line-height:1.3;margin:0 0 8px;display:block}.lh p{color:var(--sub2);font-size:14.5px;line-height:1.65;margin:0 0 16px}
.lq{display:flex;align-items:center;gap:10px;height:50px;border-radius:14px;background:var(--bg);padding:0 16px}.lq svg{width:19px;height:19px;flex:none;fill:none;stroke:var(--sub);stroke-width:2;stroke-linecap:round}.lq input{flex:1;min-width:0;border:0;background:none;color:var(--txt);font-size:16px;outline:0}.lq:focus-within{box-shadow:0 0 0 2px var(--ac)}
.lch{display:grid;gap:8px}.lch button{display:flex;align-items:center;gap:14px;width:100%;text-align:left;background:none;border:0;color:var(--txt);padding:11px 8px;border-radius:12px;cursor:pointer}.lch button:hover,.lp:hover{background:var(--bg)}
.lch .rg{width:44px;height:44px;flex:none}.lch .rg circle{fill:none;stroke-width:4}.lch b{display:block;font-size:15.5px;letter-spacing:-.02em}.lch span span{display:block;color:var(--sub);font-size:13px;margin-top:3px}
.lp{display:block;width:100%;text-align:left;background:none;border:0;border-radius:12px;padding:12px 10px;color:var(--txt);cursor:pointer}.lp b{font-size:15px}.lp b i{font-style:normal;color:var(--ac);font-size:12px;margin-left:6px;font-weight:600}.lp span{display:block;color:var(--sub);font-size:13.5px;line-height:1.55;margin-top:3px}
.lpg{max-width:720px;margin:0 auto}.lpg .card{padding:24px}.lpg h1{font-size:27px;font-weight:800;letter-spacing:-.04em;line-height:1.3;display:block;margin:6px 0 12px}.lpg .one{font-size:17.5px;line-height:1.65;font-weight:600;letter-spacing:-.02em}
.lpg .lm{background:color-mix(in srgb,#f2c230 15%,var(--card));border-radius:16px;padding:18px;margin:18px 0;font-size:15.5px;line-height:1.75}.lpg .lm b{display:block;font-size:13px;margin-bottom:6px;color:color-mix(in srgb,#b98900 70%,var(--txt))}
.lpg table{width:100%;border-collapse:collapse;margin:4px 0 16px;font-size:15px}.lpg td{padding:10px 4px;border-bottom:1px solid var(--line);vertical-align:top;line-height:1.5}.lpg td:last-child{text-align:right;font-weight:600;font-variant-numeric:tabular-nums}.lpg table.txt td:last-child{text-align:left;font-weight:500}.lpg table.txt td:first-child{white-space:nowrap;color:var(--sub)}.lpg tr.eq td{font-weight:800}.lpg tr:last-child td{border-bottom:0}
.lpg .fm{font-size:14.5px;font-weight:600;line-height:1.6;background:var(--bg);border-radius:12px;padding:13px 15px;margin-bottom:16px}
.lpg .pt{display:grid;grid-template-columns:84px 1fr;gap:4px 12px;font-size:15px;line-height:1.7;padding:12px 0;border-top:1px solid var(--line)}.lpg .pt b{font-size:13.5px;line-height:1.9}.lpg .pt.g b{color:var(--ok,#0a8f5b)}.lpg .pt.w b{color:#c9671a}
.lk2{display:flex;flex-wrap:wrap;gap:8px}.lk2 a,.lk2 button{border:0;background:var(--bg);color:var(--txt);border-radius:99px;padding:9px 14px;font-size:14px;font-weight:600;text-decoration:none;cursor:pointer}.lk2 a::after{content:" ↗";color:var(--sub)}
.lnx{display:flex;gap:10px;margin:4px 0 12px}.lnx button{flex:1;border:0;border-radius:14px;padding:15px;font-size:15px;font-weight:700;background:var(--card);color:var(--txt);cursor:pointer}.lnx button.p{background:var(--ink);color:var(--ink-fg)}
.lbk{background:none;border:0;color:var(--sub);font-size:14px;font-weight:600;padding:10px 4px;cursor:pointer}
.lsg{display:grid;gap:22px}.lsl{display:grid;gap:12px}.lsl label{display:grid;grid-template-columns:104px 1fr 84px;align-items:center;gap:10px;font-size:14px}.lsl b{text-align:right;font-variant-numeric:tabular-nums;font-size:14px}.lsl input{width:100%;accent-color:var(--ac);height:28px}
.lbar{display:flex;gap:2px;height:34px;margin:4px 0 10px}.lbar i{display:block;min-width:0;border-radius:4px;transition:flex .25s}.llg{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:13px;color:var(--sub2)}.llg i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px}
.lq3{display:grid;gap:14px}.lq3 h3{font-size:14px;margin:0 0 4px}.lq3 div.q{display:flex;justify-content:space-between;font-size:14px;padding:6px 0;border-bottom:1px solid var(--line);font-variant-numeric:tabular-nums}.lq3 .q:last-child{border:0;font-weight:800}
.lsay{background:var(--bg);border-radius:14px;padding:15px;font-size:14.5px;line-height:1.7}
.lcx{display:grid;gap:10px;background:var(--bg);border-radius:16px;padding:16px;margin-bottom:16px}.lcx label{display:flex;justify-content:space-between;align-items:center;gap:12px;font-size:14px}.lcx input{width:150px;height:42px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--txt);text-align:right;padding:0 12px;font-size:16px;font-variant-numeric:tabular-nums}.lcx .o{display:flex;justify-content:space-between;gap:12px;font-size:14.5px;padding-top:9px;border-top:1px solid var(--line)}.lcx .o b{font-size:16px;text-align:right}
.lqz button{display:block;width:100%;text-align:left;border:1px solid var(--line);background:none;color:var(--txt);border-radius:12px;padding:14px;margin-top:8px;font-size:15px;font-weight:600;cursor:pointer}.lqz button.ok{border-color:#0ca37a;background:color-mix(in srgb,#0ca37a 12%,transparent)}.lqz button.no{opacity:.55}
@media(min-width:760px){.lch{grid-template-columns:1fr 1fr}.lsg{grid-template-columns:1fr 1.25fr}.lq3{grid-template-columns:repeat(3,1fr)}.lps{display:grid;grid-template-columns:1fr 1fr;gap:2px 10px}}
@media(max-width:1023px){nav button{font-size:10.5px!important;padding-left:0;padding-right:0}}`;
  document.head.insertAdjacentHTML("beforeend", `<style>${CSS}</style>`);
  const sec = document.createElement("section"); sec.id = "t-learn"; $("t-home").after(sec);
  const scan = document.querySelector('nav button[data-t="scan"]');
  scan.insertAdjacentHTML("afterend", `<button data-t="learn"><b><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 12c3-5 9-7 13-2l5-4v12l-5-4c-4 5-10 3-13-2zM7.500 11h.01M11 9c1 2 1 4 0 6"/></svg></b>배움</button>`);
  let L = [], CH = [], M = {}, T = null, TI = {}, DN = 0, at = null, q = "", RD = new Set(); try { RD = new Set(JSON.parse(localStorage.getItem("lemon-read") || "[]")); } catch (e) {}
  const save = () => { try { localStorage.setItem("lemon-read", JSON.stringify([...RD])); } catch (e) {} };
  const nrm = s => String(s || "").toLowerCase().replace(/[\s·()\-_/.,&]/g, ""), n0 = v => Math.round(v).toLocaleString("ko-KR"), man = v => n0(v) + "만";
  const js = u => new Promise((ok, no) => { const s = document.createElement("script"); s.src = u; s.onload = ok; s.onerror = no; document.head.append(s); });
  let ld = null; const load = () => ld || (ld = load1());
  async function load1() {
    sec.innerHTML = `<div class="card"><div class="empty">백과사전을 펴는 중…</div></div>`;
    try { await js("lemon-data1.js?v=20261224zw"); await js("lemon-data2.js?v=20261224zw"); await js("lemon-data3.js?v=1"); await js("lemon-data4.js?v=1"); } catch (e) { sec.innerHTML = `<div class="card"><div class="empty">백과사전을 불러오지 못했습니다.<br><button class="more" id="l-re">다시 불러오기</button></div></div>`; $("l-re").onclick = load; ld = null; return; }
    CH = LEMON_CH; const ord = c => CH.findIndex(x => x[0] === c); L = [...LEMON].sort((a, b) => ord(a.c) - ord(b.c)); L.forEach((x, i) => { x.i = i; M[x.id] = x; }); main();
    try { const d = await (await fetch("api/terms")).json(); T = d.t || []; DN = d.deep || 0; T.forEach(t => { TI[t[4] + ":" + nrm(t[1])] = t; }); if (at === null) main(); else if (M[at]) page(at, true); } catch (e) { T = T || []; }
  }
  const hit = (s, x) => { const k = nrm(x.k), a = nrm(x.al); return k === s ? 100 : k.startsWith(s) ? 80 : k.includes(s) ? 70 : a.includes(s) ? 60 : nrm(x.o).includes(s) ? 30 : nrm((x.l || "") + (x.r || "") + (x.b || "")).includes(s) ? 10 : 0; };
  const link = t => `<a href="${t[4] === "m" ? "masterroad" : "fundroad"}/index.html#t=${encodeURIComponent(t[0])}" target="_blank" rel="noopener">${esc(t[1])}</a>`;
  function find() {
    const s = nrm(q), box = $("l-res"), rest = $("l-rest"); rest.style.display = s ? "none" : ""; if (!s) { box.innerHTML = ""; return; }
    const A = L.map(x => [hit(s, x), x]).filter(x => x[0]).sort((a, b) => b[0] - a[0]).slice(0, 12), B = (T || []).map(t => { const k = nrm(t[1]), a = nrm(t[5]); return [k === s ? 9 : k.startsWith(s) ? 7 : k.includes(s) ? 6 : a.includes(s) ? 5 : nrm(t[2]).includes(s) ? 2 : 0, t]; }).filter(x => x[0]).sort((a, b) => b[0] - a[0]).slice(0, 14);
    box.innerHTML = `<div class="card">${A.length ? `<h2>쉽게 읽기</h2>${A.map(([, x]) => `<button class="lp" data-p="${x.id}"><b>${esc(x.k)}</b><span>${esc(x.o)}</span></button>`).join("")}` : ""}${B.length ? `<h2 style="margin-top:${A.length ? 20 : 0}px">깊게 읽기</h2>${B.map(([, t]) => `<a class="lp" style="text-decoration:none" href="${t[4] === "m" ? "masterroad" : "fundroad"}/index.html#t=${encodeURIComponent(t[0])}" target="_blank" rel="noopener"><b>${esc(t[1])}<i>${esc(t[3])}</i></b><span>${esc(t[2])}</span></a>`).join("")}` : ""}${A.length || B.length ? "" : `<div class="empty">‘${esc(q)}’에 맞는 글을 찾지 못했습니다. 더 짧은 낱말로 찾아보세요.</div>`}</div>`;
  }
  const ring = p => `<svg class="rg" viewBox="0 0 44 44" aria-hidden="true"><circle cx="22" cy="22" r="18" stroke="var(--line)"/><circle cx="22" cy="22" r="18" stroke="#e0a800" stroke-linecap="round" stroke-dasharray="${(p * 113).toFixed(1)} 200" transform="rotate(-90 22 22)" style="${p ? "" : "display:none"}"/><text x="22" y="26.5" text-anchor="middle" font-size="12" font-weight="700" fill="var(--txt)">${p >= 1 ? "✓" : Math.round(p * 100)}</text></svg>`;
  function main() {
    at = null; const next = L.find(x => !RD.has(x.id)) || L[0], tot = L.length + (T ? T.length + DN : 0);
    sec.innerHTML = `<div class="card lh"><h1>붕어빵 가게 하나로<br>금융을 전부 배웁니다</h1><p>쉬운 글 ${L.length}쪽${T && T.length ? `에서 시작해 전문 백과 ${T.length}개와 심화 글 ${DN}편까지, 모두 ${n0(tot)}쪽입니다.` : "으로 시작합니다."}</p><label class="lq"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="l-q" type="search" placeholder="영업이익, 유상증자, 매수청구권, 기준가" value="${esc(q)}" autocomplete="off" aria-label="백과사전에서 찾기"></label></div>
      <div id="l-res"></div><div id="l-rest">
      <div class="card"><h2>${RD.size ? "이어서 읽기" : "여기서 시작하세요"}</h2><button class="lp" data-p="${next.id}" style="padding:6px 0"><b style="font-size:18px">${esc(next.k)}</b><span style="font-size:15px">${esc(next.o)}</span></button></div>
      <div class="card"><h2>주식 마스터 과정</h2><p class="s2" style="margin:0 0 12px">아래 ${L.length}쪽은 입문·실전 요약이에요. 긴 글은 바로 밑 본과정에 있고, 용어 사전은 여기예요.</p>
        <a class="lp" style="text-decoration:none" href="masterroad/index.html" target="_blank" rel="noopener"><b style="font-size:17px">마스터로드 ›</b><span>주식·매매를 처음부터 끝까지 — 용어 사전과 심화 글</span></a>
        <a class="lp" style="text-decoration:none" href="fundroad/index.html" target="_blank" rel="noopener"><b style="font-size:17px">펀드 백과 ›</b><span>펀드·채권·회계까지 — 용어 사전과 심화 글</span></a></div>
      <div class="card lqz" id="l-drill"></div>
      <div class="card" id="l-deep"></div>
      <div class="card"><h2>배우는 순서 <span class="tiny mut">${RD.size} / ${L.length}쪽</span></h2><div class="lch">${CH.map(c => { const P = L.filter(x => x.c === c[0]), d = P.filter(x => RD.has(x.id)).length; return `<button data-ch="${c[0]}">${ring(d / P.length)}<span><b>${esc(c[1])}</b><span>${esc(c[2])} · ${P.length}쪽</span></span></button>`; }).join("")}</div></div>
      <div class="card" id="l-sim"></div><div class="card lqz" id="l-qz"></div></div>`;
    $("l-q").oninput = e => { q = e.target.value; find(); }; deepCourse(); drill(); sim(); quiz(); if (q) find();
  }
  // ── 본과정: 마스터로드·펀드 백과의 심화 글을 분야별 과정으로 (눌러야 글 목록을 만듦) ──
  let DC = null;
  const drill = () => (window.DRILL ? Promise.resolve() : js("qbank.js?v=1").then(() => js("drill.js?v=2"))).then(() => { const b = $("l-drill"); if (b) DRILL.mount(b); }).catch(() => {});
  async function deepCourse() {
    try {
      DC = DC || await Promise.all(["masterroad", "fundroad"].map(async a => { const r = await fetch(a + "/deep/index.json"); if (!r.ok) throw 0; return [a, (await r.json()).topics]; }));
    } catch (e) { return; }
    const box = $("l-deep"); if (!box) return;
    const pages = L => L.reduce((s, t) => s + t.n_sections + 2, 0), all = DC.flatMap(x => x[1]);
    box.innerHTML = `<h2>본과정 <span class="tiny mut">${all.length}편 · ${n0(pages(all))}쪽 · 문제 ${n0(all.reduce((s, t) => s + t.n_qs, 0))}개</span></h2>` + DC.map(([a, T]) =>
      `<h3 style="font-size:14px;color:var(--sub);margin:14px 0 4px">${a === "masterroad" ? "주식·매매" : "펀드·채권·대체투자"}</h3>` + [...new Set(T.map(t => t.area))].map(area => { const P = T.filter(t => t.area === area);
        return `<details data-a="${a}" data-area="${esc(area)}"><summary class="lp" style="cursor:pointer"><b>${esc(area)}</b><span>${P.length}편 · ${n0(pages(P))}쪽</span></summary><div></div></details>`; }).join("")).join("");
    box.querySelectorAll("details").forEach(d => d.ontoggle = () => { const b = d.lastElementChild; if (!d.open || b.innerHTML) return;
      b.innerHTML = DC.find(x => x[0] === d.dataset.a)[1].filter(t => t.area === d.dataset.area).map(t => `<a class="lp" style="text-decoration:none;padding-left:20px" href="${d.dataset.a}/index.html#d=${encodeURIComponent(t.id)}" target="_blank" rel="noopener"><b style="font-size:14px">${esc(t.t)}</b><span>${t.n_sections + 2}쪽 · 문제 ${t.n_qs}개</span></a>`).join(""); });
  }
  function chap(c) {
    const C = CH.find(x => x[0] === c), P = L.filter(x => x.c === c); at = "ch:" + c;
    sec.innerHTML = `<button class="lbk" data-home>‹ 배움 처음으로</button><div class="card"><div class="tiny mut">${esc(C[2])}</div><h2 style="font-size:21px;margin:4px 0 4px">${esc(C[1])}</h2><p class="s2" style="margin:0 0 12px">${esc(C[3])}</p><div class="lps">${P.map(x => `<button class="lp" data-p="${x.id}"><b>${esc(x.k)}${RD.has(x.id) ? "<i>읽음</i>" : ""}</b><span>${esc(x.o)}</span></button>`).join("")}</div></div>`; scrollTo(0, 0);
  }
  function tbl(x) {
    if (!x) return ""; const t = x.some(r => String(r[1]).length > 17 && !/\d.*=|원$/.test(r[1])) || x.every(r => /^\d+$/.test(r[0]));
    return `<table class="${t ? "txt" : ""}">${x.map(r => `<tr class="${/^=/.test(r[0]) ? "eq" : ""}"><td>${esc(r[0].replace(/^= /, ""))}</td><td>${esc(r[1])}</td></tr>`).join("")}</table>`;
  }
  function page(id, keep) {
    const x = M[id]; if (!x) return; at = id; if (!RD.has(id)) { RD.add(id); save(); }
    const C = CH.find(c => c[0] === x.c), p = L[x.i - 1], n = L[x.i + 1], g = (x.go || []).map(k => M[k] ? `<button data-p="${k}">${esc(M[k].k)}</button>` : T && TI[k.slice(0, 2) + nrm(k.slice(2))] ? link(TI[k.slice(0, 2) + nrm(k.slice(2))]) : "").join("");
    const pt = (k, t, v) => v ? `<div class="pt ${k}"><b>${t}</b><span>${esc(v)}</span></div>` : "";
    sec.innerHTML = `<div class="lpg"><button class="lbk" data-ch="${x.c}">‹ ${esc(C[1])}</button><article class="card"><h1>${esc(x.k)}</h1><div class="one">${esc(x.o)}</div><div class="lm"><b>붕어빵 가게에서는</b>${esc(x.l)}</div>${tbl(x.x)}${x.f ? `<div class="fm">${esc(x.f)}</div>` : ""}${x.calc ? `<div class="lcx" id="l-cx"></div>` : ""}${pt("", "실제로는", x.r)}${pt("g", "좋은 때", x.g)}${pt("w", "조심할 때", x.b)}${pt("", "헷갈리지 마세요", x.t)}</article>${g ? `<div class="card"><h2>이어서 읽으면 좋은 글</h2><div class="lk2">${g}</div></div>` : ""}<div class="lnx">${p ? `<button data-p="${p.id}">‹ ${esc(p.k)}</button>` : ""}${n ? `<button class="p" data-p="${n.id}">${esc(n.k)} ›</button>` : ""}</div></div>`;
    if (x.calc) calc(x.calc); if (!keep) scrollTo(0, 0);
  }
  // ── 계산기 ──
  const CX = {
    rights: [[["지금 주가", 60000], ["새 주식 값(발행가)", 40000], ["1주당 새 주식 수", 0.2]], ([a, b, r]) => { const t = (a + b * r) / (1 + r); return [["권리락 뒤 이론가", n0(t) + "원"], ["이론가 변화", ((t / a - 1) * 100).toFixed(1) + "%"], ["신주인수권 이론 값(새 주식 1주당)", n0(Math.max(0, t - b)) + "원"]]; }],
    bonus: [[["지금 주가", 60000], ["1주당 공짜 주식 수", 1]], ([a, r]) => [["권리락 뒤 이론가", n0(a / (1 + r)) + "원"], ["1주가 되는 수", (1 + r) + "주"], ["내 돈의 합계", n0(a) + "원 그대로"]]],
    bond: [[["액면", 100000], ["표면이자(%)", 5], ["남은 햇수", 3], ["시장 금리(%)", 7]], ([f, c, n, y]) => { n = Math.min(60, Math.max(1, Math.round(n))); let p = 0, w = 0; for (let i = 1; i <= n; i++) { const v = (f * c / 100 + (i === n ? f : 0)) / (1 + y / 100) ** i; p += v; w += v * i; } return [["채권 값", n0(p) + "원"], ["평균 회수 기간(듀레이션)", (w / p).toFixed(2) + "년"], ["금리 1%p 오르면 약", "−" + (w / p / (1 + y / 100)).toFixed(1) + "%"]]; }],
    size: [[["가진 돈", 10000000], ["한 번에 잃어도 되는 비율(%)", 1], ["손절폭(%)", 5]], ([a, r, s]) => { const v = Math.min(a, a * r / Math.max(.1, s)); return [["살 수 있는 금액", n0(v) + "원"], ["틀렸을 때 잃는 돈", n0(v * s / 100) + "원"]]; }],
    ustax: [[["번 돈(원)", 10000000], ["잃은 돈(원)", 3000000]], ([a, b]) => { const n = Math.max(0, a - Math.abs(b) - 2500000); return [["세금 매길 돈", n0(n) + "원"], ["낼 세금 22%", n0(n * .22) + "원"], ["손에 남는 이익", n0(a - Math.abs(b) - n * .22) + "원"]]; }],
    nav: [[["자산 합계(원)", 10520000000], ["미지급금·보수(원)", 20000000], ["총좌수", 10000000000]], ([a, d, u]) => [["순자산", n0(a - d) + "원"], ["기준가", u ? ((a - d) / u * 1000).toLocaleString("ko-KR", {minimumFractionDigits: 2, maximumFractionDigits: 2}) + "원" : "-"]]]};
  function calc(k) {
    const [I, fn] = CX[k], b = $("l-cx"); b.innerHTML = `<b>직접 바꿔 보세요</b>${I.map(([t, v], i) => `<label>${esc(t)}<input inputmode="decimal" data-i="${i}" value="${v.toLocaleString("ko-KR")}"></label>`).join("")}<div id="l-co" style="display:grid;gap:9px"></div>`;
    const run = () => { const V = [...b.querySelectorAll("input")].map(e => parseFloat(e.value.replace(/,/g, "")) || 0); $("l-co").innerHTML = fn(V).map(([t, v]) => `<div class="o"><span>${esc(t)}</span><b>${esc(v)}</b></div>`).join(""); };
    b.oninput = run; b.onchange = e => { const v = parseFloat(e.target.value.replace(/,/g, "")); if (isFinite(v)) e.target.value = v.toLocaleString("ko-KR", {maximumFractionDigits: 4}); }; run();
  }
  // ── 재무제표 실험 (만원) ──
  const S = {p: 1000, n: 3000, c: 400, f: 90, d: 50, r: 10, v: 600};
  function sim() {
    const R = [["p", "한 개 값", 500, 2000, 50, v => n0(v) + "원"], ["n", "판 개수", 500, 6000, 100, v => n0(v) + "개"], ["c", "한 개 재료값", 100, 1200, 50, v => n0(v) + "원"], ["f", "알바비·자릿세", 0, 300, 10, man], ["d", "빌린 돈", 0, 300, 10, man], ["r", "이자율", 0, 20, 1, v => v + "%"], ["v", "가게에 매긴 값", 100, 2000, 50, man]];
    $("l-sim").innerHTML = `<h2>붕어빵 가게를 직접 운영해 보세요</h2><p class="s2" style="margin:0 0 16px">막대를 움직이면 재무제표 세 장이 함께 바뀝니다. 내 돈 100만원으로 시작했습니다.</p><div class="lsg"><div class="lsl">${R.map(r => `<label>${r[1]}<input type="range" data-k="${r[0]}" min="${r[2]}" max="${r[3]}" step="${r[4]}" value="${S[r[0]]}"><b id="ls-${r[0]}"></b></label>`).join("")}</div><div><div class="lbar" id="ls-bar"></div><div class="llg" id="ls-lg"></div><div class="lsay" id="ls-say" style="margin-top:16px"></div></div></div><div class="lq3" id="ls-3" style="margin-top:22px"></div>`;
    const run = () => {
      R.forEach(r => $("ls-" + r[0]).textContent = r[5](S[r[0]]));
      const rev = S.p * S.n / 1e4, cg = S.c * S.n / 1e4, dep = 10, op = rev - cg - S.f - dep, it = S.d * S.r / 100, pre = op - it, tx = Math.max(0, pre * .2), net = pre - tx, rec = rev * 20 / 300, inv = 5, ocf = net + dep - rec - inv, cash = 100 + S.d - 50 + ocf, eq = 100 + net, ast = cash + rec + inv + 40;
      const P = [["매출원가", cg, "#2a78d6"], ["판관비", S.f + dep, "#eb6834"], ["이자", it, "#8a8f98"], ["세금", tx, "#c79a00"], ["순이익", Math.max(0, net), "#1baf7a"]];
      $("ls-bar").innerHTML = P.filter(x => x[1] > 0).map(x => `<i style="flex:${x[1]};background:${x[2]}" title="${x[0]} ${man(x[1])}원"></i>`).join(""); $("ls-lg").innerHTML = P.map(x => `<span><i style="background:${x[2]}"></i>${x[0]} ${rev ? Math.round(x[1] / rev * 100) : 0}%</span>`).join("");
      const per = net > 0 ? S.v / net : null, roe = eq > 0 ? net / eq * 100 : null, say = [];
      say.push(op < 0 ? `팔수록 손해입니다. 영업이익이 ${man(op)}원이에요. 값을 올리거나 비용을 줄여야 합니다.` : `100원어치를 팔면 <b>${(op / rev * 100).toFixed(0)}원</b>이 영업이익으로 남습니다.`);
      say.push(per ? `가게에 ${man(S.v)}원을 매기면 PER <b>${per.toFixed(1)}배</b>, 지금처럼 벌면 본전까지 약 ${Math.round(per)}년입니다.` : "적자라서 PER은 계산할 수 없습니다.");
      if (eq <= 0) say.push("<b>자본이 모두 사라졌습니다(완전자본잠식).</b>"); else if (eq < 100) say.push(`적자로 자본이 처음 넣은 100만원보다 줄었습니다. 자본잠식 ${(100 - eq).toFixed(0)}%입니다.`);
      if (cash < 0) say.push("<b>현금이 바닥났습니다.</b> 더 빌리거나 새 조각을 팔아야(유상증자) 버틸 수 있습니다."); else if (net > 0 && ocf < net * .6) say.push("이익에 비해 들어온 현금이 적습니다. 회수하지 못한 매출채권 때문입니다.");
      if (S.d && op > 0 && it > 0) say.push(`번 돈으로 이자를 ${(op / it).toFixed(1)}번 낼 수 있습니다.`);
      $("ls-say").innerHTML = say.join("<br>");
      const t = (h, r, id) => `<div><h3><button class="lbk" style="padding:0;color:var(--ac)" data-p="${id}">${h} ›</button></h3>${r.map(([a, b]) => `<div class="q"><span>${a}</span><span>${b}</span></div>`).join("")}</div>`;
      $("ls-3").innerHTML = t("손익계산서", [["매출", man(rev)], ["매출원가", "−" + man(cg)], ["판관비", "−" + man(S.f + dep)], ["영업이익", man(op)], ["이자·세금", "−" + man(it + tx)], ["순이익", man(net)]], "is") + t("재무상태표", [["현금", man(cash)], ["매출채권·재고", man(rec + inv)], ["설비", man(40)], ["빚", man(S.d)], ["자본", man(eq)], ["자산 = 빚 + 자본", man(ast)]], "bs") + t("현금흐름표", [["영업으로", man(ocf)], ["설비 투자", "−50만"], ["출자 + 차입", "+" + man(100 + S.d)], ["ROE", roe == null ? "계산 안 됨" : roe.toFixed(0) + "%"], ["PBR", eq > 0 ? (S.v / eq).toFixed(1) + "배" : "계산 안 됨"], ["남은 현금", man(cash)]], "cf");
    };
    $("l-sim").oninput = e => { if (e.target.dataset.k) { S[e.target.dataset.k] = +e.target.value; run(); } }; run();
  }
  // ── 퀴즈 ──
  let qs = [0, 0];
  function quiz() {
    const x = L[Math.floor(Math.random() * L.length)], O = [x, ...L.filter(y => y !== x && y.c === x.c).sort(() => Math.random() - .5).slice(0, 3)].sort(() => Math.random() - .5);
    let s = x.o; x.k.split(/[·과와(),\s]+/).filter(w => w.length > 1).forEach(w => { s = s.split(w).join("◯◯"); });
    $("l-qz").innerHTML = `<h2>무엇일까요? <span class="tiny mut">${qs[1] ? `${qs[1]}문제 중 ${qs[0]}개 맞힘` : ""}</span></h2><p style="font-size:16px;line-height:1.7;margin:0 0 6px">${esc(s)}</p>${O.map(o => `<button data-o="${o.id}">${esc(o.k)}</button>`).join("")}<div id="l-qa"></div>`;
    $("l-qz").onclick = e => { const b = e.target.closest("[data-o]"); if (!b || $("l-qa").innerHTML) return; qs[1]++; const ok = b.dataset.o === x.id; if (ok) qs[0]++;
      $("l-qz").querySelectorAll("[data-o]").forEach(y => y.classList.add(y.dataset.o === x.id ? "ok" : "no")); $("l-qa").innerHTML = `<p style="font-size:15px;line-height:1.7;margin:14px 0"><b>${ok ? "맞았습니다." : `답은 ‘${esc(x.k)}’입니다.`}</b> ${esc(x.l)}</p><div class="lk2"><button data-p="${x.id}">이 글 읽기</button><button id="l-qn">다음 문제</button></div>`; $("l-qn").onclick = ev => { ev.stopPropagation(); quiz(); }; };
  }
  sec.addEventListener("click", e => { const p = e.target.closest("[data-p]"), c = e.target.closest("[data-ch]"); if (p) { page(p.dataset.p); history.pushState({lemon: p.dataset.p}, ""); } else if (c) { chap(c.dataset.ch); history.pushState({lemon: "ch:" + c.dataset.ch}, ""); } else if (e.target.closest("[data-home]")) { main(); scrollTo(0, 0); } });
  addEventListener("popstate", e => { if (!sec.classList.contains("act") || !L.length) return; const s = e.state && e.state.lemon; if (!s) { main(); scrollTo(0, 0); } else if (s.startsWith("ch:")) chap(s.slice(3)); else page(s); });
  const nb = document.querySelector('nav button[data-t="learn"]');
  nb.onclick = () => { document.querySelectorAll("nav button").forEach(x => x.classList.toggle("act", x === nb)); document.querySelectorAll("section").forEach(s => s.classList.toggle("act", s === sec)); try { localStorage.setItem("tab", "learn"); } catch (e) {} mktSync(); scrollTo(0, 0); load(); };
  window.lemon = async id => { nb.click(); await load(); if (M[id]) page(id); };
  try { if (localStorage.getItem("tab") === "learn") nb.click(); } catch (e) {}
})();
