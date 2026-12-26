# -*- coding: utf-8 -*-
"""
거시 방어 프레임 · 찐공포 4중 진입 · 가격 안전장치 4 · 다중 관점 스코어카드 룰 엔진
- 모든 수치는 NaN / Infinity 없이 정제하여 JSON 직렬화 보장
- 초보자용 쉬운 한국어 1줄 해설 함께 생성
"""

from typing import Dict, List, Optional, Tuple
from indicators import (
    atr,
    bollinger,
    cci,
    clamp,
    linear_trendline,
    rsi,
    sma,
    stochastic_k,
)


def _r(v: Optional[float], digits: int = 2) -> Optional[float]:
    if v is None:
        return None
    try:
        fv = float(v)
        if fv != fv or fv == float("inf") or fv == float("-inf"):
            return None
        return round(fv, digits)
    except (TypeError, ValueError):
        return None


def _pct_diff(target: Optional[float], base: Optional[float]) -> Optional[float]:
    if target is None or base is None or base == 0:
        return None
    return round((target / base - 1.0) * 100.0, 1)


def evaluate_macro_guard(macro_charts: Dict[str, Dict], nasdaq_weekly_bars: List[Dict]) -> Dict:
    """거시 방어 프레임(VIX · DXY · 미 10년물 · BTC · 탈출 n/4 · 회복 n/3) 판정."""
    vix = macro_charts["vix"]
    dxy = macro_charts["dxy"]
    us10y = macro_charts["us10y"]
    btc = macro_charts["btc"]
    fx = macro_charts["fx"]

    vix_val = vix["price"] or 0.0
    dxy_val = dxy["price"] or 0.0
    tnx_val = us10y["price"] or 0.0
    btc_usd = btc["price"] or 0.0
    fx_val = fx["price"] or 1330.0
    btc_krw = btc_usd * fx_val

    # BTC 200주선 근사 (일봉 2y -> 500봉 미만이면 전체 평균, 주봉 있으면 200주 사용)
    btc_bars = btc.get("bars") or []
    btc_closes = [b["close"] for b in btc_bars]
    btc_ma200 = sum(btc_closes[-200:]) / min(len(btc_closes), 200) if btc_closes else btc_usd

    # 나스닥 주봉 20주선 & 일봉 20일선
    ndx_w_closes = [b["close"] for b in nasdaq_weekly_bars]
    ndx_w_ma20 = sum(ndx_w_closes[-20:]) / 20.0 if len(ndx_w_closes) >= 20 else None
    ndx_w_last = ndx_w_closes[-1] if ndx_w_closes else None
    ndx_below_w20 = (ndx_w_last is not None and ndx_w_ma20 is not None and ndx_w_last < ndx_w_ma20)

    ndx_d_bars = macro_charts.get("nasdaq_daily", {}).get("bars") or []
    ndx_d_closes = [b["close"] for b in ndx_d_bars]
    ndx_d_ma20 = sum(ndx_d_closes[-20:]) / 20.0 if len(ndx_d_closes) >= 20 else None
    ndx_d_last = ndx_d_closes[-1] if ndx_d_closes else None
    ndx_above_d20 = (ndx_d_last is not None and ndx_d_ma20 is not None and ndx_d_last >= ndx_d_ma20)

    # 개별 상태 판정
    if vix_val < 18:
        vix_badge, vix_tone, vix_desc = "안정", "ok", "18 미만 — 공포가 낮은 편, 차분한 시장 여건"
    elif vix_val < 22:
        vix_badge, vix_tone, vix_desc = "보통", "warn", "18~22 — 평소보다 약간 출렁임, 무리한 추격 주의"
    elif vix_val < 28:
        vix_badge, vix_tone, vix_desc = "경계", "warn", "22~28 — 경계 구간, 현금 비중 확보 권장"
    elif vix_val < 40:
        vix_badge, vix_tone, vix_desc = "공포", "danger", "28~40 — 공포 확대, 분할 접근 외 대기"
    else:
        vix_badge, vix_tone, vix_desc = "패닉", "danger", "40 이상 — 극단적 폭락 변동성"

    if dxy_val < 103:
        dxy_badge, dxy_tone, dxy_desc = "달러 완화", "ok", "103 미만 — 주식·코인에 우호적인 달러 약세"
    elif dxy_val < 106:
        dxy_badge, dxy_tone, dxy_desc = "주의 구간", "warn", "103~106 — 달러가 서서히 강해지는 구간"
    else:
        dxy_badge, dxy_tone, dxy_desc = "106 저항 돌파", "danger", "106 이상 — 강달러로 위험자산 압박 · 현금 사수"

    if tnx_val < 4.0:
        tnx_badge, tnx_tone, tnx_desc = "금리 우호", "ok", "4.0% 미만 — 성장주·기술주에 편안한 금리"
    elif tnx_val < 4.5:
        tnx_badge, tnx_tone, tnx_desc = "보통", "warn", "4.0~4.5% — 무난하지만 금리 재상승 주시"
    elif tnx_val < 5.0:
        tnx_badge, tnx_tone, tnx_desc = "금리 부담", "warn", "4.5~5.0% — 고평가 주식 밸류에이션 부담"
    else:
        tnx_badge, tnx_tone, tnx_desc = "5%대 · 긴축 압박", "danger", "5% 이상 — 이자 부담 상승, 성장주 보수 접근"

    btc_above_ma = btc_usd >= btc_ma200
    btc_badge = "200일선 위" if btc_above_ma else "평균단가 아래"
    btc_tone = "ok" if btc_above_ma else "warn"

    # 탈출 단계 (0~4) / 회복 단계 (0~3)
    escape_checks = [
        {"label": "VIX 22 이상", "hit": vix_val >= 22.0, "val": f"{vix_val:.2f}"},
        {"label": "달러인덱스 106 이상", "hit": dxy_val >= 106.0, "val": f"{dxy_val:.2f}"},
        {"label": "미 10년물 5.0% 이상", "hit": tnx_val >= 5.0, "val": f"{tnx_val:.3f}%"},
        {"label": "나스닥 주봉 20주선 이탈", "hit": ndx_below_w20, "val": "이탈" if ndx_below_w20 else "유지"},
    ]
    escape_stage = sum(1 for c in escape_checks if c["hit"])

    recovery_checks = [
        {"label": "나스닥 20일선 회복", "hit": ndx_above_d20, "val": "회복" if ndx_above_d20 else "하회"},
        {"label": "VIX 20 하회", "hit": vix_val < 20.0, "val": f"{vix_val:.2f}"},
        {"label": "달러인덱스 105 하회", "hit": dxy_val < 105.0, "val": f"{dxy_val:.2f}"},
    ]
    recovery_stage = sum(1 for c in recovery_checks if c["hit"])

    # 거시 환경 점수 (높을수록 안전/우호적)
    macro_score = int(clamp(100 - escape_stage * 22 + recovery_stage * 6 - (8 if vix_val >= 18 else 0)))

    if escape_stage >= 3:
        headline = "강력 방어 · 현금 최우선"
        summary_tag = f"위험 방어 · 환경 {macro_score}"
        escape_guide = "현금 60~70% 이상 확보 · 신규 진입 보류"
        tone = "danger"
    elif escape_stage == 2:
        headline = "현금 사수 대기 (FOMO 금지)"
        summary_tag = f"현금 방어 · 관망 · 환경 {macro_score}"
        escape_guide = "현금 50% 이상 유지 · 신규 비중 30% 이하 제한"
        tone = "warn"
    elif escape_stage == 1:
        headline = "경계 · 천천히 분할 접근"
        summary_tag = f"주의 · 선별 대응 · 환경 {macro_score}"
        escape_guide = "현금 30~40% 확보 · 급등 추격 금지"
        tone = "warn"
    else:
        headline = "우호적 · 추세 따라 차분히"
        summary_tag = f"안정 · 추세 우호 · 환경 {macro_score}"
        escape_guide = "정상 분할 매수 가능 · 손절선만 지키기"
        tone = "ok"

    rec_guide = (
        "반등 신호가 3/3 모두 켜졌습니다 — 단계적 비중 확대 가능"
        if recovery_stage == 3
        else ("일부 회복 중 — 확인될 때까지 성급한 물타기 금지" if recovery_stage >= 1 else "반등 확인 전까지 대기")
    )

    return {
        "headline": headline,
        "summary_tag": summary_tag,
        "tone": tone,
        "env_score": macro_score,
        "escape_stage": escape_stage,
        "escape_max": 4,
        "escape_guide": escape_guide,
        "escape_checks": escape_checks,
        "recovery_stage": recovery_stage,
        "recovery_max": 3,
        "recovery_guide": rec_guide,
        "recovery_checks": recovery_checks,
        "fx_krw": _r(fx_val, 2),
        "vix": {
            "val": _r(vix_val, 2),
            "change_pct": _r(vix["change_pct"], 2),
            "badge": vix_badge,
            "tone": vix_tone,
            "desc": vix_desc,
            "pct_pos": round(clamp(vix_val / 45.0 * 100.0), 1),
            "simple_tip": "시장의 공포 온도계입니다. 22를 넘으면 투자자들이 겁을 먹고 있다는 신호예요.",
        },
        "dxy": {
            "val": _r(dxy_val, 2),
            "change_pct": _r(dxy["change_pct"], 2),
            "badge": dxy_badge,
            "tone": dxy_tone,
            "desc": dxy_desc,
            "pct_pos": round(clamp((dxy_val - 100.0) / 10.0 * 100.0), 1),
            "simple_tip": "달러의 힘입니다. 106 이상이면 주식·코인으로 가던 돈이 달러로 숨기 쉽습니다.",
        },
        "us10y": {
            "val": _r(tnx_val, 3),
            "change_pct": _r(us10y["change_pct"], 2),
            "badge": tnx_badge,
            "tone": tnx_tone,
            "desc": tnx_desc,
            "pct_pos": round(clamp((tnx_val - 3.0) / 3.0 * 100.0), 1),
            "simple_tip": "미국 10년 국채 금리(기준금리 역할). 5% 근처면 대출·할인 부담으로 기술주가 힘듭니다.",
        },
        "btc": {
            "val": _r(btc_usd, 0),
            "val_krw": int(round(btc_krw)),
            "change_pct": _r(btc["change_pct"], 2),
            "badge": btc_badge,
            "tone": btc_tone,
            "ma200": _r(btc_ma200, 0),
            "desc": f"원화 약 {int(round(btc_krw / 10000)):,}만원 · 환율 {fx_val:,.0f}원 · 200일선 ${btc_ma200:,.0f}",
            "pct_pos": round(clamp((btc_usd / max(btc_ma200 * 1.4, 1.0)) * 100.0), 1),
            "simple_tip": "위험 선호 심리를 가장 먼저 보여주는 지표로 참고합니다.",
        },
    }


def _pack_bars(
    bars: List[Dict],
    ma5: List[Optional[float]],
    ma20: List[Optional[float]],
    ma60: List[Optional[float]],
    ma100: List[Optional[float]],
    bb_u: List[Optional[float]],
    bb_m: List[Optional[float]],
    bb_l: List[Optional[float]],
    rsi_s: List[Optional[float]],
    pct_b_s: List[Optional[float]],
    stoch_s: List[Optional[float]],
    cci_s: List[Optional[float]],
    max_bars: int = 260,
    is_panic_mode: bool = True,
) -> Tuple[List[Dict], List[Dict]]:
    """최근 max_bars개 봉 + 찐공포 매수/과열 매도 마커 반환."""
    n = len(bars)
    start = max(0, n - max_bars)
    out = []
    signals = []
    last_buy_i = -999
    last_sell_i = -999

    for i in range(start, n):
        b = bars[i]
        pb = pct_b_s[i]
        sk = stoch_s[i]
        cc = cci_s[i]
        rs = rsi_s[i]
        m100 = ma100[i]

        buy_sig = False
        sell_sig = False
        if pb is not None and sk is not None and cc is not None and rs is not None:
            below100 = (m100 is not None and b["close"] < m100)
            if below100 or is_panic_mode:
                hits = (pb <= 2) + (sk <= 15) + (cc <= -130) + (rs <= 28)
                buy_sig = hits == 4 and (i - last_buy_i) >= 10
            else:
                hits = (pb <= 12) + (sk <= 22) + (cc <= -100) + (rs <= 36)
                buy_sig = hits == 4 and (i - last_buy_i) >= 10

            sell_hits = (pb >= 96) + (sk >= 88) + (cc >= 140) + (rs >= 75)
            sell_sig = sell_hits >= 3 and (i - last_sell_i) >= 10

        sig_type = None
        if buy_sig:
            sig_type = "buy"
            last_buy_i = i
            signals.append({"date": b["date"], "type": "buy", "label": "매수(패닉)", "price": b["close"]})
        elif sell_sig:
            sig_type = "sell"
            last_sell_i = i
            signals.append({"date": b["date"], "type": "sell", "label": "과열(매도)", "price": b["close"]})

        out.append({
            "d": b["date"],
            "o": _r(b["open"], 2),
            "h": _r(b["high"], 2),
            "l": _r(b["low"], 2),
            "c": _r(b["close"], 2),
            "v": b["volume"],
            "m5": _r(ma5[i], 2),
            "m20": _r(ma20[i], 2),
            "m60": _r(ma60[i], 2),
            "m100": _r(ma100[i], 2),
            "bu": _r(bb_u[i], 2),
            "bm": _r(bb_m[i], 2),
            "bl": _r(bb_l[i], 2),
            "rsi": _r(rs, 1),
            "pb": _r(pb, 1),
            "sig": sig_type,
        })
    return out, signals[-12:]


def analyze_symbol(
    meta: Dict,
    daily_chart: Dict,
    weekly_chart: Dict,
    macro_guard: Dict,
) -> Dict:
    """개별 종목의 차트 시리즈, 가격 안전장치 4, 찐공포 4중, 스코어카드, 3초 판단 생성."""
    bars = daily_chart.get("bars") or []
    w_bars = weekly_chart.get("bars") or []
    if len(bars) < 30:
        raise ValueError(f"{meta['symbol']} 데이터가 부족합니다 ({len(bars)}봉)")

    closes = [b["close"] for b in bars]
    highs = [b["high"] for b in bars]
    lows = [b["low"] for b in bars]
    vols = [b["volume"] for b in bars]
    n = len(bars)
    last_bar = bars[-1]
    price = daily_chart["price"] if daily_chart["price"] is not None else last_bar["close"]
    prev_close = daily_chart["prev_close"] if daily_chart["prev_close"] is not None else bars[-2]["close"]
    change = daily_chart["change"]
    change_pct = daily_chart["change_pct"]

    ma5 = sma(closes, 5)
    ma20 = sma(closes, 20)
    ma60 = sma(closes, 60)
    ma100 = sma(closes, 100)
    bb_m, bb_u, bb_l, pct_b = bollinger(closes, 20, 2.0)
    rsi14 = rsi(closes, 14)
    stoch14 = stochastic_k(highs, lows, closes, 14, 3)
    cci20 = cci(highs, lows, closes, 20)
    atr14 = atr(highs, lows, closes, 14)

    # 주봉 20주선 & 기울기
    w_closes = [b["close"] for b in w_bars]
    w_highs = [b["high"] for b in w_bars]
    w_lows = [b["low"] for b in w_bars]
    w_ma5 = sma(w_closes, 5)
    w_ma20 = sma(w_closes, 20)
    w_ma60 = sma(w_closes, 60)
    w_ma100 = sma(w_closes, 100)
    w_bb_m, w_bb_u, w_bb_l, w_pct_b = bollinger(w_closes, 20, 2.0)
    w_rsi = rsi(w_closes, 14)
    w_stoch = stochastic_k(w_highs, w_lows, w_closes, 14, 3)
    w_cci = cci(w_highs, w_lows, w_closes, 20)

    weekly_ma20_val = w_ma20[-1] if w_ma20 and w_ma20[-1] is not None else None
    weekly_ma20_prev4 = w_ma20[-5] if len(w_ma20) >= 5 and w_ma20[-5] is not None else weekly_ma20_val
    weekly_slope = _pct_diff(weekly_ma20_val, weekly_ma20_prev4) or 0.0
    below_w20 = (weekly_ma20_val is not None and price < weekly_ma20_val)

    cur_m20 = ma20[-1]
    cur_m60 = ma60[-1]
    cur_m100 = ma100[-1]
    cur_bb_l = bb_l[-1] if bb_l[-1] is not None else price * 0.92
    cur_bb_u = bb_u[-1] if bb_u[-1] is not None else price * 1.08
    cur_pb = pct_b[-1] if pct_b[-1] is not None else 50.0
    cur_rsi = rsi14[-1] if rsi14[-1] is not None else 50.0
    cur_stoch = stoch14[-1] if stoch14[-1] is not None else 50.0
    cur_cci = cci20[-1] if cci20[-1] is not None else 0.0
    cur_atr = atr14[-1] if atr14[-1] is not None else price * 0.025
    atr_pct = (cur_atr / price * 100.0) if price > 0 else 2.5

    below_m100 = (cur_m100 is not None and price < cur_m100)

    # 가격 안전장치 4
    breakout = max(highs[-20:])
    swing_15 = max(highs[-15:])
    target1 = swing_15 if swing_15 >= price * 1.015 else max(breakout, cur_bb_u)
    if target1 <= price:
        target1 = price * 1.05
    target2 = max(breakout, target1 * 1.02)

    support1 = min(cur_bb_l, price * 0.985)
    low_60 = min(lows[-min(60, n):])
    buy2 = min(support1 * 0.90, low_60) if low_60 < support1 * 0.97 else support1 * 0.90
    stop_loss = max(0.01, buy2 - 0.5 * cur_atr)

    avg_entry = (support1 + buy2) / 2.0
    rr_plan = (target1 - avg_entry) / max(avg_entry - stop_loss, 0.01)
    rr_now = max(0.0, (target1 - price) / max(price - stop_loss, 0.01))

    # 찐공포 4중 진입 조건
    if below_m100:
        regime_label = "하락 추세 구간 — 패닉 매수만"
        buy_thresholds = {"pb": 2.0, "stoch": 15.0, "cci": -130.0, "rsi": 28.0}
        regime_note = f"100일선({_r(cur_m100, 2)}) 아래라 하락 추세 구간입니다. 눌림 매수는 쓰지 않고 극단 패닉 4/4만 봅니다."
    else:
        regime_label = "우상향 추세 — 눌림 분할 가능"
        buy_thresholds = {"pb": 12.0, "stoch": 22.0, "cci": -100.0, "rsi": 36.0}
        regime_note = f"100일선({_r(cur_m100, 2)}) 위라 비교적 건강한 추세입니다. 눌림 4/4 충족 시 분할 매수를 검토합니다."

    buy_checks = [
        {"name": "볼린저 %B", "val": _r(cur_pb, 1), "rule": f"≤ {buy_thresholds['pb']:g}", "hit": cur_pb <= buy_thresholds["pb"], "tip": "가격이 밴드 바닥(0) 근처인지 확인"},
        {"name": "스토캐스틱 %K", "val": _r(cur_stoch, 1), "rule": f"≤ {buy_thresholds['stoch']:g}", "hit": cur_stoch <= buy_thresholds["stoch"], "tip": "최근 변동폭 중 얼마나 바닥인지 표시"},
        {"name": "CCI(20)", "val": _r(cur_cci, 0), "rule": f"≤ {buy_thresholds['cci']:g}", "hit": cur_cci <= buy_thresholds["cci"], "tip": "-100 아래면 평균 대비 과하게 빠진 상태"},
        {"name": "RSI(14)", "val": _r(cur_rsi, 1), "rule": f"≤ {buy_thresholds['rsi']:g}", "hit": cur_rsi <= buy_thresholds["rsi"], "tip": "30 이하면 매도가 과한 공포 구간"},
    ]
    buy_hits = sum(1 for c in buy_checks if c["hit"])

    sell_checks = [
        {"name": "볼린저 %B", "val": _r(cur_pb, 1), "rule": "≥ 96", "hit": cur_pb >= 96},
        {"name": "스토캐스틱 %K", "val": _r(cur_stoch, 1), "rule": "≥ 88", "hit": cur_stoch >= 88},
        {"name": "CCI(20)", "val": _r(cur_cci, 0), "rule": "≥ +140", "hit": cur_cci >= 140},
        {"name": "RSI(14)", "val": _r(cur_rsi, 1), "rule": "≥ 75", "hit": cur_rsi >= 75},
    ]
    sell_hits = sum(1 for c in sell_checks if c["hit"])

    # 수급 & 트랩 점검
    vol_avg20 = sum(vols[-20:]) / 20.0 if len(vols) >= 20 else (sum(vols) / max(len(vols), 1))
    vol_ratio = (last_bar["volume"] / vol_avg20) if vol_avg20 > 0 else 1.0
    candle_rng = max(last_bar["high"] - last_bar["low"], 1e-6)
    upper_wick = (last_bar["high"] - max(last_bar["open"], last_bar["close"])) / candle_rng
    fake_breakout = upper_wick >= 0.55 and last_bar["high"] >= breakout * 0.99

    low20 = min(lows[-20:])
    bounce_from_low = _pct_diff(price, low20) or 0.0
    second_drop_risk = (cur_m20 is not None and price < cur_m20 and bounce_from_low < 2.0)

    avg60_price = sum(closes[-min(60, n):]) / min(60, n)
    above_avg60 = price >= avg60_price

    # 다중 관점 스코어카드 (4개 매매법 합의)
    trend_score = 50
    if cur_m20 and price >= cur_m20:
        trend_score += 18
    else:
        trend_score -= 14
    if cur_m60 and cur_m20 and cur_m20 >= cur_m60:
        trend_score += 15
    else:
        trend_score -= 10
    if cur_m100 and price >= cur_m100:
        trend_score += 15
    else:
        trend_score -= 12
    trend_score = int(clamp(trend_score))

    reversion_score = int(clamp(50 + (50 - cur_rsi) * 1.1 + (buy_hits * 8) - (sell_hits * 8)))

    flow_score = 50
    flow_score += 12 if vol_ratio >= 1.2 else (-6 if vol_ratio < 0.7 else 0)
    flow_score += -18 if fake_breakout else 8
    flow_score += 10 if above_avg60 else -10
    flow_score += -10 if second_drop_risk else 6
    flow_score = int(clamp(flow_score))

    macro_score = macro_guard["env_score"]

    def _stance(sc: int) -> str:
        if sc >= 68:
            return "매수"
        if sc <= 36:
            return "회피"
        return "대기"

    perspectives = [
        {"key": "trend", "label": "추세 추종", "score": trend_score, "stance": _stance(trend_score), "tip": "올라가는 흐름(이평선)을 타고 있는지 확인"},
        {"key": "reversion", "label": "평균 회귀·역발상", "score": reversion_score, "stance": _stance(reversion_score), "tip": "싸게 과매도돼서 반등할 자리인지 확인"},
        {"key": "flow", "label": "수급·가격행동", "score": flow_score, "stance": _stance(flow_score), "tip": "거래량과 윗꼬리 속임수 여부 확인"},
        {"key": "macro", "label": "매크로·리스크", "score": macro_score, "stance": _stance(macro_score), "tip": "금리·달러·공포지수 등 큰 시장 분위기"},
    ]
    stance_counts = {"매수": 0, "대기": 0, "회피": 0}
    for p in perspectives:
        stance_counts[p["stance"]] += 1
    dominant = max(stance_counts.items(), key=lambda x: (x[1], x[0] == "대기"))[0]
    agreement_pct = int(round(stance_counts[dominant] / len(perspectives) * 100))
    if stance_counts[dominant] == 3:
        agreement_pct = 71
    elif stance_counts[dominant] == 4:
        agreement_pct = 92
    elif stance_counts[dominant] == 2:
        agreement_pct = 54

    overall_score = int(round(trend_score * 0.25 + reversion_score * 0.25 + flow_score * 0.20 + macro_score * 0.30))

    if buy_hits == 4 and macro_guard["escape_stage"] <= 2:
        verdict_title = "분할 매수 검토 (패닉)"
        verdict_tone = "ok"
        consensus_label = "분할 매수"
    elif macro_guard["escape_stage"] >= 2:
        verdict_title = "관망 · 현금 사수"
        verdict_tone = "warn"
        consensus_label = "대기 (관망)"
    elif overall_score >= 68 and not below_w20:
        verdict_title = "추세 보유 · 분할 접근"
        verdict_tone = "ok"
        consensus_label = "추세 우호"
    elif overall_score <= 35:
        verdict_title = "위험 회피 · 대기"
        verdict_tone = "danger"
        consensus_label = "회피"
    else:
        verdict_title = "관망 · 타점 대기"
        verdict_tone = "warn"
        consensus_label = "대기 (관망)"

    # 권장 비중 (탈출 단계 & 변동성 기반)
    if macro_guard["escape_stage"] >= 3:
        pos_cap = "≤10%"
    elif macro_guard["escape_stage"] == 2 or below_w20:
        pos_cap = "≤15%"
    elif macro_guard["escape_stage"] == 1:
        pos_cap = "≤30%"
    else:
        pos_cap = "≤50%"

    currency = meta["currency"]
    def _fmt(v: float) -> str:
        if currency == "KRW":
            return f"₩{int(round(v)):,}"
        return f"${v:,.2f}"

    if macro_guard["escape_stage"] >= 2:
        verdict_sub = f"탈출 {macro_guard['escape_stage']}단계 — 물타기 금지"
        easy_note = (
            f"지금은 사지 말고 기다리는 구간입니다. "
            f"1차 매수 후보 {_fmt(support1)}까지 내려오고 4개 신호가 모두 켜질 때만 소액 분할을 생각하세요."
        )
    elif buy_hits == 4:
        verdict_sub = "4중 과매도 신호 충족 — 소액 분할 검토"
        easy_note = (
            f"단기간에 많이 빠져서 반등 후보 자리입니다. 한 번에 다 사지 말고 {pos_cap} 이내로 나누어 접근하고 "
            f"손절 기준 {_fmt(stop_loss)}을 꼭 지켜주세요."
        )
    else:
        verdict_sub = f"신호 {buy_hits}/4개 충족 — 아직 서두를 때가 아님"
        easy_note = (
            f"현재가({_fmt(price)})는 중간 자리입니다. "
            f"안전하게 접근하려면 {_fmt(support1)} 부근 지지를 확인한 뒤 진입하는 것이 유리합니다."
        )

    profiles = {
        "trend": {
            "name": "추세추종형",
            "fit": trend_score,
            "situation": "주봉 20주선 위에서 이동평균선이 정배열로 뻗을 때",
            "entry": f"돌파가 {_fmt(breakout)} 안착 후 분할 매수" if not below_w20 else "주봉 20주선 회복 전까지 신규 매수 금지",
            "stop": _fmt(cur_m20 if cur_m20 else stop_loss),
            "target": f"{_fmt(target2)} 돌파 시 추세 보유",
            "rule": "떨어지는 칼날은 잡지 않고 확실히 올라탈 때만 탑승",
        },
        "reversion": {
            "name": "역발상 분할형",
            "fit": reversion_score,
            "situation": "볼린저·스토캐스틱·CCI·RSI 4개가 동시에 바닥을 가리킬 때",
            "entry": f"1차 {_fmt(support1)} / 2차 {_fmt(buy2)} 분할 (현재 {buy_hits}/4)",
            "stop": f"종가 기준 {_fmt(stop_loss)} 이탈 시 무효",
            "target": f"{_fmt(target1)} 부근 분할 익절",
            "rule": "남들이 무서워할 때만 정해진 가격에 기계적으로 분할",
        },
        "defensive": {
            "name": "보수적 방어형",
            "fit": int(clamp(100 - macro_score + 20 if macro_guard["escape_stage"] >= 2 else 60)),
            "situation": "VIX 22 이상 · DXY 106 이상 · 주봉 20주선 이탈 중 하나라도 걸릴 때",
            "entry": f"현금 50~60% 유지, {_fmt(support1)} 이하에서만 소액({pos_cap})",
            "stop": f"진입 시 {_fmt(stop_loss)}",
            "target": f"{_fmt(target1)} 부근 분할 청산",
            "rule": "물타기·추격 금지. 지킬 때 지켜야 다음 기회를 잡습니다",
        },
    }

    daily_packed, daily_signals = _pack_bars(
        bars, ma5, ma20, ma60, ma100, bb_u, bb_m, bb_l, rsi14, pct_b, stoch14, cci20, max_bars=250, is_panic_mode=below_m100
    )
    weekly_packed, weekly_signals = _pack_bars(
        w_bars, w_ma5, w_ma20, w_ma60, w_ma100, w_bb_u, w_bb_m, w_bb_l, w_rsi, w_pct_b, w_stoch, w_cci, max_bars=120, is_panic_mode=below_w20
    )

    return {
        "symbol": meta["symbol"],
        "display": meta["display"],
        "short": meta["short"],
        "exchange": meta["exchange"],
        "currency": currency,
        "market": meta["market"],
        "as_of": last_bar["date"],
        "price": _r(price, 2),
        "prev_close": _r(prev_close, 2),
        "change": _r(change, 2),
        "change_pct": _r(change_pct, 2),
        "open": _r(last_bar["open"], 2),
        "high": _r(last_bar["high"], 2),
        "low": _r(last_bar["low"], 2),
        "volume": last_bar["volume"],
        "vol_ratio": _r(vol_ratio, 2),
        "ma100": _r(cur_m100, 2),
        "ma100_diff_pct": _pct_diff(price, cur_m100),
        "weekly_ma20": _r(weekly_ma20_val, 2),
        "weekly_ma20_diff_pct": _pct_diff(price, weekly_ma20_val),
        "weekly_ma20_slope": _r(weekly_slope, 1),
        "below_m100": below_m100,
        "below_w20": below_w20,
        "regime_label": regime_label,
        "regime_note": regime_note,
        "atr": _r(cur_atr, 2),
        "atr_pct": _r(atr_pct, 1),
        "safety": {
            "breakout": {"price": _r(breakout, 2), "diff_pct": _pct_diff(breakout, price), "desc": "최근 20봉 최고가 · 돌파 시 추세 확인"},
            "target1": {"price": _r(target1, 2), "diff_pct": _pct_diff(target1, price), "avg_diff_pct": _pct_diff(target1, avg_entry), "desc": "직전 고점 · 먼저 일부 수익 챙길 자리"},
            "support1": {"price": _r(support1, 2), "diff_pct": _pct_diff(support1, price), "desc": "볼린저 밴드 하단 · 깨지면 안 되는 지지선"},
            "buy2": {"price": _r(buy2, 2), "diff_pct": _pct_diff(buy2, price), "desc": "1차 -10% 또는 저점 · 깊은 패닉 바닥 후보"},
            "target2": {"price": _r(target2, 2), "diff_pct": _pct_diff(target2, price), "avg_diff_pct": _pct_diff(target2, avg_entry), "desc": "직전 박스 상단 · 2차 목표가"},
            "stop_loss": {"price": _r(stop_loss, 2), "diff_pct": _pct_diff(stop_loss, price), "desc": "2차 매수 -0.5 ATR · 종가 이탈 시 계획 무효"},
            "rr_plan": _r(rr_plan, 1),
            "rr_now": _r(rr_now, 1),
        },
        "panic_rules": {
            "buy_hits": buy_hits,
            "buy_checks": buy_checks,
            "sell_hits": sell_hits,
            "sell_checks": sell_checks,
            "is_panic_mode": below_m100,
        },
        "verdict": {
            "title": verdict_title,
            "sub": verdict_sub,
            "score": overall_score,
            "tone": verdict_tone,
            "pos_cap": pos_cap,
            "easy_note": easy_note,
            "tension": "매수·매도 팽팽" if 40 <= overall_score <= 60 else ("매도 우세" if overall_score < 40 else "매수 우세"),
        },
        "scorecard": {
            "agreement_pct": agreement_pct,
            "dominant_label": consensus_label,
            "dominant_count": stance_counts[dominant],
            "dominant_stance": dominant,
            "perspectives": perspectives,
            "checks": [
                {
                    "ok": not fake_breakout,
                    "title": "Fake 돌파 없음" if not fake_breakout else "Fake 돌파 주의",
                    "desc": "최근 윗꼬리로 저항을 찍고 밀린 자리가 없습니다." if not fake_breakout else "윗꼬리가 길어 돌파 실패 가능성이 있습니다.",
                },
                {
                    "ok": not second_drop_risk,
                    "title": "2차 하락 신호 없음" if not second_drop_risk else "2차 하락 경계",
                    "desc": f"저점 대비 {bounce_from_low:+.1f}% 반등 — 재이탈 신호 아님" if not second_drop_risk else "20일선 아래에서 저점 부근에 머무르고 있습니다.",
                },
                {
                    "ok": above_avg60,
                    "title": "평균 단가 위" if above_avg60 else "평균 단가 아래",
                    "desc": f"60봉 평균({_fmt(avg60_price)}) 위 — 본전 매물 압력 낮음" if above_avg60 else f"60봉 평균({_fmt(avg60_price)}) 아래 — 반등 시 본전 매도 주의",
                },
            ],
            "profiles": profiles,
        },
        "trendline_d": linear_trendline([b["h"] for b in daily_packed], lookback=60),
        "trendline_w": linear_trendline([b["h"] for b in weekly_packed], lookback=30),
        "total_daily_bars": len(bars),
        "daily": daily_packed,
        "weekly": weekly_packed,
        "signals_d": daily_signals,
        "signals_w": weekly_signals,
    }
