"""
data_sources.py — 차트 페이지용 데이터

  종목 검색   : DART 기업코드 목록(상장사 전체, 하루 1번 받아서 캐시)  ← DART_API_KEY
  일봉 시세   : 야후 파이낸스 차트 API (키 불필요, 한국 .KS/.KQ · 미국 티커 모두)
  자사주 공시 : DART 공시검색 (주요사항보고서 중 자기주식 관련)        ← DART_API_KEY
  외국인 수급 : 한국투자증권 API (foreign_flow.py)                      ← KIS_APP_KEY/SECRET (없으면 생략)
"""

from __future__ import annotations

import io
import json
import os
import re
import threading
import time
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from xml.etree import ElementTree

import pandas as pd
import requests

CACHE = Path(os.environ.get("CHART_CACHE_DIR", "~/.cache/bbchart")).expanduser()
CACHE.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}

# DART 키가 없을 때도 최소한 검색되게
FALLBACK = {
    "삼성전자": ("005930", "00126380"), "SK하이닉스": ("000660", "00164779"),
    "현대차": ("005380", "00164742"), "NAVER": ("035420", "00266961"),
    "카카오": ("035720", "00258801"), "코웨이": ("021240", None), "세방": ("004360", None), "시디즈": ("134790", None),
}


# ── 종목 목록 / 검색 ─────────────────────────────────
def _dart_key() -> str | None:
    return os.environ.get("DART_API_KEY") or os.environ.get("DART_KEY")


_MEM: dict = {}


def load_corps() -> list[dict]:
    """[{name, code, corp_code}] — 상장사만. 메모리 1시간 캐시, 지난 것은 먼저 돌려주고 뒤에서 새로 받음."""
    hit = _MEM.get("corps")
    if hit:
        if time.time() - hit[0] >= LISTED_TTL:
            _MEM["corps"] = (time.time(), hit[1])          # 한 번만 새로 받게
            threading.Thread(target=_build_corps, daemon=True).start()
        return hit[1]
    return _build_corps()


LISTED_TTL = 3600                                            # 상장 목록은 1시간마다 — 당일 상장 종목이 검색되게


def _build_corps() -> list[dict]:
    corps = _load_corps_uncached()
    live = _listed_codes()
    if live:                                    # DART 목록엔 상장폐지된 회사(KB손해보험·국민은행 등)도 종목코드가 남아 있음 → 지금 거래되는 것만
        corps = [c for c in corps if c["code"] in live]
        have = {c["code"] for c in corps}       # DART 목록에 아직 없는 갓 상장한 종목은 네이버 이름으로 채움
        corps += [{"name": n, "code": c, "corp_code": None} for c, n in _new_names().items() if c in live and c not in have]
    _MEM["corps"] = (time.time(), corps)
    return corps


def _listed_codes() -> set[str]:
    """지금 상장된 종목코드(코스피·코스닥, 거래정지 종목 포함) — 네이버 증권 시가총액 목록, 하루 캐시.
       실패하면 급등 연구의 전 종목 표(surge-study/data/universe, 최근 10개 파일 합집합 — 이날 안 거래된 종목은 빠질 수 있음).
       둘 다 너무 작으면(1,500개 미만) 빈 집합 → 거르지 않음"""
    import csv, gzip
    f = CACHE / "listed.json"
    if f.exists() and time.time() - f.stat().st_mtime < LISTED_TTL:
        try:
            return set(json.loads(f.read_text()))
        except Exception:
            pass
    codes: set[str] = set()
    names: dict[str, str] = {}
    try:
        for mkt in ("KOSPI", "KOSDAQ"):
            for page in range(1, 80):
                j = requests.get(f"https://m.stock.naver.com/api/stocks/marketValue/{mkt}",
                                 params={"page": page, "pageSize": 100}, headers=UA, timeout=20).json()
                items = j.get("stocks", []) if isinstance(j, dict) else j
                if not items:
                    break
                codes |= {str(it.get("itemCode") or "").zfill(6) for it in items if it.get("itemCode")}
                names.update({str(it["itemCode"]).zfill(6): it["stockName"] for it in items
                              if it.get("itemCode") and it.get("stockName") and it.get("stockEndType") == "stock"})
    except Exception as e:
        print("상장 목록(네이버) 실패:", e)
    if len(codes) >= 1500:
        f.write_text(json.dumps(sorted(codes)))
        (CACHE / "listed_names.json").write_text(json.dumps(names, ensure_ascii=False))
        return codes
    codes = set()
    d = Path(__file__).resolve().parents[2] / "surge-study" / "data" / "universe"
    for g in (sorted(d.glob("*.csv.gz"))[-10:] if d.exists() else []):
        try:
            with gzip.open(g, "rt", encoding="utf-8") as fh:
                codes |= {r["code"].zfill(6) for r in csv.DictReader(fh) if r.get("code")}
        except Exception as e:
            print("상장 종목표 읽기 실패:", g.name, e)
    if len(codes) >= 1500:
        return codes
    return set(json.loads(f.read_text())) if f.exists() else set()


def _new_names() -> dict[str, str]:
    f = CACHE / "listed_names.json"
    try:
        return json.loads(f.read_text())
    except Exception:
        return {}


def _load_corps_uncached() -> list[dict]:
    f = CACHE / "corps.json"
    if f.exists() and time.time() - f.stat().st_mtime < 86400:
        return json.loads(f.read_text())
    key = _dart_key()
    corps = []
    if key:
        try:
            r = requests.get("https://opendart.fss.or.kr/api/corpCode.xml",
                             params={"crtfc_key": key}, timeout=30)
            r.raise_for_status()
            with zipfile.ZipFile(io.BytesIO(r.content)) as z:
                root = ElementTree.fromstring(z.read(z.namelist()[0]))
            for el in root.iter("list"):
                code = (el.findtext("stock_code") or "").strip()
                if code:
                    corps.append({"name": el.findtext("corp_name").strip(), "code": code,
                                  "corp_code": el.findtext("corp_code").strip()})
        except Exception as e:
            print("DART 기업목록 실패:", e)
    if corps:
        f.write_text(json.dumps(corps, ensure_ascii=False))
        return corps
    if f.exists():                      # 실패하면 오래된 캐시라도 사용
        return json.loads(f.read_text())
    return [{"name": n, "code": c, "corp_code": cc} for n, (c, cc) in FALLBACK.items()]


# ── 해외 종목 (야후 파이낸스 심볼) ───────────────────────
# 거래소 접미사 → (국가 표시, 통화)
EXCH = {"": ("🇺🇸 미국", "USD"), "T": ("🇯🇵 일본", "JPY"), "SS": ("🇨🇳 중국 상하이", "CNY"), "SZ": ("🇨🇳 중국 선전", "CNY"),
        "BJ": ("🇨🇳 중국 베이징", "CNY"), "HK": ("🇭🇰 홍콩", "HKD"), "TW": ("🇹🇼 대만", "TWD"), "TWO": ("🇹🇼 대만 OTC", "TWD"),
        "L": ("🇬🇧 영국", "GBp"), "DE": ("🇩🇪 독일", "EUR"), "F": ("🇩🇪 프랑크푸르트", "EUR"), "PA": ("🇫🇷 프랑스", "EUR"),
        "AS": ("🇳🇱 네덜란드", "EUR"), "MI": ("🇮🇹 이탈리아", "EUR"), "MC": ("🇪🇸 스페인", "EUR"), "SW": ("🇨🇭 스위스", "CHF"),
        "ST": ("🇸🇪 스웨덴", "SEK"), "CO": ("🇩🇰 덴마크", "DKK"), "OL": ("🇳🇴 노르웨이", "NOK"), "HE": ("🇫🇮 핀란드", "EUR"),
        "BR": ("🇧🇪 벨기에", "EUR"), "VI": ("🇦🇹 오스트리아", "EUR"), "LS": ("🇵🇹 포르투갈", "EUR"), "IR": ("🇮🇪 아일랜드", "EUR"),
        "TO": ("🇨🇦 캐나다", "CAD"), "V": ("🇨🇦 캐나다 벤처", "CAD"), "AX": ("🇦🇺 호주", "AUD"), "NZ": ("🇳🇿 뉴질랜드", "NZD"),
        "SI": ("🇸🇬 싱가포르", "SGD"), "NS": ("🇮🇳 인도 NSE", "INR"), "BO": ("🇮🇳 인도 BSE", "INR"), "JK": ("🇮🇩 인도네시아", "IDR"),
        "BK": ("🇹🇭 태국", "THB"), "KL": ("🇲🇾 말레이시아", "MYR"), "VN": ("🇻🇳 베트남", "VND"), "SA": ("🇧🇷 브라질", "BRL"),
        "MX": ("🇲🇽 멕시코", "MXN"), "JO": ("🇿🇦 남아공", "ZAc"), "TA": ("🇮🇱 이스라엘", "ILA"), "SR": ("🇸🇦 사우디", "SAR"),
        "KS": ("🇰🇷 코스피", "KRW"), "KQ": ("🇰🇷 코스닥", "KRW")}

# 한글 이름으로 찾기 (야후 검색은 영어 이름만 됨) — 자주 찾는 해외 종목
WORLD_KO = {
    # 일본
    "토요타": "7203.T", "도요타": "7203.T", "소니": "6758.T", "닌텐도": "7974.T", "키엔스": "6861.T", "도쿄일렉트론": "8035.T",
    "소프트뱅크그룹": "9984.T", "소프트뱅크": "9984.T", "패스트리테일링": "9983.T", "유니클로": "9983.T", "미쓰비시UFJ": "8306.T",
    "미쓰비시상사": "8058.T", "미쓰이물산": "8031.T", "이토추": "8001.T", "스미토모상사": "8053.T", "마루베니": "8002.T",
    "혼다": "7267.T", "닛산": "7201.T", "히타치": "6501.T", "파나소닉": "6752.T", "캐논": "7751.T", "신에쓰화학": "4063.T",
    "어드반테스트": "6857.T", "레이저텍": "6920.T", "디스코": "6146.T", "다이킨": "6367.T", "화낙": "6954.T", "무라타": "6981.T",
    "NTT": "9432.T", "KDDI": "9433.T", "오리엔탈랜드": "4661.T", "세븐앤아이": "3382.T", "다케다": "4502.T", "다이이찌산쿄": "4568.T",
    "미쓰비시중공업": "7011.T", "가와사키중공업": "7012.T", "IHI": "7013.T", "리쿠르트": "6098.T", "도쿄해상": "8766.T",
    "미즈호": "8411.T", "스미토모미쓰이": "8316.T", "JT": "2914.T", "일본담배": "2914.T", "아식스": "7936.T", "반다이남코": "7832.T",
    "캡콤": "9697.T", "코나미": "9766.T", "스퀘어에닉스": "9684.T", "라쿠텐": "4755.T", "니토리": "9843.T", "시세이도": "4911.T",
    # 중국 본토
    "귀주모태": "600519.SS", "구이저우마오타이": "600519.SS", "마오타이": "600519.SS", "CATL": "300750.SZ", "닝더스다이": "300750.SZ",
    "BYD": "1211.HK", "비야디": "1211.HK", "중국평안": "601318.SS", "초상은행": "600036.SS", "공상은행": "601398.SS",
    "오량액": "000858.SZ", "미디어그룹": "000333.SZ", "메이디": "000333.SZ", "항서제약": "600276.SS", "융기실리콘": "601012.SS",
    "중국석유": "601857.SS", "페트로차이나": "601857.SS", "장강전력": "600900.SS", "이리": "600887.SS", "해천미업": "603288.SS",
    "중신증권": "600030.SS", "BOE": "000725.SZ", "징둥팡": "000725.SZ", "북방화창": "002371.SZ", "중지쉬촹": "300308.SZ",
    "자금광업": "601899.SS", "중국신화에너지": "601088.SS", "하이크비전": "002415.SZ", "럭스셰어": "002475.SZ", "선전이노반스": "300124.SZ",
    # 홍콩
    "텐센트": "0700.HK", "알리바바": "9988.HK", "메이퇀": "3690.HK", "샤오미": "1810.HK", "징둥": "9618.HK", "JD닷컴": "9618.HK",
    "바이두": "9888.HK", "넷이즈": "9999.HK", "HSBC": "0005.HK", "AIA": "1299.HK", "홍콩거래소": "0388.HK", "중국이동": "0941.HK",
    "차이나모바일": "0941.HK", "CNOOC": "0883.HK", "중국해양석유": "0883.HK", "리닝": "2331.HK", "안타스포츠": "2020.HK",
    "팝마트": "9992.HK", "콰이서우": "1024.HK", "리오토": "2015.HK", "샤오펑": "9868.HK", "니오": "9866.HK", "SMIC": "0981.HK",
    "중국건설은행": "0939.HK", "중국은행": "3988.HK", "지리자동차": "0175.HK", "하이디라오": "6862.HK", "트립닷컴": "9961.HK",
    # 대만·기타 아시아
    "TSMC": "2330.TW", "대만반도체": "2330.TW", "폭스콘": "2317.TW", "홍하이": "2317.TW", "미디어텍": "2454.TW", "델타전자": "2308.TW",
    "콴타": "2382.TW", "ASE": "3711.TW", "UMC": "2303.TW", "에이수스": "2357.TW", "릴라이언스": "RELIANCE.NS", "인포시스": "INFY.NS",
    "타타모터스": "TATAMOTORS.NS", "DBS": "D05.SI", "그랩": "GRAB",
    # 유럽
    "ASML": "ASML.AS", "LVMH": "MC.PA", "루이비통": "MC.PA", "에르메스": "RMS.PA", "로레알": "OR.PA", "토탈에너지": "TTE.PA",
    "에어버스": "AIR.PA", "사노피": "SAN.PA", "슈나이더": "SU.PA", "SAP": "SAP.DE", "지멘스": "SIE.DE", "알리안츠": "ALV.DE",
    "폭스바겐": "VOW3.DE", "BMW": "BMW.DE", "벤츠": "MBG.DE", "메르세데스": "MBG.DE", "아디다스": "ADS.DE", "바이엘": "BAYN.DE",
    "라인메탈": "RHM.DE", "인피니언": "IFX.DE", "네슬레": "NESN.SW", "로슈": "ROG.SW", "노바티스": "NOVN.SW", "UBS": "UBSG.SW",
    "노보노디스크": "NOVO-B.CO", "셸": "SHEL.L", "BP": "BP.L", "아스트라제네카": "AZN.L", "HSBC런던": "HSBA.L", "유니레버": "ULVR.L",
    "롤스로이스": "RR.L", "BAE시스템스": "BA.L", "리오틴토": "RIO.L", "페라리": "RACE.MI", "인디텍스": "ITX.MC", "자라": "ITX.MC",
    "스포티파이": "SPOT", "에릭슨": "ERIC-B.ST", "볼보": "VOLV-B.ST", "에퀴노르": "EQNR.OL",
    # 미국(한글)
    "애플": "AAPL", "마이크로소프트": "MSFT", "엔비디아": "NVDA", "구글": "GOOGL", "알파벳": "GOOGL", "아마존": "AMZN", "메타": "META",
    "테슬라": "TSLA", "버크셔": "BRK-B", "버크셔해서웨이": "BRK-B", "브로드컴": "AVGO", "일라이릴리": "LLY", "JP모건": "JPM",
    "비자": "V", "마스터카드": "MA", "월마트": "WMT", "코스트코": "COST", "넷플릭스": "NFLX", "코카콜라": "KO", "펩시": "PEP",
    "맥도날드": "MCD", "스타벅스": "SBUX", "나이키": "NKE", "디즈니": "DIS", "AMD": "AMD", "인텔": "INTC", "퀄컴": "QCOM",
    "마이크론": "MU", "팔란티어": "PLTR", "오라클": "ORCL", "세일즈포스": "CRM", "어도비": "ADBE", "보잉": "BA", "캐터필러": "CAT",
    "엑슨모빌": "XOM", "셰브론": "CVX", "존슨앤존슨": "JNJ", "화이자": "PFE", "P&G": "PG", "홈디포": "HD", "치폴레": "CMG",
    "하워드휴즈": "HHH", "유니버설뮤직": "UMG.AS", "브룩필드": "BN", "힐튼": "HLT", "레스토랑브랜즈": "QSR", "우버": "UBER",
}
WORLD_KO = {k: v for k, v in WORLD_KO.items() if v}
# 기계 번역이 엉뚱하게 옮기는 회사 이름(앱러빈 → '사과 와인', SAP → '수액')은 직접 적음 — 한글 검색도 됨
US_KO = {
    "TSM": "TSMC", "ASML": "ASML", "GOOG": "구글", "BHP": "BHP", "VZ": "버라이즌", "BRK-A": "버크셔", "APP": "앱러빈", "SAP": "SAP", "IBM": "IBM", "ISRG": "인튜이티브 서지컬", "AMAT": "어플라이드 머티어리얼즈", "SHEL": "쉘", "TTE": "토탈에너지스", "ONON": "온 홀딩",
    "SCCO": "서던 코퍼", "SPCX": "스페이스X", "ADP": "ADP", "ABT": "애보트", "AXP": "아메리칸 익스프레스", "LOW": "로우스", "UNH": "유나이티드헬스", "BUD": "앤하이저부시 인베브",
    "BKNG": "부킹 홀딩스", "BMY": "브리스톨마이어스스퀴브", "BTI": "브리티시 아메리칸 토바코", "BBVA": "BBVA 은행", "SAN": "산탄데르 은행", "RY": "캐나다 왕립은행", "TD": "TD 은행",
    "TJX": "TJX", "TMUS": "T모바일", "TXN": "텍사스 인스트루먼트", "GS": "골드만삭스", "PGR": "프로그레시브", "SCHW": "찰스 슈왑", "SNY": "사노피", "MFG": "미즈호 금융그룹",
    "MUFG": "미쓰비시UFJ 금융그룹", "SMFG": "미쓰이스미토모 금융그룹", "ARM": "ARM", "DE": "디어", "MRK": "머크", "GFI": "골드필즈", "KLAC": "KLA", "PLD": "프로로지스", "UBS": "UBS",
    "PH": "파커 하니핀", "ANET": "아리스타 네트웍스", "NVO": "노보 노디스크", "HSBC": "HSBC", "MDT": "메드트로닉", "ITUB": "이타우 우니방쿠", "PM": "필립모리스", "MO": "알트리아", "BABA": "알리바바",
    "WFC": "웰스파고", "C": "씨티그룹", "SPY": "SPY (S&P 500 ETF)", "QQQ": "QQQ (나스닥 100 ETF)", "CB": "처브", "SBUX": "스타벅스", "NKE": "나이키", "MCD": "맥도날드", "CAT": "캐터필러",
    "BA": "보잉", "GM": "GM", "F": "포드", "T": "AT&T", "PFE": "화이자", "JNJ": "존슨앤드존슨", "PG": "P&G", "CVX": "셰브론", "XOM": "엑슨모빌", "HON": "하니웰", "MMM": "3M", "RTX": "RTX",
    "CMG": "치폴레", "SNOW": "스노우플레이크", "NOW": "서비스나우", "INTU": "인튜이트", "ADBE": "어도비", "CRM": "세일즈포스", "ORCL": "오라클", "UPS": "UPS", "FDX": "페덱스", "TGT": "타깃",
    "HD": "홈디포", "COST": "코스트코", "WMT": "월마트", "DIS": "디즈니", "V": "비자", "MA": "마스터카드", "PYPL": "페이팔", "ABNB": "에어비앤비", "DASH": "도어대시", "SPOT": "스포티파이",
    "RBLX": "로블록스", "U": "유니티", "SOFI": "소파이", "HOOD": "로빈후드", "COIN": "코인베이스", "MSTR": "스트래티지", "RIVN": "리비안", "LCID": "루시드", "NIO": "니오", "SNAP": "스냅",
    "PINS": "핀터레스트", "EA": "일렉트로닉 아츠", "TTWO": "테이크투", "MRNA": "모더나", "REGN": "리제네론", "VRTX": "버텍스", "BSX": "보스턴 사이언티픽", "ELV": "엘리번스 헬스", "CI": "시그나",
    "VST": "비스트라", "CEG": "컨스텔레이션 에너지", "OKLO": "오클로", "SMR": "뉴스케일 파워", "IONQ": "아이온큐", "RGTI": "리게티 컴퓨팅", "RKLB": "로켓랩", "CRWV": "코어위브", "SNDK": "샌디스크",
}
for _x in """GOOGL=구글 MU=마이크론 AMD=AMD CSCO=시스코 PLTR=팔란티어 PANW=팔로알토네트웍스 GE=GE에어로스페이스 INTC=인텔 NVS=노바티스 AZN=아스트라제네카 TMO=써모피셔 MS=모건스탠리 CRWD=크라우드스트라이크 NFLX=넷플릭스 TM=토요타(미국상장)
AMGN=암젠 LIN=린데 SHOP=쇼피파이 LRCX=램리서치 DELL=델 GEV=GE버노바 GILD=길리어드 APH=암페놀 WELL=웰타워 NEE=넥스트에라에너지 BLK=블랙록 ADI=아날로그디바이스 UNP=유니언퍼시픽 DHR=다나허 COP=코노코필립스 SONY=소니(미국상장) HDB=HDFC은행
MRVL=마벨 FTNT=포티넷 LMT=록히드마틴 BX=블랙스톤 IBKR=인터랙티브브로커스 UL=유니레버 NET=클라우드플레어 SPGI=S&P글로벌 STX=씨게이트 IBN=ICICI은행 ACN=액센추어 WDC=웨스턴디지털 ETN=이튼 PDD=핀둬둬(테무) RIO=리오틴토 MCK=맥케슨
CME=CME그룹 SYK=스트라이커 NEM=뉴몬트 ENB=엔브리지 SO=서던컴퍼니 PBR=페트로브라스 HCA=HCA헬스케어 EQIX=에퀴닉스 MAR=메리어트 GD=제너럴다이내믹스 COF=캐피털원 VLO=발레로에너지 CVS=CVS헬스 BMO=몬트리올은행 MPC=마라톤페트롤리엄 ICE=인터콘티넨털익스체인지
PWR=콴타서비스 DUK=듀크에너지 PSX=필립스66 HWM=하우멧에어로스페이스 BNS=노바스코샤은행 CMCSA=컴캐스트 BNY=뱅크오브뉴욕멜론 WM=웨이스트매니지먼트 MSI=모토로라솔루션 AMT=아메리칸타워 GLW=코닝 WMB=윌리엄스 EQNR=에퀴노르 CVNA=카바나 CTAS=신타스 EMR=에머슨
MNST=몬스터음료 TT=트레인테크놀로지스 ECL=에코랩 JCI=존슨컨트롤즈 SPG=사이먼프로퍼티 MCO=무디스 RCL=로열캐리비안 SHW=셔윈윌리엄스 USB=US뱅코프 NOC=노스롭그루먼 NGG=내셔널그리드 SNPS=시놉시스 PNC=PNC은행 MDLZ=몬델리즈 TRV=트래블러스 ITW=일리노이툴웍스
SU=선코에너지 MELI=메르카도리브레 CDNS=케이던스 CL=콜게이트 E=에니 KMI=킨더모건 FCX=프리포트맥모란 NSC=노퍽서던 ARGX=아르젠엑스 RACE=페라리 DDOG=데이터독 ORLY=오라일리 VRT=버티브 TDG=트랜스다임 NTES=넷이즈 TAK=다케다제약 BCS=바클레이스 AON=에이온
COR=센코라 URI=유나이티드렌탈스 APO=아폴로 LYG=로이즈은행 NXPI=NXP반도체 MFC=매뉴라이프 GWW=그레인저 DLR=디지털리얼티 ALL=올스테이트 HPE=휴렛팩커드엔터프라이즈 CAH=카디널헬스 LNG=셰니어에너지 NU=누홀딩스 NDAQ=나스닥 KMB=킴벌리클라크 ROST=로스스토어
BE=블룸에너지 CMI=커민스 EW=에드워즈라이프사이언스 WPM=휘턴귀금속 NUE=뉴코어 PSA=퍼블릭스토리지 DB=도이체방크 FAST=패스널 D=도미니언에너지 LITE=루멘텀 IDXX=아이덱스 AFL=애플락 B=배릭 MET=메트라이프 BDX=벡톤디킨슨 O=리얼티인컴 PCAR=파카 DEO=디아지오
DAL=델타항공 KEYS=키사이트 GRMN=가민 OXY=옥시덴털 A=애질런트 HUM=휴마나 INFY=인포시스 COHR=코히런트 DVN=데번에너지 FANG=다이아몬드백에너지 TEVA=테바 BKR=베이커휴스 AZO=오토존 KDP=큐리그닥터페퍼 SE=씨(쇼피) ZS=지스케일러 HMC=혼다(미국상장) NOK=노키아 LYV=라이브네이션
ADSK=오토데스크 XYZ=블록 EBAY=이베이 BIIB=바이오젠 YUM=얌브랜즈(KFC) TRI=톰슨로이터 ROK=로크웰오토메이션 STT=스테이트스트리트 VALE=발레 CARR=캐리어 CCL=카니발 STM=ST마이크로 KR=크로거 OKTA=옥타 WDAY=워크데이 NTAP=넷앱 CIEN=시에나 SYY=시스코(식자재)
EL=에스티로더 ALC=알콘 PRU=푸르덴셜 VOD=보다폰 KB=KB금융(미국상장) SHG=신한지주(미국상장) ALAB=아스테라랩스 JD=징둥 MCHP=마이크로칩 GEHC=GE헬스케어 AXON=액손 ILMN=일루미나 TER=테라다인 DHI=DR호튼 HSY=허쉬 UAL=유나이티드항공 ERIC=에릭슨 ZTS=조에티스 RMD=레즈메드 SN=샤크닌자
CPNG=쿠팡 PCG=PG&E TEAM=아틀라시안 UMC=UMC(대만) DG=달러제너럴 JBL=자빌 RYAAY=라이언에어 DXCM=덱스콤 CCJ=카메코 CLS=셀레스티카 EXPE=익스피디아 FWONK=포뮬러원 HPQ=HP KHC=크래프트하인즈 DLTR=달러트리 NBIS=네비우스 TWLO=트윌리오 TCOM=트립닷컴 CTSH=코그니전트
ON=온세미 CBRS=세레브라스 RBRK=루브릭 HBAN=헌팅턴은행 KKR=KKR BN=브룩필드 AIG=AIG CHTR=차터 FISV=파이서브 SKHY=SK하이닉스(미국상장) LULU=룰루레몬 SMCI=슈퍼마이크로 DECK=데커스(호카) LOGI=로지텍 ALGN=얼라인 LUV=사우스웨스트항공 AAL=아메리칸항공 MGM=MGM리조트 LVS=라스베이거스샌즈
WYNN=윈리조트 BBY=베스트바이 ULTA=울타뷰티 GIS=제너럴밀스 K=켈로그 STZ=컨스텔레이션브랜즈 HAL=할리버튼 DOW=다우 DD=듀폰 ALB=앨버말 AA=알코아 CLF=클리블랜드클리프스 X=US스틸 ZM=줌 DOCU=도큐사인 ROKU=로쿠 ETSY=엣시 W=웨이페어 CHWY=츄이 DKNG=드래프트킹스 PATH=유아이패스
MDB=몽고디비 GTLB=깃랩 ESTC=엘라스틱 TTD=트레이드데스크 AFRM=어펌 UPST=업스타트 JOBY=조비 ACHR=아처 LUNR=인튜이티브머신스 QBTS=디웨이브 SOUN=사운드하운드 BBAI=빅베어AI TEM=템퍼스AI AI=C3.ai GME=게임스톱 AMC=AMC BYND=비욘드미트 PTON=펠로톤 ENPH=엔페이즈 FSLR=퍼스트솔라""".split():
    US_KO.setdefault(*_x.split("=", 1))
for _k, _s in WORLD_KO.items():
    US_KO.setdefault(_s, _k)


def pick(q: str, us_hint=None) -> list[dict]:
    """종목 하나 고르기 — 미국 티커를 적었는데 앞 글자가 같은 다른 나라 종목(TSM → 대만 TSMC, ASM → 네덜란드 ASML)이 열리지 않게"""
    hits, t = search(q, 1), q.strip().upper()
    if hits and re.fullmatch(r"[A-Z]{1,5}(-[A-Z])?", t) and hits[0].get("us") and hits[0]["code"] != t:
        h = hits[0]; base = h["code"].split(".")[0]
        if h["name"].upper() != t or (us_hint and base == t):
            return [_g(t, US_KO.get(t))]
    return hits


def market_of(sym: str) -> tuple[str, str]:
    """야후 심볼 → (국가 표시, 통화)"""
    suf = sym.rsplit(".", 1)[1].upper() if "." in sym and not re.fullmatch(r"[A-Z]+\.[A-Z]", sym) else ""
    return EXCH.get(suf, EXCH[""])


def _g(sym: str, name: str | None = None) -> dict:
    mk, ccy = market_of(sym)
    return {"name": name or US_KO.get(sym) or sym, "code": sym, "corp_code": None, "us": True, "mkt": mk, "ccy": ccy}


def yahoo_search(q: str, limit: int = 8) -> list[dict]:
    """야후 검색(영문 이름·티커) — 주식만, 메모리 캐시 1시간"""
    k = "ys:" + q.lower()
    hit = _MEM.get(k)
    if hit and time.time() - hit[0] < 3600:
        return hit[1]
    out = []
    try:
        r = requests.get("https://query2.finance.yahoo.com/v1/finance/search", headers=UA, timeout=8,
                         params={"q": q, "quotesCount": limit + 4, "newsCount": 0, "listsCount": 0, "enableFuzzyQuery": "false"})
        for x in (r.json().get("quotes") or []):
            if x.get("quoteType") not in ("EQUITY", "ETF") or not x.get("symbol"):
                continue
            sym = x["symbol"]
            if sym.endswith((".KS", ".KQ")):       # 한국 종목은 DART 목록 쪽으로
                continue
            it = _g(sym, x.get("shortname") or x.get("longname") or sym)
            it["exch"] = x.get("exchDisp")
            out.append(it)
    except Exception as e:
        print("야후 검색 실패:", e)
    out = out[:limit]
    _MEM[k] = (time.time(), out)
    return out


def load_etfs() -> list[dict]:
    """국내 상장 ETF 목록 (DART 목록엔 ETF가 없음) — ETF 탭이 모으는 state/etf.db 의 최신일, 순자산 큰 순. 1시간 캐시"""
    hit = _MEM.get("etfs")
    if hit and time.time() - hit[0] < (3600 if hit[1] else 60):
        return hit[1]
    out = []
    try:
        import sqlite3
        p = Path(__file__).resolve().parent.parent / "state" / "etf.db"
        c = sqlite3.connect(f"file:{p}?mode=ro", uri=True, timeout=5)
        try:
            rows = c.execute("SELECT code, name FROM px WHERE d = (SELECT MAX(d) FROM days WHERE n > 0) ORDER BY net DESC").fetchall()
        finally:
            c.close()
        out = [{"name": n, "code": k, "corp_code": None, "us": False, "mkt": "🇰🇷 ETF", "etf": True, "_k": n.lower().replace(" ", "")}
               for k, n in rows if k and n]
    except Exception as e:
        print("ETF 목록 실패:", e)
    _MEM["etfs"] = (time.time(), out)
    return out


# 흔히 부르는 이름 → 종목코드 (공식 이름이 달라서 못 찾던 것들)
KR_ALIAS = dict(x.split("=") for x in """현대차=005380 현차=005380 현대자동차=005380 삼전=005930 삼성=005930 하닉=000660 하이닉스=000660 닉스=000660 네이버=035420 포스코=005490 포스코홀딩스=005490 엘지엔솔=373220 엔솔=373220 엘지에너지솔루션=373220 LG엔솔=373220 엘화=051910
삼바=207940 삼성바이오=207940 한전=015760 한국전력=015760 현중=329180 HD현대중공업=329180 현대중공업=329180 한화에어로=012450 한에어=012450 두빌=034020 두에빌=034020 두산중공업=034020 대우조선=042660 대우조선해양=042660 농협=005940 엔에이치투자증권=005940
국민은행=105560 케이비금융=105560 신한은행=055550 하나은행=086790 우리은행=316140 기업은행=024110 엔씨=036570 엔씨소프트=036570 카뱅=323410 카페이=377300 크래프톤=259960 배틀그라운드=259960 배그=259960 에코프로비엠=247540 에코비엠=247540 에프앤에프=383220
아모레=090430 아모레퍼시픽=090430 케이티앤지=033780 담배인삼공사=033780 한국항공우주=047810 카이=047810 흠슬라=011200 현대상선=011200 에이치엠엠=011200 포퓨=003670 포스코케미칼=003670 포인=047050 대우인터=047050 삼성물산=028260 삼전기=009150 삼에스디아이=006400
이마트=139480 신세계=004170 쿠쿠=284740 에쓰오일=010950 에스오일=010950 대한항공=003490 현대모비스=012330 모비스=012330 글로비스=086280 현대글로비스=086280 엘엔에프=066970 와이지=122870 에스엠=041510 제이와이피=035900 JYP=035900 와이지엔터=122870 빅히트=352820 방탄=352820 비에이치=090460
케이티=030200 KT=030200 에스케이텔레콤=017670 SKT=017670 스크=017670 엘지유플러스=032640 유플러스=032640 에스디에스=018260 불닭=003230 삼양=003230 진라면=007310 초코파이=271560 오리온=271560 신라면=004370 농심=004370 메로나=005180""".split())
_LETTERS = (("엘지", "LG"), ("에스케이", "SK"), ("케이티", "KT"), ("씨제이", "CJ"), ("지에스", "GS"), ("엘에스", "LS"), ("케이비", "KB"), ("디비", "DB"), ("에이치디", "HD"), ("비엔케이", "BNK"), ("포스코", "POSCO"))


def _mcap() -> dict:
    """국내 종목코드 → 시가총액(억) — 검색 결과를 큰 회사부터 보여 주려고. 1시간 캐시"""
    hit = _MEM.get("mcap")
    if hit and time.time() - hit[0] < (3600 if hit[1] else 60):
        return hit[1]
    out = {}
    try:
        import hero_db
        out = {c: m for c, m in hero_db.db().execute("SELECT code,mcap_eok FROM stocks WHERE market='kr'") if m}
    except Exception as e:
        print("시가총액 순서 실패:", type(e).__name__)
    _MEM["mcap"] = (time.time(), out)
    return out


_CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"


def _cho(s: str) -> str:
    return "".join(_CHO[(ord(c) - 0xAC00) // 588] if "가" <= c <= "힣" else c for c in s.lower().replace(" ", ""))


def _jamo(s: str) -> str:
    """글자를 자음·모음으로 풀어서 — 치는 중간의 '삼서', '현ㄷ'도 '삼성', '현대'의 앞부분이 되게"""
    import unicodedata
    J = {c: chr(0x1100 + i) for i, c in enumerate(_CHO)}
    return unicodedata.normalize("NFD", "".join(J.get(c, c) for c in s.lower().replace(" ", "")))


def _typing(ql: str, limit: int) -> list[dict]:
    M, p, best = _mcap(), _jamo(ql), {}
    for c in load_corps():
        if c["name"][:1] == ql[:1] or len(ql) == 1 or _jamo(c["name"][:1]).startswith(_jamo(ql[:1])):
            if _jamo(c["name"]).startswith(p):
                best[c["code"]] = c
    return sorted(best.values(), key=lambda c: -(M.get(c["code"]) or 0))[:limit]


EN_KO = {"apple": "AAPL", "google": "GOOGL", "alphabet": "GOOGL", "microsoft": "MSFT", "nvidia": "NVDA", "amazon": "AMZN", "facebook": "META", "tesla": "TSLA", "broadcom": "AVGO", "berkshire": "BRK-B", "lilly": "LLY",
         "elililly": "LLY", "walmart": "WMT", "visa": "V", "jpmorgan": "JPM", "exxon": "XOM", "exxonmobil": "XOM", "mastercard": "MA", "costco": "COST", "chevron": "CVX", "cocacola": "KO", "coca-cola": "KO", "oracle": "ORCL",
         "merck": "MRK", "homedepot": "HD", "abbvie": "ABBV", "pepsi": "PEP", "pepsico": "PEP", "verizon": "VZ", "qualcomm": "QCOM", "mcdonalds": "MCD", "pfizer": "PFE", "uber": "UBER", "adobe": "ADBE", "nike": "NKE", "caterpillar": "CAT", "spacex": "SPCX"}


def _us_by_name(q: str) -> list[dict]:
    """영어 회사 이름 → 미국 종목 (micron → 마이크론). 티커와 똑같으면 티커가 먼저라 여기 안 옴"""
    try:
        import hero_db
        c = hero_db.db()
        if c.execute("SELECT 1 FROM stocks WHERE market='us' AND code=?", (q.upper(),)).fetchone():
            return []
        like = q.replace("%", "").replace("_", "")
        return [_g(r[0]) if r[0] in US_KO else _g(r[0], r[1]) for r in c.execute(
            "SELECT code,name FROM stocks WHERE market='us' AND active=1 AND (name LIKE ? OR name LIKE ?) ORDER BY mcap_eok DESC LIMIT 4", (like + "%", "The " + like + "%"))]
    except Exception as e:
        print("영어 이름 찾기 실패:", type(e).__name__)
        return []


def _cho_list() -> list:
    """[(초성, 종목)] — 회사 이름과 흔히 부르는 이름. 하루 캐시"""
    hit = _MEM.get("cho")
    if hit and time.time() - hit[0] < 86400:
        return hit[1]
    corps = load_corps()
    by = {c["code"]: c for c in corps}
    out = [(_cho(c["name"]), c) for c in corps] + [(_cho(a), by[k]) for a, k in KR_ALIAS.items() if k in by]
    _MEM["cho"] = (time.time(), out)
    return out


def search(q: str, limit: int = 8) -> list[dict]:
    """흔히 부르는 이름까지 찾기 — '현대차'·'네이버'·'삼전'은 맨 앞에, '엘지전자'처럼 글자로 읽은 이름은 LG전자로 다시 찾음"""
    ql = q.strip().lower().replace(" ", "")
    if len(ql) > 1 and re.search("[ㄱ-ㅎ]", ql) and not re.search("[가-힣]", ql):       # 초성으로 찾기 (ㅅㅅㅈㅈ → 삼성전자)
        M, best = _mcap(), {}
        for h, c in _cho_list():
            if h.startswith(ql):
                best[c["code"]] = c
        return sorted(best.values(), key=lambda c: -(M.get(c["code"]) or 0))[:limit]
    first = [k for a, k in KR_ALIAS.items() if a.lower() == ql]
    res = _search(q, limit)
    if ql and re.search("[가-힣]", ql):
        for a, b in _LETTERS:
            if ql.startswith(a):
                res = [x for x in _search(b + ql[len(a):], limit) if not x.get("us")][:max(1, limit - 2)] + res if not any(x["name"].replace(" ", "").lower() == ql for x in res) else res
                break
    if not res and re.search("[ㄱ-ㅎ가-힣]", ql):
        res = _typing(ql, limit)
    if len(ql) >= 4 and re.fullmatch(r"[a-z0-9.&'-]+", ql) and not any(not x.get("us") for x in res[:1]):
        u = [_g(EN_KO[ql])] if ql in EN_KO else _us_by_name(q.strip())
        res = u + [x for x in res if not u or x["code"].lower() != ql]          # 'TESLA' 같은 없는 티커는 뺌
    if q.strip().upper() in US_KO and ql.isascii() and not any(x["code"].lower() == ql for x in res):       # KO → 코카콜라 (KODEX … 에 밀리지 않게)
        i = 1 if res and res[0].get("corp_code") else 0
        res = res[:i] + [_g(q.strip().upper())] + res[i:]
    if first:
        res = [c for c in load_corps() if c["code"] == first[0]] + res
    seen, out = set(), []
    for x in res:
        if x["code"] not in seen:
            seen.add(x["code"]); out.append(x)
    return out[:limit]


def is_kr_code(code: str) -> bool:
    """국내 종목코드: 숫자로 시작하는 6자리 (005930, 0091L0, 00104K)"""
    return bool(re.fullmatch(r"\d[0-9A-Z]{5}", code or ""))


def _search(q: str, limit: int = 8) -> list[dict]:
    """한국(DART 목록 + ETF) → 한글 해외 별칭 → 숫자 코드 규칙(일본·홍콩·중국) → 야후 심볼/검색"""
    q = q.strip()
    if not q:
        return []
    corps = load_corps()
    etfs = load_etfs()
    etf_hit = [e for e in etfs if e["code"].upper() == q.upper()]       # 069500, 0080G0(영문 섞인 새 코드)
    if etf_hit:
        return etf_hit
    if is_kr_code(q.upper()):                           # 005930, 0091L0(영문 섞인 새 코드)
        q = q.upper()
        hit = [c for c in corps if c["code"] == q]
        if hit:
            return hit
        if not q.isdigit():                             # 영문이 섞인 6자리는 한국뿐 — 목록에 아직 없어도 국내로
            return [{"name": q, "code": q, "corp_code": None, "us": False}]
        # 한국에 없는 6자리 = 중국 A주 (6·9 → 상하이, 0·2·3 → 선전, 4·8 → 베이징)
        suf = "SS" if q[0] in "69" else "BJ" if q[0] in "48" else "SZ"
        return [_g(f"{q}.{suf}")]
    if re.fullmatch(r"\d{4}", q):                 # 4자리: 0으로 시작하면 홍콩, 아니면 일본
        return [_g(f"{q}.HK")] if q[0] == "0" else [_g(f"{q}.T"), _g(f"{q}.HK"), _g(f"{q}.TW")]
    if re.fullmatch(r"\d{1,5}\.?(HK)?", q, re.I) and q.upper().endswith("HK"):
        return [_g(f"{int(re.sub(r'\D', '', q)):04d}.HK")]
    ql = q.lower().replace(" ", "")
    exact = [c for c in corps if c["name"].lower().replace(" ", "") == ql]
    starts = [c for c in corps if c["name"].lower().startswith(ql) and c not in exact]
    contains = [c for c in corps if ql in c["name"].lower() and c not in exact and c not in starts]
    # ETF: 띄어쓰기 무시 + 단어 모두 포함('tiger 나스닥' → TIGER 미국나스닥100). 순자산 큰 순
    toks = q.lower().split()
    em = [e for e in etfs if all(t in e["_k"] for t in toks)]
    e_exact = [e for e in em if e["_k"] == ql]
    e_starts = [e for e in em if e["_k"].startswith(toks[0]) and e not in e_exact]
    e_contains = [e for e in em if e not in e_exact and e not in e_starts]
    only_inside = bool(e_contains) and not (exact or starts or contains or e_exact or e_starts)
    exact = exact + e_exact
    # '반도체'처럼 회사 이름에도 많이 들어가는 말이면 ETF 자리를 몇 칸 남김
    M = _mcap()
    big = lambda c: (-(M.get(c["code"]) or 0), len(c["name"]))
    contains.sort(key=big)
    # 이름 중간에 들어가도 훨씬 큰 회사(앞부분이 맞는 가장 큰 회사의 3배 넘음)는 맨 앞으로 ('하이' → SK하이닉스)
    top = 3 * max((M.get(c["code"]) or 0 for c in starts), default=0)
    jumbo = [c for c in contains if top and (M.get(c["code"]) or 0) > top][:3]
    contains = [c for c in contains if c not in jumbo]
    res = (exact + jumbo + sorted(starts, key=big) + e_starts
           + contains[:limit - min(3, len(e_contains))] + e_contains)[:limit]
    if only_inside and re.fullmatch(r"[A-Za-z\-]{1,5}", q):              # 미국 티커가 국내 ETF 이름 속에 있어도 티커를 먼저
        res = ([_g(q.upper())] + res)[:limit]
    # 한글 해외 별칭 (정확히 같으면 맨 앞, 앞부분 일치는 뒤에)
    ko = [(k, v) for k, v in WORLD_KO.items() if k.lower().replace(" ", "") == ql] + \
         [(k, v) for k, v in WORLD_KO.items() if k.lower().replace(" ", "").startswith(ql) and k.lower().replace(" ", "") != ql]
    seen = set()
    world = []
    for k, v in ko:
        if v not in seen:
            seen.add(v); world.append(_g(v, k))
    res = (world[:3] + res + world[3:])[:limit] if world and not exact else (res + world)[:limit]
    if re.search("[가-힣]", q) :             # 그 밖의 미국 회사 한글 이름 — 똑같으면 앞에, 앞부분만 같으면 한국 회사 뒤에
        nm = lambda n: n.lower().replace(" ", "")
        got = {x["code"] for x in res}
        same = [_g(k) for k, n in US_KO.items() if nm(n) == ql and k not in got]
        near = [_g(k) for k, n in US_KO.items() if nm(n).startswith(ql) and nm(n) != ql and k not in got][:3 if len(ql) > 1 else 0]
        res = same + res[:limit - len(same) - len(near)] + near if not exact else res[:limit - len(same) - len(near)] + same + near
    if res:
        return res
    if re.fullmatch(r"[A-Za-z0-9^=\-]{1,12}(\.[A-Za-z]{1,3})?", q):   # 티커·심볼 (AAPL, 7203.T, MC.PA, BRK-B)
        sym = q.upper()
        ticker_like = bool(re.fullmatch(r"[A-Za-z\-]{1,5}", q)) or "." in q or q[0].isdigit()
        found = [] if re.fullmatch(r"[A-Za-z\-]{1,5}", q) else yahoo_search(q, limit)
        exact_sym = [x for x in found if x["code"].upper() == sym]
        rest = [x for x in found if x["code"].upper() != sym]
        if exact_sym or ticker_like:
            return ((exact_sym or [_g(sym)]) + rest)[:limit]
        return found or [_g(sym)]                  # 'toyota' 같은 영문 이름
    if re.search("[ㄱ-ㅎ가-힣]", q):                   # 야후 검색은 영어만 알아들음 → 기다리지 않음
        return []
    return yahoo_search(q, limit)                  # 영문 회사 이름 (toyota, tencent …)


# ── 일봉 (야후) ──────────────────────────────────────
def _yahoo(symbol: str, rng: str) -> pd.DataFrame | None:
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}",
                     params={"range": rng, "interval": "1d", "events": "div,splits"},
                     headers=UA, timeout=15)
    if r.status_code != 200:
        return None
    res = (r.json().get("chart") or {}).get("result")
    if not res or not res[0].get("timestamp"):
        return None
    res = res[0]
    q = res["indicators"]["quote"][0]
    tz = res.get("meta", {}).get("exchangeTimezoneName", "Asia/Seoul")
    idx = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert(tz).tz_localize(None).normalize()
    df = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close", "volume")}, index=idx)
    df = df.dropna(subset=["close"])
    df = df[~df.index.duplicated(keep="last")]
    meta = res.get("meta", {})
    df.attrs["currency"] = meta.get("currency", "")
    df.attrs["symbol"] = symbol
    return df if len(df) > 30 else None


def get_ohlcv(code: str, us: bool = False, rng: str = "2y") -> pd.DataFrame:
    """한국 6자리 코드면 .KS → .KQ 순으로 시도."""
    symbols = [code] if us else [f"{code}.KS", f"{code}.KQ"]
    for s in symbols:
        df = _yahoo(s, rng)
        if df is not None:
            df["volume"] = df["volume"].fillna(0)
            return df
    raise LookupError(f"{code} 시세를 찾지 못했습니다")


# ── 자사주 공시 (DART) ───────────────────────────────
BUYBACK_PATTERNS = [
    ("신탁해지", r"자기주식취득신탁계약해지"),
    ("신탁계약", r"자기주식취득신탁계약체결"),
    ("처분결정", r"자기주식처분결정"),
    ("소각결정", r"주식소각결정"),
    ("취득결정", r"자기주식취득결정"),
]


def get_buybacks(corp_code: str | None, days: int = 400) -> list[dict]:
    """자사주 관련 공시. 종목별 6시간 캐시 (장중 새 공시는 봇의 공시 감시가 따로 잡음)"""
    key = _dart_key()
    if not key or not corp_code:
        return []
    mk = f"bb:{corp_code}"
    hit = _MEM.get(mk)
    if hit and time.time() - hit[0] < 6 * 3600:
        return hit[1]
    f = CACHE / f"buyback_{corp_code}.json"
    if f.exists() and time.time() - f.stat().st_mtime < 6 * 3600:
        out = json.loads(f.read_text())
    else:
        out = _get_buybacks_uncached(key, corp_code, days)
        f.write_text(json.dumps(out, ensure_ascii=False))
    _MEM[mk] = (time.time(), out)
    return out


def _get_buybacks_uncached(key: str, corp_code: str, days: int) -> list[dict]:
    out, page = [], 1
    bgn = (datetime.now() - timedelta(days=days)).strftime("%Y%m%d")
    while page <= 5:
        r = requests.get("https://opendart.fss.or.kr/api/list.json", timeout=15, params={
            "crtfc_key": key, "corp_code": corp_code, "bgn_de": bgn,
            "pblntf_ty": "B", "page_no": page, "page_count": 100})
        d = r.json()
        if d.get("status") != "000":
            break
        for it in d.get("list", []):
            name = re.sub(r"\s", "", it["report_nm"])
            for typ, pat in BUYBACK_PATTERNS:
                if re.search(pat, name):
                    out.append({"date": f"{it['rcept_dt'][:4]}-{it['rcept_dt'][4:6]}-{it['rcept_dt'][6:]}",
                                "type": typ, "title": it["report_nm"].strip(),
                                "url": f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={it['rcept_no']}"})
                    break
        if page >= int(d.get("total_page", 1)):
            break
        page += 1
    return sorted(out, key=lambda e: e["date"])


# ── 외국인 수급 (KIS, 선택) ──────────────────────────
def get_flows(code: str) -> pd.DataFrame | None:
    if not (os.environ.get("KIS_APP_KEY") and os.environ.get("KIS_APP_SECRET")):
        return None
    try:
        from foreign_flow import fetch_investor
        from bb_strategy import flows_from_rows
        rows = fetch_investor(code)
        return flows_from_rows(rows) if rows else None
    except Exception as e:
        print("수급 실패:", e)
        return None
