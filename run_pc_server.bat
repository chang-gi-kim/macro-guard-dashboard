@echo off
chcp 65001 > nul
cd /d "%~dp0"
echo ======================================================
echo   거시방어 · 찐공포 레이더 (PC 서버 + 안드로이드 Wi-Fi 연동)
echo ======================================================
python --version > nul 2>&1
if errorlevel 1 (
    echo [오류] Python이 설치되어 있지 않습니다. python.org에서 설치해 주세요.
    pause
    exit /b 1
)
echo [1/3] 필수 패키지 점검 (requests, fastapi, uvicorn)...
python -c "import requests, fastapi, uvicorn" > nul 2>&1 || python -m pip install -q requests fastapi uvicorn
echo [2/3] 최신 시장 데이터 스냅샷 생성 중...
python backend\build_snapshot.py
echo [3/3] 실시간 서버 시작 (포트 8501)...
echo.
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do (
    echo   👉 안드로이드 크롬 접속 주소: http:%%a:8501
)
echo   👉 PC 브라우저 접속 주소:     http://127.0.0.1:8501
echo   (같은 Wi-Fi에 연결된 폰에서 접속 후 메뉴 ⋮ → 홈 화면에 추가)
echo.
python -m uvicorn backend.server:app --host 0.0.0.0 --port 8501
pause
