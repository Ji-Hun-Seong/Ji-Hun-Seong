"""❓ 왜 움직였나 — 공시·기사 제목·수급·증권사 목표가를 모아 한 줄 이유와 근거를 만든다 (조회만, 사람이 쓴 근거만 옮김)

  이유를 고르는 순서
    ① 기사 제목이 오늘 주가 방향과 함께 적은 원인   ("원전 수주 기대에 9% 급등" → "원전 수주 기대")
    ② 오늘(전날 장 마감 뒤 포함) 나온 주요 공시       ③ 외국인·기관이 하루 거래의 10% 넘게 한쪽으로 매매
    ④ 시장과 비슷하게 움직임                        ⑤ 그 밖에는 "뚜렷한 소식 없음" — 지어내지 않음
  sure: news·filing = 근거 있음 / flow·market = 약함 / none = 못 찾음

  why.py run   크게 움직인 종목(±3%↑, 최대 90개)을 미리 계산해 state/why.json 에 저장 (cron, 20분마다)
"""
from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import email.utils
import json
import os
import re
import sqlite3
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(ROOT)
OUT = os.path.join(ROOT, "state", "why.json")
ADB = os.path.expanduser("~/analyst-research/analyst.db")
KST = dt.timezone(dt.timedelta(hours=9))
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
MOVE, LIMIT = 3.0, 90

# 주가 얘기에만 쓰는 말 (그냥 '뛰었던', '1억↑' 같은 말은 빼려고 '상승·하락'은 숫자%와 붙어 있을 때만)
UP = r"급등|강세|상한가|신고가|폭등|불기둥|껑충|들썩|급반등|반등세|\d%대?\s*(?:이상\s*)?(?:상승|올라|뛰어)|주가\s*(?:상승|↑|쑥|훨훨)"
DN = r"급락|약세|하한가|신저가|폭락|추락|\d%대?\s*(?:이상\s*)?(?:하락|내려|떨어)|주가\s*(?:하락|↓|뚝)"
MV = re.compile(UP + "|" + DN + r"|%|돌파|거래|체결|장중|장\s?초반|마감|주가|개장|특징주|시총|지분율|목표가|목표주가|[\d,]+원|주식\s*[\d만]|상승|하락|↑|↓|나홀")
SKIP = re.compile(r"순매수|순매도|시황|마감체크|종목\s?시세|상위\s?종목|상한가\s?종목|오늘의|주요\s?종목|증시|코스피|코스닥\s|테마주|관련주\s?뭐|이\s?시각|체결\s?강도|[가-힣]+\(\+?-?\d")

FILING = [  # (공시 제목 규칙, 쉬운 말, 방향 +1/-1/0)
    (r"단일판매|공급계약", "공급계약 공시", 1), (r"무상증자결정", "무상증자 결정", 1), (r"주식소각", "자사주 소각 결정", 1),
    (r"자기주식취득결정|자기주식취득신탁계약체결", "자사주 매입 결정", 1), (r"공개매수", "공개매수 공시", 1),
    (r"기술이전|품목허가|라이선스", "기술이전·허가 공시", 1), (r"잠정\)?실적|손익구조", "실적 발표", 0),
    (r"유상증자결정", "유상증자 결정", -1), (r"전환사채권발행결정|신주인수권부사채권발행결정|교환사채권발행결정", "주식으로 바뀔 수 있는 채권 발행", -1),
    (r"합병결정|분할결정|최대주주변경|영업양수|타법인주식", "회사 구조 변화 공시", 0), (r"불성실공시|매매거래정지|관리종목", "거래소 경고", -1),
    (r"조회공시", "거래소가 주가 움직임을 물어봄", 0), (r"신규시설투자", "새 시설 투자", 0), (r"현금ㆍ?·?현물배당", "배당 결정", 0)]


def _num(v):
    try:
        return float(re.sub(r"[,+%\s]", "", str(v)))
    except ValueError:
        return None


def named(title, names):
    """제목에 이 회사 이름이 따로 나오는가 — 'LS에코에너지'는 LS 가 아니고, 'NH투자증권 "현대모비스 …"'는 증권사 의견"""
    for n in names:
        if re.search(r"(?<![가-힣A-Za-z0-9&])" + re.escape(n) + r"(?=$|[^가-힣A-Za-z0-9&]|(?:은|는|이|가|의|도|에|와|과|주가|주)(?![가-힣]))", title):
            return not re.search(r"(?:증권|투자|리서치)\s*[\"'“‘:]|목표(?:주)?가", title)
    return False


# ── 기사 제목에서 원인 부분만 ─────────────────────────────
def cause(title: str, names: list[str], up: bool) -> str | None:
    """제목이 오늘 방향의 움직임을 말하고 원인도 적었으면 그 원인 구절. 아니면 None"""
    t = re.sub(r"\s-\s[^-]{1,20}$", "", title)
    if SKIP.search(t) or not named(t, names):
        return None
    if not re.search(UP if up else DN, t) or re.search(DN if up else UP, t):
        return None                                        # 방향이 다르거나 섞여 있으면 쓰지 않음
    t = re.sub(r"\[[^\]]*\]|\([^)]*\)|<[^>]*>|【[^】]*】", " ", t)
    t = re.sub(r"[\"'“”‘’`]", "", t)
    for n in sorted(names, key=len, reverse=True):
        t = re.sub(re.escape(n) + r"(?:은|는|이|가|의|도)?(?=\s|$|\W)", " , ", t)
    seg = [re.sub(r"^\W+|\W+$", "", s) for s in re.split(r"…|\.{2,}|,|;|\s[-–—|]\s|[?!]|\s/\s", t)]
    ok = [s for s in seg if s and not MV.search(s) and 4 <= len(s) <= 36 and re.search(r"[가-힣]", s) and not re.search(r"왜|이유는|어디까지|전망$|개미|주주|주목|대표이사$|선정$|캠페인|봉사|후원|이웃", s) and not re.fullmatch(r"[가-힣A-Za-z&]+(?:·[가-힣A-Za-z&]+)+", s)]
    for s in seg:                                          # "원전 수주 기대에 9%대 급등"
        m = re.match(r"^(.{3,34}?)(?:에|으로|로|에도|덕에|효과에)\s*(?:이틀째|사흘째|연일|또|장\s?초반|장중|장\s?마감\s?후)?\s*[\d.]*%?대?\s*(?:" + UP + "|" + DN + ")", s)
        if m and not MV.search(m[1]) and re.search(r"[가-힣]", m[1]):
            ok.insert(0, re.sub(r"^\W+|\W+$", "", m[1]))
    return ok[0] if ok else None


def _when(s):
    try:
        return email.utils.parsedate_to_datetime(s).astimezone(KST)
    except Exception:
        return None


# ── 자료 모으기 ───────────────────────────────────────
def news(name):
    sp = os.path.join(REPO, "surge-study")
    if sp not in sys.path:
        sys.path.insert(0, sp)
    import collect
    alt = collect.short_name(name)
    out, seen = [], set()
    for x in collect._gnews(f'"{alt}" when:3d') + collect._gnews(f'"{alt}" 특징주 when:3d'):
        w = _when(x["date"])
        if w and x["title"] not in seen:
            seen.add(x["title"]); out.append({**x, "at": w})
    return [name] + ([alt] if alt != name else []), out


def filings_all(day: str, prev: str) -> dict:
    """prev~day 전체 공시 → {코드: [공시]}. 주요 공시만"""
    key, out = os.environ.get("DART_API_KEY", ""), {}
    for d in {day, prev}:
        page = 1
        while page <= 15:
            j = requests.get("https://opendart.fss.or.kr/api/list.json", timeout=20, params={
                "crtfc_key": key, "bgn_de": d, "end_de": d, "page_no": page, "page_count": 100}).json()
            if j.get("status") != "000":
                break
            for x in j.get("list") or []:
                if x.get("stock_code"):
                    out.setdefault(x["stock_code"], []).append(x)
            if page >= int(j.get("total_page") or 1):
                break
            page += 1
    return out


def pick_filings(L, day, prev):
    out = []
    for x in sorted(L or [], key=lambda x: x["rcept_no"], reverse=True):
        t = re.sub(r"\s", "", x["report_nm"])
        if re.search(r"정정|첨부추가|해지|철회", t[:9]):
            continue
        for pat, say, sign in FILING:
            if re.search(pat, t):
                out.append({"k": "공시", "t": say, "sign": sign, "sub": x["report_nm"].strip(), "day": x["rcept_dt"],
                            "url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + x["rcept_no"]})
                break
    return out


def flow(code, day):
    """그날 외국인·기관 순매수 (억원 근사, 하루 거래량 대비 비율)"""
    try:
        r = requests.get(f"https://m.stock.naver.com/api/stock/{code}/trend", params={"pageSize": 2}, headers=UA, timeout=8).json()
    except Exception:
        return None
    x = next((x for x in r or [] if x.get("bizdate") == day), None)
    if not x:
        return None
    c, v = _num(x.get("closePrice")) or 0, _num(x.get("accumulatedTradingVolume")) or 0
    f, o = _num(x.get("foreignerPureBuyQuant")) or 0, _num(x.get("organPureBuyQuant")) or 0
    return {"f": f * c / 1e8, "o": o * c / 1e8, "fr": f / v if v else 0, "or": o / v if v else 0} if v else None


def opinions(code, last=None):
    """모아 둔 증권사 의견(analyst.db) → 최근 60일 목표가. 증권사마다 가장 최근 것과 그 앞 것을 비교"""
    if not os.path.exists(ADB):
        return None
    try:
        with sqlite3.connect(f"file:{ADB}?mode=ro", uri=True, timeout=3) as c:
            top = c.execute("SELECT max(date) FROM opinion WHERE code=?", (code,)).fetchone()[0]
            R = c.execute("SELECT date,broker,target FROM opinion WHERE code=? AND target>0 AND date>=? ORDER BY date", (
                code, (dt.datetime.now(KST) - dt.timedelta(days=400)).strftime("%Y%m%d"))).fetchall()
    except sqlite3.Error:
        return None
    since, by = (dt.datetime.now(KST) - dt.timedelta(days=60)).strftime("%Y%m%d"), {}
    for d, b, t in R:
        by.setdefault(b, []).append((d, t))
    now = {b: v for b, v in by.items() if v[-1][0] >= since}
    if not now:
        return None
    avg = sum(v[-1][1] for v in now.values()) / len(now)
    ch = [(v[-1][0], b, v[-2][1], v[-1][1]) for b, v in now.items() if len(v) > 1 and v[-1][1] != v[-2][1]]
    return {"n": len(now), "avg": round(avg), "gap": round((avg / last - 1) * 100, 1) if last else None, "asof": top,
            "up": sum(x[3] > x[2] for x in ch), "down": sum(x[3] < x[2] for x in ch), "last": max(ch) if ch else None}


# ── 합치기 ───────────────────────────────────────────
def eok(v):
    v = abs(v)
    return f"{v / 1e4:.1f}조원" if v >= 1e4 else f"{v:,.0f}억원"


def build(code, name, chg, last, day, prev, F, mkt=None) -> dict:
    """day·prev = YYYYMMDD (가장 최근 거래일과 그 전 거래일), chg = 등락률 %, mkt = 코스피 등락률 %"""
    up = chg > 0
    d0 = dt.datetime.strptime(day, "%Y%m%d").replace(tzinfo=KST)
    items, line, sure = [], None, "none"
    try:
        names, N = news(name)
    except Exception:
        names, N = [name], []
    N = [x for x in N if named(x["title"], names)]
    hit = {}
    for x in N:
        if x["at"] >= d0 and x["at"] < d0 + dt.timedelta(days=1, hours=8):
            c = cause(x["title"], names, up)
            if c:
                hit.setdefault(c, []).append(x)
    # 같은 원인을 말한 기사가 많은 것 → 낱말이 다른 기사 제목에도 많이 나오는 것 → 먼저 나온 것
    pool = " ".join(x["title"] for x in N)
    def weight(c):
        w = [z for z in re.split(r"[\s·]+", c) if len(z) >= 2]
        return (len(hit[c]), sum(min(pool.count(z), 6) for z in w) / max(len(w), 1))
    best = sorted(hit, key=weight, reverse=True)
    shown = set()
    for c in best[:3]:
        x = hit[c][0]; shown.add(x["title"])
        items.append({"k": "기사", "t": re.sub(r"\s-\s[^-]{1,20}$", "", x["title"]), "sub": f"{x['source']} · {x['at']:%m/%d %H:%M}", "url": x["link"]})
    fl = [f for f in pick_filings(F.get(code), day, prev)]
    good = [f for f in fl if f["sign"] == (1 if up else -1)]
    if best:
        line, sure = best[0], "news"
    elif good:
        line, sure = good[0]["t"], "filing"
    items = [{k: f[k] for k in ("k", "t", "sub", "url")} for f in (good + [f for f in fl if f not in good])[:3]] + items
    w = flow(code, day)
    if w:
        A = [(n, v, r) for n, v, r in (("외국인", w["f"], w["fr"]), ("기관", w["o"], w["or"])) if abs(v) >= 1]
        if A:
            items.append({"k": "수급", "t": " · ".join(f"{n} {eok(v)} {'순매수' if v > 0 else '순매도'}" for n, v, _ in A), "sub": f"{day[4:6]}/{day[6:]} 하루"})
        S = [n for n, v, r in A if (v > 0) == up and abs(r) >= .10]
        if not line and S:
            line, sure = "·".join(S) + (" 매수가 몰림" if up else " 매도가 몰림"), "flow"
    if mkt is not None and abs(mkt) >= .7:
        items.append({"k": "시장", "t": f"코스피 {mkt:+.2f}%", "sub": "같은 날 시장 전체"})
        if not line and (mkt > 0) == up and abs(chg) <= abs(mkt) * 1.8:
            line, sure = "시장과 함께 " + ("오름" if up else "내림"), "market"
    if not line:
        line = "뚜렷한 소식 없음"
        for x in sorted(N, key=lambda x: x["at"], reverse=True):
            if len([i for i in items if i["k"] == "기사"]) >= 2:
                break
            if x["title"] not in shown and not SKIP.search(x["title"]):
                shown.add(x["title"])
                items.append({"k": "기사", "t": re.sub(r"\s-\s[^-]{1,20}$", "", x["title"]), "sub": f"{x['source']} · {x['at']:%m/%d %H:%M}", "url": x["link"]})
    return {"code": code, "name": name, "chg": round(chg, 2), "day": day, "line": line, "sure": sure, "items": items,
            "op": opinions(code, last), "n_news": sum(len(v) for v in hit.values()), "at": dt.datetime.now(KST).strftime("%m/%d %H:%M")}


def days(api):
    """최근 두 거래일(YYYYMMDD)과 코스피 등락률 — 지수 일봉이 있는 날 = 거래일"""
    j = api.index_candles("KOSPI", 3)
    L = sorted((j.get("candles") if isinstance(j, dict) else j) or [], key=lambda x: x["timestamp"])
    a, b = L[-2], L[-1]
    return b["timestamp"][:10].replace("-", ""), a["timestamp"][:10].replace("-", ""), (float(b["closePrice"]) / float(a["closePrice"]) - 1) * 100


def run(limit=LIMIT, base="http://127.0.0.1:8080", out=OUT):
    sys.path.insert(0, ROOT)
    import bot
    t0 = time.time()
    P = requests.get(base + "/api/board-px?m=kr", timeout=40).json().get("px") or {}
    b = requests.get(base + "/api/board?m=kr", timeout=40).json()
    ci, ni = b["cols"].index("c"), b["cols"].index("n")
    names = {r[ci]: r[ni] for r in b["rows"]}
    day, prev, mkt = days(bot.api())
    F = filings_all(day, prev)
    mv = sorted((c for c, v in P.items() if c in names and v[1] is not None and abs(v[1]) >= MOVE), key=lambda c: -abs(P[c][1]))[:limit]
    res, bad = {}, 0
    with cf.ThreadPoolExecutor(4) as ex:
        fs = {ex.submit(build, c, names[c], P[c][1], P[c][0], day, prev, F, mkt): c for c in mv}
        for f in cf.as_completed(fs):
            try:
                res[fs[f]] = f.result()
            except Exception as e:
                bad += 1; print(fs[f], type(e).__name__, str(e)[:100], flush=True)
    fil = {}                                                # 크게 안 움직인 종목도 오늘 나온 주요 공시는 표시
    for c, L in F.items():
        if c in names and c not in res:
            p = [f for f in pick_filings(L, day, prev) if f["day"] == day]
            if p:
                fil[c] = p[0]["t"]
    if mv and bad > len(mv) / 2:
        raise RuntimeError(f"절반 넘게 실패 {bad}/{len(mv)} → 저장 안 함")
    with open(out + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"day": day, "at": dt.datetime.now(KST).isoformat(timespec="minutes"), "why": res, "filing": fil}, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(out + ".tmp", out)
    n = {k: sum(v["sure"] == k for v in res.values()) for k in ("news", "filing", "flow", "market", "none")}
    print(f"{dt.datetime.now(KST):%m-%d %H:%M} 움직인 종목 {len(res)} {n} 공시만 {len(fil)} 실패 {bad} {time.time() - t0:.0f}초", flush=True)
    return res


if __name__ == "__main__" and sys.argv[1:2] == ["run"]:
    run()
