# -*- coding: utf-8 -*-
"""
순수 파이썬 기술적 지표 & 6축 공포탐욕 지수 계산 모듈
- NaN / Infinity 절대 미반환 보장
"""

import math
from typing import Dict, List, Optional, Tuple


def _clean(v: Optional[float], digits: int = 4) -> Optional[float]:
    if v is None:
        return None
    if isinstance(v, bool):
        return None
    try:
        fv = float(v)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(fv):
        return None
    return round(fv, digits)


def clamp(v: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, v))


def sma(values: List[float], period: int) -> List[Optional[float]]:
    out: List[Optional[float]] = [None] * len(values)
    if period <= 0 or len(values) < period:
        return out
    window_sum = sum(values[:period])
    out[period - 1] = window_sum / period
    for i in range(period, len(values)):
        window_sum += values[i] - values[i - period]
        out[i] = window_sum / period
    return out


def bollinger(
    closes: List[float], period: int = 20, k: float = 2.0
) -> Tuple[List[Optional[float]], List[Optional[float]], List[Optional[float]], List[Optional[float]]]:
    n = len(closes)
    mid: List[Optional[float]] = [None] * n
    upper: List[Optional[float]] = [None] * n
    lower: List[Optional[float]] = [None] * n
    pct_b: List[Optional[float]] = [None] * n
    if n < period:
        return mid, upper, lower, pct_b
    for i in range(period - 1, n):
        win = closes[i - period + 1 : i + 1]
        m = sum(win) / period
        var = sum((x - m) ** 2 for x in win) / period
        std = math.sqrt(var)
        u = m + k * std
        l = m - k * std
        mid[i] = m
        upper[i] = u
        lower[i] = l
        bw = u - l
        pct_b[i] = ((closes[i] - l) / bw * 100.0) if bw > 1e-12 else 50.0
    return mid, upper, lower, pct_b


def rsi(closes: List[float], period: int = 14) -> List[Optional[float]]:
    """Wilder smoothing 기반 RSI."""
    n = len(closes)
    out: List[Optional[float]] = [None] * n
    if n <= period:
        return out
    gains = []
    losses = []
    for i in range(1, period + 1):
        diff = closes[i] - closes[i - 1]
        gains.append(max(diff, 0.0))
        losses.append(max(-diff, 0.0))
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    out[period] = 100.0 if avg_loss == 0 else 100.0 - (100.0 / (1.0 + avg_gain / avg_loss))
    for i in range(period + 1, n):
        diff = closes[i] - closes[i - 1]
        g = max(diff, 0.0)
        l = max(-diff, 0.0)
        avg_gain = (avg_gain * (period - 1) + g) / period
        avg_loss = (avg_loss * (period - 1) + l) / period
        if avg_loss == 0:
            out[i] = 100.0
        else:
            rs = avg_gain / avg_loss
            out[i] = 100.0 - (100.0 / (1.0 + rs))
    return out


def stochastic_k(
    highs: List[float], lows: List[float], closes: List[float], k_period: int = 14, smooth: int = 3
) -> List[Optional[float]]:
    n = len(closes)
    raw_k: List[Optional[float]] = [None] * n
    for i in range(k_period - 1, n):
        hh = max(highs[i - k_period + 1 : i + 1])
        ll = min(lows[i - k_period + 1 : i + 1])
        rng = hh - ll
        raw_k[i] = ((closes[i] - ll) / rng * 100.0) if rng > 1e-12 else 50.0
    if smooth <= 1:
        return raw_k
    out: List[Optional[float]] = [None] * n
    for i in range(k_period - 1 + smooth - 1, n):
        win = [raw_k[j] for j in range(i - smooth + 1, i + 1)]
        if all(x is not None for x in win):
            out[i] = sum(win) / smooth
    return out


def cci(highs: List[float], lows: List[float], closes: List[float], period: int = 20) -> List[Optional[float]]:
    n = len(closes)
    out: List[Optional[float]] = [None] * n
    if n < period:
        return out
    tps = [(highs[i] + lows[i] + closes[i]) / 3.0 for i in range(n)]
    for i in range(period - 1, n):
        win = tps[i - period + 1 : i + 1]
        m = sum(win) / period
        md = sum(abs(x - m) for x in win) / period
        out[i] = ((tps[i] - m) / (0.015 * md)) if md > 1e-12 else 0.0
    return out


def atr(highs: List[float], lows: List[float], closes: List[float], period: int = 14) -> List[Optional[float]]:
    n = len(closes)
    out: List[Optional[float]] = [None] * n
    if n <= period:
        return out
    trs = [highs[0] - lows[0]]
    for i in range(1, n):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1]),
        )
        trs.append(tr)
    cur = sum(trs[1 : period + 1]) / period
    out[period] = cur
    for i in range(period + 1, n):
        cur = (cur * (period - 1) + trs[i]) / period
        out[i] = cur
    return out


def linear_trendline(values: List[float], lookback: int = 60) -> Optional[Dict]:
    n = len(values)
    if n < 10:
        return None
    start_idx = max(0, n - lookback)
    seg = values[start_idx:]
    m = len(seg)
    x_mean = (m - 1) / 2.0
    y_mean = sum(seg) / m
    num = sum((i - x_mean) * (seg[i] - y_mean) for i in range(m))
    den = sum((i - x_mean) ** 2 for i in range(m))
    if den < 1e-12:
        return None
    slope = num / den
    intercept = y_mean - slope * x_mean
    return {
        "start_idx": start_idx,
        "end_idx": n - 1,
        "start_val": _clean(intercept, 2),
        "end_val": _clean(intercept + slope * (m - 1), 2),
    }


def _realized_vol_series(closes: List[float], window: int = 20) -> List[Optional[float]]:
    n = len(closes)
    out: List[Optional[float]] = [None] * n
    if n <= window:
        return out
    rets = [0.0]
    for i in range(1, n):
        prev = closes[i - 1]
        rets.append(math.log(closes[i] / prev) if prev > 0 and closes[i] > 0 else 0.0)
    for i in range(window, n):
        win = rets[i - window + 1 : i + 1]
        m = sum(win) / window
        var = sum((r - m) ** 2 for r in win) / window
        out[i] = math.sqrt(var) * math.sqrt(252.0) * 100.0
    return out


def _fg_grade(score: float) -> str:
    if score < 25:
        return "극단공포"
    if score < 45:
        return "공포"
    if score < 55:
        return "중립"
    if score < 75:
        return "탐욕"
    return "극단탐욕"


def compute_fear_greed(bars: List[Dict], vol_bars: Optional[List[Dict]] = None) -> Dict:
    """6축 자체 산출 공포·탐욕 지수 (0=극단공포 ~ 100=극단탐욕)."""
    closes = [b["close"] for b in bars]
    highs = [b["high"] for b in bars]
    lows = [b["low"] for b in bars]
    dates = [b["date"] for b in bars]
    n = len(closes)

    ma5 = sma(closes, 5)
    ma20 = sma(closes, 20)
    ma100 = sma(closes, 100)
    ma125 = sma(closes, 125)
    rsi14 = rsi(closes, 14)
    rvol = _realized_vol_series(closes, 20)

    vol_map = {}
    if vol_bars:
        for vb in vol_bars:
            vol_map[vb["date"]] = vb["close"]

    def _score_at(i: int) -> Optional[Dict]:
        if i < 0 or i >= n:
            return None
        c = closes[i]
        # 1) 지수 모멘텀 (Close vs MA125, -15% ~ +15% -> 0 ~ 100)
        m125 = ma125[i] if ma125[i] else ma100[i] or ma20[i]
        mom = clamp(50.0 + ((c / m125 - 1.0) * 100.0) * (50.0 / 12.0)) if m125 else 50.0

        # 2) 하락 변동성 (VIX/VXN 또는 20일 실현변동성 역수 -> 낮을수록 탐욕)
        v_raw = vol_map.get(dates[i])
        if v_raw is not None:
            # 12 -> 100, 40 -> 0
            vol_sc = clamp((40.0 - v_raw) / 28.0 * 100.0)
        else:
            rv = rvol[i]
            if rv is not None:
                # 암호화폐 등 변동성 큰 자산은 범위 확대
                max_rv = 95.0 if rv > 55.0 else 50.0
                min_rv = 20.0 if rv > 55.0 else 10.0
                vol_sc = clamp((max_rv - rv) / (max_rv - min_rv) * 100.0)
            else:
                vol_sc = 50.0

        # 3) RSI(14)
        rsi_sc = clamp(rsi14[i] if rsi14[i] is not None else 50.0)

        # 4) 52주 고점 대비 위치
        w_start = max(0, i - 251)
        hh52 = max(highs[w_start : i + 1])
        ll52 = min(lows[w_start : i + 1])
        pos52 = clamp(((c - ll52) / (hh52 - ll52) * 100.0)) if (hh52 - ll52) > 1e-12 else 50.0

        # 5) 단기 추세 (MA5 vs MA20)
        if ma5[i] and ma20[i]:
            st_sc = clamp(50.0 + ((ma5[i] / ma20[i] - 1.0) * 100.0) * (50.0 / 5.0))
        else:
            st_sc = 50.0

        # 6) 장기 추세 (MA20 vs MA100)
        if ma20[i] and ma100[i]:
            lt_sc = clamp(50.0 + ((ma20[i] / ma100[i] - 1.0) * 100.0) * (50.0 / 10.0))
        else:
            lt_sc = 50.0

        axes = [
            {"key": "momentum", "label": "지수 모멘텀", "score": int(round(mom)), "desc": "최근 6개월 평균 가격 대비 현재 위치"},
            {"key": "volatility", "label": "하락 변동성", "score": int(round(vol_sc)), "desc": "시장 출렁임이 작을수록 높은 점수(안정)"},
            {"key": "rsi", "label": "RSI 과열도", "score": int(round(rsi_sc)), "desc": "매수 힘이 강할수록 높고, 30 아래면 공포"},
            {"key": "high52", "label": "52주 고점", "score": int(round(pos52)), "desc": "1년 최저(0)~최고(100) 중 현재 높이"},
            {"key": "short_trend", "label": "단기 추세", "score": int(round(st_sc)), "desc": "최근 5일 평균 vs 20일 평균 속도"},
            {"key": "long_trend", "label": "장기 추세", "score": int(round(lt_sc)), "desc": "20일 평균 vs 100일 평균 큰 흐름"},
        ]
        total = int(round(sum(a["score"] for a in axes) / len(axes)))
        return {"date": dates[i], "score": total, "grade": _fg_grade(total), "axes": axes}

    last_idx = n - 1
    current = _score_at(last_idx) or {"date": "", "score": 50, "grade": "중립", "axes": []}

    def _hist(offset: int) -> Dict:
        idx = max(0, last_idx - offset)
        s = _score_at(idx)
        return {"score": s["score"], "grade": s["grade"], "date": s["date"]} if s else {"score": 50, "grade": "중립", "date": ""}

    series_start = max(0, n - 30)
    series30 = []
    for i in range(series_start, n):
        s = _score_at(i)
        if s:
            series30.append({"date": s["date"][5:], "score": s["score"], "grade": s["grade"]})

    scores30 = [p["score"] for p in series30] or [50]
    return {
        "score": current["score"],
        "grade": current["grade"],
        "as_of": current["date"],
        "axes": current["axes"],
        "prev_1d": _hist(1),
        "prev_1w": _hist(5),
        "prev_1m": _hist(21),
        "prev_1y": _hist(min(252, max(0, n - 1))),
        "series_30d": series30,
        "min_30d": min(scores30),
        "avg_30d": round(sum(scores30) / len(scores30), 1),
        "max_30d": max(scores30),
    }
