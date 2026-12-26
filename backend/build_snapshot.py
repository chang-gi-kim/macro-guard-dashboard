# -*- coding: utf-8 -*-
"""
실시간 시장 스냅샷 생성기 & index.html 내장 데이터 주입기
- 단독 실행 시 data/latest_snapshot.json 생성 및 index.html 오프라인 내장 업데이트
"""

import datetime
import json
import sys
from pathlib import Path
from typing import Dict

BACKEND_DIR = Path(__file__).resolve().parent
ROOT_DIR = BACKEND_DIR.parent
DATA_DIR = ROOT_DIR / "data"
SNAPSHOT_PATH = DATA_DIR / "latest_snapshot.json"
INDEX_PATH = ROOT_DIR / "index.html"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fetcher import (
    DEFAULT_WATCHLIST,
    FEAR_GREED_MARKETS,
    INDICES_META,
    MACRO_META,
    fetch_chart,
    fetch_dynamic_top_volume,
)
from indicators import compute_fear_greed
from rule_engine import analyze_symbol, evaluate_macro_guard

INJECT_START = "/*__SNAPSHOT_START__*/"
INJECT_END = "/*__SNAPSHOT_END__*/"


def _now_kst() -> str:
    kst = datetime.timezone(datetime.timedelta(hours=9))
    return datetime.datetime.now(kst).strftime("%Y-%m-%d %H:%M:%S")


def build_snapshot() -> Dict:
    print("[1/4] 주요 지수 및 거시 지표 수집 중...")
    indices_out = []
    index_charts = {}
    for meta in INDICES_META:
        try:
            d = fetch_chart(meta["symbol"], interval="1d", range_str="2y")
            index_charts[meta["key"]] = d
            indices_out.append({
                "key": meta["key"],
                "name": meta["name"],
                "symbol": meta["symbol"],
                "market": meta["market"],
                "price": round(d["price"], 2) if d["price"] is not None else 0.0,
                "change": round(d["change"], 2),
                "change_pct": round(d["change_pct"], 2),
                "as_of": d["bars"][-1]["date"] if d["bars"] else "",
            })
        except Exception as e:
            print(f"  [경고] 지수 {meta['symbol']} 실패: {e}")

    nasdaq_weekly = fetch_chart("^IXIC", interval="1wk", range_str="3y")

    macro_charts = {"nasdaq_daily": index_charts.get("NASDAQ", {"bars": []})}
    for key, sym in MACRO_META.items():
        macro_charts[key] = fetch_chart(sym, interval="1d", range_str="2y")

    macro_guard = evaluate_macro_guard(macro_charts, nasdaq_weekly.get("bars") or [])

    print("[2/4] 5개 시장 공포·탐욕 6축 지수 산출 중...")
    fear_greed = {}
    vol_cache = {"^VXN": macro_charts["vxn"].get("bars"), "^VIX": macro_charts["vix"].get("bars")}
    for fm in FEAR_GREED_MARKETS:
        key = fm["key"]
        if key in index_charts:
            bars = index_charts[key]["bars"]
        elif key == "CRYPTO":
            bars = macro_charts["btc"]["bars"]
        else:
            bars = fetch_chart(fm["symbol"], interval="1d", range_str="2y")["bars"]
        vol_bars = vol_cache.get(fm["vol_symbol"]) if fm["vol_symbol"] else None
        fg = compute_fear_greed(bars, vol_bars=vol_bars)
        fg["label"] = fm["label"]
        fg["source"] = fm["source"]
        fear_greed[key] = fg

    print("[3/4] 기본 인기 종목 + 거래량 상위 종목(미장 5 + 국장 5) 수집 및 기술적 분석 중...")
    dynamic_list = fetch_dynamic_top_volume(us_count=5, kr_count=5)
    seen_syms = set()
    combined_list = []
    for meta in list(DEFAULT_WATCHLIST) + list(dynamic_list):
        if meta["symbol"] not in seen_syms:
            seen_syms.add(meta["symbol"])
            combined_list.append(meta)
    symbols_out = {}
    watchlist_out = []
    for meta in combined_list:
        sym = meta["symbol"]
        try:
            d_chart = fetch_chart(sym, interval="1d", range_str="2y")
            w_chart = fetch_chart(sym, interval="1wk", range_str="5y")
            analyzed = analyze_symbol(meta, d_chart, w_chart, macro_guard)
            symbols_out[sym] = analyzed
            watchlist_out.append({
                "symbol": sym,
                "display": meta["display"],
                "short": meta["short"],
                "exchange": meta["exchange"],
                "currency": meta["currency"],
                "market": meta["market"],
                "price": analyzed["price"],
                "change_pct": analyzed["change_pct"],
                "score": analyzed["verdict"]["score"],
                "tone": analyzed["verdict"]["tone"],
            })
            print(f"  [+] {meta['display']} ({sym}) OK: {analyzed['price']}")
        except Exception as e:
            print(f"  [경고] 종목 {sym} 실패: {e}")

    now_str = _now_kst()
    snapshot = {
        "schema_version": "1.0",
        "updated_at_kst": now_str,
        "updated_date": now_str[:10],
        "source_note": "Yahoo Finance v8 + Naver 거래량 TOP5 유동 연동 (참고용 · 투자 권유 아님)",
        "indices": indices_out,
        "macro": macro_guard,
        "fear_greed": fear_greed,
        "default_symbol": next(iter(symbols_out.keys()), ""),
        "watchlist": watchlist_out,
        "symbols": symbols_out,
    }
    return snapshot


def save_and_inject(snapshot: Dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    json_str = json.dumps(snapshot, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    SNAPSHOT_PATH.write_text(
        json.dumps(snapshot, ensure_ascii=False, allow_nan=False, indent=2),
        encoding="utf-8",
    )
    print(f"[4/4] 스냅샷 저장 완료: {SNAPSHOT_PATH} ({len(json_str):,} bytes)")

    if INDEX_PATH.exists():
        html = INDEX_PATH.read_text(encoding="utf-8")
        if INJECT_START in html and INJECT_END in html:
            before, rest = html.split(INJECT_START, 1)
            _, after = rest.split(INJECT_END, 1)
            new_html = f"{before}{INJECT_START}window.__EMBEDDED_SNAPSHOT__ = {json_str};{INJECT_END}{after}"
            INDEX_PATH.write_text(new_html, encoding="utf-8")
            print(f"      index.html 내장 데이터 주입 완료: {INDEX_PATH}")
        else:
            print("      [주의] index.html에 주입 마커가 없습니다.")


def main():
    snap = build_snapshot()
    save_and_inject(snap)
    print(f"[완료] 기준 시각(KST): {snap['updated_at_kst']} | 종목 {len(snap['symbols'])}개")


if __name__ == "__main__":
    main()
