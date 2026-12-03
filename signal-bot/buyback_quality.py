"""buyback_quality.py — '좋은 자사주 공시' 판별 (토스봇 실매매 + 장중 공시 알림 공용, requests만 사용)

매수 = [① 52주 고점 대비 -30% 이하  또는  ② 1년 안 재매입]  그리고  [③ 매입 규모가 시총의 1% 이상 (금액 모르면 통과)]
      그리고  [④ 시총 5조 미만 (2026-11-27 추가)]   ※ ⭐ 확실 등급은 표시용 (아래 CAP_MAX 설명)
  백테스트(README 8차, 2014~2026 자사주 원공시 1,315건, 다음 날 시가 → 10일 초과수익):
  ①② 둘 다 아님: IS -0.6%·OOS 0.0% → 제외 / 규모 1% 미만: IS +0.1%·OOS +0.5% → 제외
  최종: 거래당 IS +1.7%·OOS +2.6%, 7종목 포트폴리오 연 20.4%·MDD -27%·Sharpe 1.64, 손실 연도 없음
검증해 보니 효과 없어서 매수 이유에서 뺀 것(표시만 함): 시총 3% 이상(1~3%와 차이 없음), 소각 목적,
  밸류업 약속 이행(17건 +0.3%), 저PBR(거래당은 조금 낫지만 기회가 줄어 연수익 하락).
밸류업 계획 공시 자체도 매수하지 않음: 공시 후 60일 -4.4%(t -3.3, 2024~).
"""
from __future__ import annotations

import io
import os
import re
import time
import zipfile
from datetime import datetime, timedelta

import requests

# 재무 필터(2026-12-04, 사용자 요청: 매출·영업이익이 늘고 적자가 아닌 회사만) — ※ 과거 데이터로 검증 안 됨(아래 fin_check 설명)
#   off      끔
#   shadow   막지는 않고 통과/미달만 기록(알림·exec 로그에 표시) → 가상 운용 중 효과 확인용
#   noloss   최근 사업연도 영업이익 > 0
#   growth   noloss + 매출·영업이익이 전년보다 증가 (기본)
#   strict3  growth + 그 전 해에도 매출·영업이익이 증가 (3개년 연속)
FIN_MODE = (os.environ.get("FIN_MODE") or "growth").strip().lower()

DART = "https://opendart.fss.or.kr/api"
UA = {"User-Agent": "Mozilla/5.0"}
BB_PAT = r"자기주식취득신탁계약체결결정|^(?:주요사항보고서\()?자기주식취득결정"
VU_PAT = r"기업가치제고계획"
SIZE_MIN = 0.01        # 시총 대비 1% 미만이면 제외
BIG = 0.03             # 아빠 기준(연 3%) — 알림 표시용
DD_MAX = -0.30         # 52주 고점 대비 -30%
CAP_MAX = 5e12         # 시총 5조 이상은 제외 (2026-11-27 백테스트: 좋은 공시라도 10일 초과수익 +0.1%, 5조 미만은 +2.5%)
# ⭐ 확실 등급 점수(공시 시점에 아는 것만): 시총 1조 미만 +1, 3천억 미만 +1, 52주 고점 -30%↓ +1, 직전 20일 -10%↓ +1
#   좋은 공시 & 5조 미만 & 규모 1%↑ 중 3점↑(⭐): 10일 초과수익 ~2020 +3.7% / 2021~ +3.8%, 승률 64~67%, 연 20건
#   4점(⭐⭐): +5.5% / +7.3%, 연 8건 (표본 적음). 매수 규칙은 같고 표시만 다름.
NUM = r"(-?[\d,]+(?:\.\d+)?)"


def _n(x):
    return float(str(x).replace(",", ""))


# ── 같은 그룹 중복 매수 방지용 (백테스트 improve.py 와 같은 접두어 규칙) ──
# '현대' '대한' 처럼 이름만 같고 남남인 회사가 많아서, 접두어가 모호한 곳은 실제 그룹별로 직접 지정한다.
GROUP_PAT = r"^(한화|SNT|삼성|SK|LG|롯데|GS|CJ|두산|DB|KG|HD현대|HD|포스코|동원|코오롱|효성|한진|HL)"
GROUP_EXACT = [  # (그룹명, 회사 이름 패턴) — 위에서부터 먼저 맞는 것
    ("현대차그룹", r"^(현대차|현대자동차|기아|현대모비스|현대위아|현대로템|현대제철|현대글로비스|현대오토에버|현대건설|현대엘리베이터|현대카드|현대캐피탈|현대트랜시스|이노션)"),
    ("현대백화점그룹", r"^(현대백화점|현대지에프홀딩스|현대그린푸드|현대홈쇼핑|현대리바트|현대퓨처넷|한섬|지누스)"),
    ("HD현대", r"^(HD현대|한국조선해양|현대미포|현대일렉트릭|현대두산인프라코어)"),
    ("현대해상", r"^(현대해상|HK이노엔)"),
    ("HDC", r"^(HDC|IPARK|아이파크)"),
    ("한진", r"^(대한항공|한진|진에어|한국공항)"),
]


def group_of(name: str | None) -> str | None:
    n = (name or "").strip()
    for g, pat in GROUP_EXACT:
        if re.match(pat, n):
            return g
    if n.startswith(("현대", "대한")):      # 위에 없는 '현대…' '대한…' 은 남남으로 본다
        return None
    m = re.match(GROUP_PAT, n)
    return m.group(1) if m else None


# ── 재무 필터 ────────────────────────────────────────────────────
_fin_cache: dict = {}
# 2026-12-04: '이상형' = PBR 1 미만 + 소각 목적 + 매입 규모 시총 1%↑ + 시총 5조 미만 (백테스트 26건, 10일 초과수익 +2.9%, -10%↓ 손실 0건, 표본 작음)
# IDEAL_MODE: off | mark(기본: 표시·기록만, 매수 이유 아님) | on(지금 규칙 OR 이상형 → 매수. 백테스트 연 26.3%→27.8%)
IDEAL_MODE = (os.environ.get("IDEAL_MODE") or "mark")
_REV = ("매출액", "수익(매출액)", "영업수익", "매출")
_OP = ("영업이익", "영업이익(손실)")
_NI = ("당기순이익", "당기순이익(손실)", "연결당기순이익")      # 영업이익이 없는 금융업 대비 (순이익으로 대체)


def _amt(x):
    s = re.sub(r"[^\d\-]", "", str(x or ""))
    return float(s) if s not in ("", "-") else None


def fin_years(corp_code: str, key: str, day: str) -> dict | None:
    """공시 시점에 이미 나와 있던 최근 사업보고서의 [당기, 전기, 전전기] 매출·영업이익(원). 없거나 실패하면 None.
    DART fnlttSinglAcnt (사업보고서 11011): 한 번 호출로 3개 연도(thstrm/frmtrm/bfefrmtrm)가 나옴. 연결(CFS) 우선, 없으면 개별(OFS).
    1~3월 공시는 아직 직전 사업보고서가 안 나왔으므로 전전년도(fetch_bb_detail.py 와 같은 규칙).
    영업이익 행이 없으면(금융업 등) 당기순이익으로 대체하고 op_label 에 표시."""
    d = datetime.strptime(day, "%Y%m%d")
    fy = d.year - 2 if d.month <= 3 else d.year - 1
    k = (corp_code, fy)
    if k in _fin_cache:
        return _fin_cache[k]
    out = None
    try:
        j = requests.get(f"{DART}/fnlttSinglAcnt.json", params={"crtfc_key": key, "corp_code": corp_code,
                         "bsns_year": str(fy), "reprt_code": "11011"}, timeout=20).json()
        rows = j.get("list", []) if j.get("status") == "000" else []
        for div in ("CFS", "OFS"):
            inc = [r for r in rows if r.get("fs_div") == div and r.get("sj_div") in ("IS", "CIS")]
            nm = lambda r: re.sub(r"\s+", "", r.get("account_nm") or "")
            three = lambda r: [_amt(r.get("thstrm_amount")), _amt(r.get("frmtrm_amount")), _amt(r.get("bfefrmtrm_amount"))]
            rev = next((r for n in _REV for r in inc if nm(r) == n), None)
            op = next((r for n in _OP for r in inc if nm(r) == n), None)
            label = "영업이익"
            if op is None:
                op = next((r for n in _NI for r in inc if nm(r) == n), None); label = "순이익(영업이익 없음)"
            if rev and op:
                bs = [r for r in rows if r.get("fs_div") == div and r.get("sj_div") == "BS"]
                eq = next((r for r in bs if nm(r) == "자본총계"), None)
                out = {"fy": fy, "div": div, "rev": three(rev), "op": three(op), "op_label": label,
                       "equity": _amt(eq.get("thstrm_amount")) if eq else None}
                break
    except Exception:
        out = None
    if out is not None:                      # 실패는 캐시하지 않음(다음에 다시 시도)
        _fin_cache[k] = out
    return out


def fin_check(fy: dict | None, mode: str = FIN_MODE) -> tuple[bool | None, str]:
    """(통과 여부, 설명). 자료가 없으면 (None, ...). 과거 데이터로 효과를 검증하지 못한 사용자 선호 필터:
    ChatGPT 안 C(재무 근사: 자본·PBR)는 효과가 없었고, 영업이익·매출 증가 조건은 과거 공시별 재무 데이터가 없어 백테스트 못 함."""
    if mode == "off":
        return True, ""
    if not fy:
        return None, "재무 조회 실패/없음"
    rev, op = fy["rev"], fy["op"]
    f = lambda v: "?" if v is None else f"{v / 1e8:,.0f}"
    txt = f"{fy['fy']}년 매출 {f(rev[2])}→{f(rev[1])}→{f(rev[0])}억 · {fy['op_label']} {f(op[2])}→{f(op[1])}→{f(op[0])}억"
    if rev[0] is None or rev[1] is None or op[0] is None or op[1] is None:
        return None, "재무 일부 없음: " + txt
    ok = op[0] > 0
    if mode in ("growth", "strict3"):
        ok = ok and rev[0] > rev[1] and op[0] > op[1]
    if mode == "strict3":
        if rev[2] is None or op[2] is None:
            return None, "3개년 자료 없음: " + txt
        ok = ok and rev[1] > rev[2] and op[1] > op[2]
    return ok, txt


def doc_text(rcept_no: str, key: str) -> str:
    """DART 원문(zip 안 XML)을 태그 없는 텍스트로. 실패하면 ''."""
    try:
        r = requests.get(f"{DART}/document.xml", params={"crtfc_key": key, "rcept_no": rcept_no}, timeout=30)
        z = zipfile.ZipFile(io.BytesIO(r.content))
        raw = " ".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist())
    except Exception:
        return ""
    t = re.sub(r"<[^>]+>", " ", raw)
    t = re.sub(r"&nbsp;|&#160;", " ", t)
    return re.sub(r"\s+", " ", t)


def bb_amount(text: str, trust: bool, price: float | None = None) -> float | None:
    """자사주 취득결정·신탁계약 원문의 금액(원). 금액이 없으면 예정 주식수 × 가격."""
    if not text:
        return None
    m = (re.search(r"계약금액\s*\(원\)\s*" + NUM, text) if trust else
         re.search(r"취득예(?:상|정)금액\s*\(원\)\s*보통주식\s*" + NUM, text))
    if m and _n(m.group(1)) > 0:
        return _n(m.group(1))
    m = re.search(r"취득예정주식\s*(?:수)?\s*\(주\)\s*보통주식\s*" + NUM, text)
    if m and price and _n(m.group(1)) > 0:
        return _n(m.group(1)) * price
    return None


def _won(num: str, unit: str) -> float:
    v = _n(num)
    return v * (1e12 if unit == "조" else 1e8 if unit == "억" else 1e6 if unit == "백만" else 1)


def pledge_per_year(text: str) -> float | None:
    """밸류업 계획 원문에서 '연간' 자사주 매입 약속 금액(원). 예: '2027~2029년 자사주 매입·소각 500억원' → 166.7억.
    연도 범위가 없으면 1년으로 본다. 여러 개면 가장 큰 값."""
    best = None
    for m in re.finditer(r"자사주|자기주식", text or ""):
        win = text[max(0, m.start() - 80): m.end() + 120]
        am = re.search(r"([\d,]+(?:\.\d+)?)\s*(조|억|백만)\s*원", win)
        if not am:
            continue
        if not re.search(r"매입|취득|소각", win):
            continue
        years = 1
        yr = re.search(r"(20\d\d)\s*년?\s*[~\-–∼]\s*(?:20)?(\d\d)\s*년?", win)
        if yr:
            y1, y2 = int(yr.group(1)), int(yr.group(2)) % 100 + 2000
            if 0 <= y2 - y1 <= 9:
                years = y2 - y1 + 1
        v = _won(am.group(1), am.group(2)) / years
        best = v if best is None or v > best else best
    return best


def mcap(code: str) -> float | None:
    """네이버 시가총액(원)."""
    try:
        j = requests.get(f"https://m.stock.naver.com/api/stock/{code}/integration", headers=UA, timeout=15).json()
    except Exception:
        return None
    for it in j.get("totalInfos", []):
        if it.get("code") == "marketValue":
            s = (it.get("value") or "").replace(",", "")
            jo, eok = re.search(r"([\d.]+)조", s), re.search(r"([\d.]+)억", s)
            v = (float(jo.group(1)) * 1e12 if jo else 0) + (float(eok.group(1)) * 1e8 if eok else 0)
            return v or None
    return None


def corp_filings(corp_code: str, key: str, bgn: str, end: str) -> list:
    """한 회사의 주요사항(B)·거래소(I) 원공시 목록(정정 제외)."""
    out = []
    for ty in ("B", "I"):
        try:
            j = requests.get(f"{DART}/list.json", params={"crtfc_key": key, "corp_code": corp_code, "pblntf_ty": ty,
                             "bgn_de": bgn, "end_de": end, "page_count": 100}, timeout=20).json()
        except Exception:
            continue
        out += [x for x in j.get("list", []) if not re.sub(r"\s+", "", x.get("report_nm", "")).startswith("[")]
        time.sleep(0.2)
    return out


def assess(*, code: str, corp_code: str | None, rcept_no: str, trust: bool, key: str, day: str,
           closes: list | None = None, price: float | None = None, text: str | None = None) -> dict:
    """closes: 공시 전날까지 일봉 종가(최근 250개 이상이면 52주 고점 계산). day: YYYYMMDD.
    반환: good, reasons(통과 이유), notes(참고), pct, dd, repeat, pledge_pct"""
    r = {"good": False, "reasons": [], "notes": []}
    if closes and len(closes) >= 60:
        hi = max(closes[-250:])
        r["dd"] = closes[-1] / hi - 1
        if r["dd"] <= DD_MAX:
            r["reasons"].append(f"52주 고점 대비 {r['dd']:.0%} (많이 빠진 뒤 매입)")
        else:
            r["notes"].append(f"52주 고점 대비 {r['dd']:.0%}")
    price = price or (closes[-1] if closes else None)
    text = text if text is not None else doc_text(rcept_no, key)
    amt = bb_amount(text, trust, price)
    cap = mcap(code)
    if amt and cap:
        r["pct"] = amt / cap
        r["notes"].append(f"매입 규모 {amt / 1e8:,.0f}억 = 시총 {cap / 1e8:,.0f}억의 {r['pct']:.1%}"
                          + (" (시총 3%↑ 큰 매입)" if r["pct"] >= BIG else " (1% 미만 → 제외)" if r["pct"] < SIZE_MIN else ""))
    if corp_code:
        d = datetime.strptime(day, "%Y%m%d")
        hist = corp_filings(corp_code, key, (d - timedelta(days=730)).strftime("%Y%m%d"), (d - timedelta(days=1)).strftime("%Y%m%d"))
        one_y = (d - timedelta(days=365)).strftime("%Y%m%d")
        prev = [x for x in hist if x.get("rcept_dt", "") >= one_y and re.search(BB_PAT, re.sub(r"\s+", "", x.get("report_nm", "")))]
        r["repeat"] = bool(prev)
        if prev:
            r["reasons"].append(f"1년 안 재매입(이전 {len(prev)}건)")
        vu = [x for x in hist if re.search(VU_PAT, re.sub(r"\s+", "", x.get("report_nm", "")))]
        if vu:
            vu.sort(key=lambda x: x["rcept_no"])
            yearly = pledge_per_year(doc_text(vu[-1]["rcept_no"], key))
            if yearly and cap:
                r["pledge_pct"] = yearly / cap
                msg = f"밸류업 약속 연 {yearly / 1e8:,.0f}억(시총의 {r['pledge_pct']:.1%}) 이행"
                r["notes"].append(msg)
    r["small"] = r.get("pct") is not None and r["pct"] < SIZE_MIN
    r["cap"] = cap
    r["huge"] = bool(cap and cap >= CAP_MAX)
    if r["huge"]:
        r["notes"].append(f"시총 {cap / 1e12:,.1f}조 → 5조 이상 대형주 제외(백테스트 초과수익 0%)")
    # 2026-12-04: 시총을 못 구하면 5조 제외 규칙이 조용히 통과되던 구멍(삼성에스디에스 18조 매수) → 못 구하면 안 산다
    r["cap_unknown"] = cap is None
    if r["cap_unknown"]:
        r["notes"].append("시총 조회 실패 → 안전을 위해 안 삼")
    # 재무 필터 (FIN_MODE). 자료를 못 구하면 growth 계열은 안 산다(shadow/off 는 통과)
    r["fin_ok"], r["fin"] = True, ""
    if FIN_MODE != "off":
        okf, why = fin_check(fin_years(corp_code, key, day) if corp_code else None)
        r["fin"] = why
        r["fin_pass"] = okf                       # shadow 기록용 (True/False/None)
        if FIN_MODE != "shadow":
            r["fin_ok"] = bool(okf)
            if okf is not True:
                r["notes"].append(("재무 기준 미달: " if okf is False else "재무 확인 불가 → 안 삼: ") + why)
        elif okf is not True:
            r["notes"].append(f"(그림자 기록) 재무 기준 {'미달' if okf is False else '확인 불가'}: {why}")
    # 이상형 판정 (PBR = 시총 / 최근 사업보고서 자본총계, 소각 문구는 공시 원문)
    r["ideal"], r["pbr"] = False, None
    if IDEAL_MODE != "off":
        eq = (fin_years(corp_code, key, day) or {}).get("equity") if corp_code else None
        if cap and eq and eq > 0:
            r["pbr"] = cap / eq
        burn = bool(re.search(r"전량\s*소각|소각\s*(예정|할\s*예정)|소각을?\s*목적", text or ""))
        r["burn"] = burn
        r["ideal"] = bool(r["pbr"] is not None and r["pbr"] < 1 and burn and not r["small"]
                          and r.get("pct") is not None and not r["huge"])
        if r["ideal"]:
            r["notes"].append(f"⭐ 이상형: PBR {r['pbr']:.2f}·소각 목적·규모 {r['pct']:.1%}"
                              + ("" if IDEAL_MODE == "on" else " (표시만, 매수 이유 아님)"))
            if IDEAL_MODE == "on":
                r["reasons"].append(f"이상형(PBR {r['pbr']:.2f} + 소각 + 규모 {r['pct']:.1%})")
    pts = 0
    if cap:
        pts += (cap < 1e12) + (cap < 3e11)
    if r.get("dd") is not None and r["dd"] <= DD_MAX:
        pts += 1
    if closes and len(closes) >= 21 and closes[-21] > 0:
        r["ret20"] = closes[-1] / closes[-21] - 1
        pts += r["ret20"] <= -0.10
    r["score"] = int(pts)
    r["stars"] = 2 if pts >= 4 else 1 if pts >= 3 else 0
    r["good"] = bool(r["reasons"]) and not r["small"] and not r["huge"] and not r["cap_unknown"] and r["fin_ok"]
    return r


def valueup_alert(text: str, code: str) -> dict | None:
    """밸류업 계획 공시에서 연 시총 3% 이상 자사주 매입 약속이 있으면 요약 dict (알림용, 매수 안 함)."""
    y = pledge_per_year(text)
    cap = mcap(code)
    if not y or not cap:
        return None
    return {"yearly": y, "cap": cap, "pct": y / cap, "big": y / cap >= BIG}
