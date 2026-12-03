"""서버에서 실행: python3 backtest/research/ideal_nov.py [state 폴더]
state/exec.jsonl 의 assess 기록 중 이상형(ideal=True) 공시가 실제로 어땠는지(신호→체결→현재/청산)를 요약한다.
exec.jsonl 은 패치 적용 이후부터 쌓이므로, 적용 전 공시는 ledger.json 의 거래만 보인다."""
import json, sys, os
d = sys.argv[1] if len(sys.argv) > 1 else "toss-bot/state"
rows = [json.loads(l) for l in open(os.path.join(d, "exec.jsonl")) if l.strip()] if os.path.exists(os.path.join(d, "exec.jsonl")) else []
ass = [r for r in rows if r.get("event") == "assess"]
ideal = [r for r in ass if r.get("ideal")]
print(f"assess {len(ass)}건 중 이상형 {len(ideal)}건, 그중 지금 규칙도 통과(good) {sum(1 for r in ideal if r.get('good'))}건")
for r in ideal:
    print(r.get("ts", ""), r.get("name"), "PBR", round(r.get("pbr") or 0, 2), "good" if r.get("good") else "규칙밖")
try:
    L = json.load(open(os.path.join(d, "ledger.json")))
    names = {r.get("name") for r in ideal}
    for k, v in L.items():
        for t in (v if isinstance(v, list) else []):
            if isinstance(t, dict) and t.get("name") in names:
                print("거래:", t.get("name"), t.get("buy_px"), "→", t.get("sell_px"), t.get("ret"))
except Exception as e:
    print("ledger 읽기 생략:", e)
