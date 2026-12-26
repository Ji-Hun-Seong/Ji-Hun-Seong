"""주목할 점 · 조심할 점 — DART 재무제표 숫자만으로 계산 (국내 전 종목). 사람이 쓴 notes/ 가 있으면 화면은 그쪽을 씀
  · 최신 보고서 한 장 안에 있는 '올해'와 '1년 전(재무상태표는 작년 말)' 숫자만 견줌 → 회사가 고쳐 적은 과거 숫자도 그대로 반영
  · 한쪽 숫자가 없으면 그 문장은 만들지 않음 (추측하지 않음). 까닭도 짐작해 쓰지 않음
"""
from __future__ import annotations
import datetime as dt, re, threading
import dart_fin as D

OPS = (["dart_OperatingIncomeLoss"], D.KEY["영업이익"][1], "IS")
ASSOC = (["ifrs-full_ShareOfProfitLossOfAssociatesAndJointVenturesAccountedForUsingEquityMethod"], ["관계기업손익에대한지분", "지분법손익", "지분법이익", "관계기업투자손익"], "IS")
BUY = (["ifrs-full_PaymentsToAcquireOrRedeemEntitysShares"], ["자기주식의취득", "자기주식취득", "자기주식의취득으로인한현금의유출"], "CF")
FIN = re.compile(r"예수부채|보험계약부채|책임준비금|투자자예수|고객예수|예수금부채|투자계약부채")            # 고객이 맡긴 돈이 빚의 30%를 넘으면 금융회사로 봄
CARD = re.compile(r"카드자산|카드채권|신용카드|할부금융자산")


def latest(corp):
    """(항목들, 보고서 종류, 연도) — 가장 최근 보고서. 해가 바뀌고 사업보고서가 나오기 전에는 작년 3분기 것"""
    y = dt.date.today().year
    for yy, r in ((y, "11014"), (y, "11012"), (y, "11013"), (y - 1, "11011"), (y - 1, "11014")):
        L = D.fetch_fs(corp, yy, r)["list"]
        if L:
            return D._clean_is(L), r, yy
    return [], None, None


_c = threading.local()                                     # 달러로 공시하는 회사(두산밥캣 등)는 억 달러로 적음


def won(v):
    v = abs(v)
    if getattr(_c, "cur", "KRW") != "KRW":
        return f"{v:,.1f}억 {'달러' if _c.cur == 'USD' else _c.cur}"
    if v >= 10000:
        a, b = divmod(round(v), 10000)
        return f"{a:,}조원" if not b or v >= 1e6 else f"{a:,}조 {b:,}억원"
    return f"{v:,.0f}억원" if v >= 1 else "1억원 미만"


def times(a, b):
    return f"{a / b:,.0f}" if a / b >= 10 else f"{a / b:.1f}"


def grew(a, b):
    """1년 전 b → 올해 a. b > 0 일 때만"""
    p = (a / b - 1) * 100
    return f"{times(a, b)}배가 됐어요" if p >= 200 else f"{abs(p):.1f}% {'늘었어요' if p > 0 else '줄었어요'}"


def numbers(items, reprt):
    ann = reprt == "11011"; G = lambda s, f=None: D._pick(items, *s, reprt, f)
    prev = "frmtrm_amount" if ann else "frmtrm_add_amount"
    x = {}
    for k in ("매출액", "영업이익", "당기순이익", "지배순이익"):
        s = D.KEY[k]
        x[k] = (G(s), G(s, prev))
        x[k + "Q"] = (None, None) if ann else (G(s, "thstrm_amount"), G(s, "frmtrm_q_amount"))
    x["관계"] = (G(ASSOC), G(ASSOC, prev))
    for k in ("현금성자산", "부채총계", "자본총계", "유동자산", "유동부채", "재고자산", "자산총계"):
        x[k] = (G(D.KEY[k]), G(D.KEY[k], "frmtrm_amount"))
    x["빚"] = (D.debt(items, reprt), D.debt(items, reprt, "frmtrm_amount")); x["빚줄"] = [(n, round(v, 1)) for n, v in D.debts(items, reprt)]
    x["예금"] = (G((*D.SHORT_DEP, "BS")), None) if len(D.SHORT_DEP) == 2 else (G(D.SHORT_DEP), None)
    x["영업CF"] = (G(D.KEY["영업CF"]), G(D.KEY["영업CF"], "frmtrm_amount"))
    x["자사주"] = (G(BUY), None)
    none = x["매출액"][0] is None                              # 증권·카드·은행은 매출액 줄이 없음
    if x["매출액"][0] and x["영업이익"][0] and x["영업이익"][0] > x["매출액"][0]:      # 지주회사처럼 다른 수익 줄을 매출로 잘못 짚은 것 → 매출은 쓰지 않음
        x["매출액"] = x["매출액Q"] = (None, None)
    bs = [(D._nm(i.get("account_nm")), i.get("account_id"), D._amt(i, reprt)) for i in items if D._sj(i) == "BS"]
    held = sum(v or 0 for n, _, v in bs if FIN.search(n)) / 1e8
    x["금융"] = held > (x["부채총계"][0] or 0) * .3 or any(CARD.search(n) for n, _, _ in bs) or none or x["영업이익"][0] is None
    return x


def points(corp) -> dict:
    items, r, y = latest(corp)
    if not items:
        return {}
    _c.cur = next((i.get("currency") for i in items if i.get("currency")), "KRW")
    x = numbers(items, r); ann = r == "11011"
    T = {"11014": "3분기까지", "11012": "상반기에", "11013": "1분기에", "11011": f"{y}년에"}[r]; T = T if ann or y == dt.date.today().year else f"{y}년 {T}"
    T2 = T[:-1] if T.endswith("에") else T                                  # '상반기 매출은' / '3분기까지 매출은'
    Q = {"11014": "3분기", "11012": "2분기"}.get(r)                          # 1분기는 누적과 같아서 따로 말하지 않음
    end = "그 전해 말" if ann else "작년 말"
    fin = x["금융"]; W, K = [], []
    good = lambda s, h, t: W.append((s, h, t)); bad = lambda s, h, t: K.append((s, h, t))
    ok = lambda p: p[0] is not None and p[1] is not None
    R, O, N = x["매출액"], x["영업이익"], x["당기순이익"]; Rq, Oq, Nq = x["매출액Q"], x["영업이익Q"], x["당기순이익Q"]
    eq = x["자본총계"][0]; pct = lambda p: (p[0] / p[1] - 1) * 100 if ok(p) and p[1] > 0 else None
    rg = None if fin else pct(R); og = pct(O) if ok(O) and O[0] > 0 else None
    rt = f" 매출은 {grew(*R)}." if rg is not None and abs(rg) >= .05 else ""
    # ── 영업이익 ──
    if ok(O):
        if O[0] < 0:
            bad(100, "본업에서 손해를 보고 있어요", f"{T2} 영업손실이 {won(O[0])}이에요." + (f" 1년 전에는 {won(O[1])} 손실이었어요." if O[1] < 0 else f" 1년 전에는 {won(O[1])} 이익이었어요."))
        elif O[1] < 0:
            good(100, "본업이 흑자로 돌아섰어요", f"{T2} 영업이익이 {won(O[0])}이에요. 1년 전에는 {won(O[1])} 손실이었어요.")
        elif og is not None and og >= 5:
            good(60 + min(og, 100) * .3, "영업이익이 늘었어요", f"{T2} 영업이익은 {won(O[0])}으로 1년 전보다 {grew(*O)}.".replace("보다 " + times(*O) + "배", "의 " + times(*O) + "배") + rt)
        elif og is not None and og <= -5:
            bad(60 + min(-og, 100) * .3, "영업이익이 줄었어요", f"{T2} 영업이익은 {won(O[0])}으로 1년 전보다 {grew(*O)}." + rt)
    if not fin and ok(O) and ok(R) and R[0] > 0 and R[1] > 0 and O[0] > 0 and O[1] > 0:
        m, m0 = O[0] / R[0] * 100, O[1] / R[1] * 100
        if m - m0 >= .7: good(45 + min(m - m0, 10), "팔아서 남기는 몫이 커졌어요", f"100원어치 팔아 남긴 영업이익이 {m0:.1f}원에서 {m:.1f}원이 됐어요.")
        elif m0 - m >= .7: bad(45 + min(m0 - m, 10), "팔아서 남기는 몫이 작아졌어요", f"100원어치 팔아 남긴 영업이익이 {m0:.1f}원에서 {m:.1f}원이 됐어요.")
        if m < 2: bad(42, "본업에서 남는 돈이 적어요", f"{T2} 100원어치 팔아 {m:.1f}원을 남겼어요.")
    # ── 최근 분기 ──
    if Q and ok(Oq):
        g = pct(Oq)
        if Oq[0] < 0 and O[0] is not None and O[0] >= 0: bad(80, f"{Q}에는 본업에서 손해를 봤어요", f"{Q} 영업손실이 {won(Oq[0])}이에요." + (f" 1년 전에는 {won(Oq[1])} 이익이었어요." if Oq[1] > 0 else ""))
        elif g is not None and Oq[0] > 0 and g <= -10 and (og is None or og > -5): bad(58, f"{Q}에는 영업이익이 줄었어요", f"{Q} 영업이익은 {won(Oq[0])}으로 1년 전보다 {grew(*Oq)}.")
        elif g is not None and Oq[0] > 0 and g >= 10 and og is not None and og < 5: good(58, f"{Q}에는 나아졌어요", f"{Q} 영업이익은 {won(Oq[0])}으로 1년 전보다 " + (f"{times(*Oq)}배예요." if g >= 200 else grew(*Oq) + "."))
        elif Oq[0] > 0 and Oq[1] < 0 and O[0] is not None and O[0] < 0: good(70, f"{Q}에는 본업이 흑자였어요", f"{Q} 영업이익이 {won(Oq[0])}이에요. 1년 전에는 {won(Oq[1])} 손실이었어요.")
    # ── 매출 ──
    if rg is not None:
        if rg >= 10 and not (og is not None and og >= 5): good(48 + min(rg, 50) * .2, "매출이 늘었어요", f"{T2} 매출은 {won(R[0])}으로 1년 전보다 " + (f"{times(*R)}배예요." if rg >= 200 else grew(*R) + "."))
        elif rg <= -5 and not (og is not None and og <= -5): bad(48 + min(-rg, 50) * .2, "매출이 줄었어요", f"{T2} 매출은 {won(R[0])}으로 1년 전보다 {grew(*R)}.")
    # ── 순이익 ──
    if ok(N):
        up = O[0] is not None and O[0] > 0
        if N[0] < 0: bad(85 if up else 50, "마지막에 남은 돈은 손실이에요", f"{T2} 순손실이 {won(N[0])}이에요." + (f" 영업이익은 {won(O[0])}이었지만 이자, 세금, 영업 밖 손실까지 빼면 남지 않았어요." if up else ""))
        elif Q and ok(Nq) and Nq[0] < 0 and not (Oq[0] is not None and Oq[0] < 0): bad(72, f"{Q}에는 순손실이 났어요", f"{Q} 순손실이 {won(Nq[0])}이에요." + (f" 1년 전에는 {won(Nq[1])} 이익이었어요." if Nq[1] > 0 else ""))
        elif pct(N) is not None and pct(N) <= -15 and og is not None and og > 0: bad(62, "순이익은 줄었어요", f"영업이익은 늘었지만 {T2} 순이익은 {won(N[0])}으로 1년 전보다 {grew(*N)}. 영업 밖(이자·세금 등)에서 생긴 차이예요.")
        elif Q and ok(Nq) and pct(Nq) is not None and pct(Nq) <= -20 and pct(Oq) is not None and pct(Oq) > 0: bad(60, f"{Q} 순이익은 줄었어요", f"{Q} 영업이익은 늘었지만 순이익은 {won(Nq[1])}에서 {won(Nq[0])}으로 줄었어요. 영업 밖(이자·세금 등)에서 생긴 차이예요.")
        A = x["관계"]
        if A[0] is not None and N[0] > 0 and A[0] >= N[0] * .4: bad(40, "지분을 가진 회사들의 실적에 흔들려요", f"{T2} 그 회사들에서 온 이익이 {won(A[0])}이에요. 전체 순이익은 {won(N[0])}이에요.")
    own = x["지배순이익"][0]
    if own is not None and N[0] is not None and N[0] > 0 and 0 < own < N[0] * .7: bad(38, "번 돈이 모두 주주 몫은 아니에요", f"{T2} 순이익 {won(N[0])} 가운데 이 회사 주주 몫은 {won(own)}이에요. 나머지는 자회사의 다른 주주 몫이에요.")
    # ── 현금과 빚 (금융회사는 뜻이 달라서 뺌) ──
    C = x["영업CF"][0]
    if not fin and eq:
        if C is not None and N[0] is not None:
            if C < 0: bad(66 if N[0] > 0 else 55, "영업에서 현금이 빠져나갔어요", (f"{T2} 순이익은 {won(N[0])}인데 " if N[0] > 0 else f"{T2} ") + f"영업에서 현금 {won(C)}이 나갔어요.")
            elif N[0] > 0 and C >= N[0] * 1.2 and C > eq * .02: good(44, "이익보다 현금이 더 들어왔어요", f"{T2} 순이익은 {won(N[0])}이고 영업에서 들어온 현금은 {won(C)}이에요.")
            elif N[0] > 0 and C < N[0] * .5: bad(46, "이익만큼 현금이 들어오지 않았어요", f"{T2} 순이익은 {won(N[0])}인데 영업에서 들어온 현금은 {won(C)}이에요.")
        B = x["빚"]; bw = "빌린 돈 등 금융부채" if x["빚줄"] and all("금융부채" in n for n, _ in x["빚줄"]) else "빌린 돈과 회사채"
        if ok(B) and B[1] > 0:
            d = B[0] - B[1]
            if d / B[1] >= .15 and d > eq * .04: bad(50 + min(d / eq * 50, 15), "빌린 돈이 늘었어요", f"{bw}가 {end} {won(B[1])}에서 {won(B[0])}이 됐어요.")
            elif d / B[1] <= -.15 and -d > eq * .03: good(47, "빌린 돈을 줄였어요", f"{bw}가 {end} {won(B[1])}에서 {won(B[0])}이 됐어요.")
        cash = (x["현금성자산"][0] or 0) + (x["예금"][0] or 0)
        if B[0] is not None and B[0] >= 1 and x["현금성자산"][0] is not None and cash - B[0] > eq * .1: good(43, "빚보다 현금이 많아요", f"현금과 단기 예금이 {won(cash)}, {bw}가 {won(B[0])}이에요.")
        L = x["부채총계"][0]
        if L is not None:
            if eq < 0: bad(98, "빚이 재산보다 많아요", f"자본이 마이너스 {won(eq)}이에요(완전자본잠식).")
            elif L / eq > 2: bad(56 + min(L / eq, 8), "남의 돈이 많은 편이에요", f"내 돈 100원에 남의 돈이 {L / eq * 100:,.0f}원이에요(부채비율).")
        U, V = x["유동자산"][0], x["유동부채"][0]
        if U and V and U / V < .8: bad(44, "1년 안에 갚을 돈이 더 많아요", f"1년 안에 현금이 될 재산은 {won(U)}, 1년 안에 갚을 돈은 {won(V)}이에요.")
        I = x["재고자산"]
        if ok(I) and I[1] > 0 and x["자산총계"][0] and I[0] > x["자산총계"][0] * .05 and (I[0] / I[1] - 1) >= .2: bad(41, "쌓인 재고가 늘었어요", f"재고가 {end} {won(I[1])}에서 {won(I[0])}이 됐어요. 잘 팔려서 미리 만든 것인지, 안 팔려 쌓인 것인지 살펴보세요.")
    S = x["자사주"][0]
    if S and eq and eq > 0 and abs(S) > eq * .005: good(52, "자기 주식을 사들였어요", f"{T2} 자기 주식을 사는 데 {won(S)}을 썼어요.")
    def josa(t):                                              # '달러'는 받침이 없어서 조사가 다름
        for o, n in (("달러이에요", "달러예요"), ("달러이었", "달러였"), ("달러으로", "달러로"), ("달러이", "달러가"), ("달러은", "달러는"), ("달러을", "달러를")):
            t = t.replace(o, n) if o != "달러이" else re.sub(r"달러이(?=[ .])", n, t)
        return t
    pick = lambda L: [[h, josa(t)] for _, h, t in sorted(L, key=lambda z: -z[0])[:3]]
    return {"why": pick(W), "risk": pick(K), "y": y, "r": r, "fin": fin, "owe": x["빚줄"]}
