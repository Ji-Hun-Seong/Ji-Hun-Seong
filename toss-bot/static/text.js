// 글자 크기 (휴대폰·태블릿) — 화면 폭을 좁게 잡아 글자·버튼·차트를 같은 비율로 키움. 이 기기에만 저장. 주소 끝 ?text=1·2 로도 켤 수 있음
(function () {
  const S = [1, 1.15, 1.3], N = ["보통", "크게", "아주 크게"], m = document.querySelector('meta[name="viewport"]');
  if (!m || !matchMedia("(pointer: coarse)").matches) return;                  // PC는 브라우저의 확대(⌘ +)를 씀
  const base = m.content, get = () => { try { return +localStorage.getItem("text") || 0; } catch (e) { return now; } };
  let now = 0;
  const q = new URLSearchParams(location.search).get("text");
  if (/^[012]$/.test(q || "")) { now = +q; try { localStorage.setItem("text", q); } catch (e) {} } else now = get();
  if (!S[now]) now = 0;
  function apply() {
    const a = Math.min(screen.width, screen.height), b = Math.max(screen.width, screen.height), w = matchMedia("(orientation: landscape)").matches ? b : a;
    const s = Math.max(1, Math.min(S[now], w / 300));                          // 작은 폰에서 칸이 깨지지 않게 폭 300은 남김
    const c = s === 1 ? base : `width=${Math.floor(w / s)}, initial-scale=${s.toFixed(3)}, maximum-scale=${s.toFixed(3)}, viewport-fit=cover`;
    if (m.content !== c) m.content = c;
  }
  apply(); matchMedia("(orientation: landscape)").addEventListener("change", apply);
  document.addEventListener("DOMContentLoaded", () => {
    const t = document.getElementById("thBtn"); if (!t) return;
    const b = document.createElement("button"); b.className = "thbtn"; b.id = "txBtn"; t.before(b);
    const draw = () => { b.textContent = now ? ["", "글자 크게", "글자 최대"][now] : "글자"; b.setAttribute("aria-label", "글자 크기: " + N[now] + ". 누르면 바뀝니다"); };
    b.onclick = () => { now = (now + 1) % S.length; try { localStorage.setItem("text", now); } catch (e) {} apply(); draw(); setTimeout(() => dispatchEvent(new Event("resize")), 150); };
    draw();
  });
})();
