// 배움 › DART 보고서 읽는 지도 — 본문은 dart-data.js, 실제 재무제표는 api/fin (배움 화면 안에서 그림)
(function () {
  const G = window.DG, ST = window.DG_ST, M = {}; G.forEach((x, i) => { x.i = i; M[x.id] = x; });
  document.head.insertAdjacentHTML("beforeend", `<style>
.dg{--c:var(--ac)}.dg h1{font-size:26px;font-weight:800;letter-spacing:-.04em;line-height:1.32;margin:4px 0 10px;display:block}
.dg-hero{background:linear-gradient(140deg,color-mix(in srgb,#2a78d6 15%,var(--card)),var(--card) 60%)!important}.dg-hero p{color:var(--sub2);font-size:15px;line-height:1.7;margin:0 0 14px}
.dg-bar{height:8px;border-radius:9px;background:var(--line);overflow:hidden}.dg-bar i{display:block;height:100%;background:#2a78d6;border-radius:9px}
.dg-cta{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}.dg-cta button,.dg-go button{border:0;border-radius:13px;padding:13px 18px;font-size:15px;font-weight:700;cursor:pointer;background:var(--ink);color:var(--ink-fg)}.dg-cta button+button{background:var(--bg);color:var(--txt)}
.dg-map{position:relative}.dg-st{position:relative;padding:0 0 26px 54px}.dg-st:last-child{padding-bottom:0}.dg-st::before{content:"";position:absolute;left:18px;top:38px;bottom:-2px;width:4px;border-radius:4px;background:color-mix(in srgb,var(--c) 34%,var(--line))}.dg-st:last-child::before{display:none}
.dg-no{position:absolute;left:0;top:0;width:40px;height:40px;border-radius:50%;display:grid;place-items:center;background:var(--c);color:#fff;font-weight:800;font-size:16px}
.dg-st h3{font-size:17.5px;font-weight:800;letter-spacing:-.03em;margin:0}.dg-st h3+span{display:block;color:var(--sub);font-size:13.5px;margin:3px 0 10px}
.dg-ls{display:flex;flex-wrap:wrap;gap:7px}.dg-ls button{border:1.5px solid var(--line);background:var(--card);color:var(--txt);border-radius:12px;padding:9px 13px;font-size:14px;font-weight:600;line-height:1.35;text-align:left;cursor:pointer}.dg-ls button:hover{border-color:var(--c)}.dg-ls button.rd{background:color-mix(in srgb,var(--c) 11%,var(--card));border-color:color-mix(in srgb,var(--c) 32%,var(--line))}
.dg-pg{max-width:720px;margin:0 auto}.dg-pg .card{padding:24px}.dg-tag{display:inline-block;color:var(--c);font-size:13px;font-weight:700}.dg-one{font-size:18px;line-height:1.6;font-weight:600;letter-spacing:-.02em}
.dg-sec{padding-top:20px;margin-top:20px;border-top:1px solid var(--line)}.dg-sec h2{font-size:15.5px!important;margin:0 0 10px!important}.dg-sec p,.dg-sec li{font-size:15.5px;line-height:1.75}.dg-sec p{margin:0 0 8px}.dg-sec ol,.dg-sec ul{margin:0;padding-left:22px}.dg-sec li{margin-bottom:8px;padding-left:3px}.dg-sec ol li::marker{color:var(--c);font-weight:800}
.dg-w{background:var(--bg);border-radius:13px;padding:14px 16px;font-size:14.5px;line-height:1.65;margin-top:18px}.dg-w b{display:block;font-size:12.5px;color:var(--sub);margin-bottom:3px}
.dg-bx{border-radius:15px;padding:17px 18px;font-size:15px;line-height:1.75;margin-top:18px}.dg-bx b{display:block;font-size:14px;margin-bottom:5px}.dg-ex{background:color-mix(in srgb,#2a78d6 10%,var(--card))}.dg-pro{background:color-mix(in srgb,#c0392b 9%,var(--card))}.dg-ho{background:color-mix(in srgb,#f2c230 16%,var(--card))}
.dg-pic{margin:20px 0 4px}.dg-pic .cap{color:var(--sub);font-size:13px;margin-top:8px}
.dg-tb{border:1px solid var(--line);border-radius:14px;overflow:hidden}.dg-tb div{display:grid;grid-template-columns:minmax(104px,36%) 1fr;gap:12px;padding:12px 15px;font-size:14.5px;line-height:1.55;border-top:1px solid var(--line)}.dg-tb div:first-child{border:0}.dg-tb b{font-weight:700}.dg-tb b,.dg-tb span{min-width:0;overflow-wrap:anywhere}.dg-tb span{color:var(--sub2)}
.dg-toc{display:grid;gap:6px}.dg-toc div{display:grid;grid-template-columns:38px 1fr auto;gap:10px;align-items:center;border-radius:12px;padding:11px 13px;background:var(--bg)}.dg-toc div.h{background:color-mix(in srgb,var(--c) 15%,var(--card))}.dg-toc i{font-style:normal;font-weight:800;color:var(--c);font-size:14px}.dg-toc b{display:block;font-size:14.5px}.dg-toc span{color:var(--sub);font-size:13px}.dg-toc em{display:flex;gap:4px}.dg-toc em u{width:8px;height:8px;border-radius:50%;background:var(--line)}.dg-toc em u.o{background:var(--c)}
.dg-sp{display:grid;gap:8px}.dg-sp div{display:grid;grid-template-columns:46px 1fr;gap:12px;align-items:center;background:var(--bg);border-radius:12px;padding:11px 13px}.dg-sp i{font-style:normal;text-align:center;font-weight:800;color:var(--c);font-size:14px}.dg-sp b{display:block;font-size:14.5px;line-height:1.5}.dg-sp span{color:var(--sub);font-size:13.5px;line-height:1.5}
.dg-fl{display:grid;gap:7px}.dg-fl div{display:grid;grid-template-columns:minmax(96px,34%) 1fr 54px;gap:10px;align-items:center;font-size:14px;line-height:1.4}.dg-fl u{display:block;height:26px;position:relative;text-decoration:none}.dg-fl u i{position:absolute;top:0;bottom:0;border-radius:6px;background:var(--c)}.dg-fl .m u i{background:#c9ced6}.dg-fl .m{color:var(--sub2)}.dg-fl b{text-align:right;font-variant-numeric:tabular-nums}.dg-fl .t{font-weight:800}
.dg-2{display:grid;grid-template-columns:1fr 1fr;gap:8px}.dg-2>div{display:flex;flex-direction:column;gap:5px;height:330px}.dg-2 h4{font-size:13px;color:var(--sub);margin:0;text-align:center;font-weight:600}.dg-2 p{margin:0;border-radius:10px;padding:4px 10px;display:flex;justify-content:space-between;align-items:center;font-size:13.5px;line-height:1.3;min-height:30px;background:color-mix(in srgb,var(--c) 17%,var(--card))}.dg-2>div+div p{background:color-mix(in srgb,#eb6834 18%,var(--card))}.dg-2>div+div p:last-child{background:color-mix(in srgb,#f2c230 30%,var(--card))}
.dg-3{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.dg-3 div{text-align:center;border-radius:14px;background:var(--bg);padding:16px 6px}.dg-3 b{display:block;font-size:14px}.dg-3 strong{display:block;font-size:22px;margin:6px 0 3px;font-variant-numeric:tabular-nums}.dg-3 span{color:var(--sub);font-size:12.5px}.pls{color:#0b8f5a}.mns{color:#c9501a}
.dg-sg{display:grid;gap:7px}.dg-sg div{display:grid;grid-template-columns:repeat(3,30px) 1fr;gap:6px;align-items:center;background:var(--bg);border-radius:12px;padding:10px 12px}.dg-sg i{font-style:normal;width:28px;height:28px;border-radius:8px;display:grid;place-items:center;font-weight:800;background:var(--card)}.dg-sg p{margin:0 0 0 6px;font-size:13.5px;line-height:1.45;color:var(--sub2)}.dg-sg p b{display:block;color:var(--txt);font-size:14.5px}.dg-sg .hd{background:none;padding:0 12px;font-size:12px;color:var(--sub);text-align:center}
.dg-lp{display:grid;gap:8px}.dg-lp div{display:grid;grid-template-columns:18px 76px 1fr;gap:12px;align-items:center;background:var(--bg);border-radius:12px;padding:13px 15px;font-size:14.5px;line-height:1.5}.dg-lp i{width:16px;height:16px;border-radius:50%}.dg-lp .g i{background:#1baf7a}.dg-lp .y i{background:#f2b730}.dg-lp .r i{background:#e5484d}
.dg-fm{background:var(--bg);border-radius:13px;padding:16px;font-size:15px;font-weight:600;line-height:1.75}
.dg-ev .bt,.dg-pk{display:flex;flex-wrap:wrap;gap:7px;margin-bottom:12px}.dg-ev .bt button,.dg-pk button,.dg-tabs button{border:0;border-radius:99px;padding:10px 14px;font-size:14px;font-weight:600;background:var(--bg);color:var(--txt);cursor:pointer}.dg-ev .bt button.on,.dg-tabs button.on{background:var(--ink);color:var(--ink-fg)}
.dg-e3{display:grid;gap:8px}.dg-e3 div{border-radius:14px;background:var(--bg);padding:14px 15px;font-size:14.5px;line-height:1.6;opacity:.6}.dg-e3 div.on{opacity:1;background:color-mix(in srgb,var(--c) 14%,var(--card))}.dg-e3 b{display:block;font-size:13px;color:var(--sub);margin-bottom:2px}
.dg-nx{display:flex;gap:10px;margin:4px 0 14px}.dg-nx button{flex:1;border:0;border-radius:14px;padding:15px;font-size:15px;font-weight:700;background:var(--card);color:var(--txt);cursor:pointer}.dg-nx button.p{background:var(--ink);color:var(--ink-fg)}
.dg-f{display:flex;gap:8px}.dg-f input{flex:1;min-width:0;height:50px;border:0;border-radius:14px;background:var(--bg);color:var(--txt);padding:0 16px;font-size:16px;outline:0}.dg-f input:focus{box-shadow:0 0 0 2px var(--ac)}.dg-f button{border:0;border-radius:14px;padding:0 18px;font-size:15px;font-weight:700;background:var(--ink);color:var(--ink-fg);cursor:pointer}
.dg-pk{margin:12px 0 0}.dg-tabs{display:flex;gap:7px;flex-wrap:wrap;margin:0 0 6px}
.dg-row{border-top:1px solid var(--line)}.dg-row summary{list-style:none;color:var(--txt);display:grid;grid-template-columns:1fr auto auto;gap:4px 14px;align-items:center;padding:13px 2px;cursor:pointer;font-size:14.5px;line-height:1.4}.dg-row summary::-webkit-details-marker{display:none}.dg-row b{font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap}.dg-row em{font-style:normal;color:var(--sub);font-size:13px;text-align:right;min-width:62px;font-variant-numeric:tabular-nums}.dg-row p{margin:0 0 14px;background:var(--bg);border-radius:12px;padding:13px 15px;font-size:14.5px;line-height:1.7}.dg-row p button{border:0;background:none;color:var(--ac);font-weight:700;font-size:14px;padding:0;cursor:pointer}.dg-row summary>span::after{content:"?";display:inline-grid;place-items:center;width:17px;height:17px;border-radius:50%;background:var(--bg);color:var(--sub);font-size:11px;margin-left:6px;vertical-align:1px}
.dg-say{display:grid;gap:9px;counter-reset:s}.dg-say div{background:var(--bg);border-radius:13px;padding:14px 16px;font-size:15px;line-height:1.7}.dg-say b.q{display:block;font-size:13.5px;color:var(--sub);margin-bottom:2px}
@media(min-width:760px){.dg-e3{grid-template-columns:repeat(3,1fr)}.dg-fl div{font-size:15px}}
</style>`);
  const sec = () => document.getElementById("t-learn");
  let RD = new Set(); try { RD = new Set(JSON.parse(localStorage.getItem("dg-read") || "[]")); } catch (e) {}
  const save = () => { try { localStorage.setItem("dg-read", JSON.stringify([...RD])); } catch (e) {} };
  const sg = v => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toLocaleString("ko-KR");
  const EV = [
    ["외상으로 10만원어치 팔기", ["매출 +10만, 재료값 −4만. 이익 6만이 늘어요(세금은 빼고 생각).", "받을 돈 +10만, 팥 −4만. 자본(이익잉여금) +6만.", "아직 돈을 안 받아서 현금은 그대로예요."], [1, 1, 0]],
    ["외상값 10만원 받기", ["이미 판 날에 매출로 적었어요. 그래서 바뀌지 않아요.", "받을 돈 −10만, 현금 +10만. 합계는 그대로예요.", "영업활동 +10만"], [0, 1, 1]],
    ["붕어빵 틀 50만원에 사기", ["산 날에는 비용이 아니에요. 쓰면서 해마다 10만씩 적어요.", "현금 −50만, 틀 +50만. 합계는 그대로예요.", "투자활동 −50만"], [0, 1, 1]],
    ["틀 감가상각 10만원", ["비용 +10만이라 이익이 10만 줄어요.", "틀 −10만, 자본 −10만", "돈이 나간 것이 아니라서 현금은 그대로예요. 순이익에 다시 더해 줘요."], [1, 1, 0]],
    ["삼촌에게 50만원 빌리기", ["빌린 돈은 번 돈이 아니에요. 그대로예요.", "현금 +50만, 부채 +50만", "재무활동 +50만"], [0, 1, 1]],
    ["잔칫집에서 10만원 미리 받기", ["붕어빵을 아직 안 줬으니 매출이 아니에요.", "현금 +10만, 계약부채 +10만", "영업활동 +10만"], [0, 1, 1]],
    ["배당 20만원 주기", ["배당은 비용이 아니에요. 이익은 그대로예요.", "현금 −20만, 자본(이익잉여금) −20만", "보통 재무활동 −20만"], [0, 1, 1]],
    ["팥 5만원어치 상해서 버리기", ["손실 5만. 이익이 줄어요.", "재고 −5만, 자본 −5만", "살 때 이미 돈을 냈으니 지금은 현금이 그대로예요."], [1, 1, 0]]];
  function pic(p) {
    if (!p) return ""; const [t, d, cap] = p; let h = "";
    if (t === "tbl") h = `<div class="dg-tb">${d.map(r => `<div><b>${esc(r[0])}</b><span>${esc(r[1])}</span></div>`).join("")}</div>`;
    else if (t === "toc") h = `<div class="dg-toc">${d.map(r => `<div class="${r[3] > 2 ? "h" : ""}"><i>${r[0]}</i><p style="margin:0"><b>${esc(r[1])}</b><span>${esc(r[2])}</span></p><em aria-label="먼저 볼 정도 ${r[3]}/3">${[1, 2, 3].map(n => `<u class="${n <= r[3] ? "o" : ""}"></u>`).join("")}</em></div>`).join("")}</div>`;
    else if (t === "steps") h = `<div class="dg-sp">${d.map(r => `<div><i>${esc(r[0])}</i><p style="margin:0"><b>${esc(r[1])}</b>${r[2] ? `<span>${esc(r[2])}</span>` : ""}</p></div>`).join("")}</div>`;
    else if (t === "fall") { let z = 0; const mx = Math.max(...d.map(r => z = r.length > 2 ? r[1] : z + r[1])); let at = 0; h = `<div class="dg-fl">${d.map(r => { const tot = r.length > 2; let a, b; if (tot) { a = 0; b = r[1]; at = r[1]; } else { a = Math.min(at, at + r[1]); b = Math.max(at, at + r[1]); at += r[1]; } const k = 100 / Math.max(mx, 1) * .98; return `<div class="${tot ? "t" : "m"}"><span>${esc(r[0])}</span><u><i style="left:${a * k}%;width:${Math.max(1, (b - a) * k)}%"></i></u><b>${tot ? r[1] : sg(r[1])}</b></div>`; }).join("")}</div><div class="cap">단위: 만원</div>`; }
    else if (t === "box") { const c = L => L.map(r => `<p style="flex:${r[1]} 1 0"><span>${esc(r[0])}</span><b>${r[1]}</b></p>`).join(""); h = `<div class="dg-2"><div><h4>가진 것 = 자산 210</h4>${c(d)}</div><div><h4>어디서 온 돈 = 210</h4>${c(p[2])}</div></div><div class="cap">단위: 만원. 칸의 높이가 금액이에요.</div>`; return `<div class="dg-pic">${h}</div>`; }
    else if (t === "cf") h = `<div class="dg-3">${d.map(r => `<div><b>${r[0]}활동</b><strong class="${r[2] > 0 ? "pls" : "mns"}">${sg(r[2])}</strong><span>${esc(r[1])}</span></div>`).join("")}</div><div class="cap">더하면 +145만원. 돈통에 남은 돈이에요.</div>`;
    else if (t === "sign") h = `<div class="dg-sg"><div class="hd"><span>영업</span><span>투자</span><span>재무</span><span></span></div>${d.map(r => `<div>${[0, 1, 2].map(i => `<i class="${r[i] === "+" ? "pls" : "mns"}">${r[i]}</i>`).join("")}<p><b>${esc(r[3])}</b>${esc(r[4])}</p></div>`).join("")}</div>`;
    else if (t === "lamp") h = `<div class="dg-lp">${d.map(r => `<div class="${r[0]}"><i></i><b>${esc(r[1])}</b><span>${esc(r[2])}</span></div>`).join("")}</div>`;
    else if (t === "fm") h = `<div class="dg-fm">${esc(d).split("   →   ").join("<br>→ ")}</div>`;
    else if (t === "event") h = `<div class="dg-ev"><div class="bt">${EV.map((e, i) => `<button data-ev="${i}" class="${i ? "" : "on"}">${e[0]}</button>`).join("")}</div><div class="dg-e3" id="dg-e3">${ev(0)}</div></div>`;
    return `<div class="dg-pic">${h}${cap ? `<div class="cap">${esc(cap)}</div>` : ""}</div>`;
  }
  const ev = i => ["손익계산서", "재무상태표", "현금흐름표"].map((n, k) => `<div class="${EV[i][2][k] ? "on" : ""}"><b>${n}</b>${EV[i][1][k]}</div>`).join("");
  function map() {
    const n = G.filter(x => RD.has(x.id)).length, nx = G.find(x => !RD.has(x.id)) || G[0];
    sec().innerHTML = `<div class="dg"><button class="lbk" data-home>‹ 배움 처음으로</button>
      <div class="card dg-hero"><h1>DART 보고서 읽는 지도</h1><p>붕어빵 가게 장부에서 출발해 실제 회사의 사업보고서를 혼자 읽는 데까지 갑니다. 여덟 구간, ${G.length}쪽이에요. 앞의 네 구간은 처음 보는 사람을 위한 길이고, 뒤로 갈수록 회계사가 실제로 보는 것들이에요.</p>
        <div class="dg-bar"><i style="width:${n / G.length * 100}%"></i></div><div class="tiny mut" style="margin-top:7px">${n} / ${G.length}쪽 읽음</div>
        <div class="dg-cta"><button data-dg="${nx.id}">${n ? "이어서" : "처음부터"}: ${esc(nx.k)}</button><button data-dg="live">진짜 재무제표 펼쳐 보기</button></div></div>
      <div class="card dg-map">${ST.map((s, i) => `<div class="dg-st" style="--c:${s[2]}"><span class="dg-no">${i + 1}</span><h3>${s[0]}</h3><span>${s[1]}</span><div class="dg-ls">${G.filter(x => x.s === i).map(x => `<button data-dg="${x.id}" class="${RD.has(x.id) ? "rd" : ""}">${esc(x.k)}</button>`).join("")}</div></div>`).join("")}</div>
      <p class="tiny mut" style="padding:0 6px 14px;line-height:1.7">붕어빵 가게 숫자는 이해를 돕는 예시이고, 회사 이름이 나오는 숫자는 DART 연결 재무제표에서 가져왔어요. 목차는 2026년 3분기보고서로 확인했어요. 특정 종목을 사라는 뜻이 아니에요.</p></div>`;
  }
  function page(id) {
    const x = M[id]; if (!x) return map(); RD.add(id); save();
    const s = ST[x.s], p = G[x.i - 1], n = G[x.i + 1], li = (t, L, k) => L ? `<div class="dg-sec"><h2>${t}</h2><${k}>${L.map(v => `<li>${esc(v)}</li>`).join("")}</${k}></div>` : "";
    sec().innerHTML = `<div class="dg dg-pg" style="--c:${s[2]}"><button class="lbk" data-dg="map">‹ 지도</button><article class="card"><span class="dg-tag">${x.s + 1}구간 · ${s[0]}</span><h1>${esc(x.k)}</h1><div class="dg-one">${esc(x.o)}</div>
      <div class="dg-bx dg-ho"><b>붕어빵 가게에서는</b>${esc(x.l)}</div>${pic(x.pic)}
      ${x.d ? `<div style="margin-top:18px" class="dg-d">${x.d.map(v => `<p style="font-size:15.5px;line-height:1.75;margin:0 0 8px">${esc(v)}</p>`).join("")}</div>` : ""}
      ${x.w ? `<div class="dg-w"><b>DART 어디에 있나</b>${esc(x.w)}</div>` : ""}
      ${li("회계사는 이렇게 봐요", x.how, "ol")}${li("속기 쉬운 곳", x.warn, "ul")}
      ${x.ex ? `<div class="dg-bx dg-ex"><b>실제 회사로 보기: ${esc(x.ex[0])}</b>${esc(x.ex[1])}</div>` : ""}
      ${x.pro ? `<div class="dg-bx dg-pro"><b>스페셜리스트로 한 걸음 더</b>${esc(x.pro)}</div>` : ""}
      ${x.src ? `<p class="tiny mut" style="margin:16px 0 0">출처: <a href="${x.src[1]}" target="_blank" rel="noopener" style="color:inherit">${esc(x.src[0])}</a></p>` : ""}</article>
      ${x.go ? `<div class="card"><h2>이어서 읽으면 좋은 글</h2><div class="dg-ls">${x.go.map(g => M[g] ? `<button data-dg="${g}">${esc(M[g].k)}</button>` : "").join("")}</div></div>` : ""}
      <div class="dg-nx">${p ? `<button data-dg="${p.id}">‹ 이전</button>` : ""}<button class="p" data-dg="${n ? n.id : "live"}">${n ? esc(n.k) : "진짜 재무제표 펼쳐 보기"} ›</button></div></div>`;
  }
  // ── 진짜 재무제표: 줄을 누르면 풀이 ── [이름 규칙, 풀이, 이어 읽을 글]
  const LEX = {IS: [
    [/중단영업/, "팔거나 접기로 한 사업의 손익이에요. 내년에는 안 나와요.", "discont"], [/계속영업/, "앞으로도 이어질 사업에서 난 이익이에요.", "discont"],
    [/주당/, "순이익을 주식 수로 나눈 값, 한 주가 번 돈이에요(원). 희석은 전환사채 등이 모두 주식이 된다고 치고 나눈 값이에요.", "net"],
    [/포괄손익,|포괄.*귀속/, "총포괄손익을 내 회사 주주 몫과 자회사의 다른 주주 몫으로 나눈 거예요.", "cfs"],
    [/비지배/, "자회사의 다른 주인들 몫이에요. 내 회사 주주의 것이 아니에요.", "cfs"], [/지배기업|지배주주/, "내 회사 주주의 몫이에요. PER, ROE를 구할 때 이 숫자를 써요.", "net"],
    [/총포괄|포괄이익|포괄손익,/, "순이익에 아직 확정되지 않은 평가손익까지 더한 것이에요.", "net"],
    [/기타포괄|재분류|환산|재측정|위험회피|지분법자본/, "순이익에 넣지 않고 자본으로 바로 보내는 손익이에요. 오래 가진 주식의 값 변화, 해외 자회사의 환율 차이, 퇴직금 계산 차이가 들어가요.", "net"],
    [/파생|공정가치/, "환율·금리 계약이나 금융상품의 값이 변해서 생긴 손익이에요. 순이익에 들어가지만 아직 현금이 아닐 수 있어요.", "nonop"],
    [/매출총|총이익/, "매출에서 만드는 데 든 돈을 뺀 것. 물건의 힘을 보여 줘요.", "cogs"], [/매출원가|수익원가/, "물건을 만드는 데 직접 든 돈이에요. 재료값, 공장 사람 월급, 공장 감가상각비가 들어가요.", "cogs"],
    [/^매출|^수익|영업수익$|보험수익/, "물건이나 일을 넘겨주고 받기로 한 돈 전부예요. 아직 못 받은 외상도 들어 있어요.", "rev"],
    [/판매비|관리비|영업비용/, "파는 데, 회사를 굴리는 데 든 돈이에요. 월급, 광고, 수수료가 들어가요.", "sga"], [/영업이익|영업손실|영업손익/, "본업으로 번 돈이에요. 2027년부터는 뜻이 넓어져요.", "op"],
    [/금융수익|이자수익/, "이자를 받거나 환율, 파생상품에서 생긴 이익이에요.", "nonop"], [/금융비용|금융원가|이자비용/, "이자를 내거나 환율, 파생상품에서 생긴 손실이에요. 빚이 많으면 커져요.", "nonop"],
    [/지분법|관계기업|공동기업/, "지배하지는 않지만 지분을 많이 가진 회사의 이익 중 내 몫이에요.", "nonop"], [/법인세비용차감전|법인세차감전|세전/, "세금을 빼기 직전의 이익이에요.", "net"], [/법인세/, "올해 이익에 대한 세금이에요. 마이너스면 돌려받거나 앞으로 덜 낼 세금이 생긴 거예요.", "net"],
    [/기타.*(수익|이익|비용|손실)|영업외/, "본업이 아닌 데서 생긴 손익이에요. 땅을 팔거나 손상차손이 나면 여기로 와요.", "nonop"], [/순이익|순손실|순손익/, "모든 비용과 세금을 빼고 마지막에 남은 돈이에요.", "net"],
    [/수수료수익/, "거래를 이어 주거나 일을 대신해 주고 받은 돈이에요.", "rev"], [/수수료비용/, "다른 회사의 도움을 받고 낸 돈이에요.", "sga"],
    [/충당금|손상/, "떼일 것 같거나 값어치가 떨어진 만큼 미리 적은 손실이에요.", "prov"]], BS: [
    [/^자산총계/, "회사가 가진 것 전부예요. 부채와 자본을 더한 것과 같아요.", "bs"], [/^부채총계/, "갚거나 넘겨줘야 할 것 전부예요. 이자 없는 것도 들어 있어요.", "liab"], [/^자본총계/, "가진 것에서 빚을 뺀 주인의 몫이에요.", "equity"], [/부채와자본|부채및자본|자본과부채/, "오른쪽 합계예요. 자산총계와 같아야 해요.", "bs"],
    [/^유동자산/, "1년 안에 현금이 될 것들이에요.", "cover"], [/^비유동자산/, "1년 넘게 가지고 쓸 것들이에요. 공장, 특허, 다른 회사 지분.", "ppe"], [/^유동부채/, "1년 안에 갚거나 넘겨줘야 할 것들이에요.", "cover"], [/^비유동부채/, "1년 뒤에 갚아도 되는 것들이에요.", "liab"],
    [/현금및현금성/, "바로 쓸 수 있는 돈이에요.", "cash"], [/확정계약/, "환율을 묶어 둔 수출 계약의 값이 변한 만큼이에요. 조선·방산 회사에 자주 나와요.", "nonop"], [/계약자산|미청구/, "일은 했는데 아직 청구하지 못한 돈이에요. 매출보다 빨리 늘면 살펴봐요.", "ind-build"], [/계약부채|선수/, "먼저 받은 돈이에요. 물건이나 일로 갚아요. 주문이 많다는 뜻일 수 있어요.", "liab"],
    [/매출채권|수취채권|미수금|기타채권/, "팔고 아직 못 받은 돈이에요. 매출보다 빨리 늘면 조심해요.", "ar"], [/재고/, "아직 안 팔린 물건과 재료예요.", "inv"],
    [/매입채무|기타채무|미지급/, "재료나 일을 받고 아직 안 준 돈이에요. 보통 이자가 없어요.", "days"], [/차입금|사채|유동성장기부채/, "이자를 내는 빚이에요. 이런 줄을 모두 더해야 진짜 빚이 나와요.", "debt"], [/리스부채/, "가게, 기계, 배를 빌려 쓰고 앞으로 낼 돈이에요.", "liab"], [/사용권자산/, "빌려 쓰는 가게나 기계를 쓸 권리예요. 리스부채와 짝이에요.", "liab"],
    [/파생/, "환율이나 금리를 묶어 두려고 맺은 계약의 지금 값이에요.", "nonop"], [/충당부채/, "보증수리나 소송처럼 앞으로 나갈 것 같은 돈이에요. 회사가 어림잡아요.", "prov"], [/퇴직|확정급여/, "직원 퇴직금으로 쌓아 둘 돈과 이미 모은 돈의 차이예요.", "prov"], [/이연법인세자산/, "앞으로 세금을 덜 낼 권리예요. 앞으로 돈을 벌어야 쓸모가 있어요.", "net"], [/이연법인세부채/, "나중에 낼 세금이에요.", "liab"], [/법인세/, "낼 세금 또는 돌려받을 세금이에요.", "net"],
    [/유형자산/, "공장, 기계, 땅이에요. 땅을 빼고는 해마다 값이 줄어요.", "ppe"], [/무형자산|영업권/, "특허, 개발비, 그리고 다른 회사를 비싸게 산 웃돈이에요.", "intan"], [/투자부동산/, "쓰지 않고 빌려주거나 값이 오르길 기다리는 땅과 건물이에요.", "ppe"], [/관계기업|공동기업|종속기업/, "다른 회사의 지분이에요. 그 회사 이익 중 내 몫만큼 값이 늘어요.", "cfs"],
    [/금융부채/, "이자 내는 빚일 수도, 그냥 줄 돈일 수도 있어요. 주석을 열어 확인해야 해요.", "debt"], [/금융자산|금융상품|예금/, "예금, 펀드, 주식, 채권처럼 돈으로 가진 재산이에요.", "fv"],
    [/이익잉여금|결손금/, "여태 벌어서 모은 돈이에요. 마이너스면 잃은 돈이 더 많은 거예요.", "equity"], [/신종자본/, "자본에 적지만 이자를 주는, 빚과 닮은 돈이에요.", "equity"], [/비지배/, "자회사의 다른 주인들 몫이에요.", "cfs"], [/지배기업|지배주주/, "내 회사 주주의 몫이에요. PBR을 구할 때 써요.", "equity"], [/자기주식/, "회사가 되산 자기 주식이에요. 자본에서 빼요.", "corp"], [/자본금|주식발행초과|자본잉여|불입자본/, "주주가 넣어 준 돈이에요.", "equity"], [/포괄손익|자본조정|기타자본|자본항목|자본구성/, "아직 확정되지 않은 평가손익이나 자사주처럼 자본에서 따로 적는 것들이에요.", "equity"],
    [/매각예정/, "곧 팔기로 한 재산이나 그에 딸린 빚이에요.", "discont"], [/^기타/, "따로 이름을 붙이기에는 작은 것들을 모은 줄이에요. 갑자기 커지면 주석을 열어 보세요.", "note"]], CF: [
    [/이자비용|이자수익|법인세비용|퇴직급여/, "순이익에서 영업현금을 구하려고 더하거나 빼 주는 조정 줄이에요. 실제로 오간 돈은 '이자의 지급', '법인세의 납부' 줄에 있어요.", "cfo"], [/임대보증금/, "세입자에게 받거나 돌려준 보증금이에요.", "cff"],
    [/활동으로인한현금유입/, "그 활동에서 들어온 돈만 모은 줄이에요. 나간 돈과 함께 봐야 해요.", "cf"], [/활동으로.*현금.*유출/, "그 활동에서 나간 돈만 모은 줄이에요. 들어온 돈과 함께 봐야 해요.", "cf"],
    [/(배당금?의?)(수취|유입)/, "가진 주식에서 받은 배당이에요.", "cf"], [/배당/, "주주에게 준 배당이에요. 버는 돈보다 많으면 오래 못 가요.", "cff"], [/이자의?수취/, "받은 이자예요. 현금은 많은데 이것이 적으면 이상해요.", "cash"], [/이자/, "낸 이자예요. 빚 크기와 견줘 보세요.", "debtnote"], [/법인세/, "실제로 낸 세금이에요.", "cfo"],
    [/영업에서창출|영업으로부터창출/, "이자와 세금을 내기 전에 장사로 들어온 돈이에요.", "cfo"], [/자산.?부채의변동/, "외상과 재고 등에 묶이거나 풀린 돈이에요. 마이너스면 묶인 거예요.", "gap"], [/순이익조정|조정을위한/, "돈이 안 나간 비용은 더하고, 돈이 안 들어온 이익은 뺀 합계예요.", "cfo"], [/영업활동.*현금흐름/, "장사로 들어온 돈이에요. 순이익과 꼭 견줘 보세요.", "cfo"], [/투자활동.*현금흐름/, "미래를 위해 쓴 돈이에요. 마이너스가 보통이에요.", "cfi"], [/재무활동.*현금흐름/, "빌리고 갚고 배당한 돈이에요.", "cff"],
    [/(유형자산|무형자산|투자부동산).*(취득|증가)/, "공장, 기계, 특허를 사는 데 쓴 돈이에요. 영업에서 번 돈에서 이걸 빼면 FCF예요.", "cfi"], [/(유형자산|무형자산|투자부동산).*(처분|감소)/, "공장, 기계 등을 팔아 받은 돈이에요. 되풀이되지 않아요.", "adj"], [/감가상각|무형자산상각|사용권자산.*상각/, "이익에서 뺐지만 돈이 나간 것은 아니라 다시 더해 줘요.", "cfo"],
    [/매출채권/, "외상이 늘면 마이너스, 받으면 플러스예요.", "ar"], [/재고/, "재고가 늘면 마이너스, 줄면 플러스예요.", "inv"], [/자기주식/, "자사주를 사거나 판 돈이에요.", "corp"], [/유상증자|주식의발행/, "새 주식을 팔아 받은 돈이에요.", "corp"], [/차입금|사채|금융부채/, "돈을 빌리거나 갚은 것이에요. 빌린 것에서 갚은 것을 뺀 순증가를 보세요.", "cff"], [/리스/, "빌려 쓰는 가게, 기계 값으로 낸 돈이에요.", "cff"],
    [/금융상품|금융자산|예금|대여금|보증금/, "예금이나 투자 상품으로 옮긴 돈이에요. 진짜로 쓴 돈과 나눠 보세요.", "cfi"], [/환율/, "외국 돈으로 가진 현금이 환율 때문에 변한 만큼이에요.", "cf"], [/기초|기말|현금및현금성/, "시작할 때와 끝날 때의 현금이에요. 끝의 숫자는 재무상태표의 현금과 같아야 해요.", "cf"], [/순이익|순손실|순손익/, "출발점이에요. 여기서 조정해 영업현금까지 내려가요.", "cfo"]]};
  let F = null, tab = "IS";
  const won = (v, c) => { if (v == null) return "-"; const s = v < 0 ? "−" : ""; v = Math.abs(v); if (c && c !== "KRW") return s + v.toLocaleString("ko-KR", {maximumFractionDigits: 1}) + (c === "USD" ? "억 달러" : "억 " + c); v = Math.round(v); return s + (v >= 1e4 ? Math.floor(v / 1e4).toLocaleString("ko-KR") + "조" + (v % 1e4 ? " " + (v % 1e4).toLocaleString("ko-KR") + "억" : "") : v.toLocaleString("ko-KR") + "억"); };
  function live() {
    sec().innerHTML = `<div class="dg dg-pg"><button class="lbk" data-dg="map">‹ 지도</button><div class="card"><h1>진짜 재무제표 펼쳐 보기</h1><p style="font-size:15px;line-height:1.7;color:var(--sub2);margin:0 0 14px">국내 회사 이름을 넣으면 DART에 올라온 1년 치 재무제표를 가져와요. 모르는 줄을 누르면 쉬운 말로 풀어 줍니다.</p>
      <form class="dg-f" id="dg-f"><input id="dg-q" type="search" placeholder="회사 이름 (예: 풍산)" autocomplete="off" aria-label="회사 이름"><button>보기</button></form><div class="dg-pk">${["삼성전자", "풍산", "LG에너지솔루션", "현대건설", "한국전력"].map(n => `<button data-co="${n}">${n}</button>`).join("")}</div></div><div id="dg-o"></div></div>`;
    document.getElementById("dg-f").onsubmit = e => { e.preventDefault(); const v = document.getElementById("dg-q").value.trim(); if (v) get(v); };
    if (F) show();
  }
  let seq = 0;
  async function get(q) {
    const my = ++seq, o = document.getElementById("dg-o"); document.getElementById("dg-q").value = q; o.innerHTML = `<div class="card"><div class="empty">DART에서 ${esc(q)} 재무제표를 가져오는 중이에요. 처음 여는 회사는 10초쯤 걸려요.</div></div>`;
    let d; try { d = await (await fetch("api/fin?q=" + encodeURIComponent(q))).json(); } catch (e) { d = {error: "연결이 끊겼어요. 다시 눌러 주세요"}; }
    if (my !== seq || !document.getElementById("dg-o")) return;
    if (d.error || !d.statements) { F = null; o.innerHTML = `<div class="card"><div class="empty">${esc(d.error || "재무제표를 찾지 못했어요")}</div></div>`; return; }
    F = d; tab = "IS"; show();
  }
  function say(y) {
    const K = F.key, at = (k, i) => (K[k] || [])[i], v = k => at(k, y), w = k => at(k, y + 1), c = F.cur, out = [], n = x => x != null;
    const fin = !n(v("매출액")) || v("부채비율") > 600;
    if (n(v("영업이익")) && n(v("매출액")) && v("매출액") > 0) out.push(["100원 팔면 얼마 남나", `영업이익이 ${won(v("영업이익"), c)}원, 매출이 ${won(v("매출액"), c)}원이라 100원에 <b>${(v("영업이익") / v("매출액") * 100).toFixed(1)}원</b>이에요.${n(w("영업이익")) && w("매출액") > 0 ? ` 한 해 전에는 ${(w("영업이익") / w("매출액") * 100).toFixed(1)}원이었어요.` : ""}`, "op"]);
    if (!fin && n(v("당기순이익")) && n(v("영업CF"))) { const a = v("당기순이익"), b = v("영업CF"); out.push(["번 만큼 돈이 들어왔나", `순이익 ${won(a, c)}원, 영업활동 현금 ${won(b, c)}원이에요. ${a > 0 ? b < 0 ? "이익은 났는데 돈은 나갔어요. 매출채권과 재고 줄을 확인할 차례예요." : b < a * .7 ? "이익보다 현금이 꽤 적어요. 어디에 묶였는지 찾아보세요." : "이익만큼, 또는 그보다 많은 현금이 들어왔어요." : b > 0 ? "손실이지만 현금은 들어왔어요. 돈이 안 나간 비용(감가상각, 손상)이 큰지 보세요." : "손실도 났고 현금도 나갔어요. 얼마나 버틸 수 있는지 현금과 견줘 보세요."}`, "gap"]); }
    if (!fin && n(v("영업CF")) && n(v("CAPEX"))) { const f = v("영업CF") - v("CAPEX"); out.push(["투자하고도 남았나", `공장과 특허에 ${won(v("CAPEX"), c)}원을 쓰고 ${f >= 0 ? `<b>${won(f, c)}원</b>이 남았어요. 이 돈으로 배당을 주거나 빚을 갚아요.` : `<b>${won(-f, c)}원</b>이 모자랐어요. 가진 돈이나 빌린 돈으로 메운 거예요.`}`, "cfi"]); }
    if (n(v("자본총계")) && v("자본총계") <= 0) out.push(["남의 돈이 얼마나 되나", "빚이 가진 것보다 많아요. 자본이 모두 사라진 상태(완전자본잠식)예요.", "equity"]);
    else if (n(v("부채비율"))) out.push(["남의 돈이 얼마나 되나", fin ? "은행·증권·보험이거나 부채 비율이 특별한 회사예요. 이 숫자를 보통 회사처럼 보면 안 돼요." : `내 돈 100원에 남의 돈이 <b>${Math.round(v("부채비율"))}원</b>이에요. 이 안에 이자 없는 돈도 있으니 차입금 줄을 따로 더해 보세요.`, fin ? "ind-fin" : "liab"]);
    if (n(v("당기순이익")) && n(v("지배순이익")) && v("당기순이익") > 0 && v("지배순이익") < v("당기순이익") * .8) out.push(["그 이익은 모두 내 것인가", `순이익 ${won(v("당기순이익"), c)}원 가운데 이 회사 주주 몫은 <b>${won(v("지배순이익"), c)}원</b>이에요. 나머지는 자회사의 다른 주주 몫이에요.`, "cfs"]);
    return out;
  }
  function show() {
    const o = document.getElementById("dg-o"); if (!o || !F) return;
    let y = F.labels.findIndex(l => /^\d{4}$/.test(l)); if (y < 0) y = 0;
    const two = /^\d{4}$/.test(F.labels[y + 1] || ""), nm = {IS: "손익계산서", BS: "재무상태표", CF: "현금흐름표"}, S = say(y);
    const has = r => r.v[y] != null && !(r.v[y] === 0 && !(two && r.v[y + 1]));
    const rows = (F.statements[tab] || []).filter(has), row = r => { const k = String(r.name).replace(/\s/g, ""), h = LEX[tab].find(z => z[0].test(k)), a = r.v[y], b = two ? r.v[y + 1] : null, ps = /주당/.test(k), g = b != null && b > 0 && a != null && a >= 0 ? (a / b - 1) * 100 : null;
      return `<details class="dg-row"><summary><span>${esc(r.name)}</span><b>${ps ? Math.round(a).toLocaleString("ko-KR") + "원" : won(a, F.cur)}</b><em>${g == null ? b != null ? "" : "" : g > 999 ? "크게 늘어남" : (g > 0 ? "+" : "") + g.toFixed(0) + "%"}</em></summary><p>${h ? h[1] : "아직 풀이를 준비하지 못한 줄이에요. DART 주석에서 같은 이름을 찾아보세요."}${b != null ? `<br>${esc(F.labels[y + 1])}년에는 ${ps ? Math.round(b).toLocaleString("ko-KR") + "원" : won(b, F.cur) + "원"}이었어요.` : ""}${h && M[h[2]] ? `<br><button data-dg="${h[2]}">${esc(M[h[2]].k)} ›</button>` : ""}</p></details>`; };
    const A = rows.filter(r => r.main), B = rows.filter(r => !r.main);
    o.innerHTML = `<div class="card"><h2 style="font-size:20px">${esc(F.name)} <span class="tiny mut">${esc(F.labels[y])}년 1년 치 · ${esc((F.fs || {})[F.labels[y]] === "OFS" ? "별도" : "연결")}</span></h2><div class="dg-say">${S.map(z => `<div><b class="q">${z[0]}</b>${z[1]} <button class="lbk" style="padding:0;color:var(--ac)" data-dg="${z[2]}">왜 보나 ›</button></div>`).join("")}</div></div>
      <div class="card"><div class="dg-tabs">${Object.keys(nm).map(t => `<button data-tb="${t}" class="${t === tab ? "on" : ""}">${nm[t]}</button>`).join("")}</div><div class="tiny mut" style="margin:10px 2px">단위: ${F.cur && F.cur !== "KRW" ? "억 " + (F.cur === "USD" ? "달러" : F.cur) : "원"} · 오른쪽 %는 한 해 전과 견준 값. 사거나 갚은 돈은 보고서처럼 플러스로 적혀 있을 수 있어요.</div>${A.map(row).join("")}${B.length ? `<details style="margin-top:10px"><summary class="lp" style="cursor:pointer"><b>나머지 ${B.length}줄 더 보기</b></summary>${B.map(row).join("")}</details>` : ""}${rows.length ? "" : `<div class="empty">이 표는 DART 자료가 비어 있어요.</div>`}</div>
      <p class="tiny mut" style="padding:0 6px 14px;line-height:1.7">출처: DART 전자공시 사업보고서. 풀이는 줄 이름을 보고 붙인 일반 설명이라, 회사마다 다른 사정은 주석에서 확인하세요.</p>`;
  }
  document.addEventListener("click", e => {
    if (!e.target.closest("#t-learn")) return; const a = e.target.closest("[data-dg]"), v = e.target.closest("[data-ev]"), c = e.target.closest("[data-co]"), t = e.target.closest("[data-tb]");
    if (a) { go(a.dataset.dg); history.pushState({lemon: "dg:" + a.dataset.dg}, ""); }
    else if (v) { document.querySelectorAll("[data-ev]").forEach(b => b.classList.toggle("on", b === v)); document.getElementById("dg-e3").innerHTML = ev(+v.dataset.ev); }
    else if (c) get(c.dataset.co); else if (t) { tab = t.dataset.tb; show(); }
  });
  function go(id) { if (id === "map") map(); else if (id === "live") live(); else page(id); scrollTo(0, 0); }
  const N = s => String(s || "").toLowerCase().replace(/[\s·()\-_/.,&]/g, "");
  window.DartGuide = {go, n: G.length, read: () => G.filter(x => RD.has(x.id)).length, stages: ST,
    find: s => G.map(x => [N(x.k).includes(s) ? 9 : N(x.o).includes(s) ? 4 : N(JSON.stringify([x.pic, x.how, x.warn, x.l, x.d, x.pro])).includes(s) ? 1 : 0, x]).filter(z => z[0]).sort((a, b) => b[0] - a[0]).slice(0, 8).map(z => z[1])};
})();
