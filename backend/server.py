# -*- coding: utf-8 -*-
"""
모바일 거시 방어 대시보드 실시간 API 서버 (FastAPI + uvicorn)
- PC Wi-Fi 서버 및 Android Termux 단독 구동 완벽 지원
- 15초 TTL 인메모리 캐시로 외부 API 과호출 방어
"""

import json
import sys
import threading
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

BACKEND_DIR = Path(__file__).resolve().parent
ROOT_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from build_snapshot import INDEX_PATH, SNAPSHOT_PATH, build_snapshot, save_and_inject
from fetcher import fetch_chart, normalize_user_ticker
from rule_engine import analyze_symbol

MANIFEST_PATH = ROOT_DIR / "manifest.json"
CACHE_TTL_SEC = 15

app = FastAPI(title="모바일 거시 방어 · 찐공포 대시보드 API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_cache_lock = threading.Lock()
_cache = {"ts": 0.0, "data": None}


def _load_or_build(force: bool = False):
    now = time.time()
    with _cache_lock:
        if not force and _cache["data"] is not None and (now - _cache["ts"]) < CACHE_TTL_SEC:
            return _cache["data"]
        if not force and _cache["data"] is None and SNAPSHOT_PATH.exists():
            try:
                data = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
                _cache["data"] = data
                _cache["ts"] = now
                return data
            except Exception:
                pass
    # 네트워크 갱신은 락 밖에서 수행
    snap = build_snapshot()
    save_and_inject(snap)
    with _cache_lock:
        _cache["data"] = snap
        _cache["ts"] = time.time()
    return snap


@app.get("/")
def serve_index():
    if not INDEX_PATH.exists():
        raise HTTPException(status_code=404, detail="index.html 파일이 없습니다.")
    return FileResponse(str(INDEX_PATH), media_type="text/html; charset=utf-8")


@app.get("/manifest.json")
def serve_manifest():
    if not MANIFEST_PATH.exists():
        raise HTTPException(status_code=404, detail="manifest.json 파일이 없습니다.")
    return FileResponse(str(MANIFEST_PATH), media_type="application/manifest+json")


@app.get("/api/health")
def health():
    return {"ok": True, "cache_age_sec": round(time.time() - _cache["ts"], 1) if _cache["ts"] else None}


@app.get("/api/snapshot")
def get_snapshot():
    try:
        data = _load_or_build(force=False)
        return JSONResponse(content=data)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/refresh")
def refresh_snapshot():
    try:
        data = _load_or_build(force=True)
        return JSONResponse(content=data)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/symbol/{ticker}")
def get_custom_symbol(ticker: str):
    try:
        sym, meta = normalize_user_ticker(ticker)
        snap = _load_or_build(force=False)
        d_chart = fetch_chart(sym, interval="1d", range_str="2y")
        w_chart = fetch_chart(sym, interval="1wk", range_str="5y")
        if meta["display"] == sym and d_chart.get("long_name"):
            meta["display"] = d_chart["long_name"]
        analyzed = analyze_symbol(meta, d_chart, w_chart, snap["macro"])
        return JSONResponse(content=analyzed)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"종목 조회 실패: {exc}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8501, reload=False)
