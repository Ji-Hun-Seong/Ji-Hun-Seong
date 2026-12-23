// 골라보기 — 조건 모음 + 직접 만드는 조건 + 그 조건의 과거 성적
(function () {
  const CSS = `
#sc{padding:0;overflow:hidden}.scw{display:grid;min-width:0}.scl{display:flex;gap:7px;overflow-x:auto;scrollbar-width:none;padding:16px 18px 6px}.scl::-webkit-scrollbar{display:none}.scl h3{display:none}.scl button{flex:none;border:0;border-radius:99px;background:var(--bg);color:var(--txt);font-size:14px;font-weight:600;padding:9px 14px;cursor:pointer;white-space:nowrap}.scl button.act{background:var(--ink);color:var(--ink-fg)}
.scr{padding:14px 20px 20px;min-width:0}.scr h2{margin:0 0 4px}.scf{display:flex;flex-wrap:wrap;gap:7px;margin:14px 0}.scf>span,.scf>button{display:inline-flex;align-items:center;gap:6px;background:var(--bg);border:0;border-radius:10px;padding:7px 10px;font-size:13.5px;color:var(--txt)}.scf input{width:62px;border:0;border-bottom:1.5px solid var(--sub);background:none;color:var(--txt);font-size:15px;font-weight:700;text-align:right;padding:2px;font-variant-numeric:tabular-nums}.scf select{border:0;background:none;color:var(--txt);font-size:13.5px;font-weight:700}.scf option{color:#111}.scf .x{background:none;border:0;color:var(--sub);font-size:17px;line-height:1;padding:4px 2px 4px 4px;cursor:pointer}.scf>button{color:var(--ac);font-weight:700;cursor:pointer}
.scp{background:var(--bg);border-radius:14px;padding:14px 16px;margin:0 0 14px}.scp b.v{display:block;font-size:15px;margin-bottom:8px}.scp table{width:100%;border-collapse:collapse;font-size:13.5px;font-variant-numeric:tabular-nums}.scp th{font-weight:500;color:var(--sub);text-align:right;padding:4px}.scp td{text-align:right;padding:6px 4px}.scp th:first-child,.scp td:first-child{text-align:left}.scp p{margin:8px 0 0;font-size:12.5px;color:var(--sub);line-height:1.55}
.sct{overflow-x:auto;margin:0 -20px;padding:0 20px}.sct table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:14.5px}.sct th{position:relative;font-size:12.5px;font-weight:500;color:var(--sub);text-align:right;padding:8px 6px;white-space:nowrap;cursor:pointer}.sct th.on{color:var(--txt);font-weight:700}.sct td{text-align:right;padding:11px 6px;border-top:1px solid var(--line);white-space:nowrap}.sct th:first-child,.sct td:first-child{text-align:left;padding-left:0}.sct tr[data-code]{cursor:pointer}.sct tr[data-code]:hover td{background:var(--bg)}.sct td b{font-weight:650}.sct td .tiny{display:block;margin-top:2px;max-width:150px;overflow:hidden;text-overflow:ellipsis}
@media(min-width:1000px){.scw{grid-template-columns:236px minmax(0,1fr)}.scl{flex-direction:column;gap:1px;padding:18px 10px;border-right:1px solid var(--line);overflow:visible}.scl h3{display:block;font-size:12.5px;color:var(--sub);font-weight:600;margin:14px 10px 5px}.scl h3:first-child{margin-top:0}.scl button{background:none;border-radius:10px;text-align:left;padding:10px;font-weight:500;white-space:normal}.scl button:hover{background:var(--bg)}.scl button.act{background:var(--bg);color:var(--txt);font-weight:700}.scr{padding:20px 24px 24px}}`;
  document.head.insertAdjacentHTML("beforeend", `<style>${CSS}</style>`);
  const KEY = {cap: ["시가총액", "억원"], p: ["주가", "원"], r1: ["하루", "%"], r5: ["5일", "%"], r20: ["한 달", "%"], r60: ["석 달", "%"], r250: ["1년", "%"], up: ["계속 오른 날", "일"], dn: ["계속 내린 날", "일"], hi: ["1년 최고가의", "%"], vr: ["평소 거래의", "배"], a: ["평소 하루 거래", "억원"], q: ["보름 동안 움직인 폭", "%"], lv: ["하루 흔들림", "%"], per: ["PER", "배"], pbr: ["PBR", "배"], roe: ["ROE", "%"], g: ["자산 대비 영업이익 증가", "%"], rg: ["매출 증가", "%"], og: ["영업이익 증가", "%"], dr: ["부채비율", "%"], iss: ["자본금 증가", "%"], sc: ["우리 점수", "점"]};
  // [이름, 설명, 조건들 [항목, 이상, 이하], 정렬, 과거 성적]
  const P = {
    valuehi: ["싸고 잘 버는데 오르는 중", "번 돈에 비해 싸고, 1년 최고가 가까이 올라온 회사입니다.", [["per", .1, 10], ["roe", 10, null], ["hi", 90, null], ["cap", 500, null]], "-sc", "fin"],
    growcheap: ["실적이 좋아졌는데 아직 쌈", "영업이익이 크게 늘었는데 PER이 12.5배보다 낮은 회사입니다.", [["g", 2, null], ["per", .1, 12.5], ["cap", 500, null]], "-g", "fin"],
    value: ["싸고 잘 버는 회사", "내 돈 100원으로 10원 넘게 벌면서 PER이 10배보다 낮은 회사입니다.", [["per", .1, 10], ["roe", 10, null], ["cap", 500, null]], "-roe", "fin"],
    asset: ["가진 재산보다 싼 회사", "회사를 다 팔아 나눈 값의 절반도 안 되는 주가에, 흑자인 회사입니다.", [["pbr", .01, .5], ["per", .1, null], ["cap", 500, null]], "pbr", "fin"],
    calm: ["덜 흔들리고 빚이 적은 회사", "주가가 하루 1.5% 안쪽으로 움직이고 빚이 자본보다 적은 흑자 회사입니다.", [["lv", null, 1.5], ["dr", null, 100], ["per", .1, null], ["cap", 500, null]], "lv", "fin"],
    score: ["우리 점수 90점 넘는 회사", "싸다, 잘 번다, 좋아진다 등 여섯 가지를 합친 점수입니다.", [["sc", 90, null]], "-sc", null],
    bb: ["자사주를 사기로 한 회사", "최근 한 달 안에 자기주식을 사겠다고 공시한 회사입니다. 자동매매가 살펴보는 신호입니다.", [["bb", 1, null]], "-r20", null],
    up5: ["5일 넘게 계속 오른 종목", "하루도 쉬지 않고 5일 넘게 오른 종목입니다.", [["up", 5, null], ["a", 5, null]], "-r5", "px"],
    hi: ["1년 최고가를 새로 쓴 종목", "오늘 값이 지난 1년 가운데 가장 높은 종목입니다.", [["hi", 100, null], ["a", 5, null]], "-r20", "px"],
    vol: ["거래가 5배 넘게 터진 종목", "평소보다 거래가 5배 넘게 늘면서 3% 넘게 오른 종목입니다.", [["vr", 5, null], ["r1", 3, 28], ["a", 5, null]], "-vr", "px"],
    quiet: ["조용히 힘을 모은 종목", "보름 동안 6% 안에서만 움직이면서 1년 최고가 가까이에 있는 종목입니다.", [["q", null, 6], ["hi", 93, null], ["a", 5, null]], "q", "px"],
    drop: ["한 달 새 30% 넘게 빠진 종목", "짧은 사이에 크게 떨어진 종목입니다. 왜 빠졌는지 공시부터 보세요.", [["r20", null, -30], ["a", 5, null]], "r20", "px"],
    dn5: ["5일 넘게 계속 내린 종목", "하루도 쉬지 않고 5일 넘게 내린 종목입니다.", [["dn", 5, null], ["a", 5, null]], "r5", "px"],
    turn: ["크게 빠졌다가 돌아선 종목", "석 달 동안 크게 빠졌다가 최근 5일에 7% 넘게 오른 종목입니다.", [["r60", null, -20], ["r5", 7, null], ["a", 5, null]], "-r5", "px"],
    limit: ["상한가 간 종목", "하루에 29% 넘게 오른 종목입니다. 따라 사기 전에 아래 성적을 꼭 보세요.", [["r1", 29, null]], "-a", "px"],
    dilute: ["주식을 크게 늘린 회사", "1년 사이 자본금이 10% 넘게 늘어난 회사입니다. 내 몫이 그만큼 묽어집니다.", [["iss", 10, null], ["cap", 500, null]], "-iss", "fin"],
    loss: ["적자 회사", "최근 1년 동안 번 돈보다 쓴 돈이 많은 회사입니다.", [["roe", null, -.1], ["cap", 500, null]], "roe", "fin"]
  };
  const G = [["싸고 튼튼한 회사", ["valuehi", "growcheap", "value", "asset", "calm", "score", "bb"]], ["오르는 종목", ["up5", "hi", "vol", "quiet"]], ["떨어진 종목", ["turn", "drop", "dn5"]], ["조심할 종목", ["limit", "dilute", "loss"]]];
  const get = async u => { const c = new AbortController(), t = setTimeout(() => c.abort(), 30000); try { return await (await fetch(u, {cache: "no-store", signal: c.signal})).json(); } finally { clearTimeout(t); } };
  const sg = (v, d = 1) => v == null ? "-" : (v > 0 ? "+" : "") + Number(v).toFixed(d) + "%", col = v => v > 0 ? "up" : v < 0 ? "dn" : "mut", eok = v => v == null ? "-" : v >= 10000 ? (v / 10000).toLocaleString("ko-KR", {maximumFractionDigits: 1}) + "조" : Math.round(v).toLocaleString("ko-KR") + "억";
  const LS = "sc-mine"; let mine = {}; try { mine = JSON.parse(localStorage.getItem(LS) || "{}"); } catch (e) {} const keep = () => { try { localStorage.setItem(LS, JSON.stringify(mine)); } catch (e) {} };
  let D0 = null, id = "valuehi", F = [], th = "", mk = "", sort = "-sc", more = 0, busy = false, touched = false;
  const box = document.createElement("div"); box.className = "card w"; box.id = "sc"; $("t-pick").prepend(box);
  const FMT = {cap: eok, a: eok, p: v => v.toLocaleString("ko-KR"), r1: sg, r5: sg, r20: sg, r60: sg, r250: sg, og: v => sg(v, 0), rg: sg, g: sg, iss: v => sg(v, 0)}, show = (k, v) => v == null ? "-" : FMT[k] ? FMT[k](v) : (+v).toLocaleString("ko-KR", {maximumFractionDigits: 2}) + KEY[k][1];
  const isCol = k => ["r1", "r5", "r20", "r60", "r250", "og", "rg", "g"].includes(k);
  function pick(k) { id = k; const p = mine[k] || P[k]; F = p[2].map(x => [...x]); sort = p[3]; th = p[5] || ""; mk = p[6] || ""; more = 0; touched = false; draw(); }
  const hit = r => F.every(([k, a, b]) => { const v = r[k]; return v != null && (a == null || v >= a) && (b == null || v <= b); }) && (!th || (r.t || []).includes(th)) && (!mk || r.m === mk);
  function past(p) {
    if (!p[4] || !D0.past) return ""; if (touched) return `<div class="scp"><p style="margin:0">조건을 바꾸면 과거 성적은 보여드리지 않습니다. 처음 조건으로 돌아가면 다시 나옵니다.</p></div>`;
    const s = D0.past[p[4]][id]; if (!s) return ""; const f = p[4] === "fin", H = f ? ["한 달 뒤", "석 달 뒤", "여섯 달 뒤"] : ["하루 뒤", "5일 뒤", "20일 뒤"], a = s.a[1].avg, b = s.b[1].avg, a2 = s.a[2].avg, b2 = s.b[2].avg, w = s.all[1].win;
    const v = a < 0 && b < 0 && a2 < .3 && b2 < .3 ? "과거에는 사면 시장보다 못했습니다" : a > 0 && b > 0 && a2 > 0 && b2 > 0 ? (w < 50 ? "평균은 시장보다 나았지만, 진 적이 더 많았습니다" : "과거에는 시장보다 나았습니다") : "과거 성적이 들쭉날쭉했습니다", row = (n, x) => `<tr><td>${n}</td>${x.map(q => `<td class="${col(q.avg)}">${sg(q.avg)}</td>`).join("")}</tr>`;
    return `<div class="scp"><b class="v">${v}</b><table><tr><th>시장보다</th>${H.map(h => `<th>${h}</th>`).join("")}</tr>${row(f ? "2016~2020년" : "2013~2019년", s.a)}${row(f ? "2021~2026년" : "2020~2026년", s.b)}</table><p>${f ? "코스피 종목을 달마다 골랐을 때의 평균입니다" : "조건에 든 다음 날 아침에 샀을 때의 평균입니다"}. 사고파는 비용 0.35%를 뺐고, ${f ? "석 달" : "5일"} 뒤 시장을 이긴 비율은 ${w}%&#8288;였습니다. 상장폐지된 일부 회사는 빠져 있어 실제는 이보다 나쁠 수 있습니다.</p></div>`;
  }
  function draw() {
    const p = mine[id] || P[id] || P.valuehi;
    const L = `<div class="scl">${Object.keys(mine).length ? `<h3>내가 만든 조건</h3>${Object.entries(mine).map(([k, v]) => `<button data-p="${esc(k)}" class="${k === id ? "act" : ""}">${esc(v[0])}</button>`).join("")}` : ""}${G.map(([g, ks]) => `<h3>${g}</h3>${ks.map(k => `<button data-p="${k}" class="${k === id ? "act" : ""}">${P[k][0]}</button>`).join("")}`).join("")}</div>`;
    const sl = box.querySelector(".scl"), sx = sl ? sl.scrollLeft : 0;
    if (!D0 || D0.error) { box.innerHTML = `<div class="scw">${L}<div class="scr"><h2>${esc(p[0])}</h2><div class="empty">${D0 ? "불러오지 못했습니다. 잠시 뒤 다시 열어 주세요." : "불러오는 중…"}</div></div></div>`; return; }
    const R = D0.rows.filter(hit), k0 = sort.replace("-", ""), s = sort[0] === "-" ? -1 : 1; R.sort((x, y) => (x[k0] == null) - (y[k0] == null) || s * (x[k0] - y[k0]));
    const cols = [...new Set(["p", "r1", ...F.map(f => f[0]).filter(k => k !== "bb" && k !== "p"), k0 === "bb" ? "r20" : k0, "cap", "sc"])].slice(0, 9), n = more ? 200 : 20;
    box.innerHTML = `<div class="scw">${L}<div class="scr"><h2>${esc(p[0])}</h2><p class="s2" style="margin:0">${esc(p[1])}</p>
      <div class="scf">${F.map(([k, a, b], i) => k === "bb" ? `<span>최근 한 달 자사주 공시<button class="x" data-x="${i}" aria-label="조건 빼기">×</button></span>` : `<span>${KEY[k][0]} <input inputmode="decimal" data-i="${i}" data-s="1" value="${a == null ? "" : a}" placeholder="아래" aria-label="${KEY[k][0]} 이상">~<input inputmode="decimal" data-i="${i}" data-s="2" value="${b == null ? "" : b}" placeholder="위" aria-label="${KEY[k][0]} 이하">${KEY[k][1]}<button class="x" data-x="${i}" aria-label="조건 빼기">×</button></span>`).join("")}
        <span><select data-mk aria-label="시장"><option value="">코스피·코스닥</option><option ${mk === "코스피" ? "selected" : ""}>코스피</option><option ${mk === "코스닥" ? "selected" : ""}>코스닥</option></select></span><span><select data-th aria-label="분야"><option value="">모든 분야</option>${D0.themes.map(t => `<option ${t === th ? "selected" : ""}>${esc(t)}</option>`).join("")}</select></span>
        <span><select data-add aria-label="조건 더하기"><option value="">+ 조건 더하기</option>${Object.entries(KEY).filter(([k]) => !F.some(f => f[0] === k)).map(([k, v]) => `<option value="${k}">${v[0]} (${v[1]})</option>`).join("")}</select></span>${touched ? `<button data-save>내 조건으로 저장</button><button data-back>처음 조건으로</button>` : ""}${mine[id] ? `<button data-del>이 조건 지우기</button>` : ""}</div>
      ${past(p)}<p class="s2" style="margin:0 0 4px"><b style="color:var(--txt)">${R.length.toLocaleString("ko-KR")}개</b> · ${esc(D0.date)} 종가 기준</p>
      ${R.length ? `<div class="sct"><table><tr><th data-o="n">종목</th>${cols.map(k => `<th data-o="${k}" class="${k === k0 ? "on" : ""}">${KEY[k][0]}${k === k0 ? (s < 0 ? " ↓" : " ↑") : ""}</th>`).join("")}</tr>${R.slice(0, n).map(r => `<tr data-code="${r.c}"><td><b>${esc(r.n)}</b><span class="tiny mut">${esc((r.t || [])[0] || r.m)}</span></td>${cols.map(k => `<td class="${isCol(k) ? col(r[k]) : ""}">${k === "p" ? r.p.toLocaleString("ko-KR") : k === "sc" ? (r.sc == null ? "-" : Math.round(r.sc)) : show(k, r[k])}</td>`).join("")}</tr>`).join("")}</table></div>${R.length > n ? `<button class="more" data-more>더 보기</button>` : ""}` : `<div class="empty">조건에 맞는 종목이 없습니다. 숫자를 조금 넓혀 보세요.</div>`}</div></div>`;
    const nl = box.querySelector(".scl"), ab = nl.querySelector(".act"); nl.scrollLeft = sx; if (ab && nl.scrollWidth > nl.clientWidth && (ab.offsetLeft - nl.offsetLeft < nl.scrollLeft || ab.offsetLeft - nl.offsetLeft + ab.offsetWidth > nl.scrollLeft + nl.clientWidth)) nl.scrollLeft = ab.offsetLeft - nl.offsetLeft - 18;
  }
  async function load() { if (busy || D0 && !D0.error) return; busy = true; try { D0 = await get("api/screen"); } catch (e) { D0 = {error: 1}; } busy = false; draw(); }
  box.onclick = e => {
    const q = s => e.target.closest(s), p = q("[data-p]"), x = q("[data-x]"), o = q("[data-o]"), c = q("[data-code]");
    if (p) pick(p.dataset.p); else if (x) { F.splice(+x.dataset.x, 1); touched = true; draw(); } else if (o) { const k = o.dataset.o; if (k !== "n") { sort = sort === "-" + k ? k : "-" + k; draw(); } } else if (c) openStock(c.dataset.code);
    else if (q("[data-more]")) { more = 1; draw(); } else if (q("[data-back]")) pick(id); else if (q("[data-del]")) { delete mine[id]; keep(); pick("valuehi"); }
    else if (q("[data-save]")) { const n = (prompt("조건 이름을 적어 주세요", "내 조건 " + (Object.keys(mine).length + 1)) || "").trim().slice(0, 24); if (n) { const k = "m" + Date.now(); mine[k] = [n, "내가 만든 조건입니다.", F.map(f => [...f]), sort, null, th, mk]; keep(); pick(k); } }
  };
  box.onchange = e => { const t = e.target, d = t.dataset; if (d.i) { const v = parseFloat(t.value.replace(/[^\d.-]/g, "")); F[+d.i][+d.s] = isFinite(v) ? v : null; } else if ("mk" in d) mk = t.value; else if ("th" in d) th = t.value; else if ("add" in d && t.value) F.push([t.value, null, null]); touched = true; draw(); };
  document.querySelector('nav button[data-t="pick"]').addEventListener("click", load); if ($("t-pick").classList.contains("act")) load(); pick("valuehi");
  window.screen_ = k => { document.querySelector('nav button[data-t="pick"]').click(); if (P[k]) pick(k); };
})();
