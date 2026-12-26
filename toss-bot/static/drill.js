// 실전 훈련 — 번호마다 정해진 계산 문제 15,000개. 정답·풀이는 같은 숫자에서 공식으로 계산
(function () {
  const TOTAL = 15000;
  const rng = seed => { let a = (seed * 2654435761) >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
  const f = (v, d = 0) => (Math.abs(v) < 1e-9 ? 0 : v).toLocaleString("ko-KR", {minimumFractionDigits: d, maximumFractionDigits: d});
  const P = d => v => f(v, d) + "%", X = v => f(v, 2) + "배", W = v => f(v) + "원", E = v => f(v) + "억원", D = v => f(v, 1) + "일";
  // 유형: [이름, (r) => [문제, 정답값, 표시함수, [흔한 실수 값…], 풀이]]   r(최소, 최대, 간격)
  const T = [
    ["ROE", r => { const e = r(200, 3000, 10), n = r(10, 400, 1); return [`순이익 ${E(n)}, 자본 ${E(e)}인 회사의 ROE는?`, n / e * 100, P(1), [e / n, n / (e + n) * 100, n / e * 50], `순이익 ÷ 자본 = ${f(n)} ÷ ${f(e)}`]; }],
    ["듀폰 분석", r => { const m = r(2, 20, .5), t = r(.4, 2.5, .05), l = r(1.2, 3.5, .1); return [`순이익률 ${P(1)(m)}, 총자산회전율 ${f(t, 2)}번, 재무레버리지 ${X(l)}이면 ROE는?`, m * t * l, P(1), [m * t, m * l, m + t + l], `${f(m, 1)}% × ${f(t, 2)} × ${f(l, 1)}`]; }],
    ["영업이익률", r => { const s = r(500, 9000, 10), o = r(20, 450, 1), x = r(5, 200, 1); return [`매출 ${E(s)}, 영업이익 ${E(o)}, 순이익 ${E(x)}일 때 영업이익률은?`, o / s * 100, P(1), [x / s * 100, (o - x) / s * 100, o / (s - o) * 100], `영업이익 ÷ 매출 = ${f(o)} ÷ ${f(s)}`]; }],
    ["ROIC", r => { const o = r(50, 900, 5), tx = r(15, 30, 1), c = r(500, 6000, 50); return [`영업이익 ${E(o)}, 세율 ${tx}%, 투하자본 ${E(c)}일 때 ROIC는?`, o * (1 - tx / 100) / c * 100, P(1), [o / c * 100, o * tx / 100 / c * 100, c / o], `${f(o)} × (1 − ${tx}%) ÷ ${f(c)}`]; }],
    ["잉여현금흐름", r => { const c = r(100, 2000, 5), x = r(20, 900, 5), d = r(10, 300, 5); return [`영업활동 현금흐름 ${E(c)}, 설비투자 ${E(x)}, 배당 ${E(d)}일 때 잉여현금흐름(FCF)은?`, c - x, E, [c + x, c - x - d, c - d], `영업현금흐름 − 설비투자 = ${f(c)} − ${f(x)} (배당은 FCF를 쓰는 곳)`]; }],
    ["PER", r => { const p = r(5000, 200000, 500), e = r(300, 12000, 50); return [`주가 ${W(p)}, 주당순이익 ${W(e)}이면 PER은?`, p / e, X, [e / p * 100, p / e / 10, p / (e * 2)], `주가 ÷ 주당순이익 = ${f(p)} ÷ ${f(e)}`]; }],
    ["PBR = PER × ROE", r => { const per = r(4, 30, .5), roe = r(4, 25, .5); return [`PER ${f(per, 1)}배, ROE ${P(1)(roe)}인 회사의 PBR은?`, per * roe / 100, X, [per / roe, roe / per, per * roe / 10], `PER × ROE = ${f(per, 1)} × ${f(roe, 1)}%`]; }],
    ["EV/EBITDA", r => { const m = r(1000, 9000, 50), d = r(100, 3000, 50), c = r(50, 900, 50), e = r(150, 1500, 10); return [`시가총액 ${E(m)}, 차입금 ${E(d)}, 현금 ${E(c)}, EBITDA ${E(e)}일 때 EV/EBITDA는?`, (m + d - c) / e, X, [m / e, (m + d + c) / e, (m - d + c) / e], `(시총 + 차입금 − 현금) ÷ EBITDA = ${f(m + d - c)} ÷ ${f(e)}`]; }],
    ["적정 PBR", r => { const g = r(1, 4, .5), k = r(8, 13, .5), roe = r(6, 22, .5); return [`ROE ${P(1)(roe)}, 요구수익률 ${P(1)(k)}, 성장률 ${P(1)(g)}가 유지될 때 적정 PBR은?`, (roe - g) / (k - g), X, [roe / k, (k - g) / (roe - g), (roe - g) / k], `(ROE − g) ÷ (r − g) = ${f(roe - g, 1)} ÷ ${f(k - g, 1)}`]; }],
    ["영구성장 가치", r => { const c = r(30, 900, 5), k = r(8, 13, .5), g = r(1, 4, .5); return [`내년 현금흐름 ${E(c)}, 요구수익률 ${P(1)(k)}, 영구성장률 ${P(1)(g)}일 때 기업가치는?`, c / (k - g) * 100, E, [c / k * 100, c / (k + g) * 100, c * (1 + g / 100) / (k - g) * 100], `${f(c)} ÷ (${f(k, 1)}% − ${f(g, 1)}%)`]; }],
    ["시장이 기대하는 성장률", r => { const c = r(30, 500, 5), v = c * r(12, 30, 1), k = r(9, 13, .5); return [`기업가치 ${E(v)}, 내년 현금흐름 ${E(c)}, 요구수익률 ${P(1)(k)}이면 시장이 기대하는 영구성장률은?`, k - c / v * 100, P(2), [c / v * 100, k + c / v * 100, k], `r − 현금흐름 ÷ 가치 = ${f(k, 1)}% − ${f(c / v * 100, 2)}%`]; }],
    ["외상 회수일수", r => { const s = r(500, 9000, 10), a = r(30, 900, 5); return [`연 매출 ${E(s)}, 매출채권 ${E(a)}이면 회수일수는? (1년 365일)`, a / s * 365, D, [s / a, a / s * 100, a / s * 12], `매출채권 ÷ 매출 × 365 = ${f(a)} ÷ ${f(s)} × 365`]; }],
    ["재고일수", r => { const s = r(800, 9000, 10), c = r(400, 700, 10), i = r(30, 600, 5); return [`매출 ${E(s)}, 매출원가 ${E(c)}, 재고 ${E(i)}일 때 재고일수는?`, i / c * 365, D, [i / s * 365, c / i, i / c * 100], `재고 ÷ 매출원가 × 365 = ${f(i)} ÷ ${f(c)} × 365`]; }],
    ["희석 주당이익", r => { const n = r(50, 900, 1), s = r(500, 5000, 10), a = r(50, 450, 10); return [`순이익 ${E(n)}, 주식 ${f(s)}만 주, 전환되면 ${f(a)}만 주가 늘 때 희석 주당이익은? (이자 효과 무시)`, n * 10000 / (s + a), W, [n * 10000 / s, n * 10000 / a, n * 10000 / Math.max(1, s - a)], `순이익 ÷ (기존 + 추가 주식) = ${f(n)}억 ÷ ${f(s + a)}만 주`]; }],
    ["매수 금액 정하기", r => { const a = r(500, 9000, 100), k = r(.5, 2, .5), s = r(5, 15, 1); return [`가진 돈 ${f(a)}만원, 한 번에 감수할 손실 ${f(k, 1)}%, 손절폭 ${s}%일 때 살 금액은?`, a * k / s, v => f(v, 1) + "만원", [a * k / 100, a * s / 100, a / s], `감수할 손실액 ${f(a * k / 100, 1)}만원 ÷ 손절폭 ${s}%`]; }],
    ["손실 회복", r => { const a = r(100, 5000, 10), l = r(5, 70, .5); return [`${f(a)}만원을 넣었다가 ${f(l, 1)}% 잃은 뒤 본전이 되려면 몇 % 벌어야 할까?`, l / (100 - l) * 100, P(1), [l, l / (100 + l) * 100, l * 2], `손실률 ÷ (1 − 손실률) = ${f(l, 1)} ÷ ${f(100 - l, 1)}`]; }],
    ["매매 기대값", r => { const w = r(30, 70, 1), g = r(4, 25, .5), l = r(3, 12, .5); return [`승률 ${w}%, 평균 이익 ${P(1)(g)}, 평균 손실 ${P(1)(l)}인 매매의 한 번당 기대값은? (비용 무시)`, w / 100 * g - (1 - w / 100) * l, P(2), [w / 100 * g, g - l, w / 100 * g + (1 - w / 100) * l], `${w}% × ${f(g, 1)} − ${100 - w}% × ${f(l, 1)}`]; }],
    ["환율과 수익률", r => { const p = r(50, 400, 5), q = Math.round(p * r(.7, 1.4, .01)), a = r(1150, 1450, 10), b = r(1150, 1450, 10); return [`$${p}에 산 주식이 $${q}가 됐고 환율은 ${f(a)}원 → ${f(b)}원. 원화 수익률은? (비용 무시)`, (q * b / (p * a) - 1) * 100, P(1), [(q / p - 1) * 100, (b / a - 1) * 100, (q / p - 1) * 100 - (b / a - 1) * 100], `(${q} × ${f(b)}) ÷ (${p} × ${f(a)}) − 1`]; }],
    ["권리락 이론가", r => { const p = r(10000, 100000, 500), q = Math.round(p * r(.55, .85, .01) / 100) * 100, n = r(.1, .6, .05); return [`주가 ${W(p)}, 새 주식 발행가 ${W(q)}, 1주당 ${f(n, 2)}주 유상증자. 권리락 뒤 이론가는?`, (p + q * n) / (1 + n), W, [(p + q) / 2, p / (1 + n), p - q * n], `(주가 + 발행가 × 배정비율) ÷ (1 + 배정비율)`]; }],
    ["채권 값", r => { const c = r(1, 8, .25), y = r(1, 9, .25), n = r(2, 5, 1); const pv = yy => { let s = 0; for (let i = 1; i <= n; i++) s += (100 * c + (i === n ? 10000 : 0)) / (1 + yy / 100) ** i; return s; }; return [`액면 10,000원, 표면이자 ${f(c, 2)}%(연 1회), 만기 ${n}년 채권을 시장금리 ${f(y, 2)}%로 평가하면?`, pv(y), W, [10000 + 100 * c * n, pv(c + (c - y)), 10000 / (1 + y / 100) ** n], `해마다 이자 ${f(100 * c)}원과 만기 원금을 (1 + ${f(y, 2)}%)로 할인해 더함`]; }],
  ];
  const C = T.map(() => ({list: [], seen: new Set(), j: 0}));
  function make(n) {
    const k = (n - 1) % T.length, i = Math.floor((n - 1) / T.length), c = C[k];
    while (c.list.length <= i) { const q = build(k, k * 100000 + c.j++); if (!c.seen.has(q.q)) { c.seen.add(q.q); c.list.push(q); } }
    return {...c.list[i], n};
  }
  function build(k, seed) {
    const R = rng(seed), r = (a, b, s) => +(a + Math.floor(R() * (Math.round((b - a) / s) + 1)) * s).toFixed(4);
    const [q, ans, show, wrong, why] = T[k][1](r), right = show(ans), opts = [right];
    for (const w of wrong) { const s = show(w); if (isFinite(w) && !opts.includes(s) && opts.length < 4) opts.push(s); }
    for (const m of [1.1, .9, 1.25, .75, 1.5, .5, 2]) { if (opts.length >= 4) break; const s = show(ans === 0 ? m - 1 : ans * m); if (!opts.includes(s)) opts.push(s); }
    for (let j = 1; opts.length < 4; j++) { const s = show(ans + j); if (!opts.includes(s)) opts.push(s); }
    for (let i = opts.length - 1; i > 0; i--) { const j = Math.floor(R() * (i + 1)); [opts[i], opts[j]] = [opts[j], opts[i]]; }
    return {k, name: T[k][0], q, opts, a: opts.indexOf(right), why: `${why} = ${right}`};
  }
  const api = {TOTAL, T, make};
  if (typeof module !== "undefined") { module.exports = api; return; }
  // ── 화면 ──
  const KEY = "drill-v1";
  let S; try { S = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { S = {}; }
  S.at = S.at || 1; S.n = S.n || 0; S.ok = S.ok || 0; S.t = S.t || {};
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} };
  const rate = k => { const x = S.t[k]; return x ? x[1] / x[0] : 1; };
  const score = () => `계산 문제 ${f(TOTAL)}개 · 푼 ${f(S.n)}개${S.n ? ` · 정답률 ${Math.round(S.ok / S.n * 100)}%` : ""}`;
  api.mount = box => {
    let weak = false, cur = make(S.at), done = false;
    const pickWeak = () => { const seen = Object.keys(S.t).map(Number).filter(k => rate(k) < 1).sort((a, b) => rate(a) - rate(b)).slice(0, 3); if (!seen.length) return null; const k = seen[Math.floor(Math.random() * seen.length)]; return make(k + 1 + T.length * Math.floor(Math.random() * Math.floor(TOTAL / T.length))); };
    const draw = () => {
      box.innerHTML = `<h2>실전 훈련 <span class="tiny mut" data-score>${score()}</span></h2><div class="tiny mut">${f(cur.n)}번 · ${esc(cur.name)}${weak ? " · 약한 유형 복습" : ""}</div><p style="font-weight:700;line-height:1.6">${esc(cur.q)}</p>${cur.opts.map((o, i) => `<button data-o="${i}">${esc(o)}</button>`).join("")}<div data-why></div><div class="lk2" style="margin-top:12px"><button data-weak>${weak ? "순서대로 풀기" : "약한 유형만"}</button></div>`;
      box.querySelectorAll("[data-o]").forEach(b => b.onclick = () => {
        if (done) return; done = true;
        const i = +b.dataset.o, ok = i === cur.a, x = S.t[cur.k] = S.t[cur.k] || [0, 0];
        x[0]++; S.n++; if (ok) { x[1]++; S.ok++; } if (!weak) S.at = cur.n % TOTAL + 1; save();
        box.querySelector("[data-score]").textContent = score();
        box.querySelector(`[data-o="${cur.a}"]`).classList.add("ok"); if (!ok) b.classList.add("no");
        box.querySelector("[data-why]").innerHTML = `<p class="lsay" style="margin-top:12px">${ok ? "맞았어요. " : "틀렸어요. "}${esc(cur.why)}</p><button data-next style="text-align:center">다음 문제</button>`;
        box.querySelector("[data-next]").onclick = () => { done = false; cur = (weak && pickWeak()) || make(S.at); draw(); };
      });
      box.querySelector("[data-weak]").onclick = async () => { if (!weak && !pickWeak()) return say("아직 틀린 유형이 없어요. 먼저 몇 문제 풀어 주세요."); weak = !weak; done = false; cur = weak ? pickWeak() : make(S.at); draw(); };
    };
    draw();
  };
  window.DRILL = api;
})();
