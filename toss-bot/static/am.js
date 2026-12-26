// 운용사 — 종목 찾는 팀 · 수익률 팀 · 백오피스
(function () {
  const CSS = `
.amh{display:flex;gap:6px;margin:0 0 12px;overflow-x:auto;scrollbar-width:none}.amh button{flex:none;border:0;background:transparent;color:var(--sub);font-size:15px;font-weight:700;padding:10px 15px;border-radius:99px;cursor:pointer}.amh button.act{background:var(--ink);color:var(--ink-fg)}
.am2{display:grid;gap:12px}.am2 .card{margin:0;min-width:0}.amk{display:grid;grid-template-columns:1fr 1fr;gap:16px 12px}.amk span{display:block;font-size:13px;color:var(--sub);margin-bottom:4px}.amk b{font-size:20px;letter-spacing:-.03em;font-variant-numeric:tabular-nums}
.ams{padding:14px 0;border-top:1px solid var(--line)}.ams:first-of-type{border:0;padding-top:4px}.ams b{display:flex;gap:9px;align-items:baseline;font-size:15px;line-height:1.5}.ams b::before{content:"";flex:none;width:8px;height:8px;border-radius:50%;background:var(--sub);transform:translateY(-1px)}.ams.warn b::before{background:#d9480f}.ams.good b::before{background:#0ca37a}.ams.info b::before{background:#2a78d6}.ams p{margin:4px 0 0 17px;color:var(--sub);font-size:14px;line-height:1.6}
.amt{width:100%;border-collapse:collapse;font-size:14.5px;font-variant-numeric:tabular-nums}.amt th{font-size:12.5px;font-weight:500;color:var(--sub);text-align:right;padding:6px 4px}.amt td{padding:10px 4px;border-top:1px solid var(--line);text-align:right}.amt th:first-child,.amt td:first-child{text-align:left}.amt tr.sum td{font-weight:800}.amt button{background:none;border:0;color:var(--txt);font:inherit;font-weight:600;padding:0;cursor:pointer;text-align:left}
.amj{padding:12px 0;border-top:1px solid var(--line);font-size:14px}.amj>div{display:flex;justify-content:space-between;gap:10px;padding:3px 0;font-variant-numeric:tabular-nums}.amj .c{padding-left:28px;color:var(--sub2)}
.amv svg{display:block;width:100%;height:190px}.amv .lg{display:flex;gap:16px;font-size:13px;color:var(--sub2);margin-bottom:8px}.amv .lg i{display:inline-block;width:14px;height:3px;border-radius:2px;margin-right:6px;vertical-align:3px}.amv .tip{font-size:13px;color:var(--sub);min-height:20px;font-variant-numeric:tabular-nums;margin-top:6px}
.aml{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:3px 14px;padding:12px 0;border-top:1px solid var(--line)}.aml b{font-size:15px;line-height:1.45}.aml em{font-style:normal;font-weight:700;font-size:14.5px;text-align:right;font-variant-numeric:tabular-nums}.aml p{grid-column:1/-1;margin:0;color:var(--sub);font-size:13.5px;line-height:1.55}
.amb{display:flex;height:26px;gap:2px;margin:6px 0 10px}.amb i{border-radius:4px;min-width:3px}
@media(min-width:900px){.am2{grid-template-columns:1fr 1fr;align-items:start}.am2 .w{grid-column:1/-1}.amk{grid-template-columns:repeat(4,1fr)}}`;
  document.head.insertAdjacentHTML("beforeend", `<style>${CSS}</style>`);
  const sec = document.createElement("section"); sec.id = "t-am"; $("t-home").after(sec);
  document.querySelector('nav button[data-t="mkt"]').insertAdjacentHTML("beforebegin", `<button data-t="am"><b><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20V9l8-5 8 5v11M9 20v-6h6v6"/></svg></b>운용사</button>`);
  const get = async u => { const c = new AbortController(), t = setTimeout(() => c.abort(), 30000); try { return await (await fetch(u, {cache: "no-store", signal: c.signal})).json(); } finally { clearTimeout(t); } };
  const sg = (v, d = 1) => v == null ? "-" : (v > 0 ? "+" : "") + (v * 100).toFixed(d) + "%", col = v => v > 0 ? "up" : v < 0 ? "dn" : "mut", n0 = v => Math.round(v).toLocaleString("ko-KR"), pm = v => (v > 0 ? "+" : "") + n0(v) + "원";
  const nb = document.querySelector('nav button[data-t="am"]'); let tab = "find", K = null, R = null, busy = false;
  nb.onclick = () => { document.querySelectorAll("nav button").forEach(x => x.classList.toggle("act", x === nb)); document.querySelectorAll("section").forEach(s => s.classList.toggle("act", s === sec)); try { localStorage.setItem("tab", "am"); } catch (e) {} mktSync(); scrollTo(0, 0); draw(); load(); };
  async function load() {
    if (busy) return; busy = true;
    await Promise.all([K ? 0 : get("api/desk").then(d => { K = d; }).catch(() => { K = {error: 1}; }), R ? 0 : get("api/rating").then(d => { R = d; }).catch(() => { R = {error: 1}; })]);
    busy = false; if (sec.classList.contains("act")) draw(); if (K && K.error) K = null; if (R && R.error) R = null;
  }
  const wait = `<div class="empty">불러오는 중…</div>`, bad = `<div class="empty">불러오지 못했습니다.<br><button class="more" data-re>다시 불러오기</button></div>`;
  function draw() {
    sec.innerHTML = `<div class="amh">${[["find", "종목 찾는 팀"], ["perf", "수익률 팀"], ["back", "백오피스"]].map(([k, t]) => `<button data-am="${k}" class="${k === tab ? "act" : ""}">${t}</button>`).join("")}</div><div class="am2">${tab === "find" ? find() : tab === "perf" ? perf() : back()}</div>`;
    if (tab === "perf" && K && !K.error && !K.hidden) { labp(); chart(); } if (tab === "back") tax();
  }
  function find() {
    if (!R) return `<div class="card w">${wait}</div>`; if (R.error) return `<div class="card w">${bad}</div>`;
    const row = (x, i, L, u) => `<tr><td><button data-code="${x.code}">${esc(x.name)}</button><div class="tiny mut">${esc(x.why)}</div></td><td>${u ? `<span class="mut">${Math.round(x.was)} → </span>` : ""}<b>${Math.round(x.score)}</b></td><td class="${col(x.m1)}">${sg(x.m1)}</td></tr>`;
    const T = (h, s, L, u) => `<div class="card"><h2>${h}</h2><p class="s2" style="margin:0 0 6px">${s}</p><table class="amt"><tr><th>종목</th><th>점수</th><th>최근 한 달</th></tr>${L.slice(0, 12).map((x, i) => row(x, i, L, u)).join("")}</table></div>`;
    return T("점수가 가장 높은 종목", `${esc(R.date)} 기준 ${n0(R.n)}개를 채점했습니다. 100점에 가까울수록 앞선 종목입니다.`, R.top) + T("점수가 많이 오른 종목", "한 달 전보다 점수가 크게 오른 종목입니다. 실적이나 가격이 달라졌다는 뜻입니다.", R.up, 1) + `<div class="card w"><h2>이 점수를 믿어도 될까</h2>${R.proof || ""}</div>`;
  }
  function perf() {
    if (!K) return `<div class="card w">${wait}</div>`; if (K.error) return `<div class="card w">${bad}</div>`; if (K.hidden) return `<div class="card w"><div class="empty">실제 계좌로 매매하는 동안에는 주인만 볼 수 있습니다.</div></div>`;
    const ex = K.kret == null ? null : K.ret - K.kret, tr = (h, L) => L.length ? `<h3 style="font-size:14px;margin:14px 0 4px">${h}</h3><table class="amt">${L.map(c => `<tr><td><button data-code="${c.code}">${esc(c.name)}</button><div class="tiny mut">${esc(c.in)} ~ ${esc(c.out)}</div></td><td class="${col(c.ret)}">${sg(c.ret)}</td><td class="${col(c.pnl)}">${pm(c.pnl)}</td></tr>`).join("")}</table>` : "";
    return `<div class="card w"><h2>가상 자사주 매매 성적 <span class="tiny mut">${K.days}거래일</span></h2><div class="amk"><div><span>수익률</span><b class="${col(K.ret)}">${sg(K.ret)}</b></div><div><span>코스피보다</span><b class="${col(ex)}">${ex == null ? "-" : (ex > 0 ? "+" : "") + (ex * 100).toFixed(1) + "%p"}</b></div><div><span>가장 크게 깨진 폭</span><b>${sg(K.mdd)}</b></div><div><span>이긴 거래</span><b>${K.win} / ${K.n}</b></div></div><div class="amv" id="am-c" style="margin-top:22px"></div></div>
      <div class="card"><h2>고칠 점</h2>${K.say.length ? K.say.map(s => `<div class="ams ${s[0]}"><b>${esc(s[1])}</b><p>${esc(s[2])}</p></div>`).join("") : `<div class="empty">지금은 눈에 띄는 문제가 없습니다.</div>`}</div>
      <div class="card" data-skip hidden></div>
      <div class="card"><h2>무엇으로 벌고 잃었나</h2>${tr("가장 많이 번 거래", K.best)}${tr("가장 많이 잃은 거래", K.worst)}</div>${labs()}`;
  }
  // 시험해 본 매매법: [상태, 이름, 결과, 까닭]
  const LAB = [
    ["use", "자사주를 사겠다고 공시한 회사", "연 +9.3%", "지금 봇의 규칙 그대로 2016년 4월~2026년을 따진 결과입니다. 매출과 이익이 모두 늘어난 회사만, 공시 다음 날 아침에 사서 10거래일 뒤에 팝니다. 살 때와 팔 때 0.5%씩 불리하게 계산했습니다. 1년에 19번쯤 사고 60%가 이익이었습니다. 크게 오른 몇 번이 수익을 이끌어서, 가장 좋았던 15번을 빼면 연 0.8%입니다."],
    ["watch", "같은 매매에서 매출·이익 조건을 빼기", "연 +18.1%", "한 번 살 때 버는 돈은 조건이 있으나 없으나 비슷했습니다. 조건을 빼면 살 기회가 두 배로 늘어서 수익이 커집니다. 대신 가장 크게 깨진 폭이 22%에서 26%로 커집니다. 적자 회사만 빼면 연 16.2%입니다. 차이는 2021년 뒤에 났고, 2016~2020년에는 조건이 있는 쪽이 연 8.7%로 없는 쪽 5.3%보다 나았습니다. 아직 봇에는 넣지 않았습니다."],
    ["use", "노는 돈의 절반을 나스닥100 ETF에", "연 +14.8%", "지금 봇의 규칙에 더한 결과이고 세금도 뺐습니다. 가장 크게 깨진 폭은 30%입니다. 가상 연습에서만 합니다."],
    ["watch", "우리 점수 위 20종목을 달마다 갈아타기", "연 +3.1%, +8.6%", "앞은 2017~2020년, 뒤는 2021~2026년입니다. 최근만 좋아서 아직 믿기 어렵습니다."],
    ["watch", "미국 반도체 3배 ETF, 첫 30분에 2% 오르면 사기", "한 번에 +0.37%", "266번 가운데 가장 좋았던 10번을 빼면 손해입니다. 가상으로만 기록합니다."],
    ["watch", "삼성전자·하이닉스가 크게 움직인 날 미국 반도체 3배 ETF", "한 번에 +1.25%", "가장 크게 깨진 폭이 63%라 위험합니다. 가상으로만 기록합니다."],
    ["watch", "나스닥이 1% 넘게 내린 다음 날, 아침에 하이닉스를 사서 그날 팔기", "한 번에 +0.2%", "세금과 수수료를 뺀 값입니다. 2010~2026년 595번을 넷으로 나눠도 모두 이익이었지만, 이익이 얇아 조금만 불리하게 체결돼도 사라집니다.", "hynix"],
    ["no", "자사주 공시를 우리 점수로 거르기", "나아지지 않음", "2021년 뒤 점수가 낮은 회사는 10일에 +3.2%, 높은 회사는 +2.5%로 차이가 없었습니다."],
    ["no", "코스닥 자사주 공시까지 넓히기", "더 나빠짐", "신호는 통하지만 작은 종목이라 사고파는 비용이 이익을 먹었습니다."],
    ["no", "싸고 잘 버는데 오르는 10종목을 달마다", "연 +8.8%, +2.7%", "앞은 2017~2020년, 뒤는 2021~2026년입니다. 최근에는 비용을 빼면 남는 것이 적습니다."],
    ["no", "불붙은 분야의 앞장 3종목 따라 사기", "하루 −0.8%", "2012~2026년 427번의 평균입니다. 뉴스가 퍼진 다음 날 아침은 대체로 늦었습니다."],
    ["no", "상한가 다음 날 따라 사기", "20일 −6%", "2013~2026년 3,400번 넘게 시험했습니다. 세 번에 두 번은 시장보다 못했습니다."],
    ["no", "외국인·기관이 많이 산 종목 따라 사기", "이득 없음", "2016~2026년, 거래가 많은 100종목 안에서 많이 산 10종목을 다음 날 아침에 사서 5일이나 20일 들고 있었습니다. 비용을 빼면 두 시기 모두 평균보다 뚜렷하게 나은 방법이 없었습니다."],
    ["no", "실적이 크게 좋아진 회사를 발표 다음 날 사기", "이득 없음", "코스피 회사의 실적 발표 6,377번(2016~2026년)입니다. 이익이 가장 크게 는 20%를 다음 날 아침에 사면 5일 뒤 평균보다 −0.4%(2016~2020년), −0.9%(2021~2026년)였습니다. 비용은 뺐습니다. 좋은 소식은 아침 값에 이미 들어 있었습니다."],
    ["no", "나스닥이 꺾이면 노는 돈을 ETF에서 빼기", "나아지지 않음", "200일 평균이나 120일 평균 아래로 내려가거나 1년 전보다 낮으면 빼 봤습니다. 매출·이익 조건 없이 따졌고, 절반만 넣을 때 연 25.1%가 20.7~24.6%로 줄었습니다. 가장 크게 깨진 폭은 그대로였습니다."],
    ["no", "나쁜 공시가 나온 회사는 자사주 매매에서 빼기", "더 나빠짐", "소송이나 전환가격 조정 같은 공시가 최근 20거래일 안에 있던 회사를 빼 봤습니다. 매출·이익 조건 없이 따졌고, 연 17.6%가 15.0%로 줄었습니다. 자사주를 사기로 한 회사는 그런 공시가 있어도 비슷하게 올랐습니다."],
    ["no", "지수 ETF를 저녁에 사서 다음 날 아침에 팔기", "비용이 다 먹음", "코스피200 ETF는 2014년 뒤 이익이 모두 밤사이에 났고 낮에는 손해였습니다. 그래도 매일 사고팔면 한쪽 0.08% 비용에 연 15~25% 손해로 바뀝니다. 많이 내린 날이나 연휴 앞만 골라도 두 시기 모두 이기지는 못했습니다. 낮에만 사고파는 단타가 왜 불리한지는 분명해졌습니다."],
    ["no", "자사주 신호를 아침 말고 종가에 사기", "더 나빠짐", "다음 날 아침 시가에 살 때와 그날 종가에 살 때를 2015~2026년 629번 비교했습니다. 밤사이 미국이 오르든 내리든 아침이 나았습니다."],
    ["no", "미국이 오른 다음 날 아침 하이닉스 따라 사기", "하루 −0.5%", "나스닥이 1% 넘게 오른 다음 날 690번입니다. 시작할 때 이미 올라 있어서 그날 안에는 대체로 내렸습니다."],
    ["no", "공급계약·임상·합병 공시 다음 날 사기", "지수보다 못함", "발표 순간에 이미 값이 올라 다음 날에는 늦습니다."]];
  const labs = () => `<div class="card w"><h2>시험해 본 매매법</h2><p class="s2" style="margin:0 0 6px">과거 자료로 돌려 본 결과입니다. 앞으로도 같다는 뜻은 아닙니다.</p>${[["use", "가상 매매에 쓰는 중"], ["watch", "지켜보는 중"], ["no", "쓰지 않기로 함"]].map(([k, t]) => `<h3 style="font-size:14px;margin:18px 0 2px">${t}</h3>${LAB.filter(l => l[0] === k).map(l => `<div class="aml"><b>${l[1]}</b><em>${l[2]}</em><p>${l[3]}${l[4] ? `<span data-lab="${l[4]}"></span>` : ""}</p></div>`).join("")}`).join("")}</div>`;
  // 매출·이익 조건 하나 때문에 안 산 회사 — 조건이 돈이 되는지 앞으로의 결과로 확인 (paperlab.py skipped)
  const skipc = () => { const b = document.querySelector("[data-skip]"), L = (LB && LB.skip) || []; if (!b || !L.length) return; const W = L.filter(x => x.r != null), av = W.length ? W.reduce((a, x) => a + x.r - x.k, 0) / W.length : null, f = v => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(1)}%`;
    b.hidden = false; b.innerHTML = `<h2>매출·이익 조건 때문에 안 산 회사</h2><p class="s2" style="margin:0 0 6px">다른 조건은 모두 맞았지만 매출이나 이익이 늘지 않아 봇이 사지 않았습니다.${av == null ? "" : ` 샀다면 코스피보다 평균 <b class="${col(av)}">${f(av).replace("%", "%p")}</b>였습니다.`}</p><table class="amt">${L.slice(0, 12).map(x => `<tr><td><button data-code="${esc(x.code)}">${esc(x.name)}</button><div class="tiny mut">${esc(x.d)} 공시, ${x.r == null ? "아직 거래 전" : x.done ? "10거래일 뒤" : `${x.n + 1}거래일째`}</div></td><td class="${x.r == null ? "" : col(x.r)}">${x.r == null ? "-" : f(x.r)}</td><td class="tiny mut">${x.k == null ? "" : "코스피 " + f(x.k)}</td></tr>`).join("")}</table><p class="s2" style="margin:10px 0 0;font-size:13px">공시 다음 날 아침에 사서 10거래일 뒤에 판 것으로 계산하고, 비용은 빼지 않았습니다. ${W.length < 20 ? `아직 ${W.length}번뿐이라 조건이 좋은지 나쁜지 말하기 이릅니다.` : ""}</p>`; };
  let LB = null; const labp = async () => { const E = document.querySelectorAll("[data-lab]"); if (!E.length) return; if (!LB) try { LB = await get("api/lab"); } catch (e) { return; } skipc(); E.forEach(e => { const x = LB[e.dataset.lab]; if (x) e.innerHTML = `<br><b style="color:var(--txt);font-size:13.5px">가상 기록 ${x.n ? `${x.n}번, 이긴 적 ${x.win}번, 한 번에 평균 ${x.avg > 0 ? "+" : ""}${x.avg}%` : "아직 없음"}</b> (${x.from.replace(/-/g, ".")}부터 자동으로 적음)`; }); };
  function chart() {
    const N = K.nav, el = $("am-c"); if (N.length < 3) return; const W = 800, H = 190, A = N.flatMap(x => [x[1], x[2]]).filter(v => v != null), lo = Math.min(...A), hi = Math.max(...A), y = v => 8 + (hi - v) / ((hi - lo) || 1) * (H - 16), x = i => i / (N.length - 1) * W;
    const p = k => N.map((r, i) => r[k] == null ? "" : x(i).toFixed(1) + "," + y(r[k]).toFixed(1)).filter(Boolean).join(" ");
    el.innerHTML = `<div class="lg"><span><i style="background:#2a78d6"></i>우리 기준가</span><span><i style="background:#eb6834"></i>코스피</span></div><svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="1,000원에서 시작한 우리 기준가와 코스피"><line x1="0" x2="${W}" y1="${y(1000)}" y2="${y(1000)}" stroke="var(--line)" vector-effect="non-scaling-stroke"/><polyline points="${p(2)}" fill="none" stroke="#eb6834" stroke-width="2" vector-effect="non-scaling-stroke"/><polyline points="${p(1)}" fill="none" stroke="#2a78d6" stroke-width="2" vector-effect="non-scaling-stroke"/><line id="am-x" y1="0" y2="${H}" stroke="var(--sub)" vector-effect="non-scaling-stroke" style="display:none"/></svg><div class="tip" id="am-t"></div>`;
    const s = el.querySelector("svg"), show = i => { const r = N[i]; $("am-t").textContent = `${r[0]} · 우리 ${r[1].toLocaleString("ko-KR")}원 · 코스피 ${r[2] == null ? "-" : r[2].toLocaleString("ko-KR") + "원"} (둘 다 1,000원에서 시작)`; }; show(N.length - 1);
    s.onpointermove = e => { const b = s.getBoundingClientRect(), i = Math.max(0, Math.min(N.length - 1, Math.round((e.clientX - b.left) / b.width * (N.length - 1)))), l = $("am-x"); l.style.display = ""; l.setAttribute("x1", x(i)); l.setAttribute("x2", x(i)); show(i); }; s.onpointerleave = () => { $("am-x").style.display = "none"; show(N.length - 1); };
  }
  function back() {
    if (!K) return `<div class="card w">${wait}</div>`; if (K.error) return `<div class="card w">${bad}</div>`; if (K.hidden) return `<div class="card w"><div class="empty">실제 계좌로 매매하는 동안에는 주인만 볼 수 있습니다.</div></div>`;
    const sv = K.pos.reduce((a, p) => a + p.value, 0), cash = K.eq - sv;
    return `<div class="card w"><h2>오늘의 기준가 <span class="tiny mut">가상 자사주 매매</span></h2><div class="amk"><div><span>기준가</span><b>${(K.eq / K.cap * 1000).toLocaleString("ko-KR", {minimumFractionDigits: 2, maximumFractionDigits: 2})}원</b></div><div><span>순자산</span><b>${n0(K.eq)}원</b></div><div><span>총좌수</span><b>${n0(K.cap)}좌</b></div><div><span>다 팔 때 거래세</span><b>${n0(K.sell_cost)}원</b></div></div><p class="s2">처음 넣은 1원을 1좌로 보고 1,000좌의 값을 냈습니다. <button class="lbk" style="padding:0;color:var(--ac)" data-lemon="nav">기준가란?</button></p></div>
      <div class="card"><h2>자산 명세</h2><table class="amt"><tr><th>자산</th><th>평가액</th><th>비중</th><th>평가손익</th></tr>${K.pos.map(p => `<tr><td><button data-code="${p.code}">${esc(p.name)}</button><div class="tiny mut">${n0(p.qty)}주 · 산 값 ${n0(p.entry)}원</div></td><td>${n0(p.value)}</td><td>${(p.value / K.eq * 100).toFixed(1)}%</td><td class="${col(p.rate)}">${pm(p.value - p.qty * p.entry)}</td></tr>`).join("")}<tr><td>현금과 나머지</td><td>${n0(cash)}</td><td>${(cash / K.eq * 100).toFixed(1)}%</td><td>-</td></tr><tr class="sum"><td>순자산</td><td>${n0(K.eq)}</td><td>100%</td><td class="${col(K.unreal)}">${pm(K.unreal)}</td></tr></table></div>
      <div class="card"><h2>거래 분개</h2><p class="s2" style="margin:0 0 6px">끝난 거래를 회계 장부로 옮긴 것입니다. 산 비용은 취득가에, 판 비용은 처분손익에 넣었습니다. 미수금은 이틀 뒤 결제되면 예금으로 바뀝니다.</p>${K.journal.map(j => `<div class="amj"><b>${esc(j.d)} ${esc(j.t)}</b>${j.dr.map(r => `<div><span>(차) ${esc(r[0])}</span><span>${n0(r[1])}</span></div>`).join("")}${j.cr.map(r => `<div class="c"><span>(대) ${esc(r[0])}</span><span>${n0(r[1])}</span></div>`).join("")}</div>`).join("") || `<div class="empty">끝난 거래가 없습니다.</div>`}</div>
      <div class="card w" id="am-tax"></div>`;
  }
  // ── 세금 책상 ──
  const TX = {g: 0, l: 0};
  function tax() {
    const el = $("am-tax"); if (!el) return; const A = !window.VIEWER && D && D.account && D.account.items || [], fx = (D && D.account && D.account.rate) || (D && D.mix && D.mix.fx) || 0, U = A.filter(x => x.currency === "USD" && x.avg > 0 && x.qty > 0).map(x => ({n: x.name, s: x.symbol, g: (x.price - x.avg) * x.qty * fx}));
    const now = new Date(), ye = new Date(now.getFullYear(), 11, 31), left = Math.max(0, Math.ceil((ye - now) / 864e5));
    el.innerHTML = `<h2>세금 책상 <span class="tiny mut">올해 ${left}일 남음</span></h2><p class="s2" style="margin:0 0 14px">올해 판 해외주식의 이익과 손실을 넣으면 지금 무엇을 하면 좋을지 계산합니다. 적은 숫자는 어디에도 보내거나 저장하지 않습니다.</p>
      <div class="lcx"><label>올해 이미 번 돈(원)<input inputmode="numeric" data-k="g" value="${n0(TX.g)}"></label><label>올해 이미 잃은 돈(원)<input inputmode="numeric" data-k="l" value="${n0(TX.l)}"></label><div id="am-to" style="display:grid;gap:9px"></div></div>
      ${U.length ? `<h3 style="font-size:14px;margin:0 0 6px">가진 해외주식을 지금 판다면</h3><table class="amt"><tr><th>종목</th><th>이익과 손실</th></tr>${U.map(u => `<tr><td>${esc(u.n || u.s)}</td><td class="${col(u.g)}">${pm(u.g)}</td></tr>`).join("")}</table><p class="s2">산 날의 환율을 알 수 없어 오늘 환율로만 어림잡았습니다. 실제 세금은 증권사의 양도소득세 자료로 확인하세요.</p>` : ""}
      <div class="ams info"><b>한 해 250만원까지는 세금이 없습니다</b><p>이익이 난 해외주식을 해마다 250만원어치 이익만큼 팔았다가 다시 사면 산 값이 올라가 나중에 낼 세금이 줄어듭니다. 사고파는 수수료와 환전 비용이 더 크면 하지 마세요.</p></div>
      <div class="ams info"><b>올해 거래로 치려면 결제까지 올해 끝나야 합니다</b><p>미국 주식은 판 다음 영업일에 결제되고 우리나라 증권사에서는 하루 더 걸릴 수 있습니다. 마지막 주에는 증권사가 알려 주는 마감일을 확인하세요.</p></div>
      <div class="ams info"><b>국내 상장주식은 보통 투자자라면 판 금액의 0.20%만 냅니다</b><p>한 종목을 50억원어치 이상 갖거나 지분이 코스피 1%, 코스닥 2% 이상이면 대주주로 양도소득세 대상이 됩니다. 12월 결산 회사는 연말에 가진 양으로 정합니다.</p></div><div class="lk2" style="margin-top:8px"><button data-lemon="tax-us">해외주식 세금 쉽게 읽기</button><button data-lemon="tax-kr">대주주 기준</button><button data-lemon="tax-plan">세금 달력</button></div>`;
    const run = () => { const net = TX.g - TX.l, t = Math.max(0, net - 25e5) * .22, room = 25e5 - net, O = [["올해 이익 합계", pm(net)], ["지금 낼 세금(22%)", n0(t) + "원"], room > 0 ? ["세금 없이 더 챙길 수 있는 이익", n0(room) + "원"] : ["손실 종목을 팔아 줄일 수 있는 세금", `손실 100만원마다 ${n0(Math.min(1e6, net - 25e5) * .22)}원`]]; $("am-to").innerHTML = O.map(([a, b]) => `<div class="o"><span>${a}</span><b>${b}</b></div>`).join(""); };
    el.oninput = e => { const k = e.target.dataset.k; if (k) { TX[k] = Math.abs(parseFloat(e.target.value.replace(/[^\d.]/g, "")) || 0); run(); } }; el.onchange = e => { const k = e.target.dataset.k; if (k) e.target.value = n0(TX[k]); }; run();
  }
  sec.addEventListener("click", e => { const t = e.target.closest("[data-am]"), c = e.target.closest("[data-code]"), l = e.target.closest("[data-lemon]"); if (t) { tab = t.dataset.am; draw(); scrollTo(0, 0); } else if (c) openStock(c.dataset.code); else if (l) lemon(l.dataset.lemon); else if (e.target.closest("[data-re]")) { K = R = null; draw(); load(); } });
  // ── 종목 화면: 우리 점수 ──
  const RT = {}, card = async a => {
    if (a.us || !/^\d[0-9A-Z]{5}$/.test(a.code || "")) return; const c0 = $("sd-co"); if (!c0) return; let b = $("sd-rt"); if (!b) { b = document.createElement("div"); b.id = "sd-rt"; b.style.order = 2; $("sd-desc") ? $("sd-desc").before(b) : c0.before(b); }
    let x = RT[a.code]; if (!x) { try { x = RT[a.code] = await get("api/rating?q=" + a.code); } catch (e) { return; } } b = $("sd-rt"); if (!b || !SD.last || SD.last.code !== a.code) return; if (!x || x.none || x.score == null) { b.innerHTML = ""; return; }
    const mv = x.was == null ? "" : Math.abs(x.score - x.was) < 5 ? "한 달 전과 비슷합니다" : `한 달 전 ${Math.round(x.was)}점에서 ${x.score > x.was ? "올랐습니다" : "내렸습니다"}`;
    b.innerHTML = `<div class="card"><h2>우리 점수 <span class="tiny mut">${esc(x.date)}</span></h2><div style="display:flex;align-items:baseline;gap:10px;flex-wrap:wrap"><span class="big">${Math.round(x.score)}<span style="font-size:16px">점</span></span><b style="font-size:17px">${esc(x.lab)}</b><span class="tiny mut">${mv}</span></div>
      <div style="display:grid;gap:9px;margin:16px 0">${x.g.map((g, i) => `<div style="display:grid;grid-template-columns:108px 1fr 30px;gap:10px;align-items:center;font-size:14px"><span>${esc(g)}</span><span style="height:8px;border-radius:4px;background:var(--bg);overflow:hidden"><i style="display:block;height:100%;width:${x.p[i] || 0}%;border-radius:4px;background:#2a78d6"></i></span><b style="text-align:right;font-variant-numeric:tabular-nums">${x.p[i] == null ? "-" : x.p[i]}</b></div>`).join("")}</div>
      ${x.good.length ? `<div class="ams good"><b>좋은 점</b><p>${x.good.map(esc).join("<br>")}</p></div>` : ""}${x.bad.length ? `<div class="ams warn"><b>아쉬운 점</b><p>${x.bad.map(esc).join("<br>")}</p></div>` : ""}
      <p class="s2" style="margin-bottom:0">${x.p && x.p[0] == null ? "이 회사는 자회사 지분이 섞여 있거나 달러로 공시해서 싼지 비싼지는 채점하지 않았습니다. " : ""}${x.mk === "KOSDAQ" ? "코스닥" : "코스피"} 종목들 사이의 순위입니다. 100점이 가장 앞섭니다. 나쁜 종목을 피하는 데는 쓸 만했지만, 크게 오를 종목을 맞히지는 못했습니다. <button class="lbk" style="padding:0;color:var(--ac)" data-am-go>검증 결과 보기</button></p></div>`;
    b.querySelector("[data-am-go]").onclick = () => { tab = "find"; nb.click(); };
  };
  const st0 = UI.stock; UI.stock = a => { st0(a); try { card(a); } catch (e) {} };
  try { if (localStorage.getItem("tab") === "am") nb.click(); } catch (e) {}
})();
