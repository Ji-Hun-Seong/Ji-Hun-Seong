#!/usr/bin/env bash
# 🤖 AI 질문창 키 넣기 — 키는 화면에 안 보이고 서버 .env 에만 저장 (GitHub 에 안 올라감)
# 서버에서: bash ~/ji-hun-seong/toss-bot/setup/ai_key.sh
set -e
cd ~/ji-hun-seong/toss-bot
touch .env && chmod 600 .env
printf 'Google AI Studio 에서 만든 Gemini API 키를 붙여넣고 Enter (화면에는 안 보여요): '
read -rs K; echo
K=$(printf '%s' "$K" | tr -d "[:space:]\"'")
case "$K" in ""|*[!A-Za-z0-9_.-]*) echo "❌ 키 모양이 이상해요. 다시 복사해 주세요"; exit 1 ;; esac
sed -i '/^GEMINI_API_KEY=/d' .env
[ -z "$(tail -c1 .env)" ] || echo >> .env
echo "GEMINI_API_KEY=$K" >> .env
sudo systemctl restart toss-dash
.venv/bin/python ai_ask.py test
