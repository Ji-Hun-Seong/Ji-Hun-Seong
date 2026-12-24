// 주인에게만 내려가는 파일 (dashboard.py OWNER_STATIC). 매매 규칙·전략 신호처럼 남이 보면 안 되는 글은 여기에만 둠
(function () {
  const RULES = `
  <div class="card"><h2>매매 규칙</h2><div class="small" style="line-height:1.7">
    <b>매수 조건</b> (DART 자기주식 취득·신탁계약 공시 중 아래를 모두 만족)<br>
    · 52주 고점 -30% 이하로 빠졌거나, 1년 안 재매입<br>
    · 매입 규모가 시총의 1% 이상, 시총 5조 미만<br>
    · 시총을 못 구하면 안 삼<br>
    · 최근 사업보고서 매출·영업이익이 전년보다 늘어난 회사만 (적자 제외, 자료 없으면 안 삼)<br>
    · ⭐ PBR 1 미만 + 소각 목적 공시는 표시(12월 기록 후 매수 반영 결정)<br>
    <b>어떻게 살까</b><br>
    · 공시 직후 현재가 +0.5% 지정가 (장중·애프터마켓), 못 사면 다음날 시가 예약<br>
    · 전일 종가보다 5% 넘게 올랐으면 추격 안 함<br>
    · 최대 4종목, 종목당 25%(매입 규모가 시총 2% 이상이면 37.5%), 같은 날 신규 최대 2종목, 같은 그룹(현대차·현대백화점·HD현대 등 실제 계열사끼리) 중복 금지<br>
    <b>언제 팔까</b><br>
    · 10거래일 보유 후 청산 (앱에서 한 번 5일 연장 가능)<br>
    · 종가 -10%면 다음 날 시가에 손절<br>
    <b>안전장치</b><br>
    · 계좌가 최고점 대비 -8%면 14일간 신규 매수 중지<br>
    · 체결가와 신호 다음날 시가 차이를 기록해 슬리피지 점검<br>
    · 긴급 정지 버튼으로 새 주문 전체 중지
  </div></div>
`;
  const at = $("k-closed") && $("k-closed").closest(".card");
  if (at) at.insertAdjacentHTML("beforebegin", RULES);
  window.ownRender = d => {
    const u = d.us, sg = u.signal || {};
  if (sg.error) $("u-sig").innerHTML = `<div class="empty">${esc(sg.error)}</div>`;
  else if (sg.qqq != null) {
    const above = sg.qqq >= sg.ma200;
    $("u-sig").innerHTML = `
      <div class="row small"><span class="mut">QQQ / 200일선</span><span>${usd(sg.qqq)} / ${usd(sg.ma200)} ${above ? "🟢 위" : "🔴 아래 → 현금"}</span></div>
      <div class="row small" style="margin-top:6px"><span class="mut">최근 20일 변동성</span><span>${(sg.vol * 100).toFixed(1)}%</span></div>
      <div class="row small" style="margin-top:6px"><span class="mut">목표 레버리지</span><span><b>${sg.lev.toFixed(2)}배</b> = ${u.symbol} ${(sg.weight * 100).toFixed(0)}%</span></div>
      <div class="gauge"><i style="width:${(sg.weight * 100).toFixed(0)}%"></i></div>
      <div class="tiny mut">0배(현금) ─ 최대 2배(${u.symbol} 67%) · 차이 5%p 이상일 때만 주 1회 조정</div>`;
    line("q-chart", sg.series.map(x => x[0].slice(5)), [
      {data: sg.series.map(x => x[1]), color: TC.txt, label: "QQQ"},
      {data: sg.series.map(x => (sg.ma_series.find(m => m[0] === x[0]) || [])[1] ?? null), color: "#f5a524", dash: [4, 3], label: "200일선"}]);
  }
  const sx = (x, nm, desc) => { const xt = x ? x.trades : [], xv = x ? (x.pos ? x.pos.cost : x.cash) : 0;
    return `<div class="name" style="margin-top:14px">${nm}</div><div class="small mut" style="line-height:1.6">${desc}</div>` + (!x ? `<div class="empty">아직 기록 없음 (다음 거래일부터 기록)</div>` :
    `<div class="mid" style="margin-top:10px">${usd(xv)} <span class="${cls(xv - x.capital)}">${pct(xv / x.capital - 1, 1)}</span></div>
     <div class="tiny mut">${x.days.length}일 확인 · ${xt.length}번 매매 · 이긴 횟수 ${xt.filter(t => t.ret > 0).length}${x.pos ? ` · 지금 ${esc(x.pos.sym)} ${usd(x.pos.px)}에 가상 보유 중` : ""}</div>
     ${xt.slice(-10).reverse().map(t => `<div class="item small row"><span>${esc(t.day)} ${esc(t.sym)} <span class="mut">신호 ${pct(t.sig, 1)}</span></span><span>${usd(t.in)} → ${usd(t.out)} <b class="${cls(t.ret)}">${pct(t.ret, 2)}</b></span></div>`).join("")}`); };
  $("u-soxl").innerHTML = `<div class="small mut" style="line-height:1.6">두 방법 모두 과거 시험에서 효과가 확실하지 않아 가짜 돈으로만 지켜보는 중이에요. 밤을 넘기지 않고 그날 미국 장이 끝나기 5분 전에 반드시 팔아요.</div>`
    + sx((d.soxl || {}).open30, "① 첫 30분", "미국 장이 열리고 30분 동안 2% 넘게 오르면 SOXL을 사요.")
    + sx((d.soxl || {}).korea, "② 한국 → 미국", "삼성전자·하이닉스가 장중 평균 2% 넘게 오르면 SOXL, 2% 넘게 내리면 SOXS(거꾸로 움직이는 상품)를 오후 3시 41분에 사요.");
  };
  if (D && !D.viewer) window.ownRender(D);
})();
