<div align="center">

<img src="assets/logo.png" alt="trade-craft logo" width="140" />

# Trade-Craft

**Tableau de bord Actions, ETF & DCA Trade Republic — esthétique bureau industriel**

[![Python](https://img.shields.io/badge/Python-3.12+-222222?style=flat-square&logo=python&logoColor=ffa133)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.67+-e47b1a?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Yahoo Finance](https://img.shields.io/badge/Data-Yahoo%20Finance-6f74b8?style=flat-square)](https://finance.yahoo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-444444?style=flat-square)](#)

*Suivi quasi temps réel, signaux d'entrée/sortie, simulateur de mise en euros, journal de gains et optimisation de portefeuille ETF.*

</div>

---

> [!NOTE]
> **Avertissement** — Projet personnel et éducatif uniquement. Les calculs, signaux et probabilités statistiques reposent sur des données historiques (Yahoo Finance) et ne constituent en aucun cas un conseil financier.

---

## Ce que fait `trade-craft`

| Onglet | Fonctionnalités principales |
| :--- | :--- |
| **Actions en direct** | Flux quasi temps réel (**MAJ auto 60s** par défaut), packs en 1 clic (*Tech US*, *Géants France PEA*, *IA & Semi-conducteurs*, *Dividendes*), verdict clair (**Acheter / Conserver / Prendre profits**), graphique 6 mois avec zones **Achat / Objectif / Stop-Loss**, simulation Monte Carlo, simulateur de mise en **€** et **actualités en direct** avec tonalité. |
| **Mon Carnet (Gains)** | Journal d'achats (**Test** ou **Réel**) sauvegardé en local avec calcul automatique de la valeur actuelle, des gains/pertes et alertes objectif/stop toutes les 60s. |
| **DCA Trade Republic** | Plan d'épargne programmé (**0 € de frais**), feuille d'ordres prête à recopier, détection **PEA vs CTO**, bonus **Saveback 1 %** et projection d'intérêts composés nette d'impôts. |
| **Guide Débutant** | Checklist interactive en 5 étapes, lexique zéro jargon (*PEA/CTO, DCA, Ordre Limite, RSI, PER, Stop-Loss*) et les 5 pièges classiques à éviter. |
| **Vue ETF, Markowitz & Backtest** | Répartition actuelle vs cible, frontière efficiente (**Max Sharpe**, **Min Volatilité**, **Risk Parity**), backtest historique base 10 000 € et matrice de corrélation. |

---

## Installation & Lancement

```bash
git clone https://github.com/Nalock-dot/Trade-Craft.git
cd Trade-Craft

python -m venv .venv
```

Active l'environnement virtuel puis installe les dépendances :

```powershell
# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

```bash
# macOS / Linux
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

> Sous Windows, tu peux aussi simplement double-cliquer sur `lancer.bat` après l'installation.

---

## Architecture du projet

```text
trade-craft/
├── app.py                   # Interface Streamlit & design bureau industriel
├── portfolio_engine.py      # Moteur ETF, Markowitz, DCA Trade Republic & carnet
├── stock_probability.py     # Signaux actions, Monte Carlo, niveaux & actualités
├── portfolio.json           # Configuration du portefeuille ETF (parts & cibles)
├── .streamlit/config.toml   # Thème personnalisé (couleurs, polices, bordures)
├── requirements.txt         # Dépendances Python
└── lancer.bat               # Raccourci de lancement Windows
```

---

## Stack technique

- **Interface** : `streamlit` + thème personnalisé (`IBM Plex Mono` & `Inter Tight`)
- **Données de marché & news** : `yfinance`
- **Calculs & optimisation** : `pandas`, `numpy`, `scipy`
- **Graphiques interactifs** : `plotly`
