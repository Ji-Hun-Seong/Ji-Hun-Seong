// 나란히 비교 — 종목 화면에서 비슷한 회사와 값·성적·주가를 한눈에 (api/screen, api/mini)
(function () {
  if (typeof UI === "undefined" || !UI.stock) return;
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c])), sg = (v, d = 1) => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(d) + "%";
  const J = async u => { const r = await fetch(u); if (!r.ok) throw 0; return r.json(); }, eok = v => v >= 1e4 ? (v / 1e4).toLocaleString("ko-KR", {maximumFractionDigits: v >= 1e6 ? 0 : 1}) + "조원" : Math.round(v).toLocaleString("ko-KR") + "억원";
  const last = s => { const c = s.charCodeAt(s.length - 1); return c >= 0xAC00 && c <= 0xD7A3 ? (c - 0xAC00) % 28 > 0 : /[LMNR013678]$/i.test(s); }, ga = s => s + (last(s) ? "이" : "가");
  // [이름, 키, 어느 쪽이 좋은가(1 높을수록, -1 낮을수록, 0 없음), 표시]
  const ROW = [["회사 값(시가총액)", "cap", 0, eok], ["번 돈의 몇 배인가(PER)", "per", -1, v => v + "배"], ["가진 재산의 몇 배인가(PBR)", "pbr", -1, v => v + "배"], ["내 돈 100원으로 번 돈(ROE)", "roe", 1, v => v + "원"], ["매출 증가", "rg", 1, sg], ["영업이익 증가", "og", 1, v => sg(v, 0)],
    ["내 돈 100원에 남의 돈(부채비율)", "dr", -1, v => v + "원"], ["하루에 흔들리는 폭", "lv", -1, v => v + "%"], ["한 달 주가", "r20", 1, sg], ["1년 주가", "r250", 1, sg], ["우리 점수", "sc", 1, v => Math.round(v) + "점"]];
  let D = null, cur = null; const MN = {};
  document.head.insertAdjacentHTML("beforeend", `<style>
#sd-cmp .cx{display:flex;gap:6px;flex-wrap:wrap;margin:12px 0}#sd-cmp .cx button{border:0;border-radius:99px;background:var(--bg);color:var(--txt);font:inherit;font-size:13.5px;font-weight:600;padding:8px 13px;cursor:pointer}#sd-cmp .cx button.act{background:var(--ink);color:var(--ink-fg)}
#sd-cmp .cs{position:relative}#sd-cmp .cs input{width:100%;box-sizing:border-box;border:0;border-radius:12px;background:var(--bg);color:var(--txt);font:inherit;font-size:15px;padding:12px 14px}#sd-cmp .cl{position:absolute;z-index:5;left:0;right:0;top:calc(100% + 4px);background:var(--card);border-radius:12px;box-shadow:0 8px 28px rgba(0,0,0,.22);overflow:hidden}#sd-cmp .cl button{display:flex;justify-content:space-between;width:100%;border:0;background:none;color:var(--txt);font:inherit;font-size:14.5px;padding:12px 14px;text-align:left;cursor:pointer}#sd-cmp .cl button:hover{background:var(--bg)}
#sd-cmp table{width:100%;border-collapse:collapse;table-layout:fixed;margin-top:14px}#sd-cmp th,#sd-cmp td{padding:11px 0;border-bottom:1px solid var(--line);font-size:14.5px;text-align:right;font-variant-numeric:tabular-nums;font-weight:500;overflow-wrap:anywhere}#sd-cmp th:first-child,#sd-cmp td:first-child{text-align:left;color:var(--sub);width:42%;font-size:13.5px;padding-right:8px;word-break:keep-all}#sd-cmp td.w{font-weight:800}#sd-cmp td.l{color:var(--sub)}#sd-cmp th{font-weight:700;vertical-align:bottom}#sd-cmp th i,#sd-cmp .kx i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;vertical-align:1px}
#sd-cmp ul{margin:14px 0 0;padding:0;list-style:none;display:grid;gap:6px}#sd-cmp li{font-size:15px;line-height:1.55}#sd-cmp svg{display:block;width:100%;height:auto;margin-top:16px;overflow:visible}</style>`);
  const C = ["#2a78d6", "#eb6834"], row = c => D.rows.find(r => r.c === c);
  function peers(a) { const t = a.t || []; return D.rows.filter(r => r.c !== a.c && r.cap && t.length && (r.t || [])[0] === t[0]).sort((x, y) => Math.abs(Math.log(x.cap / a.cap)) - Math.abs(Math.log(y.cap / a.cap))).slice(0, 4); }
  function say(a, b) {
    const O = [], w = (k, d, min) => { const x = a[k], y = b[k]; if (x == null || y == null || k === "per" && (x <= 0 || y <= 0) || Math.abs(x - y) < min) return null; return (x - y) * d > 0 ? a : b; }; let z;
    if (z = w("per", -1, Math.max(.3, Math.min(a.per || 9, b.per || 9) * .1))) O.push(`버는 돈에 비하면 <b>${esc(ga(z.n))}</b> 더 쌉니다.`); if (z = w("roe", 1, 2)) O.push(`같은 돈으로 버는 힘은 <b>${esc(ga(z.n))}</b> 더 셉니다.`);
    if (z = w("rg", 1, 3)) O.push(`매출은 <b>${esc(ga(z.n))}</b> 더 ${z.rg > 0 ? "빨리 늘었습니다" : "덜 줄었습니다"}.`); if (z = w("lv", -1, .3)) O.push(`주가는 <b>${esc(ga(z.n))}</b> 덜 흔들립니다.`); return O;
  }
  function chart(A, B, a, b) {
    const n = Math.min(A.length, B.length); if (n < 10) return ""; const X = [A, B].map(v => { const s = v.slice(-n); return s.map(p => (p / s[0] - 1) * 100); }), W = 600, H = 190, all = X.flat(), hi = Math.max(0, ...all), lo = Math.min(0, ...all), y = v => 10 + (hi - v) / ((hi - lo) || 1) * (H - 20), x = i => i / (n - 1) * (W - 78);
    let e = X.map(s => y(s[n - 1])); if (Math.abs(e[0] - e[1]) < 20) { const m = (e[0] + e[1]) / 2, s = e[0] <= e[1] ? -10 : 10; e = [m + s, m - s]; }
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="최근 석 달 주가 비교"><line x1="0" x2="${W - 78}" y1="${y(0)}" y2="${y(0)}" stroke="var(--line)" stroke-width="1.5"/>${X.map((s, k) => `<polyline fill="none" stroke="${C[k]}" stroke-width="2.5" stroke-linejoin="round" points="${s.map((v, i) => x(i).toFixed(1) + "," + y(v).toFixed(1)).join(" ")}"/><text x="${W - 70}" y="${e[k] + 6}" font-size="17" font-weight="700" fill="var(--txt)">${sg(s[n - 1])}</text>`).join("")}</svg><p class="s2 kx" style="margin:4px 0 0"><i style="background:${C[0]}"></i>${esc(a.n)} &nbsp; <i style="background:${C[1]}"></i>${esc(b.n)} · 최근 ${n}거래일</p>`;
  }
  async function draw(a, c) {
    const box = $("sd-cmp"); if (!box) return; const P = peers(a), b = row(c) || P[0]; cur = b && b.c;
    const chips = P.concat(b && !P.includes(b) ? [b] : []);
    box.innerHTML = `<div class="card"><h2>다른 회사와 비교</h2>${chips.length ? `<div class="cx">${chips.map(p => `<button data-c="${p.c}" class="${p === b ? "act" : ""}">${esc(p.n)}</button>`).join("")}</div>` : `<p class="s2">비교할 회사 이름을 넣어 보세요.</p>`}<div class="cs"><input placeholder="다른 회사 이름으로 찾기" aria-label="비교할 회사 찾기"><div class="cl" hidden></div></div>
      ${b ? `<div id="cmp-g"></div><ul>${say(a, b).map(t => `<li>${t}</li>`).join("")}</ul><table><tr><th></th><th><i style="background:${C[0]}"></i>${esc(a.n)}</th><th><i style="background:${C[1]}"></i>${esc(b.n)}</th></tr>${ROW.filter(r => a[r[1]] != null || b[r[1]] != null).map(([n, k, d, f]) => { const x = a[k], y = b[k], win = !d || x == null || y == null || x === y ? 0 : (x - y) * d > 0 ? 1 : 2; return `<tr><td>${n}</td><td class="${win === 1 ? "w" : win ? "l" : ""}">${x == null ? "-" : f(x)}</td><td class="${win === 2 ? "w" : win ? "l" : ""}">${y == null ? "-" : f(y)}</td></tr>`; }).join("")}</table><p class="s2" style="margin:12px 0 0">굵은 글씨가 더 나은 쪽입니다. ${esc(D.date)} 종가와 최근 네 분기 실적으로 계산해서, 화면 맨 위의 PER(네이버 기준)과 조금 다를 수 있습니다. 하는 일이 다른 회사끼리는 숫자만으로 견주기 어렵습니다.</p>` : ""}</div>`;
    box.onclick = e => { const t = e.target.closest("[data-c]"); if (t) draw(a, t.dataset.c); };
    const i = box.querySelector("input"), l = box.querySelector(".cl"); i.oninput = () => { const q = i.value.trim().toLowerCase(), R = q ? D.rows.filter(r => r.c !== a.c && (r.n.toLowerCase().includes(q) || r.c.startsWith(q))).sort((x, y) => (y.n.toLowerCase().startsWith(q) - x.n.toLowerCase().startsWith(q)) || (y.cap || 0) - (x.cap || 0)).slice(0, 6) : []; l.hidden = !R.length; l.innerHTML = R.map(r => `<button data-c="${r.c}"><span>${esc(r.n)}</span><span class="tiny mut">${r.m}</span></button>`).join(""); };
    if (!b) return; try { const [x, y] = await Promise.all([a.c, b.c].map(async k => MN[k] = MN[k] || (await J("api/mini?q=" + k)).closes)); if (cur === b.c && $("cmp-g") && SD.last && SD.last.code === a.c) $("cmp-g").innerHTML = chart(x, y, a, b); } catch (e) {}
  }
  // PC: 두 칸 가운데 짧은 쪽에 놓음 (휴대폰은 한 줄이라 그대로)
  function place() {
    const b = $("sd-cmp"), L = document.querySelector("#t-chart .sdc.l"), R = document.querySelector("#t-chart .sdc.r"); if (!b || !L || !R || innerWidth < 1024 || !b.offsetHeight) return;
    const h = c => c.offsetHeight - (c.contains(b) ? b.offsetHeight : 0), left = h(L) < h(R); if (left && !L.contains(b)) L.append(b); else if (!left && !R.contains(b)) $("sd-desc") ? $("sd-desc").before(b) : R.append(b);
  }
  async function card(s) {
    if (s.us || !/^\w{6}$/.test(s.code || "")) return; const c0 = $("sd-co"); if (!c0) return; let b = $("sd-cmp"); if (!b) { b = document.createElement("div"); b.id = "sd-cmp"; b.style.order = 3; $("sd-desc") ? $("sd-desc").before(b) : c0.after(b); }
    if (b.dataset.for === s.code && b.innerHTML) return; b.dataset.for = s.code; b.innerHTML = "";
    if (!D) try { D = await J("api/screen"); } catch (e) { b.dataset.for = ""; return; } if (!SD.last || SD.last.code !== s.code) return; const a = row(s.code); if (a) { draw(a); place(); setTimeout(place, 2500); }
  }
  const st0 = UI.stock; UI.stock = a => { st0(a); try { card(a); } catch (e) {} };
})();