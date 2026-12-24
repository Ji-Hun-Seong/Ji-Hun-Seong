// 🤖 금융 질문 AI 창 (주인만 — 서버가 보기 전용에게는 이 파일을 안 줌). 배움 화면 아래 메뉴 바로 위 한 줄
(() => {
  const css = `#ai-btn{position:fixed;left:0;right:0;bottom:calc(64px + env(safe-area-inset-bottom));z-index:20;display:none;align-items:center;justify-content:space-between;width:calc(100% - 28px);max-width:692px;margin:0 auto 8px;border:1px solid var(--line);border-radius:14px;background:var(--card);color:var(--sub);font:600 15px inherit;font-family:inherit;text-align:left;padding:13px 16px;box-shadow:0 4px 14px rgba(0,0,0,.18);cursor:pointer}
#ai-btn b{color:#2f6bff;font-size:14px}body.ai-on{padding-bottom:calc(140px + env(safe-area-inset-bottom))}
@media(min-width:1024px){#ai-btn{left:236px;bottom:8px;max-width:520px}}
#ai-box{position:fixed;left:0;right:0;top:0;height:100%;z-index:120;display:none;flex-direction:column;background:var(--bg);color:var(--txt);box-shadow:0 0 0 100vmax var(--bg)}#ai-box.kb #ai-f{padding-bottom:10px}html.ai-lock,html.ai-lock body{overflow:hidden}#ai-box.on{display:flex}
#ai-box .h{display:flex;justify-content:space-between;align-items:center;padding:calc(12px + env(safe-area-inset-top)) 16px 10px;border-bottom:1px solid var(--line);font-weight:700}#ai-box .h button{border:0;background:var(--line);color:var(--txt);border-radius:999px;padding:7px 14px;font-weight:700}
#ai-log{flex:1;overflow-y:auto;padding:14px 16px;-webkit-overflow-scrolling:touch}#ai-log .m{margin:0 0 12px;padding:12px 14px;border-radius:16px;background:var(--card);font-size:15px;line-height:1.65;overflow-wrap:anywhere}#ai-log .m.u{margin-left:48px;background:#2f6bff;color:#fff;white-space:pre-wrap}
#ai-log .n{font-size:12.5px;color:var(--sub);line-height:1.6;margin-bottom:12px}#ai-log code{background:var(--bg);border-radius:6px;padding:1px 5px;font-size:13px}
#ai-chips{display:flex;gap:6px;flex-wrap:wrap;padding:0 16px 8px}#ai-chips button{border:1px solid var(--line);background:none;color:var(--txt);border-radius:999px;padding:7px 12px;font-size:13px}
#ai-f{display:flex;gap:8px;padding:8px 12px calc(10px + env(safe-area-inset-bottom));border-top:1px solid var(--line)}#ai-q{flex:1;resize:none;border:1px solid var(--line);border-radius:14px;background:var(--card);color:var(--txt);font:16px/1.4 inherit;font-family:inherit;padding:10px 12px}#ai-go{border:0;border-radius:14px;background:#2f6bff;color:#fff;font-weight:700;padding:0 16px}#ai-go:disabled{opacity:.45}`;
  document.head.insertAdjacentHTML("beforeend", `<style>${css}</style>`);
  document.body.insertAdjacentHTML("beforeend", `<button id="ai-btn" type="button"><span>🤖 모르는 것 물어보기</span><b>AI 질문 ›</b></button>
    <div id="ai-box" role="dialog" aria-label="금융 질문 AI"><div class="h"><span>🤖 금융 질문</span><span><button type="button" id="ai-new">새 대화</button> <button type="button" id="ai-x">닫기</button></span></div>
    <div id="ai-log"></div><div id="ai-chips"></div><form id="ai-f"><textarea id="ai-q" rows="1" maxlength="1000" placeholder="모르는 것을 물어보세요"></textarea><button id="ai-go">보내기</button></form></div>`);
  const $ = id => document.getElementById(id), e = s => String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
  const NOTE = `<div class="n">무료 AI(구글 Gemini)가 답해요. 보낸 글은 구글이 서비스 개선에 쓸 수 있으니 <b>계좌·개인정보는 넣지 마세요</b>. 틀릴 수 있으니 중요한 숫자는 다시 확인하세요.</div>`;
  let H = [], busy = false, topic = "";
  // 답은 먼저 전부 글자로 바꾼 뒤(태그 무력화) 굵게·목록만 꾸밈. 링크·그림은 만들지 않음
  const md = t => e(t).split("\n").map(l => l.replace(/^#{1,4}\s*(.*)$/, "<b>$1</b>").replace(/^(\s*)[-*]\s+/, "$1• ").replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/`([^`]+)`/g, "<code>$1</code>")).join("<br>");
  const add = (cls, html) => { const d = document.createElement("div"); d.className = cls; d.innerHTML = html; $("ai-log").append(d); $("ai-log").scrollTop = $("ai-log").scrollHeight; return d; };
  function chips() {
    const C = topic ? ["더 쉽게 설명해 줘", "숫자 예시로 보여 줘", "펀드회계에서는 어떻게 처리해?"] : H.length ? [] : ["기준가는 어떻게 계산해?", "PER이 낮으면 무조건 싼 거야?", "배당락일 분개 알려 줘"];
    $("ai-chips").innerHTML = C.map(c => `<button type="button">${e(c)}</button>`).join("");
    $("ai-chips").querySelectorAll("button").forEach(b => b.onclick = () => send(b.textContent));
  }
  async function setup() {
    let s; try { s = await (await fetch("api/ask", {cache: "no-store"})).json(); } catch (x) { return; }
    if (!s.on) add("m", `AI 키를 한 번만 넣으면 돼요.<br>1. <b>aistudio.google.com/apikey</b> 에서 키 만들기 (결제 등록은 하지 마세요)<br>2. 서버에서 <code>bash ~/ji-hun-seong/toss-bot/setup/ai_key.sh</code> 실행 후 붙여넣기`);
  }
  async function send(q) {
    q = (q || "").trim(); if (!q || busy) return;
    busy = true; $("ai-go").disabled = true; $("ai-q").value = "";
    add("m u", e(q)); const wait = add("m", "생각하는 중…");
    let r; try { r = await (await fetch("api/ask", {method: "POST", headers: {"Content-Type": "application/json", "X-Toss-Dash": "1"}, body: JSON.stringify({q, history: H.slice(-6), topic})})).json(); }
    catch (x) { r = {ok: false, error: "서버에 연결하지 못했어요"}; }
    wait.innerHTML = r.ok ? md(r.text) : e(r.error || "실패했어요");
    if (r.ok) H.push({role: "user", text: q}, {role: "model", text: r.text}); else $("ai-q").value = q;
    busy = false; $("ai-go").disabled = false; chips();
  }
  const reset = () => { H = []; $("ai-log").innerHTML = NOTE; chips(); setup(); };
  // 아이폰은 키보드가 떠도 화면 높이가 그대로라, 실제로 보이는 영역에 창을 맞춤 (안 그러면 뒤 화면이 비침)
  const vv = window.visualViewport;
  const fit = () => { const box = $("ai-box"); if (!vv || !box.classList.contains("on")) return;
    box.style.top = vv.offsetTop + "px"; box.style.height = vv.height + "px";
    box.classList.toggle("kb", window.innerHeight - vv.height > 120); };
  if (vv) { vv.addEventListener("resize", fit); vv.addEventListener("scroll", fit); }
  const open = on => { $("ai-box").classList.toggle("on", on); document.documentElement.classList.toggle("ai-lock", on); fit(); };
  $("ai-btn").onclick = () => {
    const h = document.querySelector("#t-learn.act .lpg h1"), t = h ? h.textContent.trim() : "";
    const changed = t !== topic; topic = t;
    open(true);
    if (!$("ai-log").innerHTML) reset(); else chips();
    if (changed && t) add("n", `지금 글: <b>${e(t)}</b> 에 대해 물어볼 수 있어요`);
  };
  $("ai-x").onclick = () => { $("ai-q").blur(); open(false); };
  $("ai-new").onclick = () => { if (!busy) reset(); };
  $("ai-f").onsubmit = ev => { ev.preventDefault(); send($("ai-q").value); };
  const sync = () => { const on = window.VIEWER === false && !!document.querySelector("#t-learn.act");
    $("ai-btn").style.display = on ? "flex" : "none"; document.body.classList.toggle("ai-on", on); };
  new MutationObserver(sync).observe(document.querySelector("nav"), {attributes: true, subtree: true, attributeFilter: ["class"]});
  setInterval(sync, 500);
})();
