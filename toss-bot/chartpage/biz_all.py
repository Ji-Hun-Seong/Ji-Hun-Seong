"""
biz_all.py — 코스피 보통주 전체의 '이 회사, 한눈에' 자료를 밤에 미리 읽어 두고, 빈칸을 기록 (주문과 무관, 조회만)

  · 하루 PER_RUN 개씩 — 가장 오래 안 본 종목부터. DART 하루 한도(2만 건)를 공시 감시와 나눠 쓰므로 조금씩
  · 읽은 것은 화면이 쓰는 것과 같은 디스크 캐시(state/biz, dartfin)에 저장 → 처음 여는 종목도 빨리 뜸
  · 결과: state/biz_coverage.json (종목별), state/biz_coverage.txt (요약과 빈칸 종목)

  python chartpage/biz_all.py        # 한 번 실행
"""
from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
PER_RUN = int(os.environ.get("BIZ_ALL_PER_RUN", "160"))
OUT = os.path.join(ROOT, "state", "biz_coverage.json")
LABEL = {"money": "손익·현금·빚", "seg": "사업별 매출", "dev": "개발 중인 것", "cust": "누구에게 파나", "share": "점유율"}


def load_env():
    p = os.path.join(ROOT, ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.split(" #")[0].strip().strip('"').strip("'"))


def kospi() -> list:
    """코스피 보통주 전체 (ETF·우선주·스팩 제외, 시총 제한 없음)"""
    import re
    import requests
    import data_sources as ds
    cmap = {c["code"]: c.get("corp_code") for c in ds.load_corps()}
    out, seen = [], set()
    for page in range(1, 40):
        j = requests.get("https://m.stock.naver.com/api/stocks/marketValue/KOSPI", params={"page": page, "pageSize": 100},
                         headers={"User-Agent": "Mozilla/5.0"}, timeout=15).json()
        items = j.get("stocks", []) if isinstance(j, dict) else j
        if not items:
            break
        for it in items:
            c, n = it.get("itemCode"), it.get("stockName") or ""
            if it.get("stockEndType") == "stock" and c not in seen and c.endswith("0") and not re.search(r"스팩|\d+호$", n) and cmap.get(c):
                seen.add(c)
                out.append({"code": c, "name": n, "corp": cmap[c]})
    return out


def one(x: dict) -> dict:
    import biz
    import dart_fin
    fin = dart_fin.build(x["corp"])
    m = {} if fin.get("error") else biz.kr_money(fin, None)
    f = biz.sure(biz.tidy(biz.kr_facts(x["code"], x["corp"], m.get("rev")) or {}, x["name"]), x["code"], x["name"], m.get("rev"))
    cu = f.get("cust") or {}
    return {"money": bool(m.get("rev")), "seg": bool(f.get("seg")), "dev": bool(f.get("dev")),
            "cust": bool(cu.get("names") or cu.get("orders") or cu.get("share")), "share": bool(f.get("share"))}


def report(R: dict, total: int) -> str:
    done = [v for v in R.values() if "money" in v]
    lines = [f"코스피 {total}종목 중 {len(done)}종목 읽음 · 오류 {sum('error' in v for v in R.values())}"]
    for k, t in LABEL.items():
        lines.append(f"  {t}: {sum(v[k] for v in done)}종목에 있음 / {sum(not v[k] for v in done)}종목 빈칸")
    for k in ("money", "seg"):
        lines.append(f"\n[{LABEL[k]} 빈칸] " + ", ".join(v["name"] for v in done if not v[k]))
    lines.append("\n[오류] " + ", ".join(f"{v['name']}({v['error']})" for v in R.values() if "error" in v))
    return "\n".join(lines) + "\n"


def main():
    load_env()
    try:
        with open(OUT, encoding="utf-8") as h:
            R = json.load(h)
    except (OSError, ValueError):
        R = {}
    U = kospi()
    if len(U) < 500:
        raise SystemExit(f"코스피 목록이 {len(U)}개뿐 — 중단")
    bad = 0
    for x in sorted(U, key=lambda x: R.get(x["code"], {}).get("t", 0))[:PER_RUN]:
        try:
            R[x["code"]] = {"name": x["name"], "t": time.time(), **one(x)}
            bad = 0
        except Exception as e:
            msg = f"{type(e).__name__}: {str(e)[:80]}"
            if "020" in msg or "한도" in msg:              # DART 사용 한도 → 바로 멈춤 (공시 감시 몫을 남김)
                print("DART 한도 — 중단", flush=True)
                break
            R[x["code"]] = {"name": x["name"], "t": time.time(), "error": type(e).__name__}
            bad += 1
            if bad >= 5:
                print("연속 5번 실패 — 중단:", msg, flush=True)
                break
        time.sleep(1.5)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    R = {c: v for c, v in R.items() if c in {x["code"] for x in U}}
    with open(OUT + ".tmp", "w", encoding="utf-8") as h:
        json.dump(R, h, ensure_ascii=False)
    os.replace(OUT + ".tmp", OUT)
    s = report(R, len(U))
    with open(OUT[:-5] + ".txt", "w", encoding="utf-8") as h:
        h.write(s)
    print(time.strftime("%F %T"), s.split("\n\n")[0], flush=True)


if __name__ == "__main__":
    main()
