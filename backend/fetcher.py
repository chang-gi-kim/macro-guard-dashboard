# -*- coding: utf-8 -*-
"""
Yahoo Finance v8 API 기반 경량 시장 데이터 수집기 (requests 전용)
- pandas / numpy / yfinance 불필요 -> Android Termux / PC 어디서나 초경량 구동
"""

import time
import datetime
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote

import requests

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json,text/plain,*/*",
}

INDICES_META = [
    {"symbol": "^KS11", "name": "코스피", "market": "KR", "key": "KOSPI"},
    {"symbol": "^KQ11", "name": "코스닥", "market": "KR", "key": "KOSDAQ"},
    {"symbol": "^IXIC", "name": "나스닥 종합", "market": "US", "key": "NASDAQ"},
    {"symbol": "^GSPC", "name": "S&P 500", "market": "US", "key": "SP500"},
    {"symbol": "^DJI", "name": "다우존스", "market": "US", "key": "DOW"},
]

MACRO_META = {
    "vix": "^VIX",
    "vxn": "^VXN",
    "dxy": "DX-Y.NYB",
    "us10y": "^TNX",
    "btc": "BTC-USD",
    "fx": "KRW=X",
}

DEFAULT_WATCHLIST = [
    {"symbol": "GOOGL", "display": "알파벳 Class A", "short": "GOOGL", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "QQQ", "display": "나스닥100 (QQQ)", "short": "QQQ", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "QQQM", "display": "나스닥100 (QQQM)", "short": "QQQM", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "VOO", "display": "뱅가드 S&P500 (VOO)", "short": "VOO", "exchange": "NYSE", "currency": "USD", "market": "US"},
    {"symbol": "SPY", "display": "S&P500 (SPY)", "short": "SPY", "exchange": "NYSE", "currency": "USD", "market": "US"},
    {"symbol": "SCHD", "display": "슈드 (SCHD)", "short": "SCHD", "exchange": "NYSE", "currency": "USD", "market": "US"},
    {"symbol": "NVDA", "display": "엔비디아", "short": "NVDA", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "TSLA", "display": "테슬라", "short": "TSLA", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "AAPL", "display": "애플", "short": "AAPL", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "MSFT", "display": "마이크로소프트", "short": "MSFT", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "AMZN", "display": "아마존", "short": "AMZN", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "META", "display": "메타", "short": "META", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "TQQQ", "display": "나스닥 3배 (TQQQ)", "short": "TQQQ", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "SQQQ", "display": "나스닥 3배 인버스 (SQQQ)", "short": "SQQQ", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "SOXL", "display": "반도체 3배 (SOXL)", "short": "SOXL", "exchange": "NYSE", "currency": "USD", "market": "US"},
    {"symbol": "SOXS", "display": "반도체 3배 인버스 (SOXS)", "short": "SOXS", "exchange": "NYSE", "currency": "USD", "market": "US"},
    {"symbol": "UPRO", "display": "S&P500 3배 (UPRO)", "short": "UPRO", "exchange": "NYSE", "currency": "USD", "market": "US"},
    {"symbol": "TSLL", "display": "테슬라 2배 (TSLL)", "short": "TSLL", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "PLTR", "display": "팔란티어 (PLTR)", "short": "PLTR", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "AVGO", "display": "브로드컴 (AVGO)", "short": "AVGO", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "AMD", "display": "AMD", "short": "AMD", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "IONQ", "display": "아이온큐 (IONQ)", "short": "IONQ", "exchange": "NYSE", "currency": "USD", "market": "US"},
    {"symbol": "COIN", "display": "코인베이스 (COIN)", "short": "COIN", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "MSTR", "display": "스트래티지 (MSTR)", "short": "MSTR", "exchange": "나스닥", "currency": "USD", "market": "US"},
    {"symbol": "005930.KS", "display": "삼성전자", "short": "삼성전자", "exchange": "코스피", "currency": "KRW", "market": "KR"},
    {"symbol": "000660.KS", "display": "SK하이닉스", "short": "SK하이닉스", "exchange": "코스피", "currency": "KRW", "market": "KR"},
    {"symbol": "229200.KS", "display": "KODEX 코스닥150", "short": "KODEX 코스닥150", "exchange": "코스피", "currency": "KRW", "market": "KR"},
    {"symbol": "069500.KS", "display": "KODEX 200", "short": "KODEX 200", "exchange": "코스피", "currency": "KRW", "market": "KR"},
    {"symbol": "360750.KS", "display": "TIGER 미국S&P500", "short": "TIGER 미국S&P500", "exchange": "코스피", "currency": "KRW", "market": "KR"},
    {"symbol": "133690.KS", "display": "TIGER 미국나스닥100", "short": "TIGER 미국나스닥100", "exchange": "코스피", "currency": "KRW", "market": "KR"},
    {"symbol": "005380.KS", "display": "현대차", "short": "현대차", "exchange": "코스피", "currency": "KRW", "market": "KR"},
    {"symbol": "000270.KS", "display": "기아", "short": "기아", "exchange": "코스피", "currency": "KRW", "market": "KR"},
    {"symbol": "035420.KS", "display": "NAVER", "short": "NAVER", "exchange": "코스피", "currency": "KRW", "market": "KR"},
    {"symbol": "035720.KS", "display": "카카오", "short": "카카오", "exchange": "코스피", "currency": "KRW", "market": "KR"},
    {"symbol": "012450.KS", "display": "한화에어로스페이스", "short": "한화에어로스페이스", "exchange": "코스피", "currency": "KRW", "market": "KR"},
    {"symbol": "005490.KS", "display": "POSCO홀딩스", "short": "POSCO홀딩스", "exchange": "코스피", "currency": "KRW", "market": "KR"},
    {"symbol": "373220.KS", "display": "LG에너지솔루션", "short": "LG에너지솔루션", "exchange": "코스피", "currency": "KRW", "market": "KR"},
    {"symbol": "105560.KS", "display": "KB금융", "short": "KB금융", "exchange": "코스피", "currency": "KRW", "market": "KR"},
    {"symbol": "122630.KS", "display": "KODEX 레버리지", "short": "KODEX 레버리지", "exchange": "코스피", "currency": "KRW", "market": "KR"},
    {"symbol": "252670.KS", "display": "KODEX 200선물인버스2X (곱버스)", "short": "곱버스", "exchange": "코스피", "currency": "KRW", "market": "KR"},
    {"symbol": "042700.KS", "display": "한미반도체", "short": "한미반도체", "exchange": "코스피", "currency": "KRW", "market": "KR"},
]

FEAR_GREED_MARKETS = [
    {"key": "NASDAQ", "label": "나스닥", "symbol": "^IXIC", "vol_symbol": "^VXN", "source": "Yahoo 나스닥 · Cboe VXN"},
    {"key": "KOSPI", "label": "코스피", "symbol": "^KS11", "vol_symbol": None, "source": "Yahoo 코스피 일봉 6축"},
    {"key": "KOSDAQ", "label": "코스닥", "symbol": "^KQ11", "vol_symbol": None, "source": "Yahoo 코스닥 일봉 6축"},
    {"key": "DOW", "label": "다우존스", "symbol": "^DJI", "vol_symbol": "^VIX", "source": "Yahoo 다우 · Cboe VIX"},
    {"key": "CRYPTO", "label": "암호화폐", "symbol": "BTC-USD", "vol_symbol": None, "source": "Yahoo BTC-USD 일봉 6축"},
]

_SESSION = requests.Session()
_SESSION.headers.update(HEADERS)


def _ts_to_date(ts: int, tz_offset_sec: int = 0) -> str:
    tz = datetime.timezone(datetime.timedelta(seconds=tz_offset_sec or 0))
    return datetime.datetime.fromtimestamp(ts, tz=tz).strftime("%Y-%m-%d")


def _safe_float(v) -> Optional[float]:
    if v is None:
        return None
    try:
        fv = float(v)
        if fv != fv or fv == float("inf") or fv == float("-inf"):
            return None
        return fv
    except (TypeError, ValueError):
        return None


def fetch_chart(symbol: str, interval: str = "1d", range_str: str = "2y", retries: int = 3) -> Dict:
    """Yahoo Finance v8 chart endpoint에서 정제된 OHLCV 바 리스트와 메타 정보를 반환."""
    encoded = quote(symbol, safe="")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}?interval={interval}&range={range_str}"
    last_err = None
    for attempt in range(retries):
        try:
            time.sleep(0.15)
            resp = _SESSION.get(url, timeout=10)
            if resp.status_code in (429, 500, 502, 503, 504):
                last_err = RuntimeError(f"HTTP {resp.status_code} for {symbol}")
                time.sleep(0.6 * (attempt + 1))
                continue
            resp.raise_for_status()
            payload = resp.json()
            results = payload.get("chart", {}).get("result")
            if not results:
                err_obj = payload.get("chart", {}).get("error")
                raise RuntimeError(f"Empty result for {symbol}: {err_obj}")
            res = results[0]
            meta = res.get("meta", {})
            tz_offset = int(meta.get("gmtoffset") or 0)
            timestamps = res.get("timestamp") or []
            quote_obj = ((res.get("indicators") or {}).get("quote") or [{}])[0]
            opens = quote_obj.get("open") or []
            highs = quote_obj.get("high") or []
            lows = quote_obj.get("low") or []
            closes = quote_obj.get("close") or []
            volumes = quote_obj.get("volume") or []

            bars: List[Dict] = []
            seen_dates = set()
            for i, ts in enumerate(timestamps):
                c = _safe_float(closes[i] if i < len(closes) else None)
                if c is None:
                    continue
                d_str = _ts_to_date(int(ts), tz_offset)
                o = _safe_float(opens[i] if i < len(opens) else None)
                h = _safe_float(highs[i] if i < len(highs) else None)
                l = _safe_float(lows[i] if i < len(lows) else None)
                vol = _safe_float(volumes[i] if i < len(volumes) else None)
                bar = {
                    "date": d_str,
                    "open": round(o if o is not None else c, 4),
                    "high": round(h if h is not None else c, 4),
                    "low": round(l if l is not None else c, 4),
                    "close": round(c, 4),
                    "volume": int(vol) if vol is not None else 0,
                }
                if d_str in seen_dates and bars:
                    bars[-1] = bar
                else:
                    seen_dates.add(d_str)
                    bars.append(bar)

            reg_price = _safe_float(meta.get("regularMarketPrice"))
            prev_close = _safe_float(meta.get("chartPreviousClose"))
            if len(bars) >= 2:
                prev_bar_close = bars[-2]["close"]
            else:
                prev_bar_close = prev_close

            last_price = reg_price if reg_price is not None else (bars[-1]["close"] if bars else None)
            ref_prev = prev_bar_close if (prev_bar_close and prev_bar_close > 0) else prev_close
            # 장 마감 후 메타 regularMarketPrice가 마지막 종가와 같을 때 전일 대비 등락률 정확 계산
            if bars and last_price is not None and abs(last_price - bars[-1]["close"]) < 1e-6 and len(bars) >= 2:
                ref_prev = bars[-2]["close"]
            elif bars and meta.get("regularMarketPreviousClose"):
                rmp = _safe_float(meta.get("regularMarketPreviousClose"))
                if rmp and rmp > 0:
                    ref_prev = rmp

            change = (last_price - ref_prev) if (last_price is not None and ref_prev is not None) else 0.0
            change_pct = (change / ref_prev * 100.0) if (ref_prev and ref_prev > 0) else 0.0

            return {
                "symbol": symbol,
                "currency": meta.get("currency") or "",
                "exchange": meta.get("exchangeName") or "",
                "long_name": meta.get("longName") or meta.get("shortName") or symbol,
                "market_state": meta.get("marketState") or "",
                "price": round(last_price, 4) if last_price is not None else None,
                "prev_close": round(ref_prev, 4) if ref_prev is not None else None,
                "change": round(change, 4),
                "change_pct": round(change_pct, 2),
                "market_time": meta.get("regularMarketTime"),
                "bars": bars,
            }
        except Exception as exc:
            last_err = exc
            time.sleep(0.5 * (attempt + 1))

    raise RuntimeError(f"Failed to fetch {symbol}: {last_err}")


def normalize_user_ticker(raw: str) -> Tuple[str, Dict]:
    """사용자 입력 티커(예: MSFT, 005930, 005930.KS)를 Yahoo 형식으로 정규화."""
    t = (raw or "").strip().upper()
    if not t:
        raise ValueError("종목 코드를 입력해 주세요.")
    if t.isdigit() and len(t) == 6:
        for suffix, exch in ((".KS", "코스피"), (".KQ", "코스닥")):
            cand = f"{t}{suffix}"
            try:
                data = fetch_chart(cand, interval="1d", range_str="1mo", retries=2)
                if data["bars"]:
                    return cand, {
                        "symbol": cand,
                        "display": data["long_name"],
                        "short": t,
                        "exchange": exch,
                        "currency": "KRW",
                        "market": "KR",
                    }
            except Exception:
                continue
        raise ValueError(f"한국 종목 코드 '{t}'를 찾을 수 없습니다.")
    is_kr = t.endswith(".KS") or t.endswith(".KQ")
    return t, {
        "symbol": t,
        "display": t,
        "short": t.replace(".KS", "").replace(".KQ", ""),
        "exchange": "코스피" if t.endswith(".KS") else ("코스닥" if t.endswith(".KQ") else "해외증시"),
        "currency": "KRW" if is_kr else "USD",
        "market": "KR" if is_kr else "US",
    }


def fetch_dynamic_top_volume(us_count: int = 5, kr_count: int = 5) -> List[Dict]:
    """미국(Yahoo most_actives) + 국내 코스피(Naver quantTop) 거래량 상위 종목을 유동적으로 수집."""
    out: List[Dict] = []

    # 1) 미국 거래량 상위
    try:
        r_us = _SESSION.get(
            "https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved"
            "?formatted=false&scrIds=most_actives&count=20",
            timeout=10,
        )
        if r_us.status_code == 200:
            quotes = (r_us.json().get("finance", {}).get("result") or [{}])[0].get("quotes") or []
            added_us = 0
            for q in quotes:
                sym = (q.get("symbol") or "").strip().upper()
                if not sym or "^" in sym or "=" in sym:
                    continue
                name = q.get("shortName") or q.get("longName") or sym
                out.append({
                    "symbol": sym,
                    "display": name,
                    "short": f"🔥{sym}",
                    "exchange": "미장 거래량TOP",
                    "currency": "USD",
                    "market": "US",
                })
                added_us += 1
                if added_us >= us_count:
                    break
    except Exception:
        pass

    # 2) 국내 코스피 거래량 상위 (ETF/인버스/레버리지 제외 일반주 우선)
    try:
        r_kr = _SESSION.get(
            "https://m.stock.naver.com/api/stocks/quantTop/KOSPI?page=1&pageSize=40",
            timeout=10,
        )
        if r_kr.status_code == 200:
            stocks = r_kr.json().get("stocks") or []
            skip_kw = ("KODEX", "TIGER", "KBSTAR", "RISE", "ACE", "SOL", "HANARO", "PLUS", "인버스", "레버리지", "선물", "ETN", "스팩")
            added_kr = 0
            for st in stocks:
                code = (st.get("itemCode") or "").strip()
                name = (st.get("stockName") or "").strip()
                if not code or not code.isdigit() or len(code) != 6:
                    continue
                if any(kw in name.upper() for kw in skip_kw):
                    continue
                out.append({
                    "symbol": f"{code}.KS",
                    "display": name,
                    "short": f"🔥{name}",
                    "exchange": "국장 거래량TOP",
                    "currency": "KRW",
                    "market": "KR",
                })
                added_kr += 1
                if added_kr >= kr_count:
                    break
    except Exception:
        pass

    return out if out else list(DEFAULT_WATCHLIST)

