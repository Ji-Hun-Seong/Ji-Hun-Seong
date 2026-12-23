// 홈 배치 — 넓은 화면: 왼쪽은 시장, 오른쪽은 내 돈·일정·놀이. 휴대폰: 한 줄로, 자주 보는 것부터
(function () {
  const H = $("hm"); if (!H) return; const by = id => $("hm-" + id), L = document.createElement("div"), R = document.createElement("div"); L.className = "hL"; R.className = "hR";
  const h2 = id => { const e = by(id); return e ? e.textContent : ""; }, all = [...H.children], right = new Set(["hm-a", "hm-b", "hm-c", "hm-p"]);
  all.forEach(c => (right.has(c.id) ? R : L).append(c)); H.append(L, R);
  document.head.insertAdjacentHTML("beforeend", `<style>
.hL,.hR{display:contents}#hm-i{order:1}#hm-a{order:2}#hm-b{order:3}#hm-g{order:4}#hm-s{order:5}#hm-m{order:6}#hm-n{order:7}#hm-c{order:8}#hm-p{order:9}
@media(min-width:1180px){#hm.hm{display:grid;grid-template-columns:minmax(0,1fr) 372px;gap:14px;align-items:start}.hL,.hR{display:grid;gap:14px;min-width:0;grid-template-columns:minmax(0,1fr)}.hL>.card,.hR>.card{grid-column:auto;min-width:0}.hR .card h2{font-size:16px}#h-rest{margin-top:14px}}
</style>`);
})();