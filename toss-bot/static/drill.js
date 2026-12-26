// 개념 문제 — 기초(qbank.js) + 심화 글의 확인 문제(분야별)
(function () {
  const KEY = "cq-v1";
  let S; try { S = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { S = {}; }
  S.done = S.done || {}; S.wrong = S.wrong || {}; S.area = S.area || "b:0";
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} };
  const mix = a => { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  const get = async u => { const r = await fetch(u); if (!r.ok) throw new Error(r.status); return r.json(); };
  let IDX = null; const DEEP = {};
  async function questions(key) {
    const [kind, name] = [key.slice(0, 1), key.slice(2)];
    if (kind === "b") { const area = Object.keys(QBANK)[+name] || Object.keys(QBANK)[0]; return QBANK[area].map((r, i) => ({id: `b:${area}:${i}`, q: r[0], o: r.slice(1, 5), e: r[5]})); }
    if (!DEEP[key]) { const T = IDX.filter(t => t.area === name); DEEP[key] = (await Promise.all(T.map(t => get(`${t.app}/deep/topics/${t.id}.json`).then(d => d.qs.map((r, i) => ({id: `${t.id}-${i}`, q: r[0], o: r[1], e: r[2]})))))).flat(); }
    return DEEP[key];
  }
  window.DRILL = {mount: async box => {
    try { IDX = IDX || (await Promise.all(["masterroad", "fundroad"].map(a => get(a + "/deep/index.json").then(d => d.topics.map(t => ({...t, app: a})))))).flat(); } catch (e) { IDX = []; }
    const B = Object.keys(QBANK), count = a => IDX.filter(t => t.area === a).reduce((s, t) => s + t.n_qs, 0), areas = app => [...new Set(IDX.filter(t => t.app === app).map(t => t.area))];
    const total = B.reduce((s, a) => s + QBANK[a].length, 0) + IDX.reduce((s, t) => s + t.n_qs, 0);
    const group = (label, app) => `<optgroup label="${label}">${areas(app).map(a => `<option value="d:${esc(a)}">${esc(a)} (${count(a)})</option>`).join("")}</optgroup>`;
    box.innerHTML = `<h2>개념 문제 <span class="tiny mut">${total.toLocaleString("ko-KR")}문제</span></h2><select data-area style="width:100%;height:44px;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--txt);font-size:15px;padding:0 10px">
      <optgroup label="기초 (여기부터)">${B.map((a, i) => `<option value="b:${i}">${esc(a.replace("기초: ", ""))} (${QBANK[a].length})</option>`).join("")}</optgroup>${group("심화 · 주식", "masterroad")}${group("심화 · 펀드·채권", "fundroad")}</select><div data-body></div>`;
    const sel = box.querySelector("[data-area]"), body = box.querySelector("[data-body]");
    sel.value = S.area; if (!sel.value) sel.value = S.area = "b:0";
    let wrongOnly = false;
    const run = async () => {
      const key = S.area; body.innerHTML = `<p class="tiny mut">불러오는 중…</p>`;
      let Q; try { Q = await questions(key); } catch (e) { if (key === S.area) body.innerHTML = `<p class="tiny mut">문제를 불러오지 못했어요. 분야를 다시 골라 주세요.</p>`; return; }
      if (key !== S.area) return;
      const todo = Q.filter(x => wrongOnly ? S.wrong[x.id] : !S.done[x.id]), solved = Q.filter(x => S.done[x.id]).length, nWrong = Q.filter(x => S.wrong[x.id]).length;
      const tail = `<div class="lk2" style="margin-top:12px"><button data-wrong>${wrongOnly ? "이어서 풀기" : `틀린 문제 다시 (${nWrong})`}</button></div>`;
      const x = todo[0];
      if (!x) body.innerHTML = `<p style="line-height:1.7">${wrongOnly ? "이 분야에 남은 틀린 문제가 없어요." : "이 분야를 다 풀었어요."}</p>${wrongOnly ? "" : `<button data-reset>처음부터 다시</button>`}${tail}`;
      else {
        const o = mix(x.o), right = o.indexOf(x.o[0]);
        body.innerHTML = `<div class="tiny mut" style="margin-top:10px">푼 ${solved} / ${Q.length}</div><p style="font-weight:700;line-height:1.6">${esc(x.q)}</p>${o.map((v, i) => `<button data-o="${i}">${esc(v)}</button>`).join("")}<div data-why></div>${tail}`;
        let answered = false;
        body.querySelectorAll("[data-o]").forEach(b => b.onclick = () => {
          if (answered) return; answered = true; const ok = +b.dataset.o === right;
          S.done[x.id] = 1; if (ok) delete S.wrong[x.id]; else S.wrong[x.id] = 1; save();
          body.querySelector(`[data-o="${right}"]`).classList.add("ok"); if (!ok) b.classList.add("no");
          body.querySelector("[data-why]").innerHTML = `<p class="lsay" style="margin-top:12px">${ok ? "맞았어요. " : "틀렸어요. "}${esc(x.e)}</p><button data-next style="text-align:center">다음 문제</button>`;
          body.querySelector("[data-next]").onclick = () => { if (wrongOnly && ok === false) Q.push(Q.splice(Q.indexOf(x), 1)[0]); run(); };
        });
      }
      const w = body.querySelector("[data-wrong]"); w.onclick = () => { wrongOnly = !wrongOnly; run(); };
      const r = body.querySelector("[data-reset]"); if (r) r.onclick = () => { Q.forEach(x => delete S.done[x.id]); save(); run(); };
    };
    sel.onchange = () => { S.area = sel.value; wrongOnly = false; save(); run(); };
    run();
  }};
})();
