"""눈여겨볼 공시 — 최근 며칠의 코스피 공시 가운데, 과거(2014~2026)에 그 뒤 주가가 뚜렷하게 달랐던 종류만 (시험: bt/allev3.py, split.py)"""
import datetime as dt, re
import atlasdb, rating
KST = dt.timezone(dt.timedelta(hours=9))
BAD = [(r"^조회공시요구\(현저한시황변동\)(?!에대한답변)", "주가 급변 조회공시"), (r"^투자유의안내$", "투자유의 안내"), (r"^소송등의제기ㆍ신청\(경영권분쟁소송\)$", "경영권 다툼 소송"),
       (r"^유상증자또는주식관련사채등의발행결과", "새 주식이나 전환사채 발행"), (r"^전환가액ㆍ신주인수권행사가액ㆍ교환가액의조정", "전환가격 조정"), (r"^수시공시의무관련사항\(공정공시\)$", "미리 알린 계획")]
BUY = r"^주요사항보고서\(자기주식취득결정\)$"


SAY = {"a": "많이 빠졌거나 1년 안에 또 사는 회사입니다. 과거에는 10거래일 동안 평균보다 2.1%(2014~2020년), 2.7%(2021~2026년) 더 올랐습니다.",
       "b": "시가총액이 5조원을 넘거나, 처음 사면서 주가도 많이 빠지지 않은 회사는 평균과 비슷하거나 못했습니다.",
       "foot": "살 양이 시가총액의 1%도 안 되면 효과가 없었으니 원문에서 금액을 확인하세요."}


BB = [(r"^주요사항보고서\(자기주식취득결정\)$", "직접 취득"), (r"^주요사항보고서\(자기주식취득신탁계약체결결정\)$", "신탁 계약")]


def buybacks(days=30):
    """자사주 취득 공시를 날짜순으로만 (조회용에도 나감 — 우리 기준·평가·순서는 절대 넣지 않음)"""
    n = dt.datetime.now(KST).date(); d0 = int((n - dt.timedelta(days=days)).strftime("%Y%m%d")) * 100000; c = atlasdb.con(); out = []
    try:
        N = {k: (nm, m) for k, nm, m in c.execute("SELECT code,name,market FROM stock")}
        for i, code, title, url in c.execute("SELECT id,code,title,url FROM doc WHERE id>=? AND kind='공시' AND title LIKE '%자기주식취득%' ORDER BY id DESC", (d0,)):
            t = re.sub(r"\s+", "", title or ""); s = str(i); k = next((nm for p, nm in BB if re.match(p, t)), None)
            if k and code in N:
                out.append({"c": code, "n": N[code][0], "m": {"KOSPI": "코스피", "KOSDAQ": "코스닥"}.get(N[code][1], ""), "k": k,
                            "d": f"{s[:4]}-{s[4:6]}-{s[6:8]}", "u": url if (url or "").startswith("https://") else None})
    finally: c.close()
    return out


def data(days=8):
    n = dt.datetime.now(KST).date(); d0 = n - dt.timedelta(days=days); key = lambda d: int(d.strftime("%Y%m%d")) * 100000
    R = {r["c"]: r for r in rating.screen_data()["rows"]}; c = atlasdb.con(); buy, bad, seen = [], [], set()
    try:
        KO = dict(c.execute("SELECT code,name FROM stock WHERE market='KOSPI'"))
        for i, code, title, url in c.execute("SELECT id,code,title,url FROM doc WHERE id>=? AND kind='공시' ORDER BY id DESC", (key(d0),)).fetchall():
            t = re.sub(r"\s+", "", title or "").replace("·", "ㆍ"); s = str(i)
            if code not in KO: continue
            x = {"c": code, "n": KO[code], "d": f"{s[:4]}-{s[4:6]}-{s[6:8]}", "u": url if (url or "").startswith("https://") else None}; r = R.get(code, {})
            if re.match(BUY, t):
                if (code, "b") in seen: continue
                seen.add((code, "b")); y = (dt.date(int(s[:4]), int(s[4:6]), int(s[6:8])) - dt.timedelta(days=365)); hi, cap = r.get("hi"), r.get("cap")
                L = c.execute("SELECT title FROM doc WHERE code=? AND id>=? AND id<? AND kind='공시' AND title LIKE '%자기주식취득%결정%'", (code, key(y), int(s[:8]) * 100000)).fetchall()
                again = any(not re.search("해지|처분", z[0]) for z in L)
                w = [f"1년 최고가의 {round(hi)}%까지 내려옴" if hi is not None and hi <= 70 else "", "1년 안에 또 매입" if again else "", "시가총액 5조원 이상" if cap and cap >= 50000 else ""]
                x.update(cap=cap, hi=hi, again=again, g=0 if cap and cap >= 50000 else 1 if again or hi is not None and hi <= 70 else 0, w=", ".join(t for t in w if t) or "처음 매입하고 주가도 높은 편"); buy.append(x)
            else:
                k = next((nm for p, nm in BAD if re.match(p, t)), None)
                if k and (code, k) not in seen: seen.add((code, k)); x["k"] = k; bad.append(x)
    finally: c.close()
    return {"from": d0.isoformat(), "to": n.isoformat(), "buy": sorted(buy, key=lambda x: (-x["g"], x["d"]), reverse=False), "bad": bad, "say": SAY, "bb": buybacks()}


if __name__ == "__main__":
    import json; print(json.dumps(data(), ensure_ascii=False, indent=0))