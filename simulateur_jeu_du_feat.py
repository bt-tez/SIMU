# simulateur_streamlit.py
# Simulateur de monétisation – Le Jeu du Feat
# - Titre sans emoji
# - Boutons d'aide "ⓘ" (sans texte)
# - Switch BRUT/NET (NET = TVA + commissions stores + éventuels frais réseau pub)
# - Détail Weekly/Mensuel/Annuel sous le total abonnements
# - AUCUN COÛT pris en compte

import streamlit as st
from dataclasses import dataclass

# ---------------- PARAMÈTRES ---------------- #

@dataclass
class Params:
    # Base usage
    mau: int
    sessions_per_week: float
    games_per_session: float

    # Ads
    ecpm_banner: float
    ecpm_interstitial: float
    ecpm_rewarded: float
    banner_per_game: float
    interstitial_per_game: float
    rewarded_opt_in_rate: float
    ad_network_fee: float  # fraction (0.00 à 0.20), appliquée seulement en NET

    # Subscriptions (prix TTC)
    price_weekly: float
    price_monthly: float
    price_annual: float
    conv_weekly: float
    conv_monthly: float
    conv_annual: float

    churn_weekly: float
    churn_monthly: float
    churn_annual: float

    # Stores & taxes
    commission_ios: float
    commission_android: float
    vat_rate: float
    ios_share_of_subs: float  # part iOS des abonnés (si mix différent souhaité)

# ---------------- LOGIQUE ---------------- #

def monthly_weeks() -> float:
    return 4.345

def gross_ads_revenue(p: Params):
    """Revenu pubs BRUT (avant taxes/commissions; sans coûts)."""
    weeks = monthly_weeks()
    games_total = p.mau * p.sessions_per_week * p.games_per_session * weeks
    imp_banner = games_total * p.banner_per_game
    imp_inter = games_total * p.interstitial_per_game
    imp_reward = games_total * p.rewarded_opt_in_rate

    rev_banner = (imp_banner / 1000.0) * p.ecpm_banner
    rev_inter = (imp_inter / 1000.0) * p.ecpm_interstitial
    rev_reward = (imp_reward / 1000.0) * p.ecpm_rewarded
    total = rev_banner + rev_inter + rev_reward

    explanation = f"""
**Publicité (BRUT)**
- Parties = {p.mau} × {p.sessions_per_week} × {p.games_per_session} × 4.345 ≈ **{games_total:,.0f}**
- Impressions: bannière {imp_banner:,.0f}, interstitiel {imp_inter:,.0f}, rewarded {imp_reward:,.0f}
- Revenu BRUT: bannière {rev_banner:,.2f} €, interstitiel {rev_inter:,.2f} €, rewarded {rev_reward:,.2f} €  
**Total pubs BRUT = {total:,.2f} €**
"""
    return total, (games_total, imp_banner, imp_inter, imp_reward, rev_banner, rev_inter, rev_reward), explanation

def net_ads_revenue(p: Params):
    """Revenu pubs NET après éventuels frais réseau pub (pas de TVA/commission sur pubs classiques côté éditeur)."""
    gross, _, _ = gross_ads_revenue(p)
    net_after_network = gross * (1.0 - p.ad_network_fee)
    explanation = f"""
**Publicité (NET)**
- Total pubs BRUT = {gross:,.2f} €
- Frais réseau pub: {p.ad_network_fee*100:.1f}%  
**Total pubs NET = {net_after_network:,.2f} €**
"""
    return net_after_network, explanation

def net_unit_price_from_ttc(price_ttc: float, vat: float, commission: float) -> float:
    """
    Prix net développeur = prix TTC / (1 + TVA) × (1 - commission store)
    """
    ht = price_ttc / (1.0 + vat)
    return ht * (1.0 - commission)

def gross_subs_revenue(p: Params):
    """
    Abonnements BRUT (prix TTC sans TVA/commission).
    """
    subs_w = p.mau * p.conv_weekly
    subs_m = p.mau * p.conv_monthly
    subs_a = p.mau * p.conv_annual

    rev_w = subs_w * p.price_weekly * (1.0 - p.churn_weekly)
    rev_m = subs_m * p.price_monthly * (1.0 - p.churn_monthly)
    rev_a = (subs_a * p.price_annual * (1.0 - p.churn_annual)) / 12.0
    total = rev_w + rev_m + rev_a

    explanation = f"""
**Abonnements (BRUT)**
- Weekly : {subs_w:,.0f} × {p.price_weekly:.2f} € × (1 - {p.churn_weekly*100:.1f}%) = {rev_w:,.2f} €
- Monthly : {subs_m:,.0f} × {p.price_monthly:.2f} € × (1 - {p.churn_monthly*100:.1f}%) = {rev_m:,.2f} €
- Annual : {subs_a:,.0f} × {p.price_annual:.2f} € ÷ 12 × (1 - {p.churn_annual*100:.1f}%) = {rev_a:,.2f} €
**Total abonnements BRUT = {total:,.2f} €**
"""
    return (rev_w, rev_m, rev_a, total), (subs_w, subs_m, subs_a), explanation

def net_subs_revenue(p: Params):
    """
    Abonnements NET après TVA + commissions (mix iOS/Android).
    """
    subs_w = p.mau * p.conv_weekly
    subs_m = p.mau * p.conv_monthly
    subs_a = p.mau * p.conv_annual

    ios = p.ios_share_of_subs
    andr = 1.0 - ios

    # Prix nets iOS/Android
    n_w_ios = net_unit_price_from_ttc(p.price_weekly, p.vat_rate, p.commission_ios)
    n_m_ios = net_unit_price_from_ttc(p.price_monthly, p.vat_rate, p.commission_ios)
    n_a_ios = net_unit_price_from_ttc(p.price_annual, p.vat_rate, p.commission_ios)

    n_w_and = net_unit_price_from_ttc(p.price_weekly, p.vat_rate, p.commission_android)
    n_m_and = net_unit_price_from_ttc(p.price_monthly, p.vat_rate, p.commission_android)
    n_a_and = net_unit_price_from_ttc(p.price_annual, p.vat_rate, p.commission_android)

    n_w_mix = ios * n_w_ios + andr * n_w_and
    n_m_mix = ios * n_m_ios + andr * n_m_and
    n_a_mix = ios * n_a_ios + andr * n_a_and

    rev_w = subs_w * n_w_mix * (1.0 - p.churn_weekly)
    rev_m = subs_m * n_m_mix * (1.0 - p.churn_monthly)
    rev_a = (subs_a * n_a_mix * (1.0 - p.churn_annual)) / 12.0
    total = rev_w + rev_m + rev_a

    explanation = f"""
**Abonnements (NET)**
- Prix net = prix TTC / (1 + TVA {p.vat_rate*100:.0f}%) × (1 - commission)
- iOS (commission {p.commission_ios*100:.0f}%): Weekly {n_w_ios:.2f} €, Monthly {n_m_ios:.2f} €, Annual {n_a_ios:.2f} €
- Android (commission {p.commission_android*100:.0f}%): Weekly {n_w_and:.2f} €, Monthly {n_m_and:.2f} €, Annual {n_a_and:.2f} €
- Mix (iOS {p.ios_share_of_subs*100:.0f}%): Weekly {n_w_mix:.2f} €, Monthly {n_m_mix:.2f} €, Annual {n_a_mix:.2f} €
- Revenus NET (après churn): Weekly {rev_w:,.2f} €, Monthly {rev_m:,.2f} €, Annual {rev_a:,.2f} €
**Total abonnements NET = {total:,.2f} €**
"""
    return (rev_w, rev_m, rev_a, total), (subs_w, subs_m, subs_a, n_w_ios, n_m_ios, n_a_ios, n_w_and, n_m_and, n_a_and, n_w_mix, n_m_mix, n_a_mix), explanation

def format_euro(x: float) -> str:
    return f"{x:,.2f} €".replace(",", " ").replace(".", ",")

# ---------------- UI ---------------- #

st.title("Simulateur de monétisation – Le Jeu du Feat")

# --- Mode d'affichage: BRUT ou NET ---
mode_net = st.sidebar.toggle("Afficher NET (TVA + commissions stores + frais réseau pub)")

# --- Paramètres ---
st.sidebar.header("Paramètres principaux")
mau = st.sidebar.number_input("MAU (utilisateurs actifs / mois)", value=100_000, step=10_000, min_value=1_000, max_value=5_000_000)
sessions_per_week = st.sidebar.number_input("Sessions / semaine / utilisateur", value=2.0, step=0.5, min_value=0.5, max_value=28.0)
games_per_session = st.sidebar.number_input("Parties / session", value=1.0, step=0.5, min_value=0.5, max_value=10.0)

st.sidebar.subheader("Publicité (eCPM en €)")
ecpm_banner = st.sidebar.number_input("eCPM Bannière", value=0.50, step=0.10, min_value=0.0)
ecpm_inter = st.sidebar.number_input("eCPM Interstitiel", value=6.00, step=0.50, min_value=0.0)
ecpm_reward = st.sidebar.number_input("eCPM Rewarded", value=12.00, step=0.50, min_value=0.0)
banner_per_game = st.sidebar.number_input("Bannières / partie", value=1.0, step=0.5, min_value=0.0, max_value=3.0)
inter_per_game = st.sidebar.number_input("Interstitiels / partie", value=1.0, step=0.5, min_value=0.0, max_value=3.0)
reward_optin = st.sidebar.number_input("Taux opt-in Rewarded", value=0.20, step=0.05, min_value=0.0, max_value=1.0)
ad_network_fee = st.sidebar.number_input("Frais réseau pub (NET)", value=0.00, step=0.01, min_value=0.0, max_value=0.2)

st.sidebar.subheader("Abonnements (€ TTC)")
price_w = st.sidebar.number_input("Prix hebdo", value=2.99, step=0.10, min_value=0.0)
price_m = st.sidebar.number_input("Prix mensuel", value=5.99, step=0.10, min_value=0.0)
price_a = st.sidebar.number_input("Prix annuel", value=39.99, step=0.50, min_value=0.0)

conv_w = st.sidebar.number_input("Conv. hebdo (%)", value=0.50, step=0.10, min_value=0.0, max_value=100.0) / 100.0
conv_m = st.sidebar.number_input("Conv. mensuel (%)", value=2.00, step=0.10, min_value=0.0, max_value=100.0) / 100.0
conv_a = st.sidebar.number_input("Conv. annuel (%)", value=0.50, step=0.10, min_value=0.0, max_value=100.0) / 100.0

churn_w = st.sidebar.number_input("Churn hebdo (%)", value=12.0, step=1.0, min_value=0.0, max_value=100.0) / 100.0
churn_m = st.sidebar.number_input("Churn mensuel (%)", value=7.0, step=1.0, min_value=0.0, max_value=100.0) / 100.0
churn_a = st.sidebar.number_input("Churn annuel (%)", value=30.0, step=5.0, min_value=0.0, max_value=100.0) / 100.0

st.sidebar.subheader("Stores & taxes")
commission_ios = st.sidebar.number_input("Commission iOS", value=0.15, step=0.05, min_value=0.0, max_value=0.3)
commission_android = st.sidebar.number_input("Commission Android", value=0.15, step=0.05, min_value=0.0, max_value=0.3)
vat_rate = st.sidebar.number_input("TVA (moyenne)", value=0.20, step=0.01, min_value=0.0, max_value=0.30)
ios_share_of_subs = st.sidebar.number_input("Part iOS des abonnés", value=0.50, step=0.05, min_value=0.0, max_value=1.0)

p = Params(
    mau=mau,
    sessions_per_week=sessions_per_week,
    games_per_session=games_per_session,
    ecpm_banner=ecpm_banner,
    ecpm_interstitial=ecpm_inter,
    ecpm_rewarded=ecpm_reward,
    banner_per_game=banner_per_game,
    interstitial_per_game=inter_per_game,
    rewarded_opt_in_rate=reward_optin,
    ad_network_fee=ad_network_fee,
    price_weekly=price_w,
    price_monthly=price_m,
    price_annual=price_a,
    conv_weekly=conv_w,
    conv_monthly=conv_m,
    conv_annual=conv_a,
    churn_weekly=churn_w,
    churn_monthly=churn_m,
    churn_annual=churn_a,
    commission_ios=commission_ios,
    commission_android=commission_android,
    vat_rate=vat_rate,
    ios_share_of_subs=ios_share_of_subs
)

# ---------------- CALCULS ---------------- #

# Ads
ads_gross, (games_total, imp_b, imp_i, imp_r, rev_b, rev_i, rev_r), ads_gross_exp = gross_ads_revenue(p)
ads_net, ads_net_exp = net_ads_revenue(p)

# Subscriptions
subs_gross_vals, (subs_w_count, subs_m_count, subs_a_count), subs_gross_exp = gross_subs_revenue(p)
(g_w_gross, g_m_gross, g_a_gross, g_total_gross) = subs_gross_vals

subs_net_vals, subs_net_info, subs_net_exp = net_subs_revenue(p)
(n_w_net, n_m_net, n_a_net, n_total_net) = subs_net_vals
(subs_w, subs_m, subs_a, n_w_ios, n_m_ios, n_a_ios, n_w_and, n_m_and, n_a_and, n_w_mix, n_m_mix, n_a_mix) = subs_net_info

# Choix BRUT/NET
ads_display = ads_net if mode_net else ads_gross
subs_display_total = n_total_net if mode_net else g_total_gross
subs_display_w = n_w_net if mode_net else g_w_gross
subs_display_m = n_m_net if mode_net else g_m_gross
subs_display_a = n_a_net if mode_net else g_a_gross

# Hybrid = subs + ads sur non-abonnés
subs_users_total = p.mau * (p.conv_weekly + p.conv_monthly + p.conv_annual)
non_sub_ratio = max(0.0, 1.0 - (subs_users_total / p.mau))
hybrid_ads_part = (ads_net if mode_net else ads_gross) * non_sub_ratio
hybrid_total = subs_display_total + hybrid_ads_part

# ---------------- AFFICHAGE ---------------- #

st.subheader(f"Résultats (mensuel) — Mode : {'NET' if mode_net else 'BRUT'}")

# Ads only
col1, col2 = st.columns([2,1])
with col1:
    st.metric("Ads only (Free-to-play)", format_euro(ads_display))
with col2:
    with st.expander("ⓘ"):
        st.markdown(ads_net_exp if mode_net else ads_gross_exp)

# Subscriptions total + détail
col1, col2 = st.columns([2,1])
with col1:
    st.metric("Subscriptions total", format_euro(subs_display_total))
    st.caption(f"• Weekly: {format_euro(subs_display_w)}  • Monthly: {format_euro(subs_display_m)}  • Annual: {format_euro(subs_display_a)}")
with col2:
    with st.expander("ⓘ"):
        st.markdown(subs_net_exp if mode_net else subs_gross_exp)

# Hybrid
col1, col2 = st.columns([2,1])
with col1:
    st.metric("Hybrid", format_euro(hybrid_total))
with col2:
    with st.expander("ⓘ"):
        if mode_net:
            st.markdown(
                f"""
**Hybrid (NET)**
- Non-abonnés ≈ {non_sub_ratio*100:.1f}% de la base → Ads appliquées à cette part
- Hybrid NET = Abonnements NET ({format_euro(subs_display_total)}) + Ads NET × {non_sub_ratio*100:.1f}%  
  ⇒ Ads NET part = {format_euro(ads_net * non_sub_ratio)}
**Total Hybrid NET = {format_euro(hybrid_total)}**
"""
            )
        else:
            st.markdown(
                f"""
**Hybrid (BRUT)**
- Non-abonnés ≈ {non_sub_ratio*100:.1f}% de la base → Ads appliquées à cette part
- Hybrid BRUT = Abonnements BRUT ({format_euro(subs_display_total)}) + Ads BRUT × {non_sub_ratio*100:.1f}%  
  ⇒ Ads BRUT part = {format_euro(ads_gross * non_sub_ratio)}
**Total Hybrid BRUT = {format_euro(hybrid_total)}**
"""
            )
