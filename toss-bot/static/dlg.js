// 브라우저 기본 팝업(confirm · alert · prompt) 대신 앱 모양의 아래 창. ask → true/false, say → 닫힐 때까지, askText → 글자/null
(function () {
  let close = null;
  function open(msg, {ok = "확인", cancel = "취소", tone = "", input} = {}) {
    if (close) close(false);                       // 창은 하나만 — 앞 창은 '취소'로 닫음
    return new Promise(done => {
      const prev = document.activeElement, wrap = document.createElement("div");
      wrap.className = "dlg";
      wrap.innerHTML = `<div class="dlgbox" tabindex="-1" role="dialog" aria-modal="true" aria-labelledby="dlgm"><p id="dlgm"></p>${input != null ? '<input type="text" autocomplete="off" aria-labelledby="dlgm">' : ""}<div class="dlgbtns">${cancel ? '<button type="button" data-no></button>' : ""}<button type="button" data-yes class="${tone}"></button></div></div>`;
      const q = s => wrap.querySelector(s), box = q("input"), yes = q("[data-yes]"), no = q("[data-no]");
      q("p").textContent = msg; yes.textContent = ok; if (no) no.textContent = cancel; if (box) box.value = input;
      const end = v => { close = null; document.removeEventListener("keydown", key, true); wrap.remove(); if (prev && prev.focus) prev.focus({preventScroll: true}); done(v && box ? box.value : v && true); };
      const key = e => { if (e.key === "Escape") end(false); else if (e.key === "Enter" && box && e.target === box && !e.isComposing) end(true); e.stopPropagation(); };
      yes.onclick = e => { e.stopPropagation(); end(true); };
      if (no) no.onclick = e => { e.stopPropagation(); end(false); };
      wrap.onclick = e => { e.stopPropagation(); if (e.target === wrap) end(false); };
      document.addEventListener("keydown", key, true);
      document.body.append(wrap); close = end;
      (box || q(".dlgbox")).focus({preventScroll: true});   // 버튼에 바로 올려 두지 않음 — 엔터 한 번에 주문이 나가지 않게
    });
  }
  window.ask = (msg, o) => open(msg, o);
  window.say = msg => open(msg, {cancel: ""});
  window.askText = async (msg, def = "", o) => { const v = await open(msg, {...o, input: def}); return v === false ? null : v; };
})();
