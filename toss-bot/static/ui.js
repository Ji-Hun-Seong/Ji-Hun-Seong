// 새 화면 — 지수 줄 · 홈 요약 · 실시간 소식 · 계좌 주문/체결 · 증권사 순위 · '왜 올랐을까' · 종목 분석
(function () {
  const get = async u => { const c = new AbortController(), t = setTimeout(() => c.abort(), 25000); try { return await (await fetch(u, {cache: "no-store", signal: c.signal})).json(); } finally { clearTimeout(t); } };
  const on = id => $(id).classList.contains("act") && !document.hidden;
  const sg = (v, d = 1) => v == null ? "" : (v > 0 ? "+" : "") + Number(v).toFixed(d) + "%";
  const pick = (el, fn) => el.querySelectorAll("button[data-v]").forEach(b => b.onclick = () => { el.querySelectorAll("button[data-v]").forEach(x => x.classList.toggle("act", x === b)); fn(b.dataset.v); });
  const btns = (L, v) => L.map(([k, l]) => `<button data-v="${k}" class="${String(k) === String(v) ? "act" : ""}">${l}</button>`).join("");
  const spark = (a, w, h, c) => { if (!a || a.length < 3) return ""; const lo = Math.min(...a), hi = Math.max(...a), y = v => h - 1.5 - (v - lo) / ((hi - lo) || 1) * (h - 3);
    return `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none"><polyline points="${a.map((v, i) => (i / (a.length - 1) * w).toFixed(1) + "," + y(v).toFixed(1)).join(" ")}" fill="none" stroke="${c}" stroke-width="1.6" vector-effect="non-scaling-stroke"/></svg>`; };
  const safe = u => /^https?:\/\//.test(u || "") ? esc(u) : "";
  const wait = `<div class="empty">불러오는 중…</div>`;

  // ── 틀: 왼쪽 메뉴 이름 · 지수 줄 · 알림 ──
  document.querySelector("nav").insertAdjacentHTML("afterbegin", `<div class="brand">${esc(document.querySelector("h1").textContent)}</div>`);
  document.querySelector("header").insertAdjacentHTML("afterbegin", `<button id="hs"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>종목 이름이나 코드로 찾기<kbd>/</kbd></button>`);
  const find = () => { document.querySelector('nav button[data-t="chart"]').click(); cq.focus(); cq.select(); };
  $("hs").onclick = find;
  document.addEventListener("keydown", e => { if (e.key === "/" && !e.ctrlKey && !e.metaKey && !e.target.closest("input,textarea,select")) { e.preventDefault(); find(); } });
  document.querySelector("header").insertAdjacentHTML("afterend", `<div id="tick" aria-label="주요 지수"></div>`);
  document.body.insertAdjacentHTML("beforeend", `<div id="toast" role="status"></div>`);
  async function tick() {
    if (document.hidden) return;
    let d; try { d = await get("api/ticker"); } catch (e) { return; }
    if (!d.items) return;
    const x = $("tick").scrollLeft;
    $("tick").innerHTML = d.items.map(i => `<div role="button" tabindex="0" style="cursor:pointer" data-ix="${esc(i.k)}" data-n="${esc(i.n)}" data-d="${i.d}"><span>${esc(i.n)}</span><b>${Number(i.v).toLocaleString("ko-KR", {minimumFractionDigits: i.d, maximumFractionDigits: i.d})}</b><b class="${cls(i.r)}">${sg(i.r, 2)}</b>${spark(i.s, 38, 16, i.r > 0 ? "var(--up)" : i.r < 0 ? "var(--dn)" : "var(--sub)")}</div>`).join("");
    $("tick").scrollLeft = x;
    $("hm-i").innerHTML = `<h2>세계 시장</h2><div class="ix${window.IXA ? " all" : ""}">${d.items.map(i => `<div class="tap" role="button" tabindex="0" data-ix="${esc(i.k)}" data-n="${esc(i.n)}" data-d="${i.d}"><span>${esc(i.n)}</span><b>${Number(i.v).toLocaleString("ko-KR", {minimumFractionDigits: i.d, maximumFractionDigits: i.d})}</b><i class="${cls(i.r)}">${sg(i.r, 2)}</i>${spark(i.s, 46, 34, i.r > 0 ? "var(--up)" : i.r < 0 ? "var(--dn)" : "var(--sub)")}</div>`).join("")}</div><button class="ixm">${window.IXA ? "접기" : "환율·유가·금·비트코인 더 보기"}</button>`;
    $("hm-i").querySelector(".ixm").onclick = e => { window.IXA = !window.IXA; $("hm-i").querySelector(".ix").classList.toggle("all", IXA); e.target.textContent = IXA ? "접기" : "환율·유가·금·비트코인 더 보기"; };
  }

  // ── 금 설명 (국제 금 칸) ──
  async function goldInfo(el, q) {
    let d; try { d = await get("api/gold"); } catch (e) { d = {}; }
    const box = el.querySelector("#gold");
    if (!box || el.dataset.q !== q) return;
    if (!d.usd) { box.innerHTML = `<div class="empty">${esc(d.error || "금 정보를 불러오지 못했어요")}</div>`; return; }
    const p = v => v == null ? "-" : `<b class="${cls(v)}">${sg(v)}</b>`, line = (a, b) => `<div class="row" style="padding:6px 0"><span>${a}</span><span>${b}</span></div>`;
    const why = x => x.effect > 0 ? "금에 우호적" : x.effect < 0 ? "금에 부담" : "거의 그대로";
    const link = c => c == null ? "" : Math.abs(c) < 0.2 ? "최근 1년은 같이 움직인 정도가 약함" : c < 0 ? "최근 1년 금과 반대로 움직이는 경향" : "최근 1년은 평소와 달리 금과 같은 방향";
    box.innerHTML = `<h3>지금 위치 <span class="small mut">${d.date} 국제 선물</span></h3>
      ${d.krw_g ? line("원화 환산 1g (국제)", `<b>${won(Math.round(d.krw_g))}</b>`) : ""}
      ${d.krx_g ? line("국내 KRX 금 1g", `<b>${won(Math.round(d.krx_g))}</b>`) + line("국내 웃돈(국제 대비)", p(d.premium)) : ""}
      ${d.ret.map(([k, v]) => line(k + " 수익률(달러)", p(v))).join("")}
      ${line("5년 최고가에서", p(d.from_high))}${line("200일 평균에서", p(d.vs200))}
      ${d.usd_1y != null && d.fx_1y != null ? `<div class="small mut">원화로는 금값(${sg(d.usd_1y)})과 환율(${sg(d.fx_1y)})이 함께 반영돼요 (1년).</div>` : ""}
      <h3>왜 움직이나 <span class="small mut">최근 3개월</span></h3>
      ${d.drivers.map(x => line(x.name, `<b>${x.chg > 0 ? "+" : ""}${x.chg.toFixed(2)}${x.unit}</b> · ${why(x)}`) + `<div class="small mut">${link(x.corr)}</div>`).join("") || `<div class="empty">자료를 받지 못했어요</div>`}
      <div class="small mut">금은 이자가 없어서, 보통 실질금리나 달러가 오르면 불리해요. 중앙은행 매입·지정학 위험·투자 심리도 크게 작용해요.</div>
      <h3>사는 방법별 세금 <span class="small mut">2026-12 확인</span></h3>
      ${line("KRX 금시장(증권사)", "매매차익 비과세 · 실물 인출 때 부가세 10%")}${line("국내 상장 금 ETF", "차익에 15.4%")}${line("은행 금통장", "차익에 15.4%")}${line("해외 상장 금 ETF", "양도세 22% (연 250만원 공제)")}${line("골드바", "살 때 부가세 10%")}
      <h3>2027년 전망 <span class="small mut">세계금협회 2026-12-10</span></h3>
      ${line("경제가 예상대로", "지금 수준 ±5%")}${line("높은 금리·강한 달러", "-10~15%")}${line("경기 악화·금리 하락", "+10~20%")}
      <div class="small mut">전망은 발표 시점의 가정이라 틀릴 수 있고, 매수·매도 권유가 아니에요. <a href="https://www.gold.org/research/gold-outlook-2027" target="_blank" rel="noopener">원문</a></div>`;
  }

  // 눈금 있는 선 차트: 오른쪽 가격 눈금 · 아래 날짜 · 최고/최저 · 짚으면 그날 값
  function axisChart(el, pts, f, r, color) {
    const g = el.querySelector("[data-g]"), a = pts.map(p => p[1]), n = a.length, lo = Math.min(...a), hi = Math.max(...a);
    const W = Math.max(280, Math.round(g.clientWidth)), H = 240, L = 4, R = 62, T = 20, B = 40, w = W - L - R, h = H - T - B;
    const raw = ((hi - lo) || Math.abs(hi) || 1) / 4, mag = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(v => v >= raw);
    const y0 = Math.floor(lo / step) * step, y1 = Math.max(Math.ceil(hi / step) * step, y0 + step);
    const X = i => L + i / (n - 1) * w, Y = v => T + (y1 - v) / (y1 - y0) * h;
    const num = v => v.toLocaleString("ko-KR", {maximumFractionDigits: step < 1 ? 2 : step < 10 ? 1 : 0});
    const day = s => r === "5y" ? s.slice(2, 4) + "." + s.slice(5, 7) : +s.slice(5, 7) + "/" + +s.slice(8);
    const tx = (x, y, t, anchor = "start", fill = "var(--sub)") => `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" text-anchor="${anchor}" font-size="11" fill="${fill}">${t}</text>`;
    let s = "";
    for (let i = 0; i <= Math.round((y1 - y0) / step); i++) { const v = y0 + i * step; s += `<line x1="${L}" x2="${L + w}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/>` + tx(L + w + 6, Y(v) + 4, num(v)); }
    [0, 1, 2, 3].forEach(k => { const i = Math.round(k * (n - 1) / 3), x = X(i); s += `<line x1="${x}" x2="${x}" y1="${T}" y2="${T + h}" stroke="var(--line)" stroke-dasharray="2 4"/>` + tx(x, H - 18, day(pts[i][0]), k === 0 ? "start" : k === 3 ? "end" : "middle"); });
    s += `<polyline points="${a.map((v, i) => X(i).toFixed(1) + "," + Y(v).toFixed(1)).join(" ")}" fill="none" stroke="${color}" stroke-width="1.8" stroke-linejoin="round"/>`;
    [[a.indexOf(hi), "최고", -8], [a.indexOf(lo), "최저", 16]].forEach(([i, name, dy]) => { const x = X(i); s += `<circle cx="${x}" cy="${Y(a[i])}" r="3" fill="var(--txt)"/>` + tx(x, Y(a[i]) + dy, `${name} ${f(a[i])}`, x < W * .3 ? "start" : x > W * .6 ? "end" : "middle", "var(--txt)"); });
    s += `<g data-cur style="display:none"><line y1="${T}" y2="${T + h}" stroke="var(--sub)"/><circle r="4.5" fill="${color}" stroke="var(--card)" stroke-width="2"/></g>`;
    g.innerHTML = `<svg width="100%" height="${H}" viewBox="0 0 ${W} ${H}" style="display:block">${s}</svg>`;
    const svg = g.firstChild, cur = svg.querySelector("[data-cur]"), V = el.querySelector("[data-v]"), S = el.querySelector("[data-s]");
    const at = i => { const v = a[i], c = (v / a[0] - 1) * 100; V.textContent = f(v); S.className = cls(c); S.textContent = `${sg(c, 2)} · ${pts[i][0]}`; };
    const move = e => { const box = svg.getBoundingClientRect(), i = Math.max(0, Math.min(n - 1, Math.round(((e.clientX - box.left) / box.width * W - L) / w * (n - 1))));
      cur.style.display = ""; cur.firstChild.setAttribute("x1", X(i)); cur.firstChild.setAttribute("x2", X(i)); cur.lastChild.setAttribute("cx", X(i)); cur.lastChild.setAttribute("cy", Y(a[i])); at(i); };
    g.onpointerdown = e => { g.setPointerCapture(e.pointerId); move(e); };
    g.onpointermove = e => { if (e.pointerType === "mouse" || g.hasPointerCapture(e.pointerId)) move(e); };
    at(n - 1); S.textContent = sg((a[n - 1] / a[0] - 1) * 100, 2) + " · 기간 등락";
  }

  // ── 지수 차트: 세계 시장 칸을 누르면 ──
  async function idxChart(k, name, dg, r = "3mo") {
    let el = $("ixc");
    if (!el) { document.body.insertAdjacentHTML("beforeend", `<div id="ixc" style="position:fixed;inset:0;z-index:60;background:rgba(0,0,0,.55);display:flex;align-items:flex-end;justify-content:center"></div>`); el = $("ixc"); el.onclick = e => { if (e.target === el || e.target.closest("[data-x]")) el.remove(); }; }
    el.dataset.q = k + r;
    const head = body => `<div class="card" style="width:100%;max-width:640px;margin:0;max-height:88vh;overflow-y:auto;padding-bottom:calc(24px + env(safe-area-inset-bottom))"><div class="row"><h2>${esc(name)}</h2><button data-x style="border:0;background:var(--line);color:var(--txt);border-radius:10px;padding:8px 14px;font:inherit;font-size:14px">닫기</button></div>${body}<div class="seg">${btns([["1mo", "1개월"], ["3mo", "3개월"], ["1y", "1년"], ["5y", "5년"]], r)}</div>${k === "GC" ? `<div id="gold">${wait}</div>` : ""}</div>`;
    const show = body => { el.innerHTML = head(body); pick(el.querySelector(".seg"), v => idxChart(k, name, dg, v)); if (k === "GC") goldInfo(el, k + r); };
    show(wait);
    let d; try { d = await get(`api/idxchart?k=${encodeURIComponent(k)}&r=${r}`); } catch (e) { d = {}; }
    if (el.dataset.q !== k + r || !el.isConnected) return;
    if (!d.pts) return show(`<div class="empty">${esc(d.error || "차트를 불러오지 못했어요")}</div>`);
    const a = d.pts.map(p => p[1]), f = v => Number(v).toLocaleString("ko-KR", {minimumFractionDigits: dg, maximumFractionDigits: dg}), ch = (a[a.length - 1] / a[0] - 1) * 100;
    show(`<div class="big" data-v>${f(a[a.length - 1])}</div><div data-s class="${cls(ch)}">${sg(ch, 2)}</div><div data-g style="margin:12px 0;touch-action:pan-y;user-select:none;-webkit-user-select:none"></div>
      <div class="small mut">종가 기준 · 차트를 짚으면 그날 값과 기간 시작 대비 등락이 보여요</div>`);
    axisChart(el, d.pts, f, r, ch >= 0 ? "var(--up)" : "var(--dn)");
  }
  document.addEventListener("click", e => { const x = e.target.closest("[data-ix]"); if (x) idxChart(x.dataset.ix, x.dataset.n, +x.dataset.d); });

  // ── 홈 ──
  const home = $("t-home"), rest = document.createElement("div"), hm = document.createElement("div");
  hm.className = "hm"; hm.id = "hm"; rest.id = "h-rest";
  const old = [...home.children], sumCard = $("h-kr").closest(".card"), by = id => $(id).closest(".card");
  [by("h-todo"), by("h-det"), $("h-mix"), $("h-div"), $("h-iron"), $("h-study"), $("stopCard"), ...old].forEach(e => { if (e !== sumCard && e.parentNode !== rest) rest.append(e); });
  sumCard.style.display = "none";
  home.prepend(hm); home.append(rest);
  hm.innerHTML = `<div class="card w" id="hm-i"><h2>세계 시장</h2>${wait}</div><div class="card own" id="hm-a"></div><div class="card own" id="hm-b"></div><div class="card w" id="hm-m">${wait}</div><div class="card w" id="hm-n">${wait}</div>`;
  hm.addEventListener("click", e => { const g = e.target.closest("[data-go]"), c = e.target.closest("[data-c]"); if (g) document.querySelector(`nav button[data-t="${g.dataset.go}"]`).click(); else if (c) openStock(c.dataset.c); });
  function homeTop(d) {
    const a = d.account || {}, k = d.kr, r = k.equity / k.capital - 1, V = !!d.viewer;
        if (!V) {
      const tot = a.value_krw == null ? null : a.value_krw + (a.cash_krw || 0);
      $("hm-a").innerHTML = `<button class="lk" data-go="acct">내 토스 계좌</button><div class="big">${tot == null ? "-" : won(tot)}</div>
        <div class="s2">${tot == null ? esc(a.error || "계좌를 불러오지 못했어요") : `주식 <b>${won(a.value_krw)}</b> · 현금 <b>${won(a.cash_krw)}</b>${a.value_usd ? ` · 해외 <b>${usd(a.value_usd)}</b>` : ""}${a.value_krw || a.value_usd > 1 ? `<br>오늘 <b class="${cls(a.day)}">${pct(a.day, 2)}</b> · 산 뒤 <b class="${cls(a.rate)}">${pct(a.rate, 2)}</b>` : ""}`}</div>`;
    }
    $("hm-b").className = "card own";
    $("hm-b").innerHTML = `<button class="lk" data-go="mkt">자사주 자동매매 · ${d.mode === "live" ? "실제 계좌" : "가상 연습"}</button><div class="big ${cls(r)}">${pct(r)}</div>
      <div class="s2">평가 금액 <b>${won(k.equity)}</b> ${k.hidden ? "" : `· 보유 <b>${k.positions.length}종목</b>`}${k.pending.length ? ` · 주문 대기 <b>${k.pending.length}</b>` : ""}</div>
      <div class="spk">${spark(k.curve.map(x => x[1]), 400, 54, r >= 0 ? "var(--up)" : "var(--dn)").replace("<svg", '<svg style="width:100%;height:54px"')}</div>`;
  }
  const rd = render; window.render = render = d => { rd(d); try { homeTop(d); acctNote(d); } catch (e) { console.warn(e); } };
  async function movers() {
    if (!on("t-scan")) return;
    let d; try { d = await get("api/movers"); } catch (e) { d = {}; }
    if (!d.up && $("hm-m").querySelector(".mv2")) return;
    const row = x => `<button class="mv" data-c="${esc(x.code)}"><b>${esc(x.name)}</b><i class="${cls(x.chg)}">${sg(x.chg)}</i><small>${esc(x.line)}</small></button>`;
    $("hm-m").style.display = d.up && (d.up.length || d.down.length) ? "" : "none";
    if (d.up) $("hm-m").innerHTML = `<h2>왜 움직였을까 <span class="tiny mut">${d.day ? +d.day.slice(4, 6) + "월 " + +d.day.slice(6) + "일" : ""}</span></h2><div class="mv2"><div><h3>오른 종목</h3>${d.up.map(row).join("") || `<div class="empty">없음</div>`}</div><div><h3>내린 종목</h3>${d.down.map(row).join("") || `<div class="empty">없음</div>`}</div></div>`;
  }

  // ── 실시간 소식 ──
  const NL = {f: "hot", d: null, seen: null, top: null};
  const FL = [["hot", "급등 후보"], ["up", "좋은 소식"], ["down", "나쁜 소식"], ["move", "갑자기 움직임"], ["fil", "공시"], ["all", "전체"]];
  const inF = {hot: x => x.sg > 0 && x.lv >= 2, up: x => x.sg > 0, down: x => x.sg < 0, move: x => x.k === "갑자기 움직임", fil: x => x.s === "공시", all: () => true};
  const today = () => new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
  const tm = s => s.slice(0, 10) === today() ? s.slice(11, 16) : `${+s.slice(5, 7)}/${+s.slice(8, 10)}`;
  function nrow(x, isNew) {
    const mv = x.k === "갑자기 움직임", since = x.px && x.px0 ? (x.px / x.px0 - 1) * 100 : null, u = safe(x.u);
    const meta = [mv ? `5분 새 ${sg(x.jump).replace("%", "%p")}` : esc(x.s), x.n > 1 ? `비슷한 기사 ${x.n}건` : "", !mv && x.lag != null && x.lag < 3600 ? `나온 지 ${x.lag < 90 ? x.lag + "초" : Math.round(x.lag / 60) + "분"} 만에 포착` : "", (x.more || []).length ? "함께 " + x.more.map(m => esc(m[1])).join("·") : ""].filter(Boolean).join(" · ");
    return `<div class="nr l${x.lv}${isNew ? " new" : ""}"><div class="tm">${tm(x.at)}</div><div><div class="hd"><b data-stock="${esc(x.code)}">${esc(x.name)}</b><span class="kd ${x.sg > 0 ? "u" : x.sg < 0 ? "d" : ""}">${esc(x.k)}</span></div>${u ? `<a class="tt" href="${u}" target="_blank" rel="noopener">${esc(x.t)}</a>` : `<span class="tt">${esc(x.t)}</span>`}<div class="mt">${meta}</div></div>
      <div class="pr ${cls(x.chg)}">${x.chg == null ? "" : sg(x.chg)}${since != null ? `<small>소식 뒤 ${sg(since)}</small>` : ""}</div></div>`;
  }
  function news() {
    const d = NL.d; if (!d || !d.items) return;
    const box = $("n-live"), S = d.stat, L = d.items.filter(inF[NL.f]);
    if (!$("nl-l")) {
      box.innerHTML = `<div class="card"><div class="nl-h"><h2>실시간 소식</h2></div><div class="nl-st" id="nl-s"></div><div class="ch" id="nl-f">${btns(FL, NL.f)}</div><div id="nl-l"></div><div id="nl-g"></div></div>`;
      pick($("nl-f"), v => { NL.f = v; NL.more = 0; news(); });
    }
    const bad = Object.keys(S.err || {});
    $("nl-s").innerHTML = `<span class="pulse ${S.on ? "on" : ""}"></span>${S.on ? "30초마다 새 소식 확인 중" : "장 밖이라 5분마다 확인"} · 마지막 ${S.at || "-"} · 출처 ${S.src}곳${bad.length ? ` · 지금 안 되는 곳 ${esc(bad.join(", "))}` : ""}`;
    const n = NL.more || 25;
    $("nl-l").innerHTML = L.slice(0, n).map(x => nrow(x, NL.fresh && NL.fresh.has(x.id))).join("") + (L.length > n ? `<button class="more" id="nl-m">더 보기 (${L.length - n}개)</button>` : "")
      || `<div class="empty">${NL.f === "hot" ? "지금은 급등으로 이어질 만한 소식이 없어요. ‘전체’에서 다른 소식을 볼 수 있어요." : "해당하는 소식이 없어요."}</div>`;
    if ($("nl-m")) $("nl-m").onclick = () => { NL.more = n + 40; news(); };
    $("nl-g").innerHTML = (d.score || []).length ? `<details style="margin-top:12px"><summary>어떤 소식이 실제로 더 올랐나</summary><table class="rkt"><tr><th></th><th>소식 종류</th><th>건수</th><th>30분 뒤 평균</th><th>오른 비율</th></tr>${d.score.map((s, i) => `<tr><td>${i + 1}</td><td>${esc(s.k)}</td><td>${s.n}</td><td class="${cls(s.avg)}">${sg(s.avg, 2)}</td><td>${s.up}%</td></tr>`).join("")}</table></details>` : `<div class="note" style="margin-top:12px">소식이 나온 순간 주가와 30분 뒤 주가를 계속 기록하고 있어요. 10건 이상 모이면 어떤 소식이 실제로 더 올랐는지 여기 보여 줘요.</div>`;
  }
  function homeNews() {                                    // 홈 소식 칸 — 새 소식이 없다고 답이 와도 이미 받은 것으로 채움
    if (!NL.d || !NL.d.items) return;
    const L = NL.d.items, H = L.filter(inF.hot).concat(L.filter(x => !inF.hot(x) && x.lv >= 2)).slice(0, 5);
    $("hm-n").style.display = H.length ? "" : "none"; $("hm-n").innerHTML = `<button class="lk" data-go="scan">방금 들어온 소식</button>` + H.map(x => nrow(x)).join("");
  }
  async function live() {
    if (document.hidden) return;
    let d; try { d = await get("api/live?n=150&v=" + (NL.d ? NL.d.ver : "")); } catch (e) { return; }
    if (d.error) return;
    if (d.same) { NL.d.stat = {...d.stat, src: NL.d.stat.src}; if (on("t-scan")) news(); homeNews(); return; }
    const ids = new Set(d.items.map(x => x.id)); NL.fresh = NL.seen ? new Set([...ids].filter(i => !NL.seen.has(i))) : null; NL.seen = ids; NL.d = d;
    if (on("t-scan")) news();
    homeNews();
    const t = NL.fresh && d.items.find(x => NL.fresh.has(x.id) && x.lv === 3 && x.sg);
    if (t && !on("t-scan")) { const T = $("toast"); T.innerHTML = `<button><b>${esc(t.name)} ${sg(t.chg)}</b>${esc(t.t)}</button>`; T.className = "on"; T.firstChild.onclick = () => { T.className = ""; openStock(t.code); }; clearTimeout(NL.tt); NL.tt = setTimeout(() => T.className = "", 9000); }
  }

  // ── 내 계좌: 주문·체결 ──
  const LG = {src: null, days: 30, st: "all"};
  const m2 = (v, c) => v == null ? "-" : c === "USD" ? usd(v) : won(v);
  function acctNote(d) { if (d.viewer) return;
    const a = d.account || {};
    if (a.value_krw != null) { $("a-val").previousElementSibling.textContent = "토스증권 계좌에 있는 돈"; $("a-val").textContent = won(a.value_krw + (a.cash_krw || 0)); $("a-sub").innerHTML = $("hm-a").querySelector(".s2").innerHTML; $("a-sub").className = "s2"; }
    if (!LG.src) { LG.src = d.mode === "live" ? "toss" : "bot"; LG.mode = d.mode; if (on("t-acct")) logs(); } LG.mode = d.mode; }
  async function logs(quiet) {
    if (window.VIEWER || !LG.src) return;
    const B = $("a-log");
    if (!$("lg-l")) {
      B.innerHTML = `<div class="card"><div class="lg-h"><h2>주문·체결 내역</h2><div class="tg2" id="lg-s">${btns([["toss", "토스 계좌"], ["bot", "자동매매 기록"]], LG.src)}</div></div><div id="lg-c"></div><div id="lg-l">${wait}</div></div>`;
      pick($("lg-s"), v => { LG.src = v; logs(); });
    }
    const key = LG.src + LG.days; if (!quiet) $("lg-l").innerHTML = wait;
    if (LG.src === "toss") {
      if (!$("lg-d")) { $("lg-c").innerHTML = `<div class="ch" id="lg-d">${btns([[1, "오늘"], [7, "1주"], [30, "1달"], [90, "3달"], [365, "1년"]], LG.days)}</div><div class="ch" id="lg-f">${btns([["all", "전체"], ["fill", "체결"], ["open", "대기 중"], ["off", "취소·거부"]], LG.st)}</div>`;
        pick($("lg-d"), v => { LG.days = +v; logs(); }); pick($("lg-f"), v => { LG.st = v; logs(true); }); }
      let d; try { d = await get("api/orders?days=" + LG.days); } catch (e) { d = {error: e.message}; }
      if (key !== LG.src + LG.days) return;
      if (d.error) { $("lg-l").innerHTML = `<div class="empty">불러오지 못했어요: ${esc(d.error)}</div>`; return; }
      const off = x => ["CANCELED", "REJECTED", "REPLACED"].includes(x.status) && !x.filled, op = x => ["PENDING", "PARTIAL_FILLED", "PENDING_CANCEL", "PENDING_REPLACE"].includes(x.status);
      const L = d.items.filter(x => LG.st === "all" || (LG.st === "fill" ? x.filled > 0 : LG.st === "open" ? op(x) : off(x)));
      const sum = c => { const F = d.items.filter(x => x.filled && x.ccy === c); if (!F.length) return ""; const s = (t, k) => F.filter(x => !t || x.side === t).reduce((a, x) => a + (x[k] || 0), 0);
        return `<div class="sum4"><div><small>산 금액</small><b>${m2(s("BUY", "amount"), c)}</b></div><div><small>판 금액</small><b>${m2(s("SELL", "amount"), c)}</b></div><div><small>수수료·세금</small><b>${m2(s("", "fee") + s("", "tax"), c)}</b></div><div><small>체결</small><b>${F.length}건</b></div></div>`; };
      let day = "";
      $("lg-l").innerHTML = sum("KRW") + sum("USD") + (L.map(x => { const t = x.filled_at || x.at || "", h = t.slice(0, 10) !== day ? `<div class="dy">${day = t.slice(0, 10)}</div>` : "", c = x.ccy;
        return h + `<div class="lr ${off(x) ? "off" : ""}"><div class="sd ${x.side === "BUY" ? "up" : "dn"}">${x.side === "BUY" ? "매수" : "매도"}</div><div class="nm"><b data-stock="${esc(x.code)}" data-us="${c === "USD" ? 1 : 0}">${esc(x.name)}</b>${x.by === "bot" ? `<span class="by">자동매매</span>` : x.by === "app" ? `<span class="by g">직접 주문</span>` : ""}
            <small>${t.slice(11, 16)} · ${esc(x.status_ko)} · ${x.type === "MARKET" ? "시장가" : "지정가 " + m2(x.price, c)} · ${fmtN(x.filled, c === "USD" ? 4 : 0)}/${x.qty != null ? fmtN(x.qty, c === "USD" ? 4 : 0) : "-"}주</small></div>
          <div class="am">${x.filled ? m2(x.amount ?? x.avg * x.filled, c) : "-"}<small>${x.filled ? "한 주 " + m2(x.avg, c) : ""}</small></div></div>`; }).join("")
        || `<div class="empty">${LG.days === 1 ? "오늘" : d.from.slice(5).replace("-", "/") + "부터"} ${LG.st === "all" ? "주문한 내역이" : "해당하는 주문이"} 없어요.</div>`);
      return;
    }
    $("lg-c").innerHTML = "";
    let d; try { d = await get("api/ledger"); } catch (e) { d = {error: e.message}; }
    if (key !== LG.src + LG.days) return;
    if (d.error) { $("lg-l").innerHTML = `<div class="empty">불러오지 못했어요: ${esc(d.error)}</div>`; return; }
    let day = "";
    $("lg-l").innerHTML = (d.mode === "live" ? "" : `<div class="note">지금은 <b>가상 연습 중</b>이라 아래는 실제로 낸 주문이 아니에요.</div>`) + (d.items.map(x => { const h = x.day !== day ? `<div class="dy">${esc(day = x.day)}</div>` : "", c = x.us ? "USD" : "KRW";
      return h + `<div class="lr"><div class="sd ${x.side === "BUY" ? "up" : "dn"}">${x.side === "BUY" ? "매수" : "매도"}</div><div class="nm"><b data-stock="${esc(x.code)}" data-us="${x.us ? 1 : 0}">${esc(x.name)}</b>${x.paper ? `<span class="by g">가상</span>` : `<span class="by">실제</span>`}${x.st === "대기" ? `<span class="by g">대기</span>` : ""}
          <small>${[x.t, x.qty != null ? fmtN(x.qty, x.us ? 4 : 0) + "주" : "", x.px ? "한 주 " + m2(x.px, c) : "", esc(x.why)].filter(Boolean).join(" · ")}</small></div>
        <div class="am">${x.pnl != null ? `<span class="${cls(x.pnl)}">${x.pnl > 0 ? "+" : ""}${m2(x.pnl, c)}</span><small class="${cls(x.ret)}">${pct(x.ret)}</small>` : m2(x.amt, c)}</div></div>`; }).join("") || `<div class="empty">아직 매매한 기록이 없어요.</div>`);
  }

  // ── 증권사 순위 ──
  const RK = {k: "broker", h: 120, on: true, s: "ex"};
  async function rank() {
    const O = $("p-out");
    if (window.VIEWER && !D) { O.innerHTML = `<div class="card">${wait}</div>`; return void setTimeout(() => { if (pKind === "rank") rank(); }, 700); }
    O.innerHTML = `<div class="card"><div class="lg-h"><h2>누구 말을 들었으면 벌었을까</h2><div class="tg2" id="rk-k">${btns([["broker", "증권사"], ["analyst", "애널리스트"]], RK.k)}</div></div>
      <p class="rkh">‘사라’는 리포트가 나온 다음 거래일 시가에 사서 정해진 기간 뒤 팔았다고 치고, 같은 기간 시장보다 얼마나 더 벌었는지 계산했어요.</p>
      <div class="ch" id="rk-h">${btns([[20, "1달 뒤"], [60, "3달 뒤"], [120, "6달 뒤"], [250, "1년 뒤"]], RK.h)}</div><div class="ch" id="rk-o">${btns([["1", "요즘도 쓰는 곳"], ["0", "전체"]], RK.on ? "1" : "0")}</div><div id="rk-l">${wait}</div></div>`;
    pick($("rk-k"), v => { RK.k = v; load(); }); pick($("rk-h"), v => { RK.h = +v; load(); }); pick($("rk-o"), v => { RK.on = v === "1"; load(); });
    async function load() {
      let d; try { d = await get(`api/rank?k=${RK.k}&h=${RK.h}`); } catch (e) { d = {error: e.message}; }
      if (!$("rk-l")) return;
      if (d.error) { $("rk-l").innerHTML = `<div class="empty">${d.error === "보기 전용" ? "이 화면은 주인만 볼 수 있어요." : "불러오지 못했어요: " + esc(d.error)}</div>`; return; }
      const L = d.items.filter(x => !RK.on || x.on), mx = Math.max(5, ...L.map(x => Math.min(40, Math.abs(x.ex) + (x.err || 0)))), X = v => 50 + Math.max(-1, Math.min(1, v / mx)) * 48;
      const sure = L.filter(x => x.err != null && Math.abs(x.ex) > x.err).length;
      $("rk-l").innerHTML = `<div class="scroll"><table class="rkt"><thead><tr><th></th><th>${RK.k === "broker" ? "증권사" : "애널리스트"}</th><th>시장보다</th><th>오차 범위</th><th>시장 이긴 비율</th><th class="x">그냥 수익률</th><th class="x">리포트 수</th></tr></thead><tbody>${L.map((x, i) => `<tr><td>${i + 1}</td><td>${esc(x.who.replace(/ \(.*/, ""))}${/\(/.test(x.who) ? `<small>${esc(x.who.match(/\((.*)\)/)[1])}</small>` : ""}</td><td class="${cls(x.ex)}"><b>${sg(x.ex)}</b></td>
        <td>${x.err == null ? "-" : `<span class="eb" title="${sg(x.ex - x.err)} ~ ${sg(x.ex + x.err)}"><i style="left:${X(x.ex - x.err)}%;right:${100 - X(x.ex + x.err)}%"></i><u class="${Math.abs(x.ex) > x.err ? cls(x.ex) : ""}" style="left:${X(x.ex)}%"></u></span>`}</td><td>${Math.round(x.win)}%</td><td class="x">${sg(x.ret)}</td><td class="x">${fmtN(x.n)}</td></tr>`).join("")}</tbody></table></div>
        <div class="note" style="margin-top:14px"><b>${fmtN(L.length)}곳 중 ${sure}곳만</b> 우연이라고 보기 어려운 차이가 났어요(색칠된 점). 가운데 선이 시장과 같은 수익이고, 가로줄이 선을 걸치면 실력인지 운인지 아직 몰라요. 순서는 리포트 수가 적은 곳의 운을 덜어 낸 점수예요. 지난 성적이 다음 성적으로 거의 이어지지 않아서, 이 순위만 보고 따라 사면 안 돼요.<br>${d.from.slice(0, 4)}년 ${+d.from.slice(4, 6)}월 ~ ${d.to.slice(0, 4)}년 ${+d.to.slice(4, 6)}월 리포트 기준</div>`;
    }
    const sb = document.querySelector('#p-seg [data-k="rank"]'); if (sb) sb.scrollIntoView({block: "nearest", inline: "end"});
    load();
  }

  // ── 종목 화면: 왜 움직였나 · 종목 분석 ──
  function stock(a) {
    const P = document.querySelector('.sdp[data-p="info"]'); if (!P) return;
    const mc = $("sd-mc").closest(".card"), kv = [...P.children].find(e => /투자 지표/.test(e.textContent.slice(0, 40))), pf = P.querySelector(".perf"), L = document.createElement("div"), R = document.createElement("div");
    L.className = "sdc l"; R.className = "sdc r";
    const o = new Map([[mc, 1], [$("sd-why"), 2], [$("sd-co"), 3], [$("sd-rep"), 4], [kv, 5], [pf, 6], [$("sd-desc"), 7]]);
    [...P.children].forEach(e => { e.classList.add("o" + (o.get(e) || 8)); ([mc, $("sd-co"), $("sd-rep"), pf].includes(e) ? L : R).append(e); });
    P.append(L, R);
    if (a.us || a.etf || !/^\d[0-9A-Z]{5}$/.test(a.code || "")) return;
    const chg = (a.tech || {}).chg;
    if (chg != null && Math.abs(chg) >= .01) $("sd-why").innerHTML = `<div class="card wy"><h2>${chg > 0 ? "왜 올랐을까?" : "왜 내렸을까?"}</h2><div class="ln q">기사·공시·수급을 확인하는 중…</div></div>`;
    get("api/why?q=" + a.code).then(w => {
      if (SD.last !== a || !$("sd-why")) return;
      if (w.none || w.error || !w.line) { $("sd-why").innerHTML = ""; return; }
      const op = w.op;
      $("sd-why").innerHTML = `<div class="card wy"><h2>${Math.abs(w.chg) < 1 ? "오늘 무슨 일이 있었나" : w.chg > 0 ? "왜 올랐을까?" : "왜 내렸을까?"} <span class="${cls(w.chg)}">${sg(w.chg, 2)}</span></h2><div class="ln ${w.sure === "none" ? "q" : ""}">${esc(w.sure === "none" ? "뚜렷한 소식을 찾지 못했어요" : w.line)}</div>
        ${["flow", "market"].includes(w.sure) ? `<div class="note" style="margin-top:4px">기사나 공시에서는 이유를 못 찾아서, 숫자로 보이는 것만 적었어요.</div>` : ""}
        <ul>${w.items.map(i => `<li><span>${esc(i.k)}</span><div>${safe(i.url) ? `<a href="${safe(i.url)}" target="_blank" rel="noopener">${esc(i.t)}</a>` : esc(i.t)}<small>${esc(i.sub || "")}</small></div></li>`).join("")}${op ? `<li><span>목표가</span><div>증권사 ${op.n}곳 평균 ${won(op.avg)}${op.gap != null ? ` (지금보다 ${sg(op.gap)})` : ""}<small>최근 60일 · 올린 곳 ${op.up} · 내린 곳 ${op.down}</small></div></li>` : ""}</ul></div>`;
    }).catch(() => { if ($("sd-why")) $("sd-why").innerHTML = ""; });
    if (!location.pathname.startsWith("/app")) get("api/report?q=" + a.code).then(r => { if (SD.last === a && $("sd-rep")) $("sd-rep").innerHTML = r.none || r.error ? "" : rep(r, a); }).catch(() => {});
  }
  function rep(r, a) {
    const T = r.thesis, F = r.fair, now = (a.tech || {}).close || r.price, op = T && T.op || r.op, oc = op === "긍정" ? "g" : op === "조심" ? "r" : "", d = s => `${+s.slice(4, 6)}월 ${+s.slice(6, 8)}일`, ymd = s => String(s || "").replace(/-/g, "");
    const li = L => (L || []).map(x => `<li>${esc(typeof x === "string" ? x : x.t || x[0])}</li>`).join("");
    let bar = "";
    if (F && F.bad && F.good && F.base) { const lo = Math.min(F.bad, now) * .92, hi = Math.max(F.good, now) * 1.08, X = v => (v - lo) / (hi - lo) * 100, c = v => Math.max(6, Math.min(94, X(v)));
      bar = `<div class="fv"><h3 style="margin-top:0">계산한 적정 가격</h3><div class="bar"><i style="left:${X(F.bad)}%;right:${100 - X(F.good)}%"></i><span class="p" style="left:${c(now)}%">지금 ${fmtN(now)}</span>${[["나쁠 때", F.bad], ["보통", F.base], ["좋을 때", F.good]].filter((z, i, A) => i === 1 || Math.abs(X(z[1]) - X(F.base)) > 16).map(([l, v]) => `<span class="a" style="left:${c(v)}%">${l} ${fmtN(v)}</span>`).join("")}</div></div>`; }
    const H = (r.hist || []).filter((h, i, A) => i === 0 || h[1] !== A[i - 1][1]);
    return `<div class="card rp"><div class="rh"><span>종목 분석 · ${d(ymd(T ? T.date : r.date))} 작성</span><span class="op ${oc}">${esc(op)}</span></div><h2>${esc(T ? T.head : r.head)}</h2>
      ${T ? `<h3>이렇게 접근했어요</h3><p>${esc(T.think)}</p><h3>근거로 본 숫자</h3><div class="fig">${(T.nums || []).map(([k, v]) => `<span>${esc(k)} <b>${esc(v)}</b></span>`).join("")}</div>${T.why ? `<p>${esc(T.why)}</p>` : ""}<h3>그래서 결론은</h3><p>${esc(T.end)}</p>${T.flip ? `<h3>생각이 바뀔 조건</h3><p>${esc(T.flip)}</p>` : ""}` : `<p class="note">숫자를 규칙대로 정리한 글이에요.</p>`}
      ${bar}<div class="two"><div class="gd"><h3>좋은 점</h3><ul style="margin:0">${li(r.good) || "<li>뚜렷한 것이 없어요</li>"}</ul></div><div class="bd"><h3>걱정되는 점</h3><ul style="margin:0">${li(r.bad) || "<li>뚜렷한 것이 없어요</li>"}</ul></div></div>
      ${(r.sections || []).length ? `<details><summary>숫자로 자세히 보기</summary>${r.sections.map(s => `<h3>${esc(s.h)}</h3>${(s.p || []).map(p => `<p>${esc(p)}</p>`).join("")}${(s.add || []).length ? [].concat(s.add).map(p => `<p>${esc(typeof p === "string" ? p : "")}</p>`).join("") : ""}${(s.list || []).length ? `<ul style="margin:0">${s.list.map(x => `<li>${esc(Array.isArray(x) ? x.join(" ") : typeof x === "string" ? x : x.t || "")}</li>`).join("")}</ul>` : ""}`).join("")}</details>` : ""}
      ${H.length > 1 ? `<details><summary>지난 의견과 달라진 점</summary>${H.map(h => `<p>${d(ymd(h[0]))} · ${esc(h[1])}${h[2] ? ` · 적정 ${fmtN(h[2])}원` : ""} · 그때 가격 ${fmtN(h[3])}원</p>`).join("")}</details>` : ""}
      ${r.how ? `<details><summary>적정 가격은 어떻게 계산했나</summary><p>${esc(Array.isArray(r.how) ? r.how.join(" ") : r.how)}</p></details>` : ""}
      <div class="note" style="margin-top:14px">아래 숫자는 2주마다 새로 받아요. 의견은 위에 적힌 날짜에 쓴 생각이에요. 틀릴 수 있으니 참고만 하세요.</div></div>`;
  }

  // ── 발굴 표 한 줄 요약 ──
  let WY = {};
  const line = x => { const w = WY[x.c], t = w ? w[1] : (x.why || "").replace(/^[①-⑳]\s*/, ""), k = !w ? "" : w[0] === "why" ? "why1" : w[0]; return `<td class="why ln ${k}" title="${esc(w && w[0] === "why" ? "오늘 움직인 이유: " + t : w && w[0] === "filing" ? "오늘 공시: " + t : w && w[0] === "rep" ? "클로드 애널리스트: " + t : t)}">${esc(t)}</td>`; };
  async function whys() { if (document.hidden) return; try { const d = await get("api/whys"); if (d.why) { const s = JSON.stringify(d.why); if (s !== WY._s) { WY = d.why; Object.defineProperty(WY, "_s", {value: s, enumerable: false}); if (window.BD && BD.redraw) BD.redraw(); } } } catch (e) {} }

  Object.assign(window.UI, {rank, stock, line});
  document.querySelector('nav button[data-t="scan"]').addEventListener("click", () => { news(); live(); });
  document.querySelector('nav button[data-t="home"]').addEventListener("click", () => live());
  document.querySelector('nav button[data-t="scan"]').addEventListener("click", () => movers());
  document.querySelector('nav button[data-t="acct"]').addEventListener("click", () => logs());
  if (D) { homeTop(D); acctNote(D); }
  if (window.VIEWER === false && on("t-acct")) logs();
  if (pKind === "rank" && on("t-pick")) rank();
  tick(); movers(); live(); whys();
  setInterval(tick, 20000); setInterval(movers, 120000); setInterval(live, 12000); setInterval(whys, 120000);
  setInterval(() => { if (on("t-acct") && LG.src === "toss") logs(true); }, 20000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) { tick(); live(); } });
})();
