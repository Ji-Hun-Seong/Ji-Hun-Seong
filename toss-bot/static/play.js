// 홈: 지금 볼 만한 종목 · 놀이터(차트 맞히기 · 그때 샀더라면)
(function () {
  const get = async (u, ms = 20000) => { const c = new AbortController(), t = setTimeout(() => c.abort(), ms); try { return await (await fetch(u, {cache: "no-store", signal: c.signal})).json(); } finally { clearTimeout(t); } };
  const sg = v => v == null ? "" : (v > 0 ? "+" : "") + Number(v).toFixed(1) + "%", ymd = s => `${s.slice(0, 4)}년 ${+s.slice(4, 6)}월 ${+s.slice(6)}일`;
  const hm = $("hm"), onHome = () => $("t-home").classList.contains("act") && !document.hidden;
  const again = m => `<div class="empty">${m}<br><button class="more" data-again>다시 불러오기</button></div>`;

  // ── 지금 볼 만한 종목 ──
  const K = [["search", "많이 찾는"], ["value", "거래대금 큰"], ["up", "많이 오른"], ["down", "많이 내린"], ["us", "해외"], ["claude", "분석 의견 긍정"]];
  let k = "search"; try { k = localStorage.getItem("hot-k") || k; } catch (e) {}
  const H = {}, box = document.createElement("div"); box.className = "card w"; box.id = "hm-s";
  $("hm-m").before(box);
  box.innerHTML = `<h2>지금 볼 만한 종목 <span class="tiny mut" id="ht-at"></span></h2><div class="ch" id="ht-k"></div><div id="ht-l"><div class="empty">불러오는 중…</div></div>`;
  function tabs() {
    const L = K.filter(x => x[0] !== "claude" || !window.VIEWER); if (!L.some(x => x[0] === k)) k = "search";
    $("ht-k").innerHTML = L.map(([v, t]) => `<button data-k="${v}" class="${v === k ? "act" : ""}">${t}</button>`).join("");
  }
  function draw() {
    const d = H[k]; if (!d) return;
    $("ht-at").textContent = d.at ? d.at + " 기준" : "";
    $("ht-l").innerHTML = `<div class="hts">${d.items.map((x, i) => `<button class="ht" data-code="${esc(x.code)}" data-usx="${x.us ? 1 : 0}"><em>${i + 1}</em><span><b>${esc(x.name)}</b><small>${esc(x.line || (x.val ? "거래대금 " + x.val : ""))}</small></span>${x.px == null ? "" : `<span class="p"><b>${x.us ? "$" + fmtN(x.px, 2) : fmtN(x.px) + "원"}</b><small class="${cls(x.chg)}">${sg(x.chg)}</small></span>`}</button>`).join("")}</div>`;
  }
  async function hot() {
    if (!onHome()) return;
    const me = k; let d; try { d = await get("api/hot?k=" + me); } catch (e) { d = {error: 1}; }
    if (d.items) H[me] = d;
    if (me !== k) return;
    if (H[k]) draw(); else $("ht-l").innerHTML = again("지금 순위를 못 받았어요");
  }
  box.addEventListener("click", e => {
    const t = e.target.closest("[data-k]"), s = e.target.closest("[data-code]");
    if (t) { k = t.dataset.k; try { localStorage.setItem("hot-k", k); } catch (x) {} tabs(); if (H[k]) draw(); else $("ht-l").innerHTML = `<div class="empty">불러오는 중…</div>`; hot(); }
    else if (s) openStock(s.dataset.code, {us: s.dataset.usx === "1"});
    else if (e.target.closest("[data-again]")) { $("ht-l").innerHTML = `<div class="empty">불러오는 중…</div>`; hot(); }
  });

  // ── 놀이터 ──
  const pg = document.createElement("div"); pg.className = "card w"; pg.id = "hm-p"; hm.append(pg);
  let g = "quiz", Q = null, S = {n: 0, w: 0, s: 0, b: 0};
  try { S = {...S, ...JSON.parse(localStorage.getItem("quiz-s") || "{}")}; } catch (e) {}
  const svg = (a, b, col) => { const all = a.concat(b || []), lo = Math.min(...all), hi = Math.max(...all), N = a.length + 20 - 1, X = i => (i / N * 600).toFixed(1), Y = v => (172 - (v - lo) / ((hi - lo) || 1) * 160).toFixed(1);
    return `<svg class="qz" viewBox="0 0 600 180" preserveAspectRatio="none" role="img" aria-label="가격 그래프"><line x1="${X(a.length - 1)}" x2="${X(a.length - 1)}" y1="0" y2="180" stroke="var(--line)" stroke-width="1.5" vector-effect="non-scaling-stroke"/><polyline points="${a.map((v, i) => X(i) + "," + Y(v)).join(" ")}" fill="none" stroke="var(--txt)" stroke-width="2" vector-effect="non-scaling-stroke"/>${b ? `<polyline points="${[a[a.length - 1], ...b].map((v, i) => X(a.length - 1 + i) + "," + Y(v)).join(" ")}" fill="none" stroke="${col}" stroke-width="2.6" vector-effect="non-scaling-stroke"/>` : ""}</svg>`; };
  const score = () => S.n ? `${S.n}문제 중 ${S.w}개 맞힘 (${Math.round(S.w / S.n * 100)}%) · 연속 ${S.s}개 · 최고 ${S.b}개` : "이름을 가린 실제 과거 차트예요";
  function frame() {
    pg.innerHTML = `<div class="lg-h"><h2>놀이터</h2><div class="tg2"><button data-g="quiz" class="${g === "quiz" ? "act" : ""}">차트 맞히기</button><button data-g="then" class="${g === "then" ? "act" : ""}">그때 샀더라면</button></div></div><div id="pg-b"></div>`;
    if (g === "quiz") Q ? ask() : $("pg-b").innerHTML = `<div class="note">과거 넉 달 치 차트를 보고, 그 뒤 한 달 동안 올랐을지 내렸을지 맞혀 보세요.</div><button class="go" data-a="new">시작하기</button>`;
    else thenForm();
  }
  async function next() {
    $("pg-b").innerHTML = `<div class="empty">문제를 만드는 중…</div>`;
    try { Q = await get("api/play?k=quiz"); if (Q.error) throw 0; } catch (e) { Q = null; if ($("pg-b")) $("pg-b").innerHTML = again("문제를 못 만들었어요"); return; }
    if (g === "quiz") ask();
  }
  function ask() {
    if (Q.my) return done();
    $("pg-b").innerHTML = `<div class="note">${score()}</div>${svg(Q.c)}<div class="note">세로줄 다음 한 달(20거래일) 뒤, 가격은?</div><div class="q2"><button class="up" data-a="1">올랐다</button><button class="dn" data-a="-1">내렸다</button></div>`;
  }
  function done() {
    const r = Q.n[Q.n.length - 1] - 100, ok = (r > 0) === (Q.my > 0);
    $("pg-b").innerHTML = `<div class="qr">${ok ? "맞혔어요" : "틀렸어요"} <span class="${cls(r)}">${sg(r)}</span></div>${svg(Q.c, Q.n, r > 0 ? "var(--up)" : "var(--dn)")}
      <div class="note"><b data-stock="${esc(Q.code)}" class="lkb">${esc(Q.name)}</b> · ${ymd(Q.from)} ~ ${ymd(Q.end)}<br>${score()}${S.n >= 10 ? ". 동전을 던져도 절반쯤은 맞아요. 차트만 보고 방향을 맞히기는 그만큼 어려워요." : ""}</div><button class="go" data-a="new">다음 문제</button>`;
  }
  const Y0 = new Date().getFullYear(), T = {q: "삼성전자", y: Y0 - 5, m: 1, w: 100};
  function thenForm() {
    $("pg-b").innerHTML = `<div class="tf"><div class="tf-s"><label>종목<input id="tf-q" value="${esc(T.q)}" autocomplete="off"></label><div class="sug" id="tf-sug"></div></div><label>산 해<select id="tf-y">${Array.from({length: 12}, (_, i) => Y0 - i).map(y => `<option ${y === T.y ? "selected" : ""}>${y}</option>`).join("")}</select></label><label>달<select id="tf-m">${Array.from({length: 12}, (_, i) => i + 1).map(m => `<option ${m === T.m ? "selected" : ""}>${m}</option>`).join("")}</select></label><label>금액(만원)<input id="tf-w" type="number" min="1" inputmode="numeric" value="${T.w}"></label><button class="go" data-a="calc">계산하기</button></div><div id="tf-o"></div>`;
  }
  // 종목 칸에 치면 아래에 후보 목록
  let tm, P = null;                                   // P = 목록에서 고른 종목
  const find = async v => { const L = await get("api/search?q=" + encodeURIComponent(v)); return (Array.isArray(L) ? L : []).filter(x => !x.us && /^\d[0-9A-Z]{5}$/i.test(x.code)); };
  const shut = () => { clearTimeout(tm); const s = $("tf-sug"); if (s) s.style.display = "none"; };
  function list(L) {
    const s = $("tf-sug"); if (!s) return;
    s.innerHTML = L.length ? L.map(x => `<div data-c="${esc(x.code)}" data-n="${esc(x.name)}"><span>${esc(x.name)}</span><span class="mut">${esc(x.code)}</span></div>`).join("") : `<div class="mut">국내 종목만 돼요</div>`;
    s.style.display = "block";
  }
  pg.addEventListener("input", e => {
    if (e.target.id !== "tf-q") return;
    const v = e.target.value.trim(); P = null; shut(); if (!v) return;
    tm = setTimeout(async () => { try { const L = await find(v), i = $("tf-q"); if (i && i.value.trim() === v) list(L); } catch (x) {} }, 200);
  });
  document.addEventListener("click", e => { if (!e.target.closest(".tf-s, [data-a='calc']")) shut(); });
  async function calc() {
    shut();
    T.q = $("tf-q").value.trim(); T.y = +$("tf-y").value; T.m = +$("tf-m").value; T.w = Math.max(1, +$("tf-w").value || 100);
    const O = $("tf-o"), bad = m => { if (O.isConnected) O.innerHTML = `<div class="empty">${m}</div>`; }; bad("계산하는 중…");
    try {
      let c = P && P.name === T.q ? P.code : /^\d[0-9A-Z]{5}$/i.test(T.q) ? T.q.toUpperCase() : null;
      if (!c) {
        const L = await find(T.q), n = s => s.toLowerCase().replace(/ /g, ""), x = L.find(x => n(x.name) === n(T.q)) || (L.length === 1 ? L[0] : null);
        if (!x) { if (!L.length) return bad("국내 종목 이름을 확인해 주세요"); list(L); return bad("목록에서 종목을 골라 주세요"); }
        c = x.code;
      }
      const d = await get(`api/play?k=then&q=${c}&d=${T.y}${String(T.m).padStart(2, "0")}`); if (d.error) return bad(esc(d.error.replace(/^\w+: /, "")));
      const man = T.w * 1e4, r = (d.x - 1) * 100, kr = d.k ? (d.k - 1) * 100 : null, lo = Math.min(...d.c), hi = Math.max(...d.c);
      if (!O.isConnected) return;
      O.innerHTML = `<div class="qr"><b data-stock="${esc(c)}" class="lkb">${esc(d.name)}</b> ${won(Math.round(man * d.x))} <span class="${cls(r)}">${sg(r)}</span></div>
        <svg class="qz" viewBox="0 0 600 180" preserveAspectRatio="none" role="img" aria-label="산 뒤 가격 그래프"><polyline points="${d.c.map((v, i) => (i / (d.c.length - 1) * 600).toFixed(1) + "," + (172 - (v - lo) / ((hi - lo) || 1) * 160).toFixed(1)).join(" ")}" fill="none" stroke="${r >= 0 ? "var(--up)" : "var(--dn)"}" stroke-width="2.2" vector-effect="non-scaling-stroke"/></svg>
        <div class="note">${ymd(d.d0)}에 한 주 ${fmtN(d.p0)}원이던 주식이 지금 ${fmtN(d.p1)}원이에요.${kr == null ? "" : ` 같은 돈을 코스피200 ETF에 넣었다면 <b>${won(Math.round(man * d.k))}</b> (${sg(kr)}).`}<br>들고 있는 동안 고점에서 가장 크게 빠진 폭은 <b>${sg(d.dd * 100)}</b> (${ymd(d.dd_at)})였어요. 배당과 세금은 뺀 계산이에요.</div>`;
    } catch (e) { bad("지금은 계산하지 못했어요. 잠시 뒤 다시 눌러 주세요."); }
  }
  pg.addEventListener("click", e => {
    const pick = e.target.closest("#tf-sug [data-c]");
    if (pick) { P = {code: pick.dataset.c, name: pick.dataset.n}; $("tf-q").value = P.name; return calc(); }
    const t = e.target.closest("[data-g]"), a = e.target.closest("[data-a]");
    if (t) { g = t.dataset.g; frame(); } else if (e.target.closest("[data-again]")) next();
    else if (a && a.dataset.a === "new") next(); else if (a && a.dataset.a === "calc") calc();
    else if (a && Q && !Q.my) { Q.my = +a.dataset.a; const ok = (Q.n[Q.n.length - 1] > 100) === (Q.my > 0); S.n++; S.w += ok; S.s = ok ? S.s + 1 : 0; S.b = Math.max(S.b, S.s); try { localStorage.setItem("quiz-s", JSON.stringify(S)); } catch (x) {} done(); }
  });
  pg.addEventListener("keydown", e => { if (e.key === "Enter" && e.target.matches("input")) calc(); });
  frame(); tabs(); hot();
  let V = window.VIEWER; setInterval(() => { if (V !== window.VIEWER) { V = window.VIEWER; tabs(); } }, 1500);
  setInterval(hot, 60000);
  document.querySelector('nav button[data-t="home"]').addEventListener("click", hot);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) hot(); });
})();
