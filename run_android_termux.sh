#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$(dirname "$0")"
echo "======================================================"
echo "  거시방어 · 찐공포 레이더 (안드로이드 Termux 단독 서버)"
echo "======================================================"

if ! command -v python3 >/dev/null 2>&1; then
  echo "[1/4] Termux Python 설치 중..."
  pkg update -y && pkg install -y python
fi

echo "[2/4] 경량 패키지 점검 (requests, fastapi, uvicorn)..."
python3 -c "import requests, fastapi, uvicorn" 2>/dev/null || pip install --quiet requests fastapi uvicorn

echo "[3/4] 최신 시장 데이터 스냅샷 갱신 중..."
python3 backend/build_snapshot.py

echo "[4/4] 서버 실행 완료!"
echo "👉 안드로이드 크롬에서 열기: http://127.0.0.1:8501"
echo "   (메뉴 ⋮ -> 홈 화면에 추가 하면 앱처럼 실행됩니다)"
echo "   종료하려면 Ctrl+C를 누르세요."
echo ""
python3 -m uvicorn backend.server:app --host 127.0.0.1 --port 8501
