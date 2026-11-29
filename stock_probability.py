"""Moteur d'analyse temps réel, signaux d'entrée/sortie et probabilités de hausse pour actions."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf

from portfolio_engine import get_logo_url

TRADING_DAYS = 252

STOCK_PACKS: dict[str, list[str]] = {
    "Tech US": ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META"],
    "Géants France (PEA)": ["MC.PA", "AIR.PA", "AI.PA", "TTE.PA", "OR.PA", "SU.PA"],
    "IA & Semi-conducteurs": ["NVDA", "AMD", "ASML.AS", "TSM", "AVGO", "MSFT"],
    "Dividendes solides": ["TTE.PA", "AI.PA", "SAN.PA", "KO", "JNJ", "PG"],
}

DEFAULT_WATCHLIST = STOCK_PACKS["Tech US"]

# Suffixes boursiers européens généralement éligibles au PEA pour les actions d'entreprises
PEA_STOCK_SUFFIXES = (".PA", ".AS", ".DE", ".BR", ".MI", ".MC", ".HE", ".VI")

_POS_WORDS = (
    "beat", "beats", "surge", "surges", "rally", "rallies", "jump", "jumps", "soar", "soars",
    "record", "upgrade", "upgraded", "buy", "outperform", "growth", "profit", "strong", "gain",
    "gains", "boom", "bullish", "raise", "raises", "raised", "dividend", "breakthrough", "deal",
    "hausse", "record", "positif", "croissance", "bénéfice", "solide",
)
_NEG_WORDS = (
    "miss", "misses", "drop", "drops", "fall", "falls", "plunge", "plunges", "slump", "crash",
    "downgrade", "downgraded", "sell", "underperform", "loss", "weak", "cut", "cuts", "warning",
    "warn", "lawsuit", "probe", "investigation", "fine", "recall", "layoff", "layoffs", "bearish",
    "baisse", "chute", "perte", "alerte", "procès", "amende", "risque", "déçoit",
)


def _score_headline(title: str) -> str:
    """Retourne 'Positif', 'Négatif' ou 'Neutre' selon les mots-clés du titre."""
    low = title.lower()
    pos = sum(1 for w in _POS_WORDS if w in low)
    neg = sum(1 for w in _NEG_WORDS if w in low)
    if pos > neg:
        return "Positif"
    if neg > pos:
        return "Négatif"
    return "Neutre"


def fetch_stock_news(ticker: str, limit: int = 5) -> tuple[list[dict[str, str]], str]:
    """
    Récupère les dernières actualités Yahoo Finance d'une entreprise + une tonalité globale.
    Compatible avec yfinance 0.2.x et 1.x.
    """
    symbol = ticker.strip().upper()
    if not symbol:
        return [], "Neutre"

    items: list[dict[str, str]] = []
    try:
        raw_news = yf.Ticker(symbol).news or []
    except Exception:
        return [], "Neutre"

    for entry in raw_news[:limit]:
        if not isinstance(entry, dict):
            continue
        content = entry.get("content") if isinstance(entry.get("content"), dict) else entry
        title = str(content.get("title") or "").strip()
        if not title:
            continue

        # Source / éditeur
        provider = content.get("provider")
        if isinstance(provider, dict):
            source = str(provider.get("displayName") or "Yahoo Finance")
        else:
            source = str(content.get("publisher") or "Yahoo Finance")

        # Lien cliquable
        url = ""
        for url_key in ("canonicalUrl", "clickThroughUrl"):
            u_obj = content.get(url_key)
            if isinstance(u_obj, dict) and u_obj.get("url"):
                url = str(u_obj["url"])
                break
        if not url:
            url = str(content.get("link") or "")

        # Date lisible
        pub_raw = content.get("pubDate") or content.get("displayTime") or ""
        pub_str = str(pub_raw)[:10] if pub_raw else ""

        tone = _score_headline(title)
        items.append(
            {
                "title": title,
                "source": source,
                "date": pub_str,
                "url": url,
                "tone": tone,
            }
        )

    pos_n = sum(1 for i in items if i["tone"] == "Positif")
    neg_n = sum(1 for i in items if i["tone"] == "Négatif")
    if pos_n > neg_n:
        overall = "Plutôt positif"
    elif neg_n > pos_n:
        overall = "Plutôt négatif"
    else:
        overall = "Neutre / Mixte"

    return items, overall


def is_stock_pea_eligible(ticker: str) -> bool:
    """Heuristique simple : actions cotées en zone euro (.PA, .AS, .DE, etc.) éligibles au PEA."""
    t = ticker.strip().upper()
    return any(t.endswith(sfx) for sfx in PEA_STOCK_SUFFIXES)


def compute_rsi(prices: pd.Series, window: int = 14) -> float:
    """Calcule le RSI (Relative Strength Index) sur la fenêtre donnée."""
    if len(prices) < window + 2:
        return 50.0
    delta = prices.diff()
    gain = delta.clip(lower=0.0).rolling(window=window).mean()
    loss = (-delta.clip(upper=0.0)).rolling(window=window).mean()
    last_gain = float(gain.iloc[-1])
    last_loss = float(loss.iloc[-1])
    if last_loss <= 1e-12:
        return 100.0 if last_gain > 0 else 50.0
    rs = last_gain / last_loss
    return float(100.0 - (100.0 / (1.0 + rs)))


def analyze_stock(
    ticker: str,
    horizon_days: int = 63,
    n_sims: int = 4000,
    history_period: str = "3y",
) -> dict[str, Any] | None:
    """
    Analyse une action en quasi temps réel :
    - Probabilité de hausse (Monte Carlo + historique + technique)
    - Niveaux clés pour graphique : zone d'achat, objectif prise de profits, stop-loss (ATR)
    - Verdict clair : ACHETER / RENFORCER, CONSERVER / DCA, ou PRUDENCE / PRENDRE PROFITS
    """
    symbol = ticker.strip().upper()
    if not symbol:
        return None

    tk = yf.Ticker(symbol)
    hist = tk.history(period=history_period, auto_adjust=True)
    if hist.empty or "Close" not in hist.columns or len(hist) < 30:
        return None

    close = hist["Close"].dropna()
    high = hist["High"].dropna() if "High" in hist.columns else close
    low = hist["Low"].dropna() if "Low" in hist.columns else close
    if len(close) < 30:
        return None

    current_price = float(close.iloc[-1])
    prev_close = float(close.iloc[-2]) if len(close) >= 2 else current_price
    day_change_pct = float((current_price / prev_close - 1.0) * 100.0) if prev_close > 0 else 0.0

    log_returns = np.log(close / close.shift(1)).dropna()
    if len(log_returns) < 20:
        return None

    # 1. Simulation Monte Carlo (GBM)
    mu_daily = float(log_returns.mean())
    sigma_daily = float(log_returns.std())
    drift = mu_daily - 0.5 * (sigma_daily ** 2)

    rng = np.random.default_rng(42)
    z = rng.standard_normal((horizon_days, n_sims))
    daily_steps = np.exp(drift + sigma_daily * z)
    price_paths = np.vstack([np.full((1, n_sims), current_price), current_price * np.cumprod(daily_steps, axis=0)])
    final_prices = price_paths[-1]

    prob_up_mc = float(np.mean(final_prices > current_price) * 100.0)
    prob_up_10 = float(np.mean(final_prices > current_price * 1.10) * 100.0)
    prob_down_10 = float(np.mean(final_prices < current_price * 0.90) * 100.0)
    p10, p25, p50, p75, p90 = np.percentile(final_prices, [10, 25, 50, 75, 90])

    fan_df = pd.DataFrame(
        {
            "Jour": np.arange(horizon_days + 1),
            "P10 (Pessimiste)": np.percentile(price_paths, 10, axis=1),
            "P25": np.percentile(price_paths, 25, axis=1),
            "P50 (Médian)": np.percentile(price_paths, 50, axis=1),
            "P75": np.percentile(price_paths, 75, axis=1),
            "P90 (Optimiste)": np.percentile(price_paths, 90, axis=1),
        }
    )

    # 2. Taux de réussite historique
    if len(close) > horizon_days + 5:
        rolling_ret = close.pct_change(periods=horizon_days).dropna()
        hist_win_rate = float(np.mean(rolling_ret > 0) * 100.0)
        hist_median_ret = float(rolling_ret.median() * 100.0)
    else:
        hist_win_rate = prob_up_mc
        hist_median_ret = float((p50 / current_price - 1.0) * 100.0)

    # 3. Indicateurs techniques & niveaux Achat / Profit / Stop
    sma20_s = close.rolling(20).mean()
    sma50_s = close.rolling(50).mean()
    sma200_s = close.rolling(200).mean()
    std20_s = close.rolling(20).std()
    bb_upper_s = sma20_s + 2.0 * std20_s
    bb_lower_s = sma20_s - 2.0 * std20_s

    sma20 = float(sma20_s.iloc[-1]) if not np.isnan(sma20_s.iloc[-1]) else current_price
    sma50 = float(sma50_s.iloc[-1]) if not np.isnan(sma50_s.iloc[-1]) else current_price
    sma200 = float(sma200_s.iloc[-1]) if not np.isnan(sma200_s.iloc[-1]) else sma50
    bb_upper = float(bb_upper_s.iloc[-1]) if not np.isnan(bb_upper_s.iloc[-1]) else current_price * 1.08
    bb_lower = float(bb_lower_s.iloc[-1]) if not np.isnan(bb_lower_s.iloc[-1]) else current_price * 0.92
    rsi14 = compute_rsi(close, 14)

    # ATR 14 jours pour calculer un stop-loss réaliste adapté à la volatilité
    prev_c = close.shift(1)
    tr = pd.concat([(high - low), (high - prev_c).abs(), (low - prev_c).abs()], axis=1).max(axis=1)
    atr14 = float(tr.rolling(14).mean().iloc[-1]) if len(tr) >= 14 else current_price * 0.03
    if np.isnan(atr14) or atr14 <= 0:
        atr14 = current_price * 0.03

    # Support & résistance 60 jours
    recent_low_60 = float(low.tail(60).min())
    recent_high_60 = float(high.tail(60).max())

    # Niveaux concrets pour l'utilisateur
    buy_zone_price = min(current_price, max(bb_lower, min(sma50, sma20)))
    stop_loss_price = max(0.01, min(current_price - 2.2 * atr14, recent_low_60 * 0.97))
    take_profit_price = max(current_price * 1.08, recent_high_60, bb_upper, float(p75))

    # Score technique (0 à 100)
    tech_score = 50.0
    tech_score += 12.0 if current_price > sma50 else -12.0
    tech_score += 15.0 if current_price > sma200 else -15.0
    tech_score += 8.0 if sma50 > sma200 else -8.0
    if rsi14 < 32:
        tech_score += 12.0
    elif rsi14 > 74:
        tech_score -= 12.0
    tech_score = float(np.clip(tech_score, 5.0, 95.0))

    if current_price > sma50 > sma200:
        trend_label = "Haussière forte"
    elif current_price > sma200:
        trend_label = "Haussière"
    elif current_price < sma50 < sma200:
        trend_label = "Baissière forte"
    else:
        trend_label = "Neutre / Mixte"

    # 4. Métadonnées & Consensus Analystes
    name = symbol
    currency = ""
    target_mean = None
    analyst_upside = None
    recommendation = None
    pe_ratio = None
    dividend_yield_pct = None
    sector = ""
    website = None
    try:
        info = tk.info or {}
        name = info.get("shortName") or info.get("longName") or symbol
        currency = info.get("currency") or ""
        website = info.get("website")
        target_mean = info.get("targetMeanPrice")
        if target_mean and current_price > 0:
            analyst_upside = float((target_mean / current_price - 1.0) * 100.0)
            # Intégrer l'objectif analystes dans le take-profit s'il est au-dessus du prix actuel
            if target_mean > current_price * 1.05:
                take_profit_price = float(target_mean)
        recommendation = info.get("recommendationKey")
        pe_ratio = info.get("trailingPE")
        div_y = info.get("dividendYield")
        if div_y is not None:
            dividend_yield_pct = float(div_y * 100.0) if div_y < 1.0 else float(div_y)
        sector = info.get("sector") or ""
    except Exception:
        pass

    # 5. Probabilité synthétique pondérée
    composite_prob = float(np.clip(0.45 * prob_up_mc + 0.35 * hist_win_rate + 0.20 * tech_score, 1.0, 99.0))
    ann_vol = float(sigma_daily * np.sqrt(TRADING_DAYS) * 100.0)

    # 6. Verdict d'action clair en français (Quand acheter / conserver / retirer)
    if rsi14 >= 73:
        action_signal = "PRENDRE PROFITS"
        action_color = "red"
        action_reason = (
            f"Le titre est en surachat (RSI {rsi14:.0f} > 70) après une forte hausse : "
            f"risque de respiration à court terme. Évite d'acheter d'un coup, sécurise une partie de tes gains si tu es déjà en plus-value."
        )
    elif current_price < sma200 and composite_prob < 50:
        action_signal = "PRUDENCE / ATTENDRE"
        action_color = "red"
        action_reason = (
            f"Tendance de fond baissière (sous la moyenne 200 jours à {sma200:.2f}) et probabilité de hausse faible ({composite_prob:.0f} %). "
            f"Attends un retournement au-dessus de {sma50:.2f} avant d'entrer."
        )
    elif (composite_prob >= 58 and rsi14 <= 62) or (current_price >= sma200 * 0.98 and rsi14 <= 42):
        action_signal = "ACHETER / RENFORCER"
        action_color = "green"
        action_reason = (
            f"Tendance favorable ({trend_label.lower()}), probabilité de hausse de {composite_prob:.0f} % et RSI sain ({rsi14:.0f}). "
            f"Bon créneau pour acheter en DCA ou placer un ordre Limite vers {buy_zone_price:.2f}."
        )
    else:
        action_signal = "CONSERVER / DCA"
        action_color = "orange"
        action_reason = (
            f"Zone intermédiaire (RSI {rsi14:.0f}, tendance {trend_label.lower()}). "
            f"Si tu détiens déjà l'action, garde-la ; si tu veux entrer, fractionne tes achats (DCA) ou attends un repli vers {buy_zone_price:.2f}."
        )

    # Historique 6 mois (~130 jours de bourse) pour le graphique d'entrée/sortie
    chart_df = pd.DataFrame(
        {
            "Close": close,
            "SMA50": sma50_s,
            "SMA200": sma200_s,
            "BB_upper": bb_upper_s,
            "BB_lower": bb_lower_s,
        }
    ).tail(130)

    return {
        "ticker": symbol,
        "name": name,
        "logo_url": get_logo_url(symbol, website=website),
        "sector": sector,
        "currency": currency,
        "envelope": "PEA" if is_stock_pea_eligible(symbol) else "CTO",
        "current_price": current_price,
        "day_change_pct": day_change_pct,
        "ann_volatility_pct": ann_vol,
        "composite_prob_up": composite_prob,
        "prob_up_mc": prob_up_mc,
        "hist_win_rate": hist_win_rate,
        "hist_median_ret": hist_median_ret,
        "tech_score": tech_score,
        "prob_up_10": prob_up_10,
        "prob_down_10": prob_down_10,
        "p10": float(p10),
        "p50": float(p50),
        "p90": float(p90),
        "sma20": sma20,
        "sma50": sma50,
        "sma200": sma200,
        "rsi14": rsi14,
        "atr14": atr14,
        "buy_zone_price": float(buy_zone_price),
        "take_profit_price": float(take_profit_price),
        "stop_loss_price": float(stop_loss_price),
        "action_signal": action_signal,
        "action_color": action_color,
        "action_reason": action_reason,
        "trend": trend_label,
        "target_mean": float(target_mean) if target_mean is not None else None,
        "analyst_upside": analyst_upside,
        "recommendation": recommendation,
        "pe_ratio": float(pe_ratio) if pe_ratio is not None else None,
        "dividend_yield_pct": dividend_yield_pct,
        "fan_df": fan_df,
        "final_prices": final_prices,
        "chart_df": chart_df,
        "updated_at": datetime.now().strftime("%H:%M:%S"),
    }


def scan_watchlist(
    tickers: list[str],
    horizon_days: int = 63,
    n_sims: int = 3000,
) -> tuple[pd.DataFrame, dict[str, dict[str, Any]], list[str]]:
    """Analyse une liste d'actions et retourne un tableau comparatif trié par probabilité de hausse."""
    results: dict[str, dict[str, Any]] = {}
    missing: list[str] = []
    rows: list[dict[str, Any]] = []

    seen: set[str] = set()
    for raw_t in tickers:
        t = raw_t.strip().upper()
        if not t or t in seen:
            continue
        seen.add(t)
        res = analyze_stock(t, horizon_days=horizon_days, n_sims=n_sims)
        if res is None:
            missing.append(t)
            continue
        results[t] = res
        rows.append(
            {
                "Logo": res["logo_url"],
                "Ticker": res["ticker"],
                "Entreprise": res["name"],
                "Enveloppe TR": res["envelope"],
                "Signal": res["action_signal"],
                "Prix": f"{res['current_price']:.2f} {res['currency']}".strip(),
                "Jour (%)": round(res["day_change_pct"], 2),
                "Prob. hausse (%)": round(res["composite_prob_up"], 1),
                "Zone achat": f"{res['buy_zone_price']:.2f}",
                "Objectif profit": f"{res['take_profit_price']:.2f}",
                "Seuil stop": f"{res['stop_loss_price']:.2f}",
            }
        )

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values(by="Prob. hausse (%)", ascending=False).reset_index(drop=True)
    return df, results, missing
