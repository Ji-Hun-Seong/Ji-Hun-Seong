// 배움 › DART 지도 — 고른 회사의 실제 숫자 (api/fin). 건강검진 · 두 회사 비교 · 글마다 '이 회사 숫자로 보기'
(function () {
  document.head.insertAdjacentHTML("beforeend", `<style>
.dl-pk{display:flex;flex-wrap:wrap;gap:7px;margin-top:10px}.dl-pk button{border:0;border-radius:99px;padding:9px 13px;font-size:13.5px;font-weight:600;background:var(--bg);color:var(--txt);cursor:pointer}
.dl-sg{display:grid;margin-top:8px;scroll-margin-top:90px}.dl-sg:empty{display:none}.dl-sg button{display:flex;justify-content:space-between;gap:10px;border:0;border-top:1px solid var(--line);background:none;color:var(--txt);text-align:left;padding:13px 4px;font-size:15px;font-weight:600;cursor:pointer}.dl-sg button:first-child{border:0}.dl-sg small{color:var(--sub);font-weight:500}
.dg-f{scroll-margin-top:90px}.dl-h{display:flex;justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap}.dl-h h2{margin:0}
.dl-sum{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:14px 0 4px}.dl-sum div{background:var(--bg);border-radius:13px;padding:12px 4px;text-align:center;font-size:12.5px;color:var(--sub)}.dl-sum b{display:block;font-size:22px;color:var(--c)}
.dl-ck{border-top:1px solid var(--line);padding:13px 0}.dl-ck:first-of-type{border-top:0}.dl-ck .q{display:flex;justify-content:space-between;align-items:center;gap:10px;font-weight:700;font-size:15px}.dl-ck .q em{flex:none;font-style:normal;font-size:12px;border-radius:7px;padding:3px 9px;color:var(--c);background:color-mix(in srgb,var(--c) 15%,transparent)}.dl-ck p{margin:5px 0 0;font-size:14px;line-height:1.65;color:var(--sub2)}.dl-ck button,.dl-more{border:0;background:none;color:var(--ac);font-weight:700;font-size:13.5px;padding:6px 0 0;cursor:pointer}
.dl-g{--c:#12a06a}.dl-y{--c:#d99500}.dl-r{--c:#e5484d}
.dl-lg{display:flex;gap:14px;flex-wrap:wrap;margin:10px 0 2px;font-size:12.5px;color:var(--sub)}.dl-lg i{display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:5px}
.dl-ch{display:block;width:100%;height:auto;touch-action:pan-y}.dl-ch text{fill:var(--sub);font-size:11px}.dl-ch .z{stroke:var(--line);stroke-width:1.5}.dl-ch .hit{fill:transparent;cursor:pointer}.dl-ch .hit.on{fill:var(--txt);fill-opacity:.07}
.dl-rd{background:var(--bg);border-radius:11px;padding:10px 12px;font-size:13.5px;line-height:1.6;font-variant-numeric:tabular-nums;margin-top:6px}.dl-rd b{margin-right:8px}.dl-rd span{display:inline-block;margin-right:12px}
.dl-tb{width:100%;border-collapse:collapse;font-size:13.5px;font-variant-numeric:tabular-nums}.dl-tb th,.dl-tb td{padding:10px 4px;border-bottom:1px solid var(--line);text-align:right}.dl-tb th:first-child,.dl-tb td:first-child{text-align:left;color:var(--sub)}.dl-tb th{font-size:13px}
.dl-mine{margin-top:20px;border-top:1px solid var(--line);padding-top:18px}.dl-mine h2{font-size:15.5px!important;margin:0 0 8px!important}
</style>`);
  const PICK = ["삼성전자", "SK하이닉스", "풍산", "현대건설", "한국전력"];
  let D = null, want = "", seq = 0, other = null, seen = [];
  try { seen = JSON.parse(localStorage.getItem("dg-seen") || "[]").filter(x => typeof x === "string"); } catch (e) {}
  const n = v => v != null && isFinite(v);
  const won = v => { if (!n(v)) return "-"; if (D && D.cur && D.cur !== "KRW") return v.toLocaleString("ko-KR", {maximumFractionDigits: 1}) + "억 " + (D.cur === "USD" ? "달러" : D.cur); const s = v < 0 ? "−" : ""; const a = Math.round(Math.abs(v)); return s + (a >= 1e4 ? Math.floor(a / 1e4).toLocaleString("ko-KR") + "조" + (a % 1e4 ? " " + (a % 1e4).toLocaleString("ko-KR") + "억" : "") : a.toLocaleString("ko-KR") + "억"); };
  const pct = v => n(v) ? v.toFixed(1) + "%" : "-";

  async function fetchCo(q) { try { const d = await (await fetch("api/fin?q=" + encodeURIComponent(q))).json(); return d.error || !d.statements ? {error: d.error || "재무제표를 찾지 못했어요"} : d; } catch (e) { return {error: "연결이 끊겼어요. 다시 눌러 주세요"}; } }
  async function load(q) {
    const my = ++seq; want = ""; const d = await fetchCo(q); if (my !== seq) return null;
    if (!d.error) { D = d; other = null; const nm = d.name || q; seen = [nm, ...seen.filter(x => x !== nm)].slice(0, 5); try { localStorage.setItem("dg-seen", JSON.stringify(seen)); } catch (e) {} }
    return d;
  }
  // 연간 숫자만, 오래된 해 → 최근 해 (최대 8년)
  function years(d) {
    const I = d.labels.map((l, i) => [l, i]).filter(x => /^\d{4}$/.test(x[0])).slice(0, 8).reverse();
    const g = k => I.map(x => { const v = (d.key[k] || [])[x[1]]; return n(v) ? v : null; });
    return {y: I.map(x => x[0]), g};
  }
  const div = (a, b, k = 100) => a.map((v, i) => n(v) && n(b[i]) && b[i] > 0 ? v / b[i] * k : null);
  const end = a => a[a.length - 1];
  const isFin = d => { const {g} = years(d); return !n(end(g("매출액"))) || end(g("부채비율")) > 600; };

  // ── 막대 그림: 해를 누르면 아래에 숫자 ──
  let CID = 0; const CH = {};
  function bars(y, S, fmt = won) {
    const all = S.flatMap(s => s.v).filter(n); if (!all.length) return "";
    const id = "dl" + ++CID, W = 340, H = 150, hi = Math.max(0, ...all), lo = Math.min(0, ...all), k = (H - 8) / ((hi - lo) || 1), Y = v => 4 + (hi - v) * k, cw = W / y.length, bw = Math.min(16, (cw - 8) / S.length);
    CH[id] = {y, S, fmt};
    const body = y.map((yy, i) => S.map((s, j) => { const v = s.v[i]; if (!n(v)) return ""; const x = i * cw + (cw - bw * S.length) / 2 + j * bw; return `<rect x="${x.toFixed(1)}" y="${Math.min(Y(v), Y(0)).toFixed(1)}" width="${(bw - 1.5).toFixed(1)}" height="${Math.max(1.5, Math.abs(Y(v) - Y(0))).toFixed(1)}" rx="2.5" fill="${s.c}"/>`; }).join("") + `<text x="${(i + .5) * cw}" y="${H + 14}" text-anchor="middle">'${yy.slice(2)}</text><rect class="hit${i === y.length - 1 ? " on" : ""}" data-ci="${id}:${i}" x="${i * cw}" y="0" width="${cw}" height="${H + 20}" rx="6"/>`).join("");
    return `<div><div class="dl-lg">${S.map(s => `<span><i style="background:${s.c}"></i>${s.n}</span>`).join("")}</div><svg class="dl-ch" viewBox="0 0 ${W} ${H + 20}" role="img" aria-label="${S.map(s => s.n).join(", ")} 연도별 그림"><line class="z" x1="0" x2="${W}" y1="${Y(0)}" y2="${Y(0)}"/>${body}</svg><div class="dl-rd" id="${id}">${read(id, y.length - 1)}</div></div>`;
  }
  const read = (id, i) => { const c = CH[id]; return `<b>${c.y[i]}년</b>${c.S.map(s => `<span>${s.n} ${c.fmt(s.v[i])}</span>`).join("")}`; };
  document.addEventListener("click", e => {
    const h = e.target.closest("[data-ci]"); if (!h) return; const [id, i] = h.dataset.ci.split(":");
    h.closest("svg").querySelectorAll(".hit").forEach(r => r.classList.toggle("on", r === h)); document.getElementById(id).innerHTML = read(id, +i);
  });

  const B = "#2a78d6", O = "#eb6834", Gn = "#1baf7a";
  function fall(rows) {
    const mx = Math.max(...rows.map(r => Math.abs(r[1])), 1); let at = 0;
    const P = rows.map(([t, v, tot]) => { let a, b; if (tot) { a = Math.min(0, v); b = Math.max(0, v); at = v; } else { a = Math.min(at, at + v); b = Math.max(at, at + v); at += v; } return {t, v, tot, a, b}; });
    const lo = Math.min(0, ...P.map(p => p.a)), hi = Math.max(mx, ...P.map(p => p.b)), k = 100 / (hi - lo);
    return `<div class="dg-fl">${P.map(p => `<div class="${p.tot ? "t" : "m"}" style="grid-template-columns:minmax(84px,28%) 1fr 84px"><span>${p.t}</span><u><i style="left:${(p.a - lo) * k}%;width:${Math.max(.8, (p.b - p.a) * k)}%"></i></u><b style="font-size:12.5px">${won(p.v)}</b></div>`).join("")}</div>`;
  }

  // ── 그림 조각 (글 화면과 검진에서 함께 씀) ──
  const V = {
    profit(d) { const {y, g} = years(d), m = div(g("영업이익"), g("매출액")); return bars(y, [{n: "매출", v: g("매출액"), c: B}, {n: "영업이익", v: g("영업이익"), c: O}]) + bars(y, [{n: "영업이익률", v: m, c: Gn}], pct); },
    stair(d) {
      const {y, g} = years(d), s = end(g("매출액")), c = end(g("매출원가")), a = end(g("판관비")), op = end(g("영업이익")), net = end(g("당기순이익"));
      if (![s, op, net].every(n)) return "";
      const R = [["매출", s, 1]];
      if (n(c) && n(a)) { R.push(["매출원가", -c], ["매출총이익", s - c, 1], ["판매관리비", -a]); const rest = op - (s - c - a); if (Math.abs(rest) > Math.max(1, Math.abs(s) * .002)) R.push(["그 밖의 영업손익", rest]); }
      else R.push(["영업에 든 돈", op - s]);
      R.push(["영업이익", op, 1], ["영업 밖·세금 등", net - op], ["순이익", net, 1]);
      return `<p class="s2" style="margin:0 0 10px">${end(y)}년, 매출에서 순이익까지 내려가는 계단</p>` + fall(R);
    },
    cash(d) { const {y, g} = years(d); return bars(y, [{n: "순이익", v: g("당기순이익"), c: B}, {n: "영업활동 현금", v: g("영업CF"), c: O}]); },
    flows(d) { const {y, g} = years(d); return bars(y, [{n: "영업", v: g("영업CF"), c: B}, {n: "투자", v: g("투자CF"), c: O}, {n: "재무", v: g("재무CF"), c: Gn}]); },
    fcf(d) { const {y, g} = years(d); return bars(y, [{n: "영업활동 현금", v: g("영업CF"), c: B}, {n: "설비·특허 투자", v: g("CAPEX"), c: O}, {n: "남은 돈(FCF)", v: g("FCF"), c: Gn}]); },
    debt(d) { const {y, g} = years(d); return bars(y, [{n: "빌린 돈", v: g("차입금"), c: O}, {n: "현금·단기예금", v: g("현금성자산").map((v, i) => n(v) ? v + (g("단기금융상품")[i] || 0) : null), c: B}]) + bars(y, [{n: "부채비율", v: g("부채비율"), c: Gn}], pct); },
    ar(d) { const {y, g} = years(d); return bars(y, [{n: "받을 돈 받는 데 걸리는 날", v: div(g("매출채권"), g("매출액"), 365), c: B}], v => n(v) ? Math.round(v) + "일" : "-"); },
    inv(d) { const {y, g} = years(d); const c = g("매출원가"), base = c.some(n) ? c : g("매출액"); return bars(y, [{n: `재고가 팔리는 데 걸리는 날 (${c.some(n) ? "매출원가" : "매출"} 기준)`, v: div(g("재고자산"), base, 365), c: O}], v => n(v) ? Math.round(v) + "일" : "-"); },
    roe(d) {
      const {y, g} = years(d), m = div(g("당기순이익"), g("매출액")), t = div(g("매출액"), g("자산총계"), 1), l = div(g("자산총계"), g("자본총계"), 1);
      const row = i => `<tr><td>${y[i]}</td><td>${pct(m[i])}</td><td>${n(t[i]) ? t[i].toFixed(2) + "번" : "-"}</td><td>${n(l[i]) ? l[i].toFixed(2) + "배" : "-"}</td><td><b>${pct(n(m[i]) && n(t[i]) && n(l[i]) ? m[i] * t[i] * l[i] : null)}</b></td></tr>`;
      return `<table class="dl-tb"><tr><th>해</th><th>남기는 힘</th><th>돌리는 힘</th><th>빚 지렛대</th><th>ROE</th></tr>${y.map((_, i) => row(i)).reverse().join("")}</table><p class="tiny mut" style="margin:8px 0 0">그해 말 자산·자본으로 계산해서 다른 곳의 평균 자본 ROE와 조금 다를 수 있어요.</p>`;
    },
    own(d) {
      const {y, g} = years(d), A = end(g("자산총계")), Lb = end(g("부채총계")), E = end(g("자본총계")); if (![A, Lb, E].every(n) || A <= 0) return "";
      const rows = (total, L) => { let rest = total; const R = L.filter(x => n(x[1]) && x[1] > 0).map(x => { rest -= x[1]; return x; }); if (rest > total * .005) R.push(["나머지", rest]); return R.map(([t, v]) => `<div><b>${t}</b><span>${won(v)} · ${(v / total * 100).toFixed(0)}%</span></div>`).join(""); };
      const de = end(g("차입금"));
      return `<p class="s2" style="margin:0 0 8px">${end(y)}년 말 가진 것 ${won(A)}</p><div class="dg-tb">${rows(A, [["현금", end(g("현금성자산"))], ["받을 돈", end(g("매출채권"))], ["재고", end(g("재고자산"))], ["공장·기계·땅", end(g("유형자산"))], ["무형자산", end(g("무형자산"))]])}</div><p class="s2" style="margin:14px 0 8px">그 돈이 온 곳</p><div class="dg-tb"><div><b>부채</b><span>${won(Lb)} · ${(Lb / A * 100).toFixed(0)}%${n(de) ? ` (이 가운데 빌린 돈 ${won(de)})` : ""}</span></div><div><b>자본</b><span>${won(E)} · ${(E / A * 100).toFixed(0)}%</span></div></div>`;
    }
  };

  // ── 검진: 기계적인 규칙. '틀렸다'가 아니라 '어디를 열어 볼지' ──
  function checks(d) {
    const {y, g} = years(d), out = [], fin = isFin(d), sum = a => { const t = a.slice(-3); return t.length === 3 && t.every(n) ? t.reduce((s, v) => s + v, 0) : null; };
    const add = (c, q, t, go) => out.push({c, q, t, go});
    const op = g("영업이익"), L3 = op.slice(-3).filter(n);
    if (L3.length) { const bad = L3.filter(v => v < 0).length; add(end(op) < 0 ? "r" : bad ? "y" : "g", "본업에서 벌고 있나", bad ? `최근 ${L3.length}년 중 ${bad}년이 영업손실이에요. ${end(y)}년 영업이익 ${won(end(op))}원.` : `최근 ${L3.length}년 모두 영업이익이 났어요. ${end(y)}년 ${won(end(op))}원.`, "op"); }
    if (!fin) {
      const ni = sum(g("당기순이익")), cf = sum(g("영업CF"));
      if (n(ni) && n(cf)) add(cf <= 0 ? "r" : ni <= 0 || cf >= ni ? (ni <= 0 ? "y" : "g") : cf >= ni * .7 ? "y" : "r", "번 만큼 현금이 들어왔나", `3년 합계 순이익 ${won(ni)}원, 영업활동 현금 ${won(cf)}원이에요.`, "gap");
      const days = (k, base, name, go) => { const a = div(g(k), base, 365), now = end(a), was = a[a.length - 3]; if (n(now) && n(was) && was > 0) add(now > was * 1.5 && now - was > 15 ? "r" : now > was * 1.2 && now - was > 7 ? "y" : "g", name, `${y[y.length - 3]}년 ${Math.round(was)}일 → ${end(y)}년 ${Math.round(now)}일이에요.`, go); };
      days("매출채권", g("매출액"), "외상값이 늦어지고 있나", "ar");
      days("재고자산", g("매출원가").some(n) ? g("매출원가") : g("매출액"), "재고가 쌓이고 있나", "inv");
      const dr = end(g("부채비율")), eq = end(g("자본총계"));
      if (n(eq) && eq <= 0) add("r", "남의 돈이 얼마나 되나", "자본이 모두 사라진 상태(완전자본잠식)예요.", "equity");
      else if (n(dr)) add(dr < 100 ? "g" : dr < 200 ? "y" : "r", "남의 돈이 얼마나 되나", `부채비율 ${Math.round(dr)}%. 업종마다 보통 수준이 다르고, 이자 없는 부채도 들어 있어요.`, "liab");
      const nc = end(g("순현금"));
      if (n(nc) && n(end(g("차입금")))) add(nc >= 0 ? "g" : end(op) > 0 ? "y" : "r", "빌린 돈을 감당할 수 있나", nc >= 0 ? `현금과 단기예금이 빌린 돈보다 ${won(nc)}원 많아요.` : `빌린 돈이 현금과 단기예금보다 ${won(-nc)}원 많아요.${end(op) > 0 && n(end(g("차입금"))) ? ` 빌린 돈은 한 해 영업이익의 ${(end(g("차입금")) / end(op)).toFixed(1)}배예요.` : ""}`, "cover");
      const f = sum(g("FCF"));
      if (n(f)) add(f > 0 ? "g" : "y", "투자하고도 돈이 남나", f > 0 ? `3년 동안 설비·특허에 쓰고도 ${won(f)}원이 남았어요.` : `3년 동안 ${won(-f)}원이 모자랐어요. 크게 투자하는 시기인지, 버는 힘이 약한지 나눠 보세요.`, "cfi");
    }
    return out;
  }
  const NAME = {g: "괜찮음", y: "살펴보기", r: "주의"};
  const card = (t, body, go) => body ? `<div class="card"><h2>${t}</h2>${body}${go ? `<button class="dl-more" data-dg="${go}">읽는 법 ›</button>` : ""}</div>` : "";
  function headline(C) {
    const bad = C.filter(x => x.c === "r"), mid = C.filter(x => x.c === "y"), L = (bad.length ? bad : mid).slice(0, 2).map(x => `'${x.q}'`).join(", ");
    return !C.length ? "판정할 숫자가 부족해요." : bad.length ? `먼저 열어 볼 곳은 ${L}예요.` : mid.length ? `주의는 없고, ${L} 항목을 살펴보면 돼요.` : "정해 둔 기준에 걸린 항목이 없어요.";
  }
  function ytd(d) {
    const t = d.ytd; if (!t) return "";
    const R = [["매출", "매출액"], ["영업이익", "영업이익"], ["순이익", "당기순이익"]].map(([nm, k]) => {
      const [a, b] = t[k] || []; if (!n(a) || !n(b)) return "";
      const ch = b > 0 && a >= 0 ? `${a >= b ? "+" : "−"}${Math.abs((a / b - 1) * 100).toFixed(1)}%` : b <= 0 && a > 0 ? "흑자로 바뀜" : b > 0 && a < 0 ? "적자로 바뀜" : "적자 이어짐";
      return `<tr><td>${nm}</td><td>${won(a)}</td><td>${won(b)}</td><td><b>${ch}</b></td></tr>`;
    }).join("");
    return R ? card(`올해 들어 (${esc(t.label.replace(/^(\d\d)\./, "20$1년 ").replace("누적", " 누적"))})`, `<table class="dl-tb"><tr><th></th><th>올해</th><th>작년 같은 기간</th><th>변화</th></tr>${R}</table>`, "cum") : "";
  }
  function health(box) {
    const d = D, C = checks(d), fin = isFin(d), {y} = years(d);
    box.innerHTML = `<div class="card"><div class="dl-h"><h2 style="font-size:20px">${esc(d.name)}</h2><span class="tiny mut">${y[0]}~${end(y)}년 · ${esc(d.fs_note || "")}</span></div>
      <div class="dl-sum">${["g", "y", "r"].map(c => `<div class="dl-${c}">${NAME[c]}<b>${C.filter(x => x.c === c).length}</b></div>`).join("")}</div>
      <p class="s2" style="color:var(--txt);font-weight:600">${headline(C)}</p>
      ${fin ? `<p class="s2">금융회사이거나 매출 형태가 달라서 현금·재고·빚 검사는 뺐어요. <button class="dl-more" data-dg="ind-fin">금융회사 읽는 법 ›</button></p>` : ""}
      ${C.map(x => `<div class="dl-ck dl-${x.c}"><div class="q"><span>${x.q}</span><em>${NAME[x.c]}</em></div><p>${x.t}</p><button data-dg="${x.go}">왜 보나 ›</button></div>`).join("")}
      <p class="tiny mut" style="margin:10px 0 0;line-height:1.7">정해 둔 숫자 기준으로 자동 판정한 것이라 좋은 회사·나쁜 회사를 뜻하지 않아요. 사거나 팔라는 뜻도 아니에요.</p></div>
      ${ytd(d)}${card("얼마나 벌었나", V.profit(d), "is")}${card("이익 계단", V.stair(d), "is")}${fin ? "" : card("이익과 현금", V.cash(d), "gap") + card("현금 세 갈래", V.flows(d), "sign") + card("투자하고 남은 돈", V.fcf(d), "cfi") + card("빚과 현금", V.debt(d), "debt") + card("가진 것과 빌린 것", V.own(d), "bs")}
      <div class="card"><h2>다른 회사와 견주기</h2><form class="dg-f" id="dl-f2"><input id="dl-q2" type="search" placeholder="견줄 회사 이름" autocomplete="off" aria-label="견줄 회사"><button>견주기</button></form><div id="dl-cmp"></div></div>`;
    box.querySelector("#dl-f2").onsubmit = async e => {
      e.preventDefault(); const q = box.querySelector("#dl-q2").value.trim(), o = box.querySelector("#dl-cmp"); if (!q) return;
      o.innerHTML = `<div class="empty">${esc(q)} 가져오는 중…</div>`; const r = await fetchCo(q); if (D !== d) return;
      if (r.error) { o.innerHTML = `<div class="empty">${esc(r.error)}</div>`; return; } other = r; o.innerHTML = compare(d, r);
    };
    if (other) box.querySelector("#dl-cmp").innerHTML = compare(d, other);
  }
  function compare(a, b) {
    const A = years(a), Z = years(b), common = A.y.filter(v => Z.y.includes(v)); if (!common.length) return `<div class="empty">겹치는 해가 없어요</div>`;
    const yr = end(common), at = (Y, k) => Y.g(k)[Y.y.indexOf(yr)], r = (Y, p, q) => n(at(Y, p)) && at(Y, q) > 0 ? at(Y, p) / at(Y, q) * 100 : null;
    const R = [["매출", Y => won(at(Y, "매출액"))], ["영업이익", Y => won(at(Y, "영업이익"))], ["영업이익률", Y => pct(r(Y, "영업이익", "매출액"))], ["순이익", Y => won(at(Y, "당기순이익"))], ["영업활동 현금", Y => won(at(Y, "영업CF"))], ["ROE", Y => pct(at(Y, "ROE"))], ["부채비율", Y => pct(at(Y, "부채비율"))], ["빌린 돈", Y => won(at(Y, "차입금"))]];
    return `<table class="dl-tb" style="margin-top:12px"><tr><th>${yr}년</th><th>${esc(a.name)}</th><th>${esc(b.name)}</th></tr>${R.map(([t, f]) => `<tr><td>${t}</td><td>${f(A)}</td><td>${f(Z)}</td></tr>`).join("")}</table>${a.cur !== b.cur ? `<p class="tiny mut">두 회사의 통화가 달라 금액은 바로 견줄 수 없어요.</p>` : ""}`;
  }
  // ── 글 화면: 이 개념을 실제 회사로 ──
  const PG = {is: "stair", rev: "profit", cogs: "stair", sga: "stair", op: "profit", nonop: "stair", net: "stair", bs: "own", cash: "debt", ar: "ar", inv: "inv", ppe: "own", intan: "own", liab: "debt", debt: "debt", equity: "own", cf: "flows", cfo: "cash", cfi: "fcf", cff: "flows", sign: "flows", link: "cash", gap: "cash", days: ["ar", "inv"], dupont: "roe", cover: "debt", quality: "cash"};
  const picker = () => `<form class="dg-f dl-form"><input type="search" placeholder="회사 이름 (예: 풍산)" autocomplete="off" aria-label="회사 이름"><button>보기</button></form><div class="dl-pk">${[...new Set([...seen, ...PICK])].slice(0, 6).map(c => `<button type="button" data-co="${esc(c)}">${esc(c)}</button>`).join("")}</div>`;
  function bind(fn, root = document.getElementById("t-learn")) {
    const f = root.querySelector(".dl-form"); if (!f) return;
    f.onsubmit = e => { e.preventDefault(); const v = f.querySelector("input").value.trim(); if (v) fn(v); };
    root.querySelectorAll(".dl-pk [data-co]").forEach(b => b.onclick = () => fn(b.dataset.co));
  }
  function mine(box, id) {
    const k = PG[id]; if (!box || !k) return;
    const draw = () => {
      const body = isFin(D) && !["stair", "profit", "roe"].includes(k) ? "" : [].concat(k).map(x => V[x](D)).join("");
      box.innerHTML = `<div class="dl-mine"><h2>${esc(D.name)} 숫자로 보기</h2>${body || `<p class="s2">이 회사는 이 그림에 필요한 숫자가 없거나, 금융회사라 같은 방식으로 볼 수 없어요.</p>`}<button class="dl-more" data-dg="live">다른 회사 고르기 · 전체 검진 ›</button></div>`;
    };
    if (D) return draw();
    box.innerHTML = `<div class="dl-mine"><h2>실제 회사 숫자로 보기</h2>${picker()}</div>`;
    bind(async q => { box.innerHTML = `<div class="dl-mine"><div class="empty">DART에서 가져오는 중…</div></div>`; const d = await load(q); if (!d || !box.isConnected) return; if (d.error) { box.innerHTML = `<div class="dl-mine"><div class="empty">${esc(d.error)}</div></div>`; return; } draw(); }, box);
  }
  // ── 치는 동안 아래에 회사 이름 보여 주기 (국내 상장사만) ──
  let tm = 0;
  function suggest(input) {
    const f = input.closest("form"); let box = f.nextElementSibling;
    if (!box || !box.classList.contains("dl-sg")) { box = document.createElement("div"); box.className = "dl-sg"; f.after(box); }
    const chips = box.nextElementSibling && box.nextElementSibling.classList.contains("dl-pk") ? box.nextElementSibling : null;
    const q = input.value.trim(); clearTimeout(tm);
    const put = html => { box.innerHTML = html; if (chips) chips.style.display = html ? "none" : ""; };
    if (!q) return put("");
    tm = setTimeout(async () => {
      let r = []; try { r = await (await fetch("api/search?q=" + encodeURIComponent(q))).json(); } catch (e) { return; }
      if (input.value.trim() !== q || !Array.isArray(r)) return;
      const L = r.filter(x => !x.us && x.corp_code).slice(0, 6);
      put(L.map(x => `<button type="button" data-sg="${esc(x.name)}"><span>${esc(x.name)}</span><small>${esc(x.code)}</small></button>`).join("") || `<button type="button" disabled><small>맞는 국내 회사가 없어요</small></button>`);
      if (L.length) f.scrollIntoView({block: "start", behavior: "smooth"});
    }, 180);
  }
  document.addEventListener("input", e => { if (e.target.matches("#t-learn .dg-f input[type=search]:not(#dg-s)")) suggest(e.target); });
  document.addEventListener("click", e => {
    const b = e.target.closest("#t-learn [data-sg]"); if (!b) return;
    const box = b.parentElement, f = box.previousElementSibling, i = f.querySelector("input");
    clearTimeout(tm); i.value = b.dataset.sg; i.blur(); box.innerHTML = ""; if (box.nextElementSibling && box.nextElementSibling.classList.contains("dl-pk")) box.nextElementSibling.style.display = "";
    f.requestSubmit();
  });
  window.DartLab = {load, health, mine, picker, bind, data: () => D, want: q => { want = q; }, wanted: () => want, checks: d => checks(d)};
})();
