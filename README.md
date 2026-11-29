# ETF.DESK — Tableau de bord Actions, ETF & DCA Trade Republic

Un tableau de bord web local construit avec **Streamlit** et **Python**, habillé dans une esthétique **bureau industriel / Teenage Engineering**, pour explorer les actions d'entreprises, optimiser un portefeuille ETF et simuler un DCA sur Trade Republic.

> **Avertissement** : Projet personnel et éducatif uniquement. Les calculs, signaux et probabilités statistiques sont basés sur des données historiques (Yahoo Finance) et ne constituent en aucun cas un conseil financier.

## Fonctionnalités

- **Actions en direct (Signaux)** : suivi quasi temps réel (MAJ auto 60s), packs d'entreprises en 1 clic (Tech US, Géants France PEA, IA & Semi-conducteurs, Dividendes), signaux d'entrée/sortie, graphique 6 mois avec zones Achat / Objectif / Stop-Loss, simulation Monte Carlo, simulateur de mise en euros et actualités en direct avec tonalité.
- **Mon Carnet (Gains)** : journal d'achats (mode Test ou Réel) avec suivi automatique des gains/pertes et alertes objectif / stop.
- **DCA Trade Republic** : plan d'épargne programmé (0 € de frais), feuille d'ordres prête à recopier, détection PEA vs CTO, calculateur Saveback 1 % et projection d'intérêts composés nette d'impôts.
- **Guide Débutant** : checklist en 5 étapes, lexique zéro jargon et pièges classiques à éviter.
- **Vue ETF, Optimisation Markowitz & Backtest** : frontière efficiente (Max Sharpe, Min Volatilité, Risk Parity), backtest historique base 10 000 € et matrice de corrélation.

## Installation & Lancement

```bash
git clone https://github.com/Nalock-dot/etf-portfolio-dashboard.git
cd etf-portfolio-dashboard

python -m venv .venv
# Windows PowerShell :
.\.venv\Scripts\Activate.ps1
# macOS / Linux :
# source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

Sous Windows, tu peux aussi simplement double-cliquer sur `lancer.bat` après l'installation.

## Stack technique

- **Interface** : Streamlit + thème personnalisé (`.streamlit/config.toml`)
- **Données de marché & news** : `yfinance`
- **Calculs & optimisation** : `pandas`, `numpy`, `scipy`
- **Graphiques interactifs** : `plotly`
