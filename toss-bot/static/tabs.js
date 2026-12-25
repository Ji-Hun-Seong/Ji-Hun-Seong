// 아래 메뉴는 5개: 홈 · 종목 · 자동매매 · 배움 · 내 계좌. 발굴·실시간·일정은 '종목' 위쪽 줄, 운용사는 '자동매매', 연습은 '배움' 위쪽 줄에서
// 홈에는 지금 확인할 것만: 세계 시장 · 장 요약 · 내 계좌 · 자동매매 · 관심 종목 · 지금 볼 만한 종목 · 오늘 할 일. 나머지 카드는 아래에서 각 탭으로 옮김
(function () {
  const G = {chart: [["chart", "종목"], ["pick", "발굴"], ["scan", "실시간"], ["cal", "일정"]], mkt: [["mkt", "매매"], ["am", "운용사"]], learn: [["learn", "배우기"], ["play", "연습"]]};
  const nav = document.querySelector("nav"), btn = t => nav.querySelector(`button[data-t="${t}"]`), el = id => document.getElementById(id);

  // 새 화면 '일정'·'연습' (아래 메뉴 버튼은 숨기고 위쪽 줄에서만 씀)
  function page(t, ids) {
    const sec = document.createElement("section"); sec.id = "t-" + t; el("t-home").after(sec);
    ids.forEach(id => el(id) && sec.append(el(id)));
    btn("chart").parentNode.insertAdjacentHTML("beforeend", `<button data-t="${t}"></button>`);
    const b = btn(t);
    b.onclick = () => { nav.querySelectorAll("button").forEach(x => x.classList.toggle("act", x === b)); document.querySelectorAll("section").forEach(s => s.classList.toggle("act", s === sec)); try { localStorage.setItem("tab", t); } catch (e) {} mktSync(); window.scrollTo(0, 0); };
  }
  page("cal", ["hm-c", "h-div"]);
  page("play", ["h-study", "hm-p", "hm-mk", "h-iron"]);

  // 오늘 할 일은 홈 카드들과 한 묶음으로
  const todo = el("h-todo")?.closest(".card"), left = document.querySelector("#hm .hL");
  if (todo && left) { todo.id = "hm-t"; left.append(todo); }

  // 시장 움직임 → 실시간
  const mv = el("hm-m");
  if (mv && el("n-live")) { el("n-live").before(mv); mv.addEventListener("click", e => { const c = e.target.closest("[data-c]"); if (c) openStock(c.dataset.c); }); }

  // 긴급 정지·최근 공시 → 자동매매, 9:1 비중 → 내 계좌
  const stop = el("stopCard"), det = el("h-det")?.closest(".card"), mix = el("h-mix");
  if (mix) el("a-log").before(mix);
  function place() {
    const sec = el("t-" + MKT);
    if (stop && stop.parentNode !== sec) sec.prepend(stop);
    if (det && det.parentNode !== el("t-kr")) el("t-kr").append(det);
  }
  place(); el("mktBtn").addEventListener("click", place);
  const back = (s, t, l) => { const b = document.querySelector(`#t-${s} .back`); if (b) { b.textContent = "‹ " + l; b.setAttribute("onclick", `goTab('${t}')`); } };
  back("det", "mkt", "자동매매"); back("div", "cal", "일정");
  if (btn("learn")) btn("mkt").after(btn("learn"));
  document.head.insertAdjacentHTML("beforeend", `<style>
nav button[data-t="pick"],nav button[data-t="scan"],nav button[data-t="am"],nav button[data-t="cal"],nav button[data-t="play"]{display:none!important}
#hm-g,#hm-n{display:none!important}#hm-i{order:1}#hm-z,#hm-e{order:2}#hm-a{order:3}#hm-b{order:4}#hm-w{order:5}#hm-s{order:6}#hm-t{order:7}
#t-scan>#hm-m{margin-bottom:12px}
nav button.gact{color:var(--txt)}nav button.gact svg{stroke-width:2.2}
@media(max-width:1023px){nav button{font-size:11.5px!important}}
#subnav{display:flex;gap:4px;margin:0 0 12px}#subnav[hidden]{display:none}
#subnav button{border:0;background:transparent;color:var(--sub);font:inherit;font-size:15px;font-weight:700;padding:9px 16px;border-radius:99px;cursor:pointer}
#subnav button.act{background:var(--card);color:var(--txt)}
@media(min-width:1024px){nav button.gact{background:var(--line)}#subnav{max-width:1180px;margin-left:auto;margin-right:auto}}
</style>`);
  const bar = document.createElement("div"); bar.id = "subnav"; bar.setAttribute("data-noswipe", "");
  (document.getElementById("tick") || document.querySelector("header")).after(bar);
  function sync() {
    const t = nav.querySelector("button.act")?.dataset.t, g = Object.keys(G).find(k => G[k].some(x => x[0] === t));
    nav.querySelectorAll("button[data-t]").forEach(b => b.classList.toggle("gact", b.dataset.t === g && t !== g));
    const L = g ? G[g].filter(([k]) => btn(k)) : [];
    bar.hidden = L.length < 2;
    bar.innerHTML = L.map(([k, l]) => `<button data-sub="${k}" class="${k === t ? "act" : ""}">${l}</button>`).join("");
  }
  bar.onclick = e => { const b = e.target.closest("[data-sub]"); if (b) { btn(b.dataset.sub).click(); window.scrollTo(0, 0); } };
  new MutationObserver(sync).observe(nav, {attributes: true, subtree: true, attributeFilter: ["class"]});
  sync();
  try { const t = localStorage.getItem("tab"); if (t === "cal" || t === "play") btn(t).click(); else if (t === "scan") btn(t).click(); } catch (e) {}
})();
