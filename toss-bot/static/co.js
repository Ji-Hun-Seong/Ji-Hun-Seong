// 회사 한눈에 — 무엇으로 돈을 버나 · 현금과 빚 · 개발 중인 것 · 누구에게 파나 · 투자자가 볼 점  (자료: api/biz)
(function () {
  const CSS = `
:root{--c1:#257de0;--c2:#f47230;--c3:#00b894;--c4:#f2a600;--c5:#ee7fac;--c6:#008a17;--c7:#6a4ce2;--c0:#b4bac4}
:root[data-theme=dark]{--c1:#338ced;--c2:#e76624;--c3:#00a888;--c4:#d28e05;--c5:#e24d8b;--c6:#0aac23;--c7:#9887ef;--c0:#565d69}
.co h2{margin-bottom:6px}.co .one{font-size:19px;font-weight:700;line-height:1.45;letter-spacing:-.025em;margin-bottom:4px;text-wrap:pretty}
.co .when{font-size:13px;color:var(--sub)}.co h3{font-size:16px;font-weight:700;letter-spacing:-.02em;margin:26px 0 10px}
.co svg.flow{display:block;width:100%;height:auto;margin:14px 0 2px;overflow:visible}.co svg text{font-family:inherit;fill:var(--txt)}.co svg .s{fill:var(--sub)}
.co svg path{opacity:.3;transition:opacity .15s}.co svg g.h path{opacity:.62}
.co .leg{display:grid;gap:0}.co .leg div{display:grid;grid-template-columns:12px minmax(0,1fr) auto;gap:10px;align-items:baseline;padding:9px 0;border-top:1px solid var(--line);font-size:15px}.co .leg div:first-child{border:0}
.co .leg i{width:10px;height:10px;border-radius:3px}.co .leg small{display:block;color:var(--sub);font-size:13px;line-height:1.45}.co .leg b{font-weight:700;font-variant-numeric:tabular-nums;text-align:right}.co .leg b small{font-weight:500}
.co .chip{display:inline-block;font-size:13px;font-weight:700;border-radius:99px;padding:4px 11px;margin-left:8px;vertical-align:1px;background:var(--line);color:var(--sub2)}.co .chip.g{background:var(--g-bg);color:var(--g-fg)}.co .chip.r{background:var(--y-bg);color:var(--y-fg)}
.co .bal{display:grid;gap:12px}.co .bal .r{display:grid;grid-template-columns:44px minmax(0,1fr) auto;gap:10px;align-items:center;font-size:15px}.co .bal .r>i{display:block;height:14px;border-radius:0 4px 4px 0;min-width:2px}.co .bal b{font-variant-numeric:tabular-nums}
.co p{font-size:15px;line-height:1.65;margin-top:12px;max-width:62ch}.co p b{font-weight:700}
.co .it{display:grid;gap:0}.co .it>div{padding:11px 0;border-top:1px solid var(--line)}.co .it>div:first-child{border:0;padding-top:2px}.co .it b{display:block;font-size:15.5px;font-weight:700;letter-spacing:-.015em}.co .it span{display:block;font-size:14.5px;line-height:1.55;color:var(--sub2);margin-top:2px}
.co .it a{font-size:12.5px;color:var(--sub);text-decoration:underline;text-underline-offset:2px}.co .none{font-size:14.5px;color:var(--sub);line-height:1.6}
.co .two{display:grid;gap:0 32px}@media(min-width:640px){.co .two{grid-template-columns:1fr 1fr}}
.co .src{font-size:12.5px;color:var(--sub);line-height:1.6;margin-top:20px;border-top:1px solid var(--line);padding-top:12px}.co .src a{color:var(--sub)}
.ix{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 20px}.ix div{display:grid;grid-template-columns:minmax(0,1fr) 46px;gap:0 8px;align-items:center;padding:11px 0;border-top:1px solid var(--line)}.ix div:nth-child(-n+2){border:0}
.ix span{font-size:13px;color:var(--sub);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.ix b{grid-column:1;font-size:16px;font-weight:700;letter-spacing:-.02em;font-variant-numeric:tabular-nums}.ix i{grid-column:1;font-style:normal;font-size:13px;font-weight:600;font-variant-numeric:tabular-nums}.ix svg{grid-column:2;grid-row:1/4;width:46px;height:34px}
@media(max-width:759px){.ix:not(.all) div:nth-child(n+7){display:none}}.ixm{display:block;width:100%;border:0;background:transparent;color:var(--sub);font-size:14px;font-weight:600;padding:12px 0 0;min-height:44px}@media(min-width:760px){.ixm{display:none}.ix{grid-template-columns:repeat(4,minmax(0,1fr));gap:0 36px}.ix div:nth-child(-n+4){border:0}}`;
  document.head.insertAdjacentHTML("beforeend", `<style>${CSS}</style>`);
  const C = i => `var(--c${i + 1})`, num = v => typeof v === "number" && isFinite(v);
  const P1 = v => (v >= 10 ? Math.round(v) : +v.toFixed(1)) + "%";
  // 금액: 원화는 억원, 달러는 백만 달러로 들어옴
  const money = (v, c) => { if (!num(v)) return "-"; const s = v < 0 ? "-" : "", a = Math.abs(v);
    if (c === "USD") return s + (a >= 1e6 ? (a / 1e6).toFixed(2) + "조 달러" : a >= 100 ? Math.round(a / 100).toLocaleString() + "억 달러" : (a / 100).toFixed(1) + "억 달러");
    return s + (a >= 1e4 ? (a / 1e4).toFixed(a >= 1e6 ? 0 : 1) + "조원" : Math.round(a).toLocaleString() + "억원"); };

  /* 흐름 그림: 사업 → 매출 → 쓴 돈·남은 돈. 폭에 따라 다시 그림 */
  function flow(W, S, M, c) {
    const wide = W > 560, H = wide ? 300 : 280, top = 26, nl = wide ? 170 : 96, nr = wide ? 176 : 98, w = 9, x0 = nl, x1 = Math.round((nl + W - nr) / 2) - w / 2, x2 = W - nr - w, f = wide ? 14 : 12.5;
    const sum = S.reduce((s, x) => s + x.pct, 0) || 1, gap = S.length > 1 ? 9 : 0;
    const minH = wide ? 30 : 28;                                        // 이름표가 겹치지 않게 최소 간격
    const R = []; const rev = M.rev;
    if (num(M.op) && rev > 0) {
      const g = num(M.gross) && M.gross <= rev && M.gross >= Math.max(0, M.op) ? M.gross : null;
      if (M.op >= 0) R.push({n: "영업이익", v: M.op, c: "var(--ok)"});
      if (g != null) { R.push({n: "파는 데 쓴 돈", s: "인건비·연구비", v: g - Math.max(0, M.op), c: "var(--c0)"}); R.push({n: "만드는 데 쓴 돈", s: "재료·공장", v: rev - g, c: "var(--c0)"}); }
      else R.push({n: "쓴 돈", s: "재료·인건비", v: rev - Math.max(0, M.op), c: "var(--c0)"});
    }
    const h = H - top - 8, mid = top + 8, mh = h - 16;
    const lay = (A, val, tot, X) => { const g = A.length > 1 ? gap : 0, use = h - g * (A.length - 1); let y = top; const o = A.map(a => { const t = Math.max(2, val(a) / tot * use), z = {a, y, t}; y += t + g; return z; });
      let ly = -1e9; o.forEach(z => { z.l = Math.max(z.y + z.t / 2, ly + minH); ly = z.l; }); const over = ly + minH / 2 - (H + 4); if (over > 0) { let lim = H + 4 - minH / 2; [...o].reverse().forEach(z => { z.l = Math.min(z.l, lim); lim = z.l - minH; }); } return o; };
    const band = (xa, ya, ta, xb, yb, tb) => { const m = (xa + xb) / 2; return `M${xa} ${ya}C${m} ${ya} ${m} ${yb} ${xb} ${yb}V${yb + tb}C${m} ${yb + tb} ${m} ${ya + ta} ${xa} ${ya + ta}Z`; };
    let out = "", y = mid;
    lay(S, a => a.pct, sum).forEach((z, i) => { const t = z.a.pct / sum * mh;
      out += `<g data-k="${i}"><title>${esc(z.a.name)} ${P1(z.a.pct)}</title><path d="${band(x0 + w, z.y, z.t, x1, y, t)}" fill="${C(i)}"/><rect x="${x0}" y="${z.y}" width="${w}" height="${z.t}" rx="2" fill="${C(i)}"/>
        <text x="${x0 - 8}" y="${z.l - 1}" text-anchor="end" font-size="${f}" font-weight="600">${esc(cut(z.a.name, wide ? 15 : 8))}</text><text class="s" x="${x0 - 8}" y="${z.l + 13}" text-anchor="end" font-size="${f - 1}">${P1(z.a.pct)}</text></g>`; y += t; });
    out += `<rect x="${x1}" y="${mid}" width="${w}" height="${mh}" rx="2" fill="var(--txt)"/><text x="${x1 + w / 2}" y="${top - 12}" text-anchor="middle" font-size="${f + 1}" font-weight="700">매출 ${money(rev, c)}</text>`;
    y = mid; const rt = R.reduce((s, r) => s + r.v, 0) || 1;
    lay(R, a => a.v, rt).forEach(z => { const t = z.a.v / rt * mh;
      out += `<g><title>${z.a.n} ${money(z.a.v, c)}</title><path d="${band(x1 + w, y, t, x2, z.y, z.t)}" fill="${z.a.c}"/><rect x="${x2}" y="${z.y}" width="${w}" height="${z.t}" rx="2" fill="${z.a.c}"/>
        <text x="${x2 + w + 7}" y="${z.l - 1}" font-size="${f}" font-weight="600">${z.a.n}</text><text class="s" x="${x2 + w + 7}" y="${z.l + 13}" font-size="${f - 1}">${money(z.a.v, c)}</text></g>`; y += t; });
    return `<svg class="flow" viewBox="0 0 ${W} ${H + 6}" role="img" aria-label="사업별 매출이 모여 전체 매출이 되고, 비용을 빼고 영업이익이 남는 그림">${out}</svg>`;
  }
  const cut = (s, n) => s.length > n ? s.slice(0, n - 1) + "…" : s;

  function balance(M, a, owe) {
    const b = M.bal || {}, c = M.cur, p = b.peer || {}, fin = p.dr > 400 || (a.us ? /financ|bank|insur/i.test((a.profile || {}).sector || "") : false);
    if (!num(b.cash) && !num(b.dr)) return "";
    const has = num(b.cash) && num(b.debt), net = has ? b.cash - b.debt : null, mx = has ? Math.max(b.cash, b.debt, 1) : 1;
    const mon = /(\d)Q/.exec(M.when || ""), yr = M.op > 0 ? M.op * (a.us ? (/석 달/.test(M.when) ? 4 : 1) : mon ? 4 / +mon[1] : 1) : null;
    let L = "보통", k = "";
    if (!fin) { if ((net == null || net >= 0) && (!num(b.dr) || b.dr < 100)) { L = "튼튼한 편"; k = "g"; } else if ((num(b.dr) && b.dr > 200) || (net < 0 && !yr)) { L = "살펴볼 필요"; k = "r"; } }
    const t = [];
    if (fin) t.push("은행·증권·보험은 고객이 맡긴 돈도 빚으로 잡혀요. 그래서 이 숫자를 제조업처럼 보면 안 돼요.");
    else {
      if (net != null) t.push(net >= 0 ? `가진 현금으로 이자 내는 빚을 다 갚아도 <b>${money(net, c)}</b>이 남아요.` : yr ? `현금을 다 써도 빚이 <b>${money(-net, c)}</b> 남아요. 지금처럼 벌면 영업이익 ${-net / yr < 1 ? "1년 치보다 적은 정도" : `약 ${(-net / yr).toFixed(1)}년 치`}예요.` : `현금을 다 써도 빚이 <b>${money(-net, c)}</b> 남고, 지금은 영업이익이 나지 않아요.`);
      if (num(b.dr)) t.push(`내 돈 100원에 남의 돈이 <b>${Math.round(b.dr)}원</b>(부채비율 ${Math.round(b.dr)}%)이에요. ${num(p.dr) ? `같은 업종 ${p.n}개 회사의 가운데 값 ${Math.round(p.dr)}%${b.dr < p.dr * .9 ? "보다 낮아요" : b.dr > p.dr * 1.1 ? "보다 높아요" : "와 비슷해요"}.` : ""} 제조업은 흔히 100% 아래면 안정, 200%를 넘으면 조심하라고 봐요.`);
    }
    if (!fin && !a.us && num(b.cash) && !num(b.debt)) t.push("보고서 재무제표에 빌린 돈을 따로 적은 줄이 없어서 빚 금액은 비워 뒀어요.");
    if (!fin && has && owe && owe.length && owe.every(x => /금융부채/.test(x[0]))) t.push("이 회사는 빌린 돈을 '금융부채'로 묶어 적어서, 다른 금융 빚이 조금 섞여 있을 수 있어요.");
    return `<h3>현금과 빚, 괜찮을까?${fin ? "" : `<span class="chip ${k}">${L}</span>`}</h3>
      ${has && !fin ? `<div class="bal"><div class="r"><span>현금</span><i style="width:${b.cash / mx * 100}%;background:var(--c3)"></i><b>${money(b.cash, c)}</b></div><div class="r"><span>빚</span><i style="width:${b.debt / mx * 100}%;background:var(--c2)"></i><b>${money(b.debt, c)}</b></div></div>` : ""}
      <p>${t.join(" ")}</p>`;
  }
  const link = (u, t) => /^https:\/\//.test(u || "") ? `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t)}</a>` : esc(t);
  function draw(a, d) {
    const E = $("sd-co"); if (!E) return;
    const N = d.note || {}, F = d.facts || {}, AU = d.auto || {}; let M = d.money || {};
    if (a.us && !M.rev) {                                  // SEC 자료가 없으면 이미 받아 둔 분기 손익으로 (현금·빚은 비움)
      const f = ((a.finance || {}).quarter) || {}, P = f.periods || [], R = f.rows || {}, i = P.map((p, j) => !p.est && num((R["매출액"] || [])[j]) ? j : -1).reduce((x, y) => Math.max(x, y), -1);
      if (i >= 0 && (!a.ccy || a.ccy === "USD")) M = {when: `${P[i].key.slice(0, 4)}년 ${+P[i].key.slice(4)}월까지 석 달`, cur: "USD", rev: R["매출액"][i], op: (R["영업이익"] || [])[i], src: "야후 파이낸스", bal: {}}; }
    const c = M.cur || (a.us ? "USD" : "KRW"), dart = F.rno ? "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + F.rno : "";
    const cite = k => { const s = (N.src || {})[k]; return s ? link(s[1] === "dart" ? (N.rno ? "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + N.rno : dart) : s[1], s[0]) : ""; };
    let S = [], when = "";
    if (N.seg) { S = N.seg.map(x => ({name: x[0], amt: x[1], pct: x[1] / N.segsum * 100, what: x[2]})); when = N.segwhen; }
    else if ((F.seg || []).length) { S = F.seg.map(x => ({...x, name: (N.names || {})[x.raw || x.name] || x.name})); when = F.rep; }
    else if (a.us && ((a.segments || {}).items || []).length) { S = a.segments.items.slice(0, 7).map(x => ({name: x.name, pct: x.pct})); when = String(a.segments.asof || "").slice(0, 10) + " 기준"; }
    S = S.slice(0, 7);
    const same = N.seg && M.rev ? Math.abs(N.segsum / M.rev - 1) < .03 : true;                  // 사업 표와 손익의 기간이 다르면 한 그림에 잇지 않음
    const list = L => `<div class="it">${L.map(x => `<div><b>${esc(x[0])}</b>${x[1] ? `<span>${esc(x[1])}</span>` : ""}${x[2] ? cite(x[2]) : ""}</div>`).join("")}</div>`;
    const cu = F.cust || {}, cust = N.cust || [...(cu.names || []).length ? [[cu.names.join(" · "), "회사가 보고서에 적은 주요 매출처"]] : [], ...(cu.orders || []).map(o => [o.who, o.what + (o.end ? ` · ${o.end}까지` : "")])];
    if (!N.cust && cu.share) cust.push([`상위 ${cu.share.n}곳이 매출의 ${cu.share.pct}%`, cu.share.pct >= 50 ? "몇몇 고객에게 많이 기대는 편이에요" : ""]);
    if (!N.cust && (F.geo || []).length) cust.push([F.geo.map(x => `${x[0]} ${P1(x[1])}`).join(" · "), "어디에서 팔렸나 (매출 비율)"]);
    const dev = (N.dev || []).length ? N.dev : (F.dev || []).map(x => [x.field || x.text, x.field ? x.text : ""]);
    const sh = F.share || [];
    const q = (() => { if (!a.us) { const f = ((a.finance || {}).quarter) || {}, P = f.periods || [], R = f.rows || {}, A = P.map((p, i) => ({k: p.key, e: p.est, r: (R["매출액"] || [])[i], o: (R["영업이익"] || [])[i]})).filter(x => !x.e && num(x.r));
        const z = A[A.length - 1], b = z && A.find(x => x.k === (+z.k.slice(0, 4) - 1) + z.k.slice(4)); return z && b && b.r > 0 ? {when: `${z.k.slice(0, 4)}년 ${+z.k.slice(4) / 3}분기`, rev: z.r, op: z.o, rev0: b.r, op0: b.o} : null; } return M.q; })();
    const g = q && q.rev0 > 0 ? (q.rev / q.rev0 - 1) * 100 : null;
    if (!S.length && !M.rev && !cust.length && !dev.length && !AU.y && !N.why) { E.innerHTML = ""; return; }
    const one = N.one || (S.length ? S.length === 1 ? `${S[0].name.replace(/ ?(사업)?부문$/, "")} 한 가지 사업에 집중하는 회사예요.` : S.reduce((s, x) => s + x.pct, 0) > 103 ? `가장 큰 사업은 ${S[0].name} 쪽이에요.` : `${S[0].name}에서 매출의 ${P1(S[0].pct)}\u2060가 나와요.` : "");
    const blank = t => `<div class="none">${t}</div>`;
    const over = S.reduce((s, x) => s + x.pct, 0) > 103;
    E.innerHTML = `<div class="card co"><h2>이 회사, 한눈에</h2>${one ? `<div class="one">${esc(one)}</div>` : ""}<div class="when">${esc((same && M.when || when || M.when || "").replace(/^(\d\d)\.(\d)Q누적$/, "20$1년 1~$2분기 합계"))}</div>
      ${M.rev && same && S.length ? `<div id="co-f"></div>` : ""}
      ${S.length ? `<div class="leg" style="margin-top:10px">${S.map((x, i) => `<div><i style="background:${C(i)}"></i><span>${esc(x.name)}${x.what ? `<small>${esc(x.what)}</small>` : ""}</span><b>${P1(x.pct)}${x.amt ? `<small>${money(x.amt, N.seg && a.us ? "USD" : "KRW")}</small>` : ""}</b></div>`).join("")}</div>${over ? `<div class="when" style="margin-top:6px">사업부끼리 사고판 금액이 들어 있어 합이 100%를 넘어요.</div>` : ""}` : blank((F.geo || []).length ? "보고서에 사업별 매출은 없고 나라별 매출만 있어요." : "사업별 매출을 공시에서 읽지 못해 비워 뒀어요.")}
      ${M.rev ? `<p>${M.op >= 0 ? `100원어치 팔면 <b>${(M.op / M.rev * 100).toFixed(1).replace(/\.0$/, "")}원</b>이 영업이익으로 남아요.${(M.bal || {}).peer && num(M.bal.peer.opm) && !(M.bal.peer.dr > 400) ? ` 같은 업종의 가운데 값은 ${M.bal.peer.opm}원이에요(2025년 기준).` : ""}` : `지금은 100원어치 팔면 <b>${Math.abs(M.op / M.rev * 100).toFixed(1)}원</b>을 손해 보고 있어요.`}${g != null ? ` ${esc(q.when)}에는 1년 전보다 매출 <b class="${cls(g)}">${g > 0 ? "+" : ""}${g.toFixed(0)}%</b>${num(q.op) && q.op0 > 0 && q.op > 0 ? `, 영업이익 <b class="${cls(q.op - q.op0)}">${q.op > q.op0 ? "+" : ""}${((q.op / q.op0 - 1) * 100).toFixed(0)}%</b>` : ""}예요.` : ""}</p>` : ""}
      ${balance(M, a, AU.owe)}
      ${N.why ? `<div class="two"><div><h3>주목할 점</h3>${list(N.why)}</div><div><h3>조심할 점</h3>${list(N.risk)}</div></div>` : AU.y ? `<div class="two"><div><h3>주목할 점</h3>${AU.why.length ? list(AU.why) : blank("숫자로는 뚜렷하게 좋아진 점이 없어요.")}</div><div><h3>조심할 점</h3>${AU.risk.length ? list(AU.risk) : blank("숫자로는 뚜렷하게 나빠진 점이 없어요.")}</div></div>` : ""}
      <div class="two"><div><h3>지금 개발하고 있는 것</h3>${dev.length ? list(dev) : blank("확인된 내용이 없어 비워 뒀어요.")}</div><div><h3>누구에게 파나</h3>${cust.length ? list(cust) : blank("보고서에 고객 이름이 없어 비워 뒀어요.")}</div></div>
      ${sh.length ? `<h3>시장에서 차지하는 자리</h3><div class="leg">${sh.map(x => `<div><i></i><span>${esc(x.name)}<small>${esc(x.pwhen)} ${x.prev}%</small></span><b>${x.now}%<small>${x.now > x.prev ? "▲" : x.now < x.prev ? "▼" : ""} ${esc(x.when)}</small></b></div>`).join("")}</div>` : ""}
      <div class="src">${F.rep ? `출처: ${link(dart, F.rep + " (DART)")}. ${N.why ? "" : "주목할 점과 조심할 점은 보고서 숫자를 1년 전과 견줘 계산했고, 나머지는 보고서 글을 자동으로 읽은 것이라 빠진 내용이 있을 수 있어요."}` : M.src ? `손익·현금·빚 출처: ${esc(M.src)}.` : ""}${N.asof ? ` 직접 확인해 쓴 날 ${esc(N.asof)}.` : ""} 사라는 뜻이 아니라 회사를 이해하기 위한 정보예요.</div></div>`;
    const fl = () => { const f = $("co-f"); if (f && f.clientWidth > 40 && f.dataset.w !== String(f.clientWidth)) { f.dataset.w = f.clientWidth; f.innerHTML = flow(f.clientWidth, S, M, c);
      f.querySelectorAll("g").forEach(x => { x.onpointerenter = () => x.classList.add("h"); x.onpointerleave = () => x.classList.remove("h"); }); } };
    fl(); if ($("co-f") && window.ResizeObserver) new ResizeObserver(fl).observe($("co-f"));
  }
  const old = UI.stock; const mem = {};
  UI.stock = a => {
    old(a); const E = $("sd-co"); if (!E || a.etf || !a.code) return;
    const k = a.code; if (mem[k]) return draw(a, mem[k]);
    E.innerHTML = `<div class="card co"><h2>이 회사, 한눈에</h2><div class="none">공시를 읽는 중이에요. 처음 여는 종목은 몇 초 걸려요.</div></div>`;
    const c = new AbortController(), t = setTimeout(() => c.abort(), 60000);
    fetch(`api/biz?q=${encodeURIComponent(k)}&us=${a.us ? 1 : 0}&ind=${encodeURIComponent((a.profile || {}).industry_code || "")}`, {signal: c.signal}).then(r => r.json()).then(d => { if (d.error) throw 0; mem[k] = d; if (SD.last && SD.last.code === k) draw(SD.last, d); })
      .catch(() => { if (SD.last && SD.last.code === k && $("sd-co")) $("sd-co").innerHTML = ""; }).finally(() => clearTimeout(t));
  };
  UI.co = a => { if (mem[a.code]) draw(a, mem[a.code]); };
})();
