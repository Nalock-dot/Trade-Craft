"""Moteur d'analyse, d'optimisation et de rééquilibrage de portefeuille ETF."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf
from scipy.optimize import minimize

TRADING_DAYS = 252
DEFAULT_PORTFOLIO_PATH = Path(__file__).parent / "portfolio.json"
DEFAULT_JOURNAL_PATH = Path(__file__).parent / "journal.json"

DEFAULT_PORTFOLIO: dict[str, Any] = {
    "currency": "EUR",
    "holdings": [
        {
            "ticker": "CW8.PA",
            "name": "Amundi MSCI World (PEA)",
            "category": "Actions Monde",
            "shares": 0.0,
            "target_weight": 55.0,
        },
        {
            "ticker": "ESE.PA",
            "name": "BNP Easy S&P 500 (PEA)",
            "category": "Actions US",
            "shares": 0.0,
            "target_weight": 20.0,
        },
        {
            "ticker": "PAEEM.PA",
            "name": "Amundi MSCI Emerging Markets (PEA)",
            "category": "Actions Émergents",
            "shares": 0.0,
            "target_weight": 15.0,
        },
        {
            "ticker": "4GLD.DE",
            "name": "Xetra-Gold (Or Physique)",
            "category": "Matières Premières",
            "shares": 0.0,
            "target_weight": 10.0,
        },
    ],
}

KNOWN_LOGO_DOMAINS: dict[str, str] = {
    # ETFs courants
    "CW8.PA": "amundi.com",
    "PAEEM.PA": "amundi.com",
    "WPEA.PA": "ishares.com",
    "ESE.PA": "bnpparibas.com",
    "4GLD.DE": "xetra-gold.com",
    "VWCE.DE": "vanguard.com",
    "IWDA.AS": "ishares.com",
    # Actions US & Europe
    "AAPL": "apple.com",
    "MSFT": "microsoft.com",
    "NVDA": "nvidia.com",
    "AMZN": "amazon.com",
    "GOOGL": "google.com",
    "META": "meta.com",
    "TSLA": "tesla.com",
    "AMD": "amd.com",
    "ASML.AS": "asml.com",
    "TSM": "tsmc.com",
    "AVGO": "broadcom.com",
    "KO": "coca-colacompany.com",
    "JNJ": "jnj.com",
    "PG": "pg.com",
    "MC.PA": "lvmh.com",
    "AIR.PA": "airbus.com",
    "AI.PA": "airliquide.com",
    "TTE.PA": "totalenergies.com",
    "OR.PA": "loreal.com",
    "SU.PA": "se.com",
    "SAN.PA": "sanofi.com",
    "BNP.PA": "bnpparibas.com",
}


def get_logo_url(ticker: str, website: str | None = None) -> str:
    """Retourne une URL de logo HD (favicon Google) pour un ticker d'action ou d'ETF."""
    t = ticker.strip().upper()
    domain = KNOWN_LOGO_DOMAINS.get(t)
    if not domain and website:
        cleaned = website.strip().lower().replace("https://", "").replace("http://", "").replace("www.", "")
        domain = cleaned.split("/")[0] if cleaned else None
    if domain:
        return f"https://www.google.com/s2/favicons?domain={domain}&sz=128"
    return "https://www.google.com/s2/favicons?domain=finance.yahoo.com&sz=128"


def load_portfolio(path: Path = DEFAULT_PORTFOLIO_PATH) -> dict[str, Any]:
    """Charge la configuration du portefeuille depuis le fichier JSON."""
    if not path.exists():
        save_portfolio(DEFAULT_PORTFOLIO, path)
        return json.loads(json.dumps(DEFAULT_PORTFOLIO))
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_portfolio(data: dict[str, Any], path: Path = DEFAULT_PORTFOLIO_PATH) -> None:
    """Sauvegarde la configuration du portefeuille dans le fichier JSON."""
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_journal(path: Path = DEFAULT_JOURNAL_PATH) -> list[dict[str, Any]]:
    """Charge le carnet d'achats (vrais achats ou entraînement)."""
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else []


def save_journal(entries: list[dict[str, Any]], path: Path = DEFAULT_JOURNAL_PATH) -> None:
    """Sauvegarde le carnet d'achats dans journal.json."""
    with path.open("w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)


def fetch_market_data(tickers: list[str], period: str = "3y") -> tuple[pd.DataFrame, dict[str, float], list[str]]:
    """
    Récupère les prix de clôture ajustés historiques et le dernier prix connu pour chaque ticker.
    Retourne (prices_df, latest_prices, missing_tickers).
    """
    clean_tickers = [t.strip().upper() for t in tickers if t and t.strip()]
    if not clean_tickers:
        return pd.DataFrame(), {}, []

    raw = yf.download(
        tickers=clean_tickers,
        period=period,
        interval="1d",
        auto_adjust=True,
        progress=False,
        threads=True,
    )

    if raw.empty:
        return pd.DataFrame(), {}, clean_tickers

    if isinstance(raw.columns, pd.MultiIndex):
        if "Close" in raw.columns.get_level_values(0):
            prices = raw["Close"].copy()
        else:
            prices = raw.xs(raw.columns.levels[0][0], axis=1, level=0).copy()
    else:
        col = "Close" if "Close" in raw.columns else raw.columns[0]
        prices = raw[[col]].copy()
        prices.columns = [clean_tickers[0]]

    # S'assurer que les noms de colonnes sont bien en majuscules
    prices.columns = [str(c).upper() for c in prices.columns]

    missing: list[str] = []
    valid_cols: list[str] = []
    for t in clean_tickers:
        if t not in prices.columns or prices[t].dropna().empty:
            missing.append(t)
        else:
            valid_cols.append(t)

    if not valid_cols:
        return pd.DataFrame(), {}, missing

    prices = prices[valid_cols].ffill().dropna(how="all")
    latest_prices: dict[str, float] = {}
    for t in valid_cols:
        series = prices[t].dropna()
        if not series.empty:
            latest_prices[t] = float(series.iloc[-1])

    # Pour les calculs multi-actifs, on garde les dates communes
    common_prices = prices.dropna()
    return common_prices, latest_prices, missing


def compute_portfolio_stats(
    weights: np.ndarray,
    mean_returns: pd.Series,
    cov_matrix: pd.DataFrame,
    risk_free_rate: float = 0.03,
) -> dict[str, float]:
    """Calcule rendement annualisé, volatilité annualisée et ratio de Sharpe."""
    w = np.asarray(weights, dtype=float)
    w_sum = np.sum(w)
    if w_sum > 0:
        w = w / w_sum

    ann_return = float(np.dot(w, mean_returns.values) * TRADING_DAYS)
    ann_vol = float(np.sqrt(np.dot(w.T, np.dot(cov_matrix.values * TRADING_DAYS, w))))
    sharpe = (ann_return - risk_free_rate) / ann_vol if ann_vol > 1e-12 else 0.0
    return {
        "return": ann_return,
        "volatility": ann_vol,
        "sharpe": sharpe,
    }


def compute_series_metrics(daily_returns: pd.Series, risk_free_rate: float = 0.03) -> dict[str, float]:
    """Calcule CAGR, volatilité, Sharpe et drawdown max d'une série de rendements journaliers."""
    if daily_returns.empty or len(daily_returns) < 2:
        return {"cagr": 0.0, "volatility": 0.0, "sharpe": 0.0, "max_drawdown": 0.0}

    cumulative = (1.0 + daily_returns).cumprod()
    n_years = len(daily_returns) / TRADING_DAYS
    total_return = float(cumulative.iloc[-1])
    cagr = (total_return ** (1.0 / n_years) - 1.0) if n_years > 0 and total_return > 0 else 0.0

    ann_vol = float(daily_returns.std() * np.sqrt(TRADING_DAYS))
    sharpe = (cagr - risk_free_rate) / ann_vol if ann_vol > 1e-12 else 0.0

    running_max = cumulative.cummax()
    drawdown = cumulative / running_max - 1.0
    max_dd = float(drawdown.min())

    return {
        "cagr": cagr,
        "volatility": ann_vol,
        "sharpe": sharpe,
        "max_drawdown": max_dd,
    }


def optimize_portfolios(
    prices: pd.DataFrame,
    risk_free_rate: float = 0.03,
    max_weight: float = 1.0,
) -> dict[str, Any]:
    """
    Calcule les portefeuilles optimaux :
    - max_sharpe : meilleur rendement ajusté du risque
    - min_vol : volatilité minimale
    - risk_parity : contribution au risque équilibrée
    - frontier : points de la frontière efficiente
    """
    returns = prices.pct_change().dropna()
    n = len(prices.columns)
    mean_ret = returns.mean()
    cov = returns.cov()
    cov_ann = cov.values * TRADING_DAYS
    mu_ann = mean_ret.values * TRADING_DAYS

    bounds = tuple((0.0, max_weight) for _ in range(n))
    if max_weight * n < 1.0:
        bounds = tuple((0.0, 1.0) for _ in range(n))
    init_w = np.ones(n) / n
    sum_constraint = {"type": "eq", "fun": lambda w: np.sum(w) - 1.0}

    # 1. Min Volatility
    def port_vol(w: np.ndarray) -> float:
        return float(np.sqrt(np.dot(w.T, np.dot(cov_ann, w))))

    res_min_vol = minimize(
        port_vol,
        init_w,
        method="SLSQP",
        bounds=bounds,
        constraints=[sum_constraint],
    )
    w_min_vol = res_min_vol.x if res_min_vol.success else init_w

    # 2. Max Sharpe
    def neg_sharpe(w: np.ndarray) -> float:
        ret = float(np.dot(w, mu_ann))
        vol = port_vol(w)
        return -(ret - risk_free_rate) / vol if vol > 1e-12 else 1e6

    res_max_sharpe = minimize(
        neg_sharpe,
        init_w,
        method="SLSQP",
        bounds=bounds,
        constraints=[sum_constraint],
    )
    w_max_sharpe = res_max_sharpe.x if res_max_sharpe.success else init_w

    # 3. Risk Parity (contribution égale au risque)
    def risk_parity_obj(w: np.ndarray) -> float:
        vol = port_vol(w)
        if vol < 1e-12:
            return 1e6
        mrc = np.dot(cov_ann, w) / vol
        rc = w * mrc
        target_rc = vol / n
        return float(np.sum((rc - target_rc) ** 2))

    res_rp = minimize(
        risk_parity_obj,
        init_w,
        method="SLSQP",
        bounds=bounds,
        constraints=[sum_constraint],
    )
    w_rp = res_rp.x if res_rp.success else init_w

    # 4. Frontière efficiente
    min_r = float(np.dot(w_min_vol, mu_ann))
    max_r = float(np.max(mu_ann))
    if max_r <= min_r + 1e-4:
        max_r = min_r + 0.05

    target_returns = np.linspace(min_r, max_r, 30)
    frontier_vols: list[float] = []
    frontier_rets: list[float] = []
    for tr in target_returns:
        cons = [
            sum_constraint,
            {"type": "eq", "fun": lambda w, target=tr: float(np.dot(w, mu_ann)) - target},
        ]
        res = minimize(port_vol, init_w, method="SLSQP", bounds=bounds, constraints=cons)
        if res.success:
            frontier_vols.append(port_vol(res.x))
            frontier_rets.append(float(np.dot(res.x, mu_ann)))

    return {
        "tickers": list(prices.columns),
        "mean_returns": mean_ret,
        "cov_matrix": cov,
        "max_sharpe": {
            "weights": w_max_sharpe,
            "stats": compute_portfolio_stats(w_max_sharpe, mean_ret, cov, risk_free_rate),
        },
        "min_vol": {
            "weights": w_min_vol,
            "stats": compute_portfolio_stats(w_min_vol, mean_ret, cov, risk_free_rate),
        },
        "risk_parity": {
            "weights": w_rp,
            "stats": compute_portfolio_stats(w_rp, mean_ret, cov, risk_free_rate),
        },
        "frontier": {
            "volatility": frontier_vols,
            "return": frontier_rets,
        },
    }


def compute_dca_plan(
    holdings_df: pd.DataFrame,
    target_weights_pct: dict[str, float],
    deposit_amount: float,
    allow_fractional: bool = False,
) -> tuple[pd.DataFrame, float]:
    """
    Calcule un plan d'achat DCA (sans vente) pour rapprocher le portefeuille des poids cibles.
    Retourne (plan_df, leftover_cash).
    """
    df = holdings_df.copy()
    total_current = float(df["Valeur (€)"].sum())
    new_total = total_current + deposit_amount

    # Normalisation des poids cibles
    raw_targets = np.array([max(0.0, float(target_weights_pct.get(t, 0.0))) for t in df["Ticker"]])
    if raw_targets.sum() <= 0:
        raw_targets = np.ones(len(df))
    norm_targets = raw_targets / raw_targets.sum()

    df["Poids cible (%)"] = norm_targets * 100.0
    target_values = norm_targets * new_total
    deficits = np.maximum(0.0, target_values - df["Valeur (€)"].values)

    if deficits.sum() > 0:
        ideal_alloc = deficits / deficits.sum() * deposit_amount
    else:
        ideal_alloc = norm_targets * deposit_amount

    prices = df["Prix (€)"].values
    if allow_fractional:
        shares_to_buy = np.where(prices > 0, ideal_alloc / prices, 0.0)
        amount_to_buy = shares_to_buy * prices
        leftover = max(0.0, deposit_amount - float(amount_to_buy.sum()))
    else:
        # Allocation entière gloutonne pour minimiser l'écart aux cibles
        shares_to_buy = np.zeros(len(df), dtype=float)
        remaining = float(deposit_amount)
        current_vals = df["Valeur (€)"].values.copy()

        # Première passe : partie entière de l'allocation idéale
        for i in range(len(df)):
            if prices[i] > 0:
                qty = np.floor(ideal_alloc[i] / prices[i])
                cost = qty * prices[i]
                if cost <= remaining + 1e-9:
                    shares_to_buy[i] += qty
                    current_vals[i] += cost
                    remaining -= cost

        # Deuxième passe : utiliser le reste pour acheter 1 part de l'ETF le plus sous-pondéré achetable
        while True:
            affordable = [i for i in range(len(df)) if prices[i] > 0 and prices[i] <= remaining + 1e-9]
            if not affordable:
                break
            tot_now = current_vals.sum() + remaining
            gaps = [
                (norm_targets[i] * tot_now - current_vals[i], i)
                for i in affordable
            ]
            best_gap, best_idx = max(gaps, key=lambda x: x[0])
            if best_gap <= 0 and remaining < min(prices[i] for i in affordable):
                break
            shares_to_buy[best_idx] += 1.0
            current_vals[best_idx] += prices[best_idx]
            remaining -= prices[best_idx]

        amount_to_buy = shares_to_buy * prices
        leftover = max(0.0, remaining)

    new_values = df["Valeur (€)"].values + amount_to_buy
    invested_total = float(new_values.sum())
    new_weights = (new_values / invested_total * 100.0) if invested_total > 0 else np.zeros(len(df))

    plan = pd.DataFrame(
        {
            "Ticker": df["Ticker"],
            "Nom": df["Nom"],
            "Prix (€)": prices,
            "Poids actuel (%)": df["Poids actuel (%)"],
            "Poids cible (%)": df["Poids cible (%)"],
            "Parts à acheter": np.round(shares_to_buy, 4 if allow_fractional else 0),
            "Montant à investir (€)": np.round(amount_to_buy, 2),
            "Nouveau poids (%)": np.round(new_weights, 2),
            "Écart résiduel (%)": np.round(new_weights - df["Poids cible (%)"].values, 2),
        }
    )
    return plan, round(leftover, 2)


def compute_full_rebalance(
    holdings_df: pd.DataFrame,
    target_weights_pct: dict[str, float],
    deposit_amount: float = 0.0,
) -> pd.DataFrame:
    """Calcule un rééquilibrage complet (achats + ventes) vers les poids cibles."""
    df = holdings_df.copy()
    new_total = float(df["Valeur (€)"].sum()) + deposit_amount

    raw_targets = np.array([max(0.0, float(target_weights_pct.get(t, 0.0))) for t in df["Ticker"]])
    if raw_targets.sum() <= 0:
        raw_targets = np.ones(len(df))
    norm_targets = raw_targets / raw_targets.sum()

    target_vals = norm_targets * new_total
    diff_vals = target_vals - df["Valeur (€)"].values
    prices = df["Prix (€)"].values
    diff_shares = np.where(prices > 0, diff_vals / prices, 0.0)

    actions = [
        "Acheter" if v > 1.0 else ("Vendre" if v < -1.0 else "Conserver")
        for v in diff_vals
    ]

    return pd.DataFrame(
        {
            "Ticker": df["Ticker"],
            "Nom": df["Nom"],
            "Action": actions,
            "Montant (€)": np.round(diff_vals, 2),
            "Parts (~)": np.round(diff_shares, 2),
            "Poids actuel (%)": np.round(df["Poids actuel (%)"].values, 2),
            "Poids cible (%)": np.round(norm_targets * 100.0, 2),
        }
    )


# ETFs couramment éligibles au PEA en France
PEA_ELIGIBLE_TICKERS = {
    "CW8.PA",
    "WPEA.PA",
    "EWLD.PA",
    "ESE.PA",
    "PSP5.PA",
    "PAEEM.PA",
    "PUST.PA",
    "PANX.PA",
    "PCEU.PA",
    "C40.PA",
    "CAC.PA",
    "RS2K.PA",
    "CL2.PA",
    "LQQ.PA",
}


def is_pea_eligible(ticker: str) -> bool:
    """Indique si un ticker ETF courant est éligible au PEA français."""
    return ticker.strip().upper() in PEA_ELIGIBLE_TICKERS


def compute_trade_republic_projection(
    initial_capital: float,
    monthly_dca: float,
    annual_return_rate: float,
    years: int = 10,
    monthly_card_spend: float = 0.0,
    n_lines: int = 4,
    orders_per_month_freq: int = 1,
) -> dict[str, Any]:
    """
    Projette l'évolution du capital avec les optimisations Trade Republic :
    - Plan d'investissement programmé (0 €) vs ordres manuels (1 €/ordre)
    - Saveback 1 % (plafonné à 15 €/mois pour 1 500 € dépensés par carte)
    - Fiscalité nette PEA (17,2 % après 5 ans) vs CTO (30 % Flat Tax)
    """
    months = years * 12
    r_m = (1.0 + annual_return_rate) ** (1.0 / 12.0) - 1.0

    # Saveback Trade Republic : 1 % des dépenses carte, plafonné à 15 €/mois (si plan >= 50 €/mois)
    saveback_monthly = min(15.0, max(0.0, monthly_card_spend) * 0.01) if monthly_dca >= 50.0 else 0.0
    # Frais économisés en utilisant le plan programmé (0 €) vs ordres manuels (1 € x nb lignes x fréquence)
    manual_fee_monthly = float(max(1, n_lines) * max(1, orders_per_month_freq))

    cap_opt = float(initial_capital)
    cap_manual = float(initial_capital)
    total_contributed = float(initial_capital)
    total_saveback = 0.0
    total_fees_saved = 0.0

    timeline: list[dict[str, float]] = []
    for m in range(1, months + 1):
        # Avec optimisations TR (0 € frais + saveback réinvesti)
        cap_opt = cap_opt * (1.0 + r_m) + monthly_dca + saveback_monthly
        # Sans optimisations (1 € par ordre manuel, sans saveback)
        effective_manual_dca = max(0.0, monthly_dca - manual_fee_monthly)
        cap_manual = cap_manual * (1.0 + r_m) + effective_manual_dca

        total_contributed += monthly_dca
        total_saveback += saveback_monthly
        total_fees_saved += manual_fee_monthly

        if m % 12 == 0:
            yr = m // 12
            gain_opt = max(0.0, cap_opt - total_contributed)
            net_pea = total_contributed + gain_opt * (1.0 - 0.172)
            net_cto = total_contributed + gain_opt * (1.0 - 0.30)
            timeline.append(
                {
                    "Année": yr,
                    "Versé de ta poche (€)": round(total_contributed, 0),
                    "Brut optimisé TR (€)": round(cap_opt, 0),
                    "Net PEA (17,2 %)": round(net_pea, 0),
                    "Net CTO (30 %)": round(net_cto, 0),
                    "Sans opti (ordres 1 €)": round(cap_manual, 0),
                }
            )

    final_gain = max(0.0, cap_opt - total_contributed)
    final_net_pea = total_contributed + final_gain * (1.0 - 0.172)
    final_net_cto = total_contributed + final_gain * (1.0 - 0.30)
    tax_saved_pea = final_net_pea - final_net_cto

    return {
        "saveback_monthly": round(saveback_monthly, 2),
        "saveback_total": round(total_saveback, 2),
        "fees_saved_annual": round(manual_fee_monthly * 12.0, 2),
        "fees_saved_total": round(total_fees_saved, 2),
        "final_brut": round(cap_opt, 2),
        "final_net_pea": round(final_net_pea, 2),
        "final_net_cto": round(final_net_cto, 2),
        "tax_saved_pea": round(tax_saved_pea, 2),
        "total_contributed": round(total_contributed, 2),
        "bonus_vs_manual": round(cap_opt - cap_manual, 2),
        "timeline_df": pd.DataFrame(timeline),
    }
