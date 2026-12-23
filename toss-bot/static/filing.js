// 최근 공시, 과거에는 어땠나 — 코스피 공시 66종류를 2014~2026년에 모두 비교해 두 시기에서 방향이 같고 뚜렷했던 것만 (bt/allev3.py)
(function () {
  if (typeof UI === "undefined" || !UI.stock) return;
  // [제목 규칙, 쉬운 이름, 무슨 뜻인가, 2014~2020 평균 차이(10거래일), 2021~2026, 횟수]
  const S = [[/^주요사항보고서\(자기주식취득결정\)$/, "자기 회사 주식 사기", "회사가 자기 주식을 시장에서 사들이기로 했습니다.", 1.2, 1.2, 609],
    [/^조회공시요구\(현저한시황변동\)(?!에대한답변)/, "주가 급변 조회공시", "주가나 거래량이 갑자기 움직여 거래소가 회사에 까닭을 물었습니다.", -1.6, -5.8, 455],
    [/^투자유의안내$/, "투자유의 안내", "거래소가 조심하라고 알린 종목입니다. 횟수가 적어 크기는 참고만 하세요.", -9.2, -9.1, 38],
    [/^소송등의제기ㆍ신청\(경영권분쟁소송\)$/, "경영권 다툼 소송", "회사를 누가 이끌지를 두고 소송이 걸렸습니다.", -1.9, -2.8, 323],
    [/^유상증자또는주식관련사채등의발행결과/, "새 주식이나 전환사채 발행 끝", "주식 수가 늘었거나 앞으로 늘 수 있습니다.", -1.6, -1.9, 995],
    [/^전환가액ㆍ신주인수권행사가액ㆍ교환가액의조정/, "전환가격 조정", "빚을 주식으로 바꾸는 가격이 바뀌었습니다. 가격이 낮아지면 새로 생길 주식이 늘어납니다.", -1.9, -1.5, 1304],
    [/^수시공시의무관련사항\(공정공시\)$/, "회사가 미리 알린 계획", "앞으로의 계획이나 전망을 회사가 스스로 알렸습니다.", -2.1, -1.3, 543]];
  const key = t => { t = String(t || "").replace(/[·‧・]/g, "ㆍ").replace(/\s+/g, ""); return S.findIndex(s => s[0].test(t)); };
  const p = v => `<b class="${v > 0 ? "up" : "dn"}">${v > 0 ? "+" : "−"}${Math.abs(v).toFixed(1)}%</b>`;
  document.head.insertAdjacentHTML("beforeend", `<style>#sd-fil .fq{padding:12px 0;border-bottom:1px solid var(--line)}#sd-fil .fq:last-of-type{border-bottom:0}#sd-fil .fq>div{display:flex;justify-content:space-between;gap:12px;font-size:15.5px;font-weight:700}#sd-fil .fq a{color:var(--sub);font-size:13px;font-weight:500;white-space:nowrap}#sd-fil .fq p{margin:4px 0 0;font-size:14.5px;line-height:1.55}#sd-fil .fq p+p{color:var(--sub);font-size:13.5px;font-variant-numeric:tabular-nums}</style>`);
  function card(a) {
    let b = $("sd-fil"); const H = {}; if (!a.us) for (const f of a.filings || []) { const k = key(f.title); if (k < 0 || Date.now() - new Date(f.date + "T00:00:00+09:00") > 22 * 864e5) continue; (H[k] = H[k] || []).push(f); }
    const L = Object.entries(H); if (!L.length) { if (b) b.remove(); return; } const c0 = $("sd-co"); if (!c0) return;
    if (!b) { b = document.createElement("div"); b.id = "sd-fil"; b.style.order = 2; const t = $("sd-rt") || $("sd-desc"); t ? t.before(b) : c0.after(b); }
    b.innerHTML = `<div class="card"><h2>최근 공시, 과거에는 어땠나</h2>${L.map(([k, F]) => { const s = S[k].slice(1), f = F[0], d = f.date.split("-"); return `<div class="fq"><div><span>${s[0]}${F.length > 1 ? ` ${F.length}건` : ""}</span><a href="${/^https:/.test(f.url) ? esc(f.url) : "#"}" target="_blank" rel="noopener">${+d[1]}월 ${+d[2]}일 원문</a></div><p>${s[1]}</p><p>이런 공시 뒤 10거래일, 시장 평균보다 ${p(s[2])} (2014~2020년), ${p(s[3])} (2021~2026년)</p></div>`; }).join("")}<p class="s2" style="margin:10px 0 0;font-size:13px">공시 다음 날 아침에 산 것으로 보고, 코스피 회사로만 따진 평균입니다(${L.map(([k]) => `${S[k][1]} ${S[k][5].toLocaleString("ko-KR")}번`).join(", ")}). 이 회사가 꼭 그렇게 된다는 뜻은 아닙니다.</p></div>`;
  }
  const st0 = UI.stock; UI.stock = a => { st0(a); try { card(a); } catch (e) {} };
})();