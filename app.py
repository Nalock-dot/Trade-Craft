"""Tableau de bord ETF & Optimisations DCA Trade Republic — esthétique industrielle aywen.fr."""

from __future__ import annotations

import html
from datetime import date

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from portfolio_engine import (
    DEFAULT_PORTFOLIO,
    compute_dca_plan,
    compute_full_rebalance,
    compute_portfolio_stats,
    compute_series_metrics,
    compute_trade_republic_projection,
    fetch_market_data,
    get_logo_url,
    is_pea_eligible,
    load_journal,
    load_portfolio,
    optimize_portfolios,
    save_journal,
    save_portfolio,
)
from stock_probability import DEFAULT_WATCHLIST, STOCK_PACKS, fetch_stock_news, scan_watchlist

st.set_page_config(
    page_title="DESK // Optimiseur ETF & DCA Trade Republic",
    page_icon=":material/monitoring:",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- CSS Tactile inspiré de aywen.fr (Industrial Desk / Teenage Engineering) ---
AYWEN_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600;700&family=Inter+Tight:wght@400;500;600;700&display=swap');

:root {
    --paper: #eceef1;
    --ink: #222222;
    --ink-soft: #444444;
    --slab: #444444;
    --bone: #eeeeee;
    --kraft: #d6c9b0;
    --kraft-dark: #c2b295;
    --cement: #c0c0c0;
    --accent: #ffa133;
    --accent-2: #e47b1a;
    --blueprint-1: #b3b6e4;
    --blueprint-2: #979bd3;
    --mono: 'IBM Plex Mono', ui-monospace, 'SF Mono', Menlo, monospace;
    --sans: 'Inter Tight', -apple-system, BlinkMacSystemFont, sans-serif;
}

/* Header top bar façon aywen.fr */
.aywen-topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 12px;
    padding: 10px 0 14px 0;
    border-bottom: 1px solid #c0c0c0;
    margin-bottom: 18px;
}
.aywen-brand {
    display: flex;
    align-items: center;
    gap: 10px;
}
.aywen-brand-mark {
    background: #cccccc;
    color: #222222;
    font-family: var(--mono);
    font-weight: 700;
    font-size: 20px;
    letter-spacing: -0.02em;
    padding: 3px 10px;
    text-transform: uppercase;
}
.aywen-brand-sub {
    font-family: var(--mono);
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #555555;
}
.aywen-status-strip {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
}

/* Étiquette Dymo inversée */
.dymo {
    display: inline-block;
    background: #222222;
    color: #eceef1;
    font-family: var(--mono);
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    padding: 3px 8px;
    line-height: 1.3;
}
.dymo-light {
    display: inline-block;
    background: #eeeeee;
    color: #333333;
    font-family: var(--mono);
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    padding: 3px 8px;
    line-height: 1.3;
}
.dymo-orange {
    display: inline-block;
    background: #ffa133;
    color: #222222;
    font-family: var(--mono);
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    padding: 3px 8px;
    line-height: 1.3;
}

/* 1. Carte Ardoise Charbon (ID Badge / Hero DCA) */
.card-slab {
    position: relative;
    background: #444444;
    color: #eeeeee;
    padding: 20px 22px 22px 22px;
    font-family: var(--mono);
    min-height: 235px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}
.lanyard-slot {
    width: 54px;
    height: 10px;
    background: #eceef1;
    border-radius: 999px;
    margin: 0 auto 14px auto;
    box-shadow: inset 0 2px 3px rgba(0, 0, 0, 0.4);
}
.slab-big {
    font-size: 34px;
    font-weight: 700;
    letter-spacing: -0.03em;
    line-height: 1.1;
    color: #ffffff;
    margin: 10px 0 4px 0;
}
.slab-muted {
    font-size: 12px;
    color: rgba(238, 238, 238, 0.72);
    line-height: 1.45;
}
.slab-meta-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 10px;
    margin-top: 14px;
    padding-top: 12px;
    border-top: 1px solid rgba(238, 238, 238, 0.2);
}
.slab-meta-label {
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: rgba(238, 238, 238, 0.6);
}
.slab-meta-val {
    font-size: 16px;
    font-weight: 700;
    color: #ffa133;
}

/* 2. Carte Aluminium Brossé avec vis (Hardware Device — Spread & Timing TR) */
.card-device {
    position: relative;
    background: linear-gradient(180deg, #dcdcdc 0%, #cccccc 100%);
    border-radius: 14px;
    padding: 22px 24px;
    color: #222222;
    font-family: var(--mono);
    box-shadow: inset 0 1px 0 #f4f4f4, inset 0 -3px 0 #b4b4b4, 0 1px 2px rgba(0, 0, 0, 0.25);
    min-height: 235px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}
.screw {
    position: absolute;
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: #b8b8b8;
    box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.45), 0 1px 0 #f4f4f4;
}
.screw.tl { top: 10px; left: 10px; }
.screw.tr { top: 10px; right: 10px; }
.screw.bl { bottom: 10px; left: 10px; }
.screw.br { bottom: 10px; right: 10px; }
.device-screen {
    background: #222222;
    color: #eeeeee;
    padding: 12px 14px;
    margin: 12px 0;
    border: 2px solid #9e9e9e;
    box-shadow: inset 0 2px 6px rgba(0, 0, 0, 0.6);
}
.device-screen-title {
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #ffa133;
    margin-bottom: 4px;
}
.device-screen-val {
    font-size: 18px;
    font-weight: 700;
    color: #ffffff;
}
.device-screen-sub {
    font-size: 11px;
    color: #bbbbbb;
    margin-top: 4px;
    line-height: 1.4;
}

/* 3. Feuille Papier Perforé Blanc (Listing / Ordres Trade Republic) */
.card-paper {
    position: relative;
    background: #ffffff;
    color: #222222;
    border: 1px solid #d5d8dc;
    padding: 18px 28px;
    font-family: var(--mono);
    background-image:
        radial-gradient(circle, #eceef1 4.5px, transparent 5px),
        radial-gradient(circle, #eceef1 4.5px, transparent 5px);
    background-size: 18px 28px;
    background-position: 2px 10px, calc(100% - 2px) 10px;
    background-repeat: repeat-y;
}
.paper-inner {
    border-left: 1px dashed #e0e2e5;
    border-right: 1px dashed #e0e2e5;
    padding: 4px 16px;
}
.paper-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 11px 0;
    border-bottom: 1px solid rgba(192, 192, 192, 0.65);
}
.paper-row:last-child {
    border-bottom: none;
}
.paper-ticker {
    font-weight: 700;
    font-size: 14px;
    color: #222222;
}
.paper-name {
    font-family: var(--sans);
    font-size: 12px;
    color: #555555;
}
.paper-amount {
    font-weight: 700;
    font-size: 16px;
    color: #e47b1a;
    text-align: right;
}
.paper-shares {
    font-size: 11px;
    color: #555555;
    text-align: right;
}
.tag-pea {
    display: inline-block;
    background: #222222;
    color: #ffa133;
    font-size: 10px;
    font-weight: 700;
    padding: 1px 5px;
    margin-left: 6px;
    vertical-align: middle;
}
.tag-cto {
    display: inline-block;
    background: #d6c9b0;
    color: #222222;
    font-size: 10px;
    font-weight: 700;
    padding: 1px 5px;
    margin-left: 6px;
    vertical-align: middle;
}

/* 4. Carte Kraft (Optimisation Fiscale PEA vs CTO) */
.card-kraft {
    position: relative;
    background: #d6c9b0;
    color: #2b2f3a;
    padding: 18px 20px;
    font-family: var(--mono);
    border-top: 3px dashed rgba(43, 47, 58, 0.25);
    min-height: 210px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}
.kraft-stamp {
    display: inline-block;
    border: 2.5px solid #2b2f3a;
    padding: 3px 9px;
    font-size: 12px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    transform: rotate(-2deg);
    margin: 8px 0;
}
.kraft-big {
    font-size: 28px;
    font-weight: 700;
    color: #222222;
    letter-spacing: -0.02em;
}

/* 5. Ticket Blueprint Lavande (Saveback 1% & Plan 0€) */
.card-ticket {
    position: relative;
    background: linear-gradient(160deg, #b3b6e4 0%, #a4a8dc 55%, #979bd3 100%);
    color: #222222;
    padding: 18px 22px 18px 30px;
    font-family: var(--mono);
    clip-path: polygon(18px 0, 100% 0, 100% 100%, 18px 100%, 0 calc(100% - 18px), 0 18px);
    min-height: 210px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}
.ticket-divider {
    border-top: 1.5px dashed rgba(68, 72, 130, 0.5);
    margin: 10px 0;
}
.ticket-big {
    font-size: 28px;
    font-weight: 700;
    color: #1e2038;
    letter-spacing: -0.02em;
}

/* Cartes métriques Streamlit nettes façon bureau industriel */
[data-testid="stMetric"] {
    background-color: #ffffff;
    border: 1px solid #c0c0c0;
    padding: 14px 16px;
    border-radius: 0px;
}
[data-testid="stMetricValue"] {
    font-family: var(--mono) !important;
    font-weight: 700 !important;
    letter-spacing: -0.02em;
}
[data-testid="stMetricLabel"] {
    font-family: var(--mono) !important;
    text-transform: uppercase;
    font-size: 11px !important;
    letter-spacing: 0.05em;
}

/* Boutons style touche mécanique (keycap) */
.stButton > button[kind="primary"] {
    font-family: var(--mono) !important;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-weight: 700 !important;
    box-shadow: 0 3px 0 #a3520c;
    transition: transform 0.06s ease, box-shadow 0.06s ease;
}
.stButton > button[kind="primary"]:active {
    transform: translateY(2px);
    box-shadow: 0 1px 0 #a3520c;
}
</style>
"""
st.html(AYWEN_CSS)


def style_plotly_aywen(fig: go.Figure, height: int = 360) -> go.Figure:
    """Applique le style industriel papier/encre de aywen.fr aux graphiques Plotly."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#ffffff",
        font=dict(family="IBM Plex Mono, monospace", color="#222222", size=12),
        height=height,
        margin=dict(t=24, b=20, l=20, r=20),
        xaxis=dict(gridcolor="#e5e7eb", linecolor="#c0c0c0", zerolinecolor="#c0c0c0"),
        yaxis=dict(gridcolor="#e5e7eb", linecolor="#c0c0c0", zerolinecolor="#c0c0c0"),
        legend=dict(bgcolor="rgba(255,255,255,0.85)", bordercolor="#c0c0c0", borderwidth=1),
    )
    return fig


def fmt_eur(val: float, decimals: int = 0) -> str:
    if decimals == 0:
        return f"{val:,.0f} €".replace(",", " ")
    return f"{val:,.{decimals}f} €".replace(",", " ")


@st.cache_data(ttl=900, show_spinner="Récupération des cours ETF sur Yahoo Finance...")
def cached_market_data(tickers_tuple: tuple[str, ...], period: str):
    return fetch_market_data(list(tickers_tuple), period=period)


@st.cache_data(ttl=60, show_spinner="Synchronisation des cours en direct...")
def cached_stock_scan(tickers_tuple: tuple[str, ...], horizon_days: int):
    return scan_watchlist(list(tickers_tuple), horizon_days=horizon_days, n_sims=3500)


@st.cache_data(ttl=300, show_spinner=False)
def cached_stock_news(ticker: str):
    return fetch_stock_news(ticker, limit=5)


@st.cache_data(ttl=60, show_spinner=False)
def cached_live_quotes(tickers_tuple: tuple[str, ...]):
    _, latest, _ = fetch_market_data(list(tickers_tuple), period="5d")
    return latest


# --- Initialisation de l'état ---
if "portfolio" not in st.session_state:
    st.session_state.portfolio = load_portfolio()
if "journal" not in st.session_state:
    st.session_state.journal = load_journal()

# --- Barre latérale : Configuration & Édition (lisible, sans tableau coupé) ---
with st.sidebar:
    st.html('<span class="dymo">01 // MON PORTEFEUILLE ETF</span>')
    st.caption("Indique combien de parts tu possèdes (0 si tu débutes) et ton objectif en %.")

    updated_holdings: list[dict[str, object]] = []
    remove_idx: int | None = None

    for idx, h in enumerate(st.session_state.portfolio["holdings"]):
        t_code = str(h.get("ticker", "")).strip().upper()
        t_name = str(h.get("name", t_code))
        t_cat = str(h.get("category", "ETF"))
        logo = html.escape(get_logo_url(t_code))

        with st.container(border=True):
            head_l, head_r = st.columns([4.5, 1.0], vertical_alignment="center")
            with head_l:
                st.html(
                    f"""
                    <div style="display:flex; align-items:center; gap:8px;">
                        <img src="{logo}" alt="{html.escape(t_code)}" style="width:20px; height:20px; background:#fff; padding:1px; border:1px solid #d5d8dc; object-fit:contain;" />
                        <div style="line-height:1.2;">
                            <div style="font-family:var(--mono); font-weight:700; font-size:12px;">{html.escape(t_code)}</div>
                            <div style="font-size:11px; color:#555555;">{html.escape(t_name)}</div>
                        </div>
                    </div>
                    """
                )
            with head_r:
                if len(st.session_state.portfolio["holdings"]) > 1:
                    if st.button("", icon=":material/close:", key=f"rm_etf_{idx}_{t_code}", help="Retirer cet ETF"):
                        remove_idx = idx

            c_sh, c_tg = st.columns(2)
            with c_sh:
                new_shares = st.number_input(
                    "Parts",
                    min_value=0.0,
                    value=float(h.get("shares", 0.0)),
                    step=1.0,
                    format="%.2f",
                    key=f"sh_{idx}_{t_code}",
                )
            with c_tg:
                new_target = st.number_input(
                    "Cible (%)",
                    min_value=0.0,
                    max_value=100.0,
                    value=float(h.get("target_weight", 0.0)),
                    step=5.0,
                    format="%.0f",
                    key=f"tg_{idx}_{t_code}",
                )

            updated_holdings.append(
                {
                    "ticker": t_code,
                    "name": t_name,
                    "category": t_cat,
                    "shares": float(new_shares),
                    "target_weight": float(new_target),
                }
            )

    if remove_idx is not None:
        st.session_state.portfolio["holdings"].pop(remove_idx)
        save_portfolio(st.session_state.portfolio)
        st.rerun()

    col_save, col_reset = st.columns(2)
    with col_save:
        if st.button("Sauvegarder", icon=":material/save:", width="stretch", type="primary"):
            st.session_state.portfolio["holdings"] = updated_holdings
            save_portfolio(st.session_state.portfolio)
            st.toast("Portefeuille sauvegardé !", icon=":material/check_circle:")
            st.rerun()

    with col_reset:
        if st.button("Remettre à 0", icon=":material/restart_alt:", width="stretch"):
            st.session_state.portfolio = load_portfolio()
            for item in st.session_state.portfolio["holdings"]:
                item["shares"] = 0.0
            save_portfolio(st.session_state.portfolio)
            st.toast("Toutes les parts remises à 0", icon=":material/restart_alt:")
            st.rerun()

    with st.expander("Ajouter un ETF", icon=":material/add:"):
        add_ticker = st.text_input("Ticker Yahoo", placeholder="Ex: WPEA.PA", key="add_etf_ticker")
        add_name = st.text_input("Nom lisible", placeholder="Ex: iShares MSCI World PEA", key="add_etf_name")
        add_target = st.number_input("Cible (%)", min_value=0.0, max_value=100.0, value=10.0, step=5.0, key="add_etf_target")
        if st.button("Ajouter à la liste", icon=":material/add_circle:", width="stretch"):
            t_clean = add_ticker.strip().upper()
            if t_clean:
                st.session_state.portfolio["holdings"].append(
                    {
                        "ticker": t_clean,
                        "name": add_name.strip() or t_clean,
                        "category": "ETF",
                        "shares": 0.0,
                        "target_weight": float(add_target),
                    }
                )
                save_portfolio(st.session_state.portfolio)
                st.toast(f"{t_clean} ajouté !", icon=":material/check_circle:")
                st.rerun()

    st.space("small")
    st.html('<span class="dymo">02 // PARAMÈTRES</span>')
    period_label = st.segmented_control(
        "Historique d'analyse",
        options=["1 an", "3 ans", "5 ans"],
        default="3 ans",
        selection_mode="single",
    ) or "3 ans"
    period_map = {"1 an": "1y", "3 ans": "3y", "5 ans": "5y"}
    period = period_map[period_label]

    risk_free_pct = st.slider(
        "Taux sans risque (%)",
        min_value=0.0,
        max_value=6.0,
        value=3.0,
        step=0.25,
        help="Utilisé pour le ratio de Sharpe (ex: Livret A / taux BCE).",
    )
    risk_free_rate = risk_free_pct / 100.0

    max_weight_pct = st.slider(
        "Plafond par ETF (optimisation %)",
        min_value=25,
        max_value=100,
        value=60,
        step=5,
        help="Empêche l'optimiseur de tout concentrer sur un seul ETF.",
    )

    if st.button("Actualiser les prix", icon=":material/refresh:", width="stretch"):
        cached_market_data.clear()
        cached_stock_scan.clear()
        st.rerun()

# --- Chargement des données ---
holdings = st.session_state.portfolio.get("holdings", [])
if not holdings:
    st.warning("Ajoute au moins un ETF dans la barre latérale pour démarrer.")
    st.stop()

tickers = [h["ticker"].strip().upper() for h in holdings if h.get("ticker")]
prices_df, latest_prices, missing_tickers = cached_market_data(tuple(tickers), period)

if missing_tickers:
    st.warning(
        f"Impossible de récupérer les données pour : **{', '.join(missing_tickers)}**. "
        "Vérifie le ticker Yahoo Finance (ex. `.PA` pour Euronext Paris, `.DE` pour Xetra)."
    )

valid_holdings = [h for h in holdings if h["ticker"].strip().upper() in latest_prices]
if not valid_holdings or prices_df.empty:
    st.error("Aucune donnée de marché disponible pour les tickers configurés.")
    st.stop()

# --- Construction du tableau de positions ---
rows = []
for h in valid_holdings:
    t = h["ticker"].strip().upper()
    price = latest_prices[t]
    shares = float(h.get("shares", 0.0))
    val = shares * price
    rows.append(
        {
            "Logo": get_logo_url(t),
            "Ticker": t,
            "Nom": h.get("name", t),
            "Catégorie": h.get("category", "ETF"),
            "Enveloppe": "PEA" if is_pea_eligible(t) else "CTO",
            "Parts": shares,
            "Prix (€)": round(price, 2),
            "Valeur (€)": round(val, 2),
            "Poids cible (%)": float(h.get("target_weight", 0.0)),
        }
    )

pos_df = pd.DataFrame(rows)
total_value = float(pos_df["Valeur (€)"].sum())
pos_df["Poids actuel (%)"] = np.round(pos_df["Valeur (€)"] / total_value * 100.0, 2) if total_value > 0 else 0.0

target_sum = float(pos_df["Poids cible (%)"].sum())
norm_target_pct = (
    pos_df["Poids cible (%)"] / target_sum * 100.0 if target_sum > 0 else np.ones(len(pos_df)) * (100.0 / len(pos_df))
)
pos_df["Écart (%)"] = np.round(pos_df["Poids actuel (%)"] - norm_target_pct, 2)

ordered_tickers = list(pos_df["Ticker"])
prices_aligned = prices_df[ordered_tickers].dropna()
daily_returns = prices_aligned.pct_change().dropna()

w_current = (pos_df["Valeur (€)"].values / total_value) if total_value > 0 else np.ones(len(pos_df)) / len(pos_df)
w_target = norm_target_pct.values / 100.0

opt = optimize_portfolios(
    prices_aligned,
    risk_free_rate=risk_free_rate,
    max_weight=max_weight_pct / 100.0,
)

current_port_returns = (daily_returns * w_current).sum(axis=1)
current_metrics = compute_series_metrics(current_port_returns, risk_free_rate=risk_free_rate)

# --- En-tête supérieur façon aywen.fr ---
pea_count = int((pos_df["Enveloppe"] == "PEA").sum())
cto_count = int((pos_df["Enveloppe"] == "CTO").sum())

st.html(
    f"""
    <div class="aywen-topbar">
        <div class="aywen-brand">
            <span class="aywen-brand-mark">ETF.DESK</span>
            <span class="aywen-brand-sub">Trade Republic DCA // Markowitz // Probabilités</span>
        </div>
        <div class="aywen-status-strip">
            <span class="dymo">VALEUR {fmt_eur(total_value)}</span>
            <span class="dymo-orange">SHARPE {current_metrics['sharpe']:.2f}</span>
            <span class="dymo">PEA {pea_count} · CTO {cto_count}</span>
        </div>
    </div>
    """
)

# --- Onglets principaux (Actions en direct en 1er !) ---
tab_stocks, tab_journal, tab_tr_dca, tab_guide, tab_overview, tab_opt, tab_backtest = st.tabs(
    [
        ":material/radar: Actions en direct",
        ":material/receipt_long: Mon Carnet (Gains)",
        ":material/bolt: DCA Trade Republic",
        ":material/school: Guide Débutant",
        ":material/pie_chart: Vue ETF",
        ":material/tune: Markowitz",
        ":material/show_chart: Backtest",
    ]
)

# ==============================================================================
# TAB 1 : ACTIONS EN DIRECT — QUAND ACHETER / CONSERVER / RETIRER
# ==============================================================================
with tab_stocks:
    top_l, top_r = st.columns([2.2, 1.0], vertical_alignment="bottom")
    with top_l:
        pack_choice = st.segmented_control(
            "Choisis un pack d'entreprises (ou Personnalisé)",
            options=[*STOCK_PACKS.keys(), "Personnalisé"],
            default="Tech US",
            selection_mode="single",
        ) or "Tech US"
    with top_r:
        auto_live = st.toggle(
            "Mode temps réel (MAJ auto 60s)",
            value=True,
            help="Rafraîchit automatiquement les prix et signaux toutes les 60 secondes sans recharger toute la page.",
        )

    c_wl, c_hor = st.columns([2.2, 1.0], vertical_alignment="bottom")
    with c_wl:
        if pack_choice == "Personnalisé":
            watchlist_str = st.text_input(
                "Entre tes entreprises (tickers Yahoo Finance séparés par des virgules)",
                value=", ".join(DEFAULT_WATCHLIST),
                help="Ex: AAPL (Apple), NVDA (Nvidia), MC.PA (LVMH), AIR.PA (Airbus), TTE.PA (TotalEnergies), AI.PA (Air Liquide)",
            )
            parsed_tickers = [t.strip().upper() for t in watchlist_str.split(",") if t.strip()]
        else:
            parsed_tickers = STOCK_PACKS[pack_choice]
            st.caption(f"Entreprises suivies dans **{pack_choice}** : `{' · '.join(parsed_tickers)}`")
    with c_hor:
        horizon_label = st.selectbox(
            "Horizon d'analyse",
            options=["1 mois (21j)", "3 mois (63j)", "6 mois (126j)", "1 an (252j)"],
            index=1,
            key="stock_horizon_sel",
        )
    horizon_map = {"1 mois (21j)": 21, "3 mois (63j)": 63, "6 mois (126j)": 126, "1 an (252j)": 252}
    horizon_days = horizon_map[horizon_label]

    def _render_live_stocks_body(tickers_list: list[str], h_days: int, h_label: str) -> None:
        if not tickers_list:
            st.info("Entre au moins un ticker d'entreprise (ex: `AAPL, NVDA, MC.PA`).")
            return

        scan_df, stock_results, missing_stocks = cached_stock_scan(tuple(tickers_list), h_days)

        if missing_stocks:
            st.warning(f"Tickers introuvables : **{', '.join(missing_stocks)}**")

        if scan_df.empty:
            st.error("Aucune action valide trouvée. Vérifie les tickers saisis.")
            return

        first_res = next(iter(stock_results.values()))
        st.html(
            f"""
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin:4px 0 12px 0;">
                <span class="dymo">CONNECTÉ // FLUX DE MARCHÉ YAHOO FINANCE</span>
                <span class="dymo-orange">DERNIÈRE SYNCHRO : {first_res['updated_at']}</span>
            </div>
            """
        )

        # Tableau classement rapide avec logos
        st.dataframe(
            scan_df,
            width="stretch",
            hide_index=True,
            column_config={
                "Logo": st.column_config.ImageColumn("", width="small"),
                "Prob. hausse (%)": st.column_config.ProgressColumn(
                    "Prob. hausse (%)",
                    min_value=0,
                    max_value=100,
                    format="%.1f %%",
                ),
                "Jour (%)": st.column_config.NumberColumn("Jour (%)", format="%+.2f %%"),
            },
        )

        st.space("small")
        selected_ticker = st.selectbox(
            "Sélectionne une entreprise pour voir son graphique et quand acheter / retirer",
            options=list(scan_df["Ticker"]),
            key="selected_live_stock",
        )
        detail = stock_results[selected_ticker]
        cur = detail["currency"]
        curr_p = detail["current_price"]
        day_chg = detail["day_change_pct"]
        day_sign = "+" if day_chg >= 0 else ""

        # Couleur badge verdict
        sig_bg = "#10ac84" if detail["action_color"] == "green" else ("#e47b1a" if detail["action_color"] == "orange" else "#d63031")
        buy_diff = (detail["buy_zone_price"] / curr_p - 1.0) * 100.0
        tp_diff = (detail["take_profit_price"] / curr_p - 1.0) * 100.0
        sl_diff = (detail["stop_loss_price"] / curr_p - 1.0) * 100.0

        # --- BENTO ACTIONS : Carte Ardoise (Verdict) + Boîtier Alu (Niveaux Achat / Retrait / Stop) ---
        s_left, s_right = st.columns([1.1, 1.15], gap="medium")

        with s_left:
            pe_val = detail["pe_ratio"]
            if pe_val is None:
                pe_txt = "N/A"
            elif pe_val < 16:
                pe_txt = f"{pe_val:.0f}× (Pas chère)"
            elif pe_val <= 30:
                pe_txt = f"{pe_val:.0f}× (Correct)"
            else:
                pe_txt = f"{pe_val:.0f}× (Chère)"

            vol_val = detail["ann_volatility_pct"]
            risk_label = "Calme" if vol_val < 22 else ("Modéré" if vol_val <= 36 else "Sportif")
            rsi_val = detail["rsi14"]
            rsi_human = "Rebond possible" if rsi_val < 35 else ("Surchauffe" if rsi_val > 70 else "Sain")

            div_txt = f"{detail['dividend_yield_pct']:.2f} %" if detail["dividend_yield_pct"] is not None else "0 %"
            st.html(
                f"""
                <div class="card-slab">
                    <div>
                        <div class="lanyard-slot"></div>
                        <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
                            <div style="display:flex; align-items:center; gap:10px;">
                                <img src="{html.escape(detail['logo_url'])}" alt="{html.escape(detail['ticker'])}" style="width:30px; height:30px; background:#ffffff; padding:3px; object-fit:contain; border:1px solid #222222;" />
                                <span class="dymo-light">{html.escape(detail['ticker'])} · {detail['envelope']} · RISQUE {risk_label.upper()}</span>
                            </div>
                            <span style="background:{sig_bg}; color:#ffffff; font-weight:700; font-size:11px; padding:3px 9px; letter-spacing:0.06em;">
                                {html.escape(detail['action_signal'])}
                            </span>
                        </div>
                        <div class="slab-big">{curr_p:.2f} {cur} <span style="font-size:16px; color:#ffa133;">({day_sign}{day_chg:.2f}%)</span></div>
                        <div class="slab-muted" style="margin-top:6px;">
                            <strong>{html.escape(detail['name'])}</strong><br>
                            {html.escape(detail['action_reason'])}
                        </div>
                    </div>
                    <div class="slab-meta-grid">
                        <div>
                            <div class="slab-meta-label">Prob. hausse ({h_label.split()[0]} {h_label.split()[1]})</div>
                            <div class="slab-meta-val">{detail['composite_prob_up']:.1f} %</div>
                        </div>
                        <div>
                            <div class="slab-meta-label">Température (RSI)</div>
                            <div class="slab-meta-val">{rsi_val:.0f} · {rsi_human}</div>
                        </div>
                        <div>
                            <div class="slab-meta-label">Prix entreprise (PER)</div>
                            <div class="slab-meta-val">{pe_txt}</div>
                        </div>
                        <div>
                            <div class="slab-meta-label">Dividende / an</div>
                            <div class="slab-meta-val">{div_txt}</div>
                        </div>
                    </div>
                </div>
                """
            )

        with s_right:
            st.html(
                f"""
                <div class="card-device">
                    <div class="screw tl"></div>
                    <div class="screw tr"></div>
                    <div class="screw bl"></div>
                    <div class="screw br"></div>
                    <div>
                        <span class="dymo">REPÈRES VISUELS // QUAND ENTRER &amp; QUAND RETIRER</span>
                        <div class="device-screen">
                            <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:10px;">
                                <div>
                                    <div class="device-screen-title">1. QUAND ACHETER</div>
                                    <div class="device-screen-val" style="color:#2ecc71;">{detail['buy_zone_price']:.2f} {cur}</div>
                                    <div class="device-screen-sub">Zone support ({buy_diff:+.1f}%)</div>
                                </div>
                                <div>
                                    <div class="device-screen-title">2. PRENDRE PROFITS</div>
                                    <div class="device-screen-val" style="color:#ffa133;">{detail['take_profit_price']:.2f} {cur}</div>
                                    <div class="device-screen-sub">Objectif ({tp_diff:+.1f}%)</div>
                                </div>
                                <div>
                                    <div class="device-screen-title">3. SEUIL STOP</div>
                                    <div class="device-screen-val" style="color:#ff6b6b;">{detail['stop_loss_price']:.2f} {cur}</div>
                                    <div class="device-screen-sub">Alerte baisse ({sl_diff:+.1f}%)</div>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div style="font-size:12px; line-height:1.5; color:#222222;">
                        <strong>Comment utiliser ces 3 chiffres sur Trade Republic :</strong><br>
                        • <strong>Entrer :</strong> programme un <strong>Plan DCA (0 €)</strong> ou place un <strong>ordre Limite</strong> près de <strong>{detail['buy_zone_price']:.2f} {cur}</strong>.<br>
                        • <strong>Retirer / sécuriser :</strong> quand le prix atteint <strong>{detail['take_profit_price']:.2f} {cur}</strong>, vends 25–50 % pour encaisser tes gains.<br>
                        • <strong>Protéger :</strong> si le cours casse <strong>{detail['stop_loss_price']:.2f} {cur}</strong>, réévalue ta position (ou place un ordre Stop).
                    </div>
                </div>
                """
            )

        st.space("small")

        # --- GRAPHIQUE INTERACTIF 6 MOIS : COURS + ZONES ACHAT / PRISE DE PROFITS / STOP ---
        st.html(f'<span class="dymo">GRAPHIQUE 6 MOIS // COURS &amp; ZONES D\'ACTION ({html.escape(detail["ticker"])})</span>')
        cdf = detail["chart_df"]
        fig_price = go.Figure()

        # Bande Bollinger discrète
        fig_price.add_trace(
            go.Scatter(
                x=cdf.index,
                y=cdf["BB_upper"],
                mode="lines",
                line=dict(width=0),
                showlegend=False,
                hoverinfo="skip",
            )
        )
        fig_price.add_trace(
            go.Scatter(
                x=cdf.index,
                y=cdf["BB_lower"],
                mode="lines",
                line=dict(width=0),
                fill="tonexty",
                fillcolor="rgba(192, 192, 192, 0.25)",
                name="Canal volatilité (Bollinger)",
            )
        )
        # Moyennes mobiles
        fig_price.add_trace(
            go.Scatter(
                x=cdf.index,
                y=cdf["SMA50"],
                mode="lines",
                name="Moyenne 50j (court/moyen terme)",
                line=dict(color="#6f74b8", width=1.8, dash="dot"),
            )
        )
        fig_price.add_trace(
            go.Scatter(
                x=cdf.index,
                y=cdf["SMA200"],
                mode="lines",
                name="Moyenne 200j (tendance de fond)",
                line=dict(color="#c2b295", width=2),
            )
        )
        # Cours principal
        fig_price.add_trace(
            go.Scatter(
                x=cdf.index,
                y=cdf["Close"],
                mode="lines",
                name=f"Cours {detail['ticker']}",
                line=dict(color="#222222", width=3),
            )
        )

        # Lignes horizontales d'action
        fig_price.add_hline(
            y=detail["take_profit_price"],
            line_dash="dash",
            line_color="#e47b1a",
            annotation_text=f"OBJECTIF PRISE DE PROFITS : {detail['take_profit_price']:.2f} {cur}",
            annotation_position="top left",
        )
        fig_price.add_hline(
            y=detail["buy_zone_price"],
            line_dash="dash",
            line_color="#10ac84",
            annotation_text=f"ZONE D'ACHAT FAVORABLE : {detail['buy_zone_price']:.2f} {cur}",
            annotation_position="bottom left",
        )
        fig_price.add_hline(
            y=detail["stop_loss_price"],
            line_dash="dot",
            line_color="#d63031",
            annotation_text=f"SEUIL STOP / VIGILANCE : {detail['stop_loss_price']:.2f} {cur}",
            annotation_position="bottom right",
        )

        fig_price.update_layout(
            xaxis_title="Date",
            yaxis_title=f"Prix ({cur})" if cur else "Prix",
            legend=dict(orientation="h", yanchor="bottom", y=-0.24, xanchor="center", x=0.5),
        )
        st.plotly_chart(style_plotly_aywen(fig_price, height=400), width="stretch")

        # --- FEUILLE PAPIER PERFORÉ : MODE D'EMPLOI TRADE REPUBLIC + PROJECTION MONTE CARLO ---
        g_left, g_right = st.columns([1.05, 1.15], gap="medium")

        with g_left:
            env_explain = (
                "Action européenne → ouvre ton <strong>PEA</strong> dans Trade Republic (fiscalité 17,2 % après 5 ans)."
                if detail["envelope"] == "PEA"
                else "Action hors Europe → ouvre ton <strong>Compte-Titres (CTO)</strong> dans Trade Republic (fractions dès 1 €)."
            )
            st.html(
                f"""
                <div class="card-paper">
                    <div class="paper-inner">
                        <span class="dymo">MODE D'EMPLOI // TRADE REPUBLIC</span>
                        <div class="paper-row">
                            <div>
                                <div class="paper-ticker">ÉTAPE 1 · ENVELOPPE ({detail['envelope']})</div>
                                <div class="paper-name">{env_explain}</div>
                            </div>
                        </div>
                        <div class="paper-row">
                            <div>
                                <div class="paper-ticker">ÉTAPE 2 · COMMENT ACHETER</div>
                                <div class="paper-name">
                                    • <strong>Option 0 € frais :</strong> crée un Plan d'épargne programmé (ex. 50–100 €/mois) pour lisser ton prix.<br>
                                    • <strong>Option achat ponctuel (1 €) :</strong> passe un <strong>ordre Limite</strong> à <strong>{detail['buy_zone_price']:.2f} {cur}</strong> entre 15h30 et 17h30.
                                </div>
                            </div>
                        </div>
                        <div class="paper-row">
                            <div>
                                <div class="paper-ticker">ÉTAPE 3 · QUAND RETIRER / SÉCURISER</div>
                                <div class="paper-name">
                                    • Si le cours atteint <strong>{detail['take_profit_price']:.2f} {cur}</strong> (<strong>{tp_diff:+.1f} %</strong>), tu peux vendre une partie pour encaisser.<br>
                                    • Ne mets jamais plus de <strong>5–10 %</strong> de ton portefeuille sur une seule entreprise.
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                """
            )

        with g_right:
            st.html(f'<span class="dymo">SIMULATION MONTE CARLO // {h_label.upper()}</span>')
            fan = detail["fan_df"]
            fig_fan = go.Figure()
            fig_fan.add_trace(go.Scatter(x=fan["Jour"], y=fan["P90 (Optimiste)"], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"))
            fig_fan.add_trace(go.Scatter(x=fan["Jour"], y=fan["P10 (Pessimiste)"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(111, 116, 184, 0.22)", name="Zone 80 % (P10–P90)"))
            fig_fan.add_trace(go.Scatter(x=fan["Jour"], y=fan["P75"], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"))
            fig_fan.add_trace(go.Scatter(x=fan["Jour"], y=fan["P25"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(228, 123, 26, 0.25)", name="Zone 50 % (P25–P75)"))
            fig_fan.add_trace(go.Scatter(x=fan["Jour"], y=fan["P50 (Médian)"], mode="lines", line=dict(color="#222222", width=3), name="Scénario médian (P50)"))
            fig_fan.add_hline(y=curr_p, line_dash="dash", line_color="#e47b1a", annotation_text=f"Actuel : {curr_p:.2f}")
            fig_fan.update_layout(xaxis_title="Jours de bourse", yaxis_title=f"Prix ({cur})" if cur else "Prix")
            st.plotly_chart(style_plotly_aywen(fig_fan, height=310), width="stretch")

        # --- SIMULATEUR DÉBUTANT : "SI J'INVESTIS X € AUJOURD'HUI ?" ---
        st.space("small")
        st.html(f'<span class="dymo">SIMULATEUR CONCRET // COMBIEN JE MISE SUR {html.escape(detail["ticker"])} ?</span>')
        sim_c1, sim_c2, sim_c3, sim_c4 = st.columns([1.1, 1.1, 1.0, 1.1], vertical_alignment="bottom")
        with sim_c1:
            total_budget_user = st.number_input(
                "Ton capital total bourse (€)",
                min_value=50.0,
                max_value=500000.0,
                value=1000.0,
                step=100.0,
                key="sim_total_budget",
            )
        with sim_c2:
            stake_eur = st.number_input(
                f"Montant à mettre sur {detail['ticker']} (€)",
                min_value=10.0,
                max_value=100000.0,
                value=100.0,
                step=25.0,
                key="sim_stake_eur",
            )
        with sim_c3:
            trade_mode = st.segmented_control(
                "Type d'enregistrement",
                options=["Test", "Réel"],
                default="Test",
                selection_mode="single",
                key="sim_trade_mode",
            ) or "Test"
        with sim_c4:
            if st.button("Noter dans Mon Carnet", icon=":material/add_circle:", width="stretch", type="primary", key="btn_log_trade"):
                shares_est = stake_eur / curr_p if curr_p > 0 else 0.0
                st.session_state.journal.append(
                    {
                        "date": str(date.today()),
                        "ticker": detail["ticker"],
                        "name": detail["name"],
                        "envelope": detail["envelope"],
                        "mode": trade_mode,
                        "amount_invested": round(float(stake_eur), 2),
                        "buy_price": round(float(curr_p), 2),
                        "shares": round(float(shares_est), 4),
                        "target_price": round(float(detail["take_profit_price"]), 2),
                        "stop_price": round(float(detail["stop_loss_price"]), 2),
                        "currency": cur or "EUR",
                    }
                )
                save_journal(st.session_state.journal)
                st.toast(f"{detail['ticker']} ajouté à Mon Carnet ({trade_mode}) !", icon=":material/check_circle:")

        pct_of_budget = (stake_eur / total_budget_user * 100.0) if total_budget_user > 0 else 0.0
        gain_brut_tp = stake_eur * (detail["take_profit_price"] / curr_p - 1.0)
        tax_rate = 0.172 if detail["envelope"] == "PEA" else 0.30
        gain_net_tp = gain_brut_tp * (1.0 - tax_rate) if gain_brut_tp > 0 else gain_brut_tp
        loss_at_stop = stake_eur * (detail["stop_loss_price"] / curr_p - 1.0)
        shares_bought = stake_eur / curr_p if curr_p > 0 else 0.0

        sm1, sm2, sm3, sm4 = st.columns(4)
        sm1.metric("Parts achetées (fraction)", f"{shares_bought:.3f} part(s)")
        sm2.metric(f"Gain net estimé à l'objectif ({detail['envelope']})", f"+{gain_net_tp:.2f} €", f"{tp_diff:+.1f} % brut")
        sm3.metric("Perte max si seuil Stop touché", f"{loss_at_stop:.2f} €", f"{sl_diff:+.1f} %")
        sm4.metric("Poids dans ton capital", f"{pct_of_budget:.1f} %", "Prudent (≤ 10 %)" if pct_of_budget <= 10.0 else "Élevé (> 10 %)")

        if pct_of_budget > 10.0:
            st.warning(
                f"Conseil débutant : tu mises **{pct_of_budget:.0f} %** de ton capital sur une seule entreprise. "
                f"Pour dormir tranquille, essaie de rester sous **10 %** par entreprise (soit max **{total_budget_user * 0.10:.0f} €** ici).",
                icon=":material/shield:",
            )

        # --- ACTUALITÉS EN DIRECT & FILTRE DE TONALITÉ ---
        st.space("small")
        news_items, news_overall = cached_stock_news(detail["ticker"])
        if news_items:
            tone_badge_bg = "#10ac84" if "positif" in news_overall.lower() else ("#d63031" if "négatif" in news_overall.lower() else "#444444")
            news_rows_html = []
            for item in news_items:
                t_bg = "#10ac84" if item["tone"] == "Positif" else ("#d63031" if item["tone"] == "Négatif" else "#666666")
                title_esc = html.escape(item["title"])
                src_esc = html.escape(item["source"])
                dt_esc = html.escape(item["date"])
                url_esc = html.escape(item["url"])
                link_html = (
                    f'<a href="{url_esc}" target="_blank" rel="noopener noreferrer" '
                    f'style="color:#222222; text-decoration:none; font-weight:600;">{title_esc} ↗</a>'
                    if url_esc
                    else f'<span style="color:#222222; font-weight:600;">{title_esc}</span>'
                )
                news_rows_html.append(
                    f"""
                    <div class="paper-row">
                        <div style="flex:1;">
                            <div style="font-family:var(--sans); font-size:13px; line-height:1.35;">{link_html}</div>
                            <div style="font-size:11px; color:#666666; margin-top:3px;">{src_esc}{(" · " + dt_esc) if dt_esc else ""}</div>
                        </div>
                        <span style="background:{t_bg}; color:#ffffff; font-size:10px; font-weight:700; padding:2px 7px; text-transform:uppercase; white-space:nowrap;">
                            {item["tone"]}
                        </span>
                    </div>
                    """
                )

            st.html(
                f"""
                <div class="card-paper">
                    <div class="paper-inner">
                        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:8px;">
                            <span class="dymo">ACTUALITÉS EN DIRECT // {html.escape(detail["ticker"])}</span>
                            <span style="background:{tone_badge_bg}; color:#ffffff; font-size:11px; font-weight:700; padding:3px 9px; text-transform:uppercase;">
                                TONALITÉ : {html.escape(news_overall)}
                            </span>
                        </div>
                        {"".join(news_rows_html)}
                        <div style="font-size:11px; color:#666666; margin-top:10px;">
                            Astuce débutant : utilise les actualités comme <strong>filtre de sécurité</strong> avant d'acheter (vérifier qu'il n'y a pas de mauvaise surprise en cours).
                        </div>
                    </div>
                </div>
                """
            )
        else:
            st.caption(f"Aucune actualité récente remontée par Yahoo Finance pour {detail['ticker']}.")

        st.caption(
            "Information éducative et statistique uniquement (pas un conseil financier personnalisé). "
            "Les cours Yahoo Finance sont quasi temps réel (délai ~0–15 min selon les bourses)."
        )

    if auto_live:
        @st.fragment(run_every=60)
        def _live_stocks_fragment() -> None:
            _render_live_stocks_body(parsed_tickers, horizon_days, horizon_label)

        _live_stocks_fragment()
    else:
        _render_live_stocks_body(parsed_tickers, horizon_days, horizon_label)

# ==============================================================================
# TAB 2 : MON CARNET (SUIVI DE MES ACHATS & GAINS EN DIRECT)
# ==============================================================================
with tab_journal:
    st.html('<span class="dymo">MON CARNET // SUIVI DE MES ACHATS (RÉEL OU ENTRAÎNEMENT)</span>')
    st.caption(
        "Enregistre ici tes achats faits sur Trade Republic — ou entraîne-toi d'abord en mode 'Test' avec de l'argent fictif "
        "avant de mettre tes vrais euros !"
    )

    journal_entries = st.session_state.journal
    if not journal_entries:
        st.info(
            "Ton carnet est vide pour l'instant. Va dans l'onglet **Actions en direct**, choisis une entreprise "
            "et clique sur **Noter dans Mon Carnet** pour suivre tes gains/pertes en direct !",
            icon=":material/receipt_long:",
        )
    else:
        def _render_journal_live() -> None:
            j_tickers = list({e["ticker"] for e in st.session_state.journal})
            j_latest = cached_live_quotes(tuple(j_tickers))

            j_rows = []
            tot_invested = 0.0
            tot_now = 0.0
            for idx, e in enumerate(st.session_state.journal):
                t = e["ticker"]
                buy_p = float(e["buy_price"])
                live_p = float(j_latest.get(t, buy_p))
                inv = float(e["amount_invested"])
                val_now = inv * (live_p / buy_p) if buy_p > 0 else inv
                pnl_eur = val_now - inv
                pnl_pct = (live_p / buy_p - 1.0) * 100.0 if buy_p > 0 else 0.0
                tp = float(e.get("target_price", buy_p * 1.15))
                sl = float(e.get("stop_price", buy_p * 0.90))

                if live_p >= tp:
                    statut = "OBJECTIF ATTEINT (Prendre profits)"
                elif live_p <= sl:
                    statut = "SEUIL STOP TOUCHÉ (Vérifier)"
                elif pnl_pct >= 0:
                    statut = "En gain"
                else:
                    statut = "En attente"

                tot_invested += inv
                tot_now += val_now
                j_rows.append(
                    {
                        "N°": idx + 1,
                        "Logo": get_logo_url(t),
                        "Date": e["date"],
                        "Mode": e.get("mode", "Test"),
                        "Ticker": t,
                        "Entreprise": e["name"],
                        "Enveloppe": e.get("envelope", "CTO"),
                        "Mis (€)": round(inv, 2),
                        "Prix achat": round(buy_p, 2),
                        "Prix actuel": round(live_p, 2),
                        "Valeur actuelle (€)": round(val_now, 2),
                        "Gain / Perte (€)": round(pnl_eur, 2),
                        "Gain (%)": round(pnl_pct, 2),
                        "Statut": statut,
                    }
                )

            tot_pnl = tot_now - tot_invested
            tot_pnl_pct = (tot_pnl / tot_invested * 100.0) if tot_invested > 0 else 0.0

            jk1, jk2, jk3, jk4 = st.columns(4)
            jk1.metric("Total misé", fmt_eur(tot_invested, 2))
            jk2.metric("Valeur actuelle", fmt_eur(tot_now, 2))
            jk3.metric("Gain / Perte total", f"{tot_pnl:+.2f} €", f"{tot_pnl_pct:+.2f} %")
            jk4.metric("Lignes suivies", f"{len(j_rows)}")

            st.space("small")
            st.dataframe(
                pd.DataFrame(j_rows),
                width="stretch",
                hide_index=True,
                column_config={
                    "Logo": st.column_config.ImageColumn("", width="small"),
                    "Gain (%)": st.column_config.NumberColumn("Gain (%)", format="%+.2f %%"),
                    "Gain / Perte (€)": st.column_config.NumberColumn("Gain / Perte (€)", format="%+.2f €"),
                },
            )

        if auto_live:
            @st.fragment(run_every=60)
            def _live_journal_fragment() -> None:
                _render_journal_live()

            _live_journal_fragment()
        else:
            _render_journal_live()

        jc1, jc2 = st.columns([2.0, 1.0], vertical_alignment="bottom")
        with jc1:
            del_idx = st.selectbox(
                "Supprimer une ligne du carnet",
                options=list(range(len(journal_entries))),
                format_func=lambda i: f"#{i + 1} — {journal_entries[i]['ticker']} ({journal_entries[i]['amount_invested']} € le {journal_entries[i]['date']})",
            )
        with jc2:
            if st.button("Supprimer cette ligne", icon=":material/delete:", width="stretch"):
                st.session_state.journal.pop(del_idx)
                save_journal(st.session_state.journal)
                st.toast("Ligne supprimée", icon=":material/delete:")
                st.rerun()

# ==============================================================================
# TAB 4 : GUIDE DÉBUTANT & LEXIQUE ZÉRO JARGON
# ==============================================================================
with tab_guide:
    st.html('<span class="dymo">PARCOURS // TES 5 ÉTAPES SUR TRADE REPUBLIC</span>')
    st.caption("Coche chaque étape au fur et à mesure pour démarrer proprement sans stress.")

    step1 = st.checkbox("1. Ouvrir mon PEA dans Trade Republic dès la validation du compte (lance le compteur fiscal des 5 ans)", value=False)
    step2 = st.checkbox("2. Garder mon épargne de sécurité (Livret A / LEP) à part — n'investir que de l'argent dont je n'ai pas besoin avant 3–5 ans", value=False)
    step3 = st.checkbox("3. M'entraîner 1 semaine en mode 'Test' dans l'onglet Mon Carnet pour comprendre comment bougent les prix", value=False)
    step4 = st.checkbox("4. Commencer petit : un Plan d'épargne programmé (0 € de frais) ou un petit achat en ordre Limite entre 15h30 et 17h30", value=False)
    step5 = st.checkbox("5. Respecter la règle de sécurité : max 5 à 10 % de mon budget sur une seule entreprise (et le reste en ETF diversifié)", value=False)
    done_steps = sum([step1, step2, step3, step4, step5])
    st.progress(done_steps / 5, text=f"Progression débutant : {done_steps} / 5 étapes validées")

    st.space("small")
    gl, gr = st.columns([1.15, 1.0], gap="medium")

    with gl:
        st.html(
            """
            <div class="card-paper">
                <div class="paper-inner">
                    <span class="dymo">LEXIQUE // ZÉRO JARGON</span>
                    <div class="paper-row">
                        <div>
                            <div class="paper-ticker">PEA vs CTO</div>
                            <div class="paper-name"><strong>PEA</strong> = enveloppe française à fiscalité réduite (17,2 % d'impôt sur les gains après 5 ans) pour les actions européennes &amp; ETF PEA. <strong>CTO</strong> = compte libre pour acheter Apple, Nvidia, etc. (30 % d'impôt sur les gains).</div>
                        </div>
                    </div>
                    <div class="paper-row">
                        <div>
                            <div class="paper-ticker">DCA (Plan programmé 0 €)</div>
                            <div class="paper-name">Investir la même petite somme chaque mois automatiquement (ex. 50 € ou 100 €). Ça évite d'acheter au pire moment et c'est gratuit sur Trade Republic.</div>
                        </div>
                    </div>
                    <div class="paper-row">
                        <div>
                            <div class="paper-ticker">Ordre Limite vs Ordre au Marché</div>
                            <div class="paper-name">Un <strong>ordre Limite</strong> fixe le prix maximum que tu acceptes de payer (recommandé !). L'ordre au marché achète immédiatement à n'importe quel prix.</div>
                        </div>
                    </div>
                    <div class="paper-row">
                        <div>
                            <div class="paper-ticker">RSI (Température de l'action)</div>
                            <div class="paper-name">Note de 0 à 100. Sous <strong>35</strong> = l'action a beaucoup baissé (rebond possible). Au-dessus de <strong>70</strong> = elle a monté très vite (surchauffe, prudence).</div>
                        </div>
                    </div>
                    <div class="paper-row">
                        <div>
                            <div class="paper-ticker">PER (Est-ce que l'action est chère ?)</div>
                            <div class="paper-name">Combien d'années de bénéfices tu paies pour acheter l'entreprise. Sous 15× = peu chère ; 15–30× = normal ; au-dessus de 30× = entreprise très attendue (ex. IA/Tech).</div>
                        </div>
                    </div>
                    <div class="paper-row">
                        <div>
                            <div class="paper-ticker">Stop-Loss (Seuil de sécurité)</div>
                            <div class="paper-name">Prix plancher en dessous duquel tu te demandes s'il faut vendre pour éviter une grosse perte.</div>
                        </div>
                    </div>
                </div>
            </div>
            """
        )

    with gr:
        st.html(
            """
            <div class="card-kraft">
                <div>
                    <span class="dymo">LES 5 PIÈGES CLASSIQUES À ÉVITER</span><br>
                    <span class="kraft-stamp">RÈGLES DE SURVIE</span>
                    <div style="font-size:12px; line-height:1.65; margin-top:8px;">
                        <strong>1. Tout mettre sur une seule action :</strong> même une grande entreprise peut chuter de -30 %. Garde max 5–10 % par entreprise.<br><br>
                        <strong>2. Acheter quand tout le monde s'emballe (FOMO) :</strong> si une action vient de faire +40 % en 1 mois (RSI &gt; 75), attends une respiration.<br><br>
                        <strong>3. Vendre en panique au premier -5 % :</strong> en bourse, des variations de -5 % à -10 % sont totalement normales.<br><br>
                        <strong>4. Passer des ordres le soir ou le week-end :</strong> les spreads (écarts de prix) sont plus chers. Passe tes ordres entre <strong>15h30 et 17h30</strong>.<br><br>
                        <strong>5. Multiplier les petits ordres manuels à 1 € :</strong> 1 € sur un ordre de 20 €, c'est déjà <strong>-5 % de perte immédiate</strong>. Utilise le Plan programmé (0 €) !
                    </div>
                </div>
            </div>
            """
        )

# ==============================================================================
# TAB 1 : DCA & OPTIMISATIONS TRADE REPUBLIC (STYLE AYWEN.FR)
# ==============================================================================
with tab_tr_dca:
    # Contrôles tactiles en haut
    ctrl1, ctrl2, ctrl3, ctrl4 = st.columns([1.15, 1.15, 1.25, 1.15], vertical_alignment="bottom")
    with ctrl1:
        monthly_deposit = st.number_input(
            "Budget DCA mensuel (€)",
            min_value=10.0,
            max_value=50000.0,
            value=500.0,
            step=50.0,
        )
    with ctrl2:
        freq_label = st.segmented_control(
            "Fréquence plan TR (0 €)",
            options=["1×/mois", "2×/mois", "Hebdo"],
            default="1×/mois",
            selection_mode="single",
        ) or "1×/mois"
    with ctrl3:
        target_mode = st.selectbox(
            "Stratégie de rééquilibrage",
            options=[
                "Mes cibles manuelles",
                "Optimisé — Max Sharpe",
                "Optimisé — Min Volatilité",
                "Optimisé — Risk Parity",
            ],
        )
    with ctrl4:
        monthly_card_spend = st.number_input(
            "Dépenses carte TR (€/mois)",
            min_value=0.0,
            max_value=5000.0,
            value=800.0,
            step=100.0,
            help="La carte Trade Republic reverse 1 % en Saveback (plafonné à 15 €/mois) dès 50 €/mois de plan programmé.",
        )

    opt_row1, opt_row2, opt_row3 = st.columns([1.2, 1.2, 1.2], vertical_alignment="bottom")
    with opt_row1:
        allow_frac = st.toggle(
            "Fractions de parts (plan programmé TR)",
            value=True,
            help="Active l'investissement exact au centime près (idéal sur les plans programmés Trade Republic).",
        )
    with opt_row2:
        proj_years = st.segmented_control(
            "Horizon de projection",
            options=["5 ans", "10 ans", "20 ans"],
            default="10 ans",
            selection_mode="single",
        ) or "10 ans"
    with opt_row3:
        expected_return_pct = st.slider(
            "Rendement annuel estimé (%)",
            min_value=3.0,
            max_value=12.0,
            value=8.0,
            step=0.5,
            help="Moyenne historique long terme d'un ETF MSCI World ≈ 7–9 %/an (non garanti).",
        )

    freq_div = {"1×/mois": 1, "2×/mois": 2, "Hebdo": 4}[freq_label]
    years_int = {"5 ans": 5, "10 ans": 10, "20 ans": 20}[proj_years]

    if target_mode == "Mes cibles manuelles":
        chosen_targets = dict(zip(pos_df["Ticker"], norm_target_pct))
    elif target_mode == "Optimisé — Max Sharpe":
        chosen_targets = dict(zip(opt["tickers"], opt["max_sharpe"]["weights"] * 100.0))
    elif target_mode == "Optimisé — Min Volatilité":
        chosen_targets = dict(zip(opt["tickers"], opt["min_vol"]["weights"] * 100.0))
    else:
        chosen_targets = dict(zip(opt["tickers"], opt["risk_parity"]["weights"] * 100.0))

    dca_plan, leftover = compute_dca_plan(
        pos_df,
        target_weights_pct=chosen_targets,
        deposit_amount=monthly_deposit,
        allow_fractional=allow_frac,
    )

    active_lines = int((dca_plan["Montant à investir (€)"] > 0).sum())
    proj = compute_trade_republic_projection(
        initial_capital=total_value,
        monthly_dca=monthly_deposit,
        annual_return_rate=expected_return_pct / 100.0,
        years=years_int,
        monthly_card_spend=monthly_card_spend,
        n_lines=max(1, active_lines),
        orders_per_month_freq=freq_div,
    )

    # --- BENTO ROW 1 : Ardoise Charbon (Hero DCA) + Aluminium Brossé (Spread & Timing) ---
    b1_left, b1_right = st.columns([1.05, 1.15], gap="medium")

    with b1_left:
        per_exec = monthly_deposit / freq_div
        st.html(
            f"""
            <div class="card-slab">
                <div>
                    <div class="lanyard-slot"></div>
                    <span class="dymo-light">PLAN DCA // TRADE REPUBLIC</span>
                    <div class="slab-big">{fmt_eur(monthly_deposit, 0)} / mois</div>
                    <div class="slab-muted">
                        Rééquilibrage automatique par achats uniquement (0 vente, 0 frottement fiscal) ·
                        Exécution : <strong>{freq_label}</strong> ({fmt_eur(per_exec, 2)} par passage).
                    </div>
                </div>
                <div class="slab-meta-grid">
                    <div>
                        <div class="slab-meta-label">Frais plan programmé</div>
                        <div class="slab-meta-val">0,00 €</div>
                    </div>
                    <div>
                        <div class="slab-meta-label">Frais économisés ({years_int} ans)</div>
                        <div class="slab-meta-val">+{fmt_eur(proj['fees_saved_total'], 0)}</div>
                    </div>
                    <div>
                        <div class="slab-meta-label">Saveback 1 % / mois</div>
                        <div class="slab-meta-val">+{fmt_eur(proj['saveback_monthly'], 2)}</div>
                    </div>
                    <div>
                        <div class="slab-meta-label">Cash résiduel</div>
                        <div class="slab-meta-val">{fmt_eur(leftover, 2)}</div>
                    </div>
                </div>
            </div>
            """
        )

    with b1_right:
        st.html(
            """
            <div class="card-device">
                <div class="screw tl"></div>
                <div class="screw tr"></div>
                <div class="screw bl"></div>
                <div class="screw br"></div>
                <div>
                    <span class="dymo">HARDWARE // OPTIMISATION EXÉCUTION TR</span>
                    <div class="device-screen">
                        <div class="device-screen-title">FENÊTRE DE SPREAD OPTIMAL (HEURE DE PARIS)</div>
                        <div class="device-screen-val">15:30 → 17:30 · LUN–VEN</div>
                        <div class="device-screen-sub">
                            Euronext + Xetra + Wall Street ouverts simultanément : liquidité maximale et spread minimal sur Lang &amp; Schwarz.
                        </div>
                    </div>
                </div>
                <div style="font-size:12px; line-height:1.5; color:#222222;">
                    <strong>Règles d'or Trade Republic :</strong><br>
                    1. Toujours utiliser le <strong>Plan d'épargne (0 €)</strong> plutôt que l'ordre ponctuel (1 €).<br>
                    2. Si tu passes un ordre manuel, mets un <strong>ordre Limite</strong> entre 15h30 et 17h30 (jamais hors séance).<br>
                    3. Active le <strong>Saveback 1 %</strong> sur ton ETF cœur (ex. MSCI World) dès 50 €/mois de plan.
                </div>
            </div>
            """
        )

    st.space("small")

    # --- BENTO ROW 2 : Feuille Papier Perforé (Ordres à programmer) + Kraft (PEA) + Ticket (Saveback/Projection) ---
    b2_left, b2_right = st.columns([1.25, 1.0], gap="medium")

    with b2_left:
        # Construire les lignes de la feuille papier perforé
        paper_rows_html = []
        env_map = dict(zip(pos_df["Ticker"], pos_df["Enveloppe"]))
        for _, row in dca_plan.iterrows():
            amt = float(row["Montant à investir (€)"])
            amt_per_exec = amt / freq_div
            shares_buy = float(row["Parts à acheter"])
            ticker_str = html.escape(str(row["Ticker"]))
            name_str = html.escape(str(row["Nom"]))
            env = env_map.get(str(row["Ticker"]), "CTO")
            tag_cls = "tag-pea" if env == "PEA" else "tag-cto"
            new_w = float(row["Nouveau poids (%)"])
            tgt_w = float(row["Poids cible (%)"])

            if amt > 0:
                shares_txt = (
                    f"{shares_buy:.4f} part(s) · {fmt_eur(amt_per_exec, 2)} / passage"
                    if allow_frac
                    else f"{int(shares_buy)} part(s) entière(s)"
                )
                amount_display = fmt_eur(amt, 2)
            else:
                shares_txt = "Déjà surpondéré — 0 € ce mois-ci"
                amount_display = "0,00 €"

            logo_etf = html.escape(get_logo_url(str(row["Ticker"])))
            paper_rows_html.append(
                f"""
                <div class="paper-row">
                    <div style="display:flex; align-items:center; gap:10px;">
                        <img src="{logo_etf}" alt="{ticker_str}" style="width:24px; height:24px; background:#ffffff; padding:2px; border:1px solid #d5d8dc; object-fit:contain;" />
                        <div>
                            <div class="paper-ticker">{ticker_str} <span class="{tag_cls}">{env}</span></div>
                            <div class="paper-name">{name_str} · Cible {tgt_w:.1f}% → Après achat {new_w:.1f}%</div>
                        </div>
                    </div>
                    <div>
                        <div class="paper-amount">{amount_display}</div>
                        <div class="paper-shares">{shares_txt}</div>
                    </div>
                </div>
                """
            )

        st.html(
            f"""
            <div class="card-paper">
                <div class="paper-inner">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                        <span class="dymo">ORDRES À PROGRAMMER // TRADE REPUBLIC</span>
                        <span style="font-size:11px; color:#555;">FRÉQ. {freq_label.upper()}</span>
                    </div>
                    {"".join(paper_rows_html)}
                </div>
            </div>
            """
        )

    with b2_right:
        # Carte Kraft (Fiscalité PEA vs CTO)
        pea_tickers = [t for t, e in env_map.items() if e == "PEA"]
        cto_tickers = [t for t, e in env_map.items() if e == "CTO"]
        pea_list_str = ", ".join(pea_tickers) if pea_tickers else "Aucun"
        cto_list_str = ", ".join(cto_tickers) if cto_tickers else "Aucun"

        st.html(
            f"""
            <div class="card-kraft">
                <div>
                    <span class="dymo">FISCALITÉ // PEA vs CTO</span><br>
                    <span class="kraft-stamp">GAIN FISCAL +{fmt_eur(proj['tax_saved_pea'], 0)}</span>
                    <div class="kraft-big">{fmt_eur(proj['final_net_pea'], 0)} net PEA</div>
                    <div style="font-size:12px; margin-top:4px;">
                        vs <strong>{fmt_eur(proj['final_net_cto'], 0)}</strong> net en CTO (Flat Tax 30 %) sur {years_int} ans.
                    </div>
                </div>
                <div style="font-size:11px; margin-top:12px; padding-top:8px; border-top:1px solid rgba(43,47,58,0.25);">
                    <strong>À placer en PEA (17,2 % après 5 ans) :</strong> {html.escape(pea_list_str)}<br>
                    <strong>En CTO uniquement :</strong> {html.escape(cto_list_str)}
                </div>
            </div>
            """
        )

        st.space("small")

        # Ticket Blueprint Lavande (Saveback + Bonus Optimisation)
        st.html(
            f"""
            <div class="card-ticket">
                <div>
                    <span class="dymo">BONUS // SAVEBACK + 0 € FRAIS</span>
                    <div class="ticket-big" style="margin-top:10px;">+{fmt_eur(proj['bonus_vs_manual'], 0)}</div>
                    <div style="font-size:12px;">
                        de capital supplémentaire en {years_int} ans grâce au plan 0 € + Saveback 1 % composé.
                    </div>
                </div>
                <div class="ticket-divider"></div>
                <div style="display:flex; justify-content:space-between; font-size:11px;">
                    <span>SAVEBACK CUMULÉ : <strong>{fmt_eur(proj['saveback_total'], 0)}</strong></span>
                    <span>VERSÉ : <strong>{fmt_eur(proj['total_contributed'], 0)}</strong></span>
                </div>
            </div>
            """
        )

    st.space("small")

    # --- Graphique de projection composée PEA vs CTO ---
    st.html('<span class="dymo">PROJECTION COMPOSÉE // NETTE D\'IMPÔTS</span>')
    tl = proj["timeline_df"]
    fig_proj = go.Figure()
    fig_proj.add_trace(
        go.Scatter(
            x=tl["Année"],
            y=tl["Net PEA (17,2 %)"],
            mode="lines+markers",
            name="Net PEA optimisé (17,2 %)",
            line=dict(color="#e47b1a", width=3),
        )
    )
    fig_proj.add_trace(
        go.Scatter(
            x=tl["Année"],
            y=tl["Net CTO (30 %)"],
            mode="lines+markers",
            name="Net CTO (30 % Flat Tax)",
            line=dict(color="#6f74b8", width=2.5, dash="dot"),
        )
    )
    fig_proj.add_trace(
        go.Scatter(
            x=tl["Année"],
            y=tl["Versé de ta poche (€)"],
            mode="lines",
            name="Versé de ta poche",
            line=dict(color="#222222", width=2, dash="dash"),
            fill="tozeroy",
            fillcolor="rgba(34, 34, 34, 0.06)",
        )
    )
    fig_proj.update_layout(xaxis_title="Années", yaxis_title="Capital (€)")
    st.plotly_chart(style_plotly_aywen(fig_proj, height=340), width="stretch")

    with st.expander("Voir le tableau détaillé DCA & l'option rééquilibrage complet (achats + ventes)", icon=":material/table_chart:"):
        st.dataframe(dca_plan, width="stretch", hide_index=True)
        st.caption("Rééquilibrage complet (si tu souhaites aussi vendre les lignes surpondérées) :")
        full_reb = compute_full_rebalance(pos_df, chosen_targets, deposit_amount=monthly_deposit)
        st.dataframe(full_reb, width="stretch", hide_index=True)

# ==============================================================================
# TAB 2 : VUE D'ENSEMBLE
# ==============================================================================
with tab_overview:
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Valeur totale", fmt_eur(total_value, 2))
    k2.metric(f"Rendement ({period_label} CAGR)", f"{current_metrics['cagr'] * 100:.2f} %")
    k3.metric("Volatilité annuelle", f"{current_metrics['volatility'] * 100:.2f} %")
    k4.metric("Ratio de Sharpe", f"{current_metrics['sharpe']:.2f}")
    k5.metric("Pire baisse (Drawdown)", f"{current_metrics['max_drawdown'] * 100:.2f} %")

    st.space("small")
    col_left, col_right = st.columns([1.05, 1.0], gap="medium")

    with col_left:
        st.html('<span class="dymo">RÉPARTITION ACTUELLE</span>')
        if total_value > 0:
            fig_pie = px.pie(
                pos_df,
                values="Valeur (€)",
                names="Nom",
                hole=0.52,
                color_discrete_sequence=["#222222", "#e47b1a", "#6f74b8", "#c2b295", "#ffa133", "#666666"],
            )
            fig_pie.update_traces(textposition="inside", textinfo="percent+label")
            fig_pie.update_layout(showlegend=False)
            st.plotly_chart(style_plotly_aywen(fig_pie, height=340), width="stretch")
        else:
            st.info("Renseigne un nombre de parts > 0 pour voir la répartition actuelle.")

    with col_right:
        st.html('<span class="dymo">ACTUEL vs CIBLE (%)</span>')
        comp_df = pd.DataFrame(
            {
                "ETF": pos_df["Ticker"],
                "Actuel (%)": pos_df["Poids actuel (%)"],
                "Cible (%)": np.round(norm_target_pct, 2),
            }
        ).melt(id_vars="ETF", var_name="Type", value_name="Poids (%)")

        fig_bar = px.bar(
            comp_df,
            x="ETF",
            y="Poids (%)",
            color="Type",
            barmode="group",
            color_discrete_map={"Actuel (%)": "#222222", "Cible (%)": "#e47b1a"},
        )
        st.plotly_chart(style_plotly_aywen(fig_bar, height=340), width="stretch")

    st.html('<span class="dymo">DÉTAIL DES POSITIONS</span>')
    st.dataframe(
        pos_df[
            ["Logo", "Ticker", "Nom", "Enveloppe", "Catégorie", "Parts", "Prix (€)", "Valeur (€)", "Poids actuel (%)", "Poids cible (%)", "Écart (%)"]
        ],
        width="stretch",
        hide_index=True,
        column_config={"Logo": st.column_config.ImageColumn("", width="small")},
    )

# ==============================================================================
# TAB 3 : OPTIMISATION (MARKOWITZ)
# ==============================================================================
with tab_opt:
    st.html('<span class="dymo">FRONTIÈRE EFFICIENTE // MARKOWITZ & RISK PARITY</span>')
    st.caption(f"Calculé sur l'historique de {period_label} (taux sans risque {risk_free_pct:.2f} %, plafond {max_weight_pct} % par ETF).")

    curr_stats = compute_portfolio_stats(w_current, opt["mean_returns"], opt["cov_matrix"], risk_free_rate)
    tgt_stats = compute_portfolio_stats(w_target, opt["mean_returns"], opt["cov_matrix"], risk_free_rate)

    fig_ef = go.Figure()
    fig_ef.add_trace(
        go.Scatter(
            x=[v * 100 for v in opt["frontier"]["volatility"]],
            y=[r * 100 for r in opt["frontier"]["return"]],
            mode="lines",
            name="Frontière efficiente",
            line=dict(color="#222222", width=3),
        )
    )

    points = [
        ("Portefeuille actuel", curr_stats, "#d63031", "circle"),
        ("Cibles manuelles", tgt_stats, "#ffa133", "diamond"),
        ("Max Sharpe (Optimal)", opt["max_sharpe"]["stats"], "#e47b1a", "star"),
        ("Min Volatilité", opt["min_vol"]["stats"], "#6f74b8", "square"),
        ("Risk Parity", opt["risk_parity"]["stats"], "#2b2f3a", "triangle-up"),
    ]
    for label, stats, color, symbol in points:
        fig_ef.add_trace(
            go.Scatter(
                x=[stats["volatility"] * 100],
                y=[stats["return"] * 100],
                mode="markers+text",
                name=label,
                text=[label],
                textposition="top center",
                marker=dict(size=14, color=color, symbol=symbol, line=dict(width=1.5, color="#ffffff")),
            )
        )

    fig_ef.update_layout(
        xaxis_title="Volatilité annuelle / Risque (%)",
        yaxis_title="Rendement annuel espéré (%)",
        legend=dict(orientation="h", yanchor="bottom", y=-0.26, xanchor="center", x=0.5),
    )
    st.plotly_chart(style_plotly_aywen(fig_ef, height=420), width="stretch")

    st.html('<span class="dymo">COMPARAISON DES ALLOCATIONS (%)</span>')
    opt_table = pd.DataFrame(
        {
            "Ticker": opt["tickers"],
            "Actuel (%)": np.round(w_current * 100, 1),
            "Ta cible (%)": np.round(w_target * 100, 1),
            "Max Sharpe (%)": np.round(opt["max_sharpe"]["weights"] * 100, 1),
            "Min Volatilité (%)": np.round(opt["min_vol"]["weights"] * 100, 1),
            "Risk Parity (%)": np.round(opt["risk_parity"]["weights"] * 100, 1),
        }
    )
    st.dataframe(opt_table, width="stretch", hide_index=True)

    st.caption("Appliquer un profil optimisé comme nouvelles cibles :")
    b1, b2, b3 = st.columns(3)

    def apply_weights_as_target(weights_arr: np.ndarray, label: str) -> None:
        weight_map = dict(zip(opt["tickers"], np.round(weights_arr * 100.0, 1)))
        for h in st.session_state.portfolio["holdings"]:
            t = h["ticker"].strip().upper()
            if t in weight_map:
                h["target_weight"] = float(weight_map[t])
        save_portfolio(st.session_state.portfolio)
        st.toast(f"Poids '{label}' appliqués", icon=":material/check_circle:")
        st.rerun()

    with b1:
        if st.button("Appliquer Max Sharpe", icon=":material/star:", width="stretch", type="primary"):
            apply_weights_as_target(opt["max_sharpe"]["weights"], "Max Sharpe")
    with b2:
        if st.button("Appliquer Min Volatilité", icon=":material/shield:", width="stretch"):
            apply_weights_as_target(opt["min_vol"]["weights"], "Min Volatilité")
    with b3:
        if st.button("Appliquer Risk Parity", icon=":material/balance:", width="stretch"):
            apply_weights_as_target(opt["risk_parity"]["weights"], "Risk Parity")

# ==============================================================================
# TAB 4 : BACKTEST & CORRÉLATIONS
# ==============================================================================
with tab_backtest:
    st.html(f'<span class="dymo">BACKTEST HISTORIQUE // BASE 10 000 € ({period_label.upper()})</span>')

    ret_curr = (daily_returns * w_current).sum(axis=1)
    ret_tgt = (daily_returns * w_target).sum(axis=1)
    ret_ms = (daily_returns * opt["max_sharpe"]["weights"]).sum(axis=1)
    ret_rp = (daily_returns * opt["risk_parity"]["weights"]).sum(axis=1)

    growth_df = pd.DataFrame(
        {
            "Portefeuille actuel": (1 + ret_curr).cumprod() * 10_000,
            "Ta cible manuelle": (1 + ret_tgt).cumprod() * 10_000,
            "Max Sharpe": (1 + ret_ms).cumprod() * 10_000,
            "Risk Parity": (1 + ret_rp).cumprod() * 10_000,
        }
    )

    fig_growth = px.line(
        growth_df,
        labels={"value": "Valeur (€)", "Date": "Date", "variable": "Stratégie"},
        color_discrete_sequence=["#222222", "#ffa133", "#e47b1a", "#6f74b8"],
    )
    st.plotly_chart(style_plotly_aywen(fig_growth, height=360), width="stretch")

    perf_rows = []
    for name, series in [
        ("Portefeuille actuel", ret_curr),
        ("Ta cible manuelle", ret_tgt),
        ("Max Sharpe", ret_ms),
        ("Risk Parity", ret_rp),
    ]:
        m = compute_series_metrics(series, risk_free_rate=risk_free_rate)
        perf_rows.append(
            {
                "Stratégie": name,
                "Valeur finale (base 10k €)": fmt_eur(float((1 + series).cumprod().iloc[-1] * 10_000), 0),
                "CAGR (%)": f"{m['cagr'] * 100:.2f} %",
                "Volatilité (%)": f"{m['volatility'] * 100:.2f} %",
                "Sharpe": f"{m['sharpe']:.2f}",
                "Drawdown max (%)": f"{m['max_drawdown'] * 100:.2f} %",
            }
        )
    st.dataframe(pd.DataFrame(perf_rows), width="stretch", hide_index=True)

    st.space("small")
    col_dd, col_corr = st.columns(2, gap="medium")

    with col_dd:
        st.html('<span class="dymo">DRAWDOWN HISTORIQUE</span>')
        cum_curr = (1 + ret_curr).cumprod()
        dd_curr = (cum_curr / cum_curr.cummax() - 1) * 100
        fig_dd = px.area(
            x=dd_curr.index,
            y=dd_curr.values,
            labels={"x": "Date", "y": "Drawdown (%)"},
            color_discrete_sequence=["#e47b1a"],
        )
        st.plotly_chart(style_plotly_aywen(fig_dd, height=320), width="stretch")

    with col_corr:
        st.html('<span class="dymo">MATRICE DE CORRÉLATION</span>')
        corr_matrix = daily_returns.corr().round(2)
        fig_corr = px.imshow(
            corr_matrix,
            text_auto=True,
            color_continuous_scale="RdBu_r",
            zmin=-1,
            zmax=1,
            aspect="auto",
        )
        st.plotly_chart(style_plotly_aywen(fig_corr, height=320), width="stretch")
