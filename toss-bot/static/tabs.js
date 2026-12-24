// 아래 메뉴는 5개: 홈 · 종목 · 자동매매 · 배움 · 내 계좌. 발굴·실시간은 '종목' 위쪽 줄, 운용사는 '자동매매' 위쪽 줄에서
(function () {
  const G = {chart: [["chart", "종목"], ["pick", "발굴"], ["scan", "실시간"]], mkt: [["mkt", "매매"], ["am", "운용사"]]};
  const nav = document.querySelector("nav"), btn = t => nav.querySelector(`button[data-t="${t}"]`);
  if (btn("learn")) btn("mkt").after(btn("learn"));
  document.head.insertAdjacentHTML("beforeend", `<style>
nav button[data-t="pick"],nav button[data-t="scan"],nav button[data-t="am"]{display:none!important}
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
})();
