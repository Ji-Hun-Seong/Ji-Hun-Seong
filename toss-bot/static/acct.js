// 내 계좌: 실제 계좌로 바꾸기 전 확인 (주인 화면, 가상 연습 중일 때만). 바꾸는 단추는 일부러 두지 않음
(function () {
  const sec = $("t-acct"); if (!sec) return; const won = v => Math.round(v).toLocaleString("ko-KR") + "원";
  document.head.insertAdjacentHTML("beforeend", `<style>@media(min-width:1024px){#t-acct:has(#ac-go){grid-template-rows:auto auto auto 1fr}#t-acct:has(#ac-go) #a-log{grid-row:2 / span 3}#ac-go{align-self:start}}#ac-go ol{list-style:none;margin:14px 0 0;padding:0}#ac-go li{display:grid;grid-template-columns:22px minmax(0,1fr);gap:10px;padding:11px 0;border-bottom:1px solid var(--line);font-size:15px;line-height:1.5}#ac-go li:last-child{border-bottom:0}#ac-go li i{width:18px;height:18px;border-radius:50%;margin-top:2px;display:grid;place-items:center;font-style:normal;font-size:11px;font-weight:800;color:#fff;border:2px solid var(--sub);box-sizing:border-box}#ac-go li.ok i{background:#0f9d58;border-color:#0f9d58}#ac-go small{display:block;color:var(--sub);font-size:13px}#ac-go code{display:block;background:var(--bg);border-radius:10px;padding:11px 13px;margin-top:8px;font-size:12.5px;overflow-x:auto;white-space:nowrap}#ac-go details{margin-top:8px}#ac-go summary{cursor:pointer;font-weight:650;font-size:14px;padding:6px 0}</style>`);
  async function go() {
    let d; try { d = await (await fetch("api/data")).json(); } catch (e) { return; } let b = $("ac-go"); if (d.viewer || d.mode !== "paper" || !d.account) { if (b) b.remove(); return; }
    if (!b) { b = document.createElement("div"); b.className = "card"; b.id = "ac-go"; const h = $("a-items"), c = h && h.closest(".card"); c ? c.after(b) : sec.append(b); }
    const cash = d.account.cash_krw || 0, n = (d.kr || {}).slots || 4, one = cash / n, L = [
      [cash >= 1e6, `계좌에 돈 넣기`, `지금 ${won(cash)}. 한 종목에 ${n}분의 1씩 쓰므로 한 번에 약 ${won(one)}어치를 삽니다.${one < 1e5 ? " 이대로는 한 주 값이 비싼 회사를 살 수 없습니다." : ""}`],
      [!d.stopped, d.stopped ? "긴급 정지 풀기" : "긴급 정지 꺼짐", d.stopped ? "켜져 있어 새로 사지 않습니다." : "켜면 언제든 새 주문이 멈춥니다."],
      [false, "서버에서 직접 바꾸기", "실제 돈이 걸린 일이라 화면에는 단추를 두지 않았습니다."]];
    const op = b.querySelector("details") && b.querySelector("details").open;
    b.innerHTML = `<h2>실제 계좌로 바꾸기 전에</h2><p class="s2" style="margin:0">지금은 가상 연습 중이라 토스증권에 주문을 보내지 않습니다.</p><ol>${L.map(([ok, t, s]) => `<li class="${ok ? "ok" : ""}"><i aria-label="${ok ? "됨" : "아직"}">${ok ? "✓" : ""}</i><span>${t}<small>${s}</small></span></li>`).join("")}</ol>
      <details ${op ? "open" : ""}><summary>바꾸는 방법과 달라지는 점</summary><p class="s2" style="margin:0">서버의 toss-bot 폴더에서 아래 줄을 실행하고, 물어보면 <b>실전</b>이라고 적습니다.</p><code>.venv/bin/python bot.py mode live</code>
      <p class="s2" style="margin:10px 0 0">가상 기록은 따로 보관되고 빈 장부로 시작합니다. 지금 가상으로 들고 있는 ${((d.kr || {}).positions || []).length}종목은 이어지지 않고, 다음 새 공시부터 삽니다. 실제로 주문하는 것은 한국 자사주 공시 매매 하나입니다. 미국 ETF는 가상으로 남고, 노는 돈 ETF는 실제 계좌에서는 사지 않습니다. 공개 주소에서는 보유 종목과 거래 내역이 자동으로 가려지고 수익률만 보입니다.</p></details>`;
  }
  document.querySelector('nav button[data-t="acct"]')?.addEventListener("click", () => setTimeout(go, 300)); if (sec.classList.contains("act")) go();
})();