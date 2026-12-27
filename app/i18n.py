"""Bilingual EN / TR translation layer for the Aurelia Assurance pricing workbench."""

from __future__ import annotations

SUPPORTED_LANGS: tuple[str, ...] = ("EN", "TR")


def normalize_lang(lang: str | None) -> str:
    """Return 'TR' when explicitly selected, otherwise fall back to 'EN'."""
    return "TR" if lang == "TR" else "EN"


STATUS_LABELS: dict[str, dict[str, str]] = {
    "Stable": {"EN": "Stable", "TR": "Stabil"},
    "OK": {"EN": "OK", "TR": "Uygun"},
    "Low Risk": {"EN": "Low Risk", "TR": "Düşük Risk"},
    "Moderate Shift": {"EN": "Moderate Shift", "TR": "Orta Kayma"},
    "Moderate Risk": {"EN": "Moderate Risk", "TR": "Orta Risk"},
    "Elevated Risk": {"EN": "Elevated Risk", "TR": "Artmış Risk"},
    "Review": {"EN": "Review", "TR": "İnceleme"},
    "Significant Drift": {"EN": "Significant Drift", "TR": "Ciddi Drift"},
    "High Risk": {"EN": "High Risk", "TR": "Yüksek Risk"},
    "High Priority (SIU)": {"EN": "High Priority (SIU)", "TR": "Yüksek Öncelik (SIU)"},
    "Medium Priority": {"EN": "Medium Priority", "TR": "Orta Öncelik"},
}

FUEL_LABELS: dict[str, dict[str, str]] = {
    "Regular": {"EN": "Regular", "TR": "Benzin / Standart"},
    "Diesel": {"EN": "Diesel", "TR": "Dizel"},
}

TEXTS: dict[str, dict[str, str]] = {
    # Brand & Top Bar
    "brand_name": {"EN": "Aurelia Assurance", "TR": "Aurelia Assurance"},
    "brand_est": {"EN": "EST. 1924 · ZURICH", "TR": "KURULUŞ 1924 · ZÜRİH"},
    "brand_sub": {"EN": "Motor Actuarial Desk", "TR": "Motor Aktüerya Masası"},
    "topbar_eyebrow": {
        "EN": "AURELIA ASSURANCE · MOTOR UNDERWRITING & ACTUARIAL DESK · EST. 1924",
        "TR": "AURELIA ASSURANCE · MOTOR SİGORTACILIK & AKTÜERYA MASASI · KUR. 1924",
    },
    # Header
    "header_eyebrow": {
        "EN": "Aurelia Assurance · Fictional Swiss-Alpine Carrier · freMTPL2",
        "TR": "Aurelia Assurance · Hayali İsviçre-Alp Sigorta Şirketi · freMTPL2",
    },
    "header_title": {
        "EN": "Motor Pricing & Risk Intelligence",
        "TR": "Motor Fiyatlama & Risk İstihbaratı",
    },
    "chip_dark": {"EN": "Dark Obsidian", "TR": "Koyu Obsidyen"},
    "chip_light": {"EN": "Light Alabaster", "TR": "Açık Alabaster"},
    "chip_demo": {"EN": "Demo: {count} policies", "TR": "Demo: {count} poliçe"},
    "chip_real": {"EN": "{count} freMTPL2", "TR": "{count} freMTPL2"},
    "disclosure_demo": {
        "EN": (
            "<strong>Methodology note:</strong> Aurelia Assurance is a fictional carrier interface. "
            "Live scoring, SQL views and simulator run on an isolated <code>{count}</code>-policy synthetic workspace; "
            "validation, governance and BI metrics reflect the full <code>678,013</code>-policy real <code>freMTPL2</code> run. "
            "<code>estimated_premium</code> and <code>policy_date</code> are deterministic derived fields."
        ),
        "TR": (
            "<strong>Metodoloji notu:</strong> Aurelia Assurance hayali bir sigorta şirketi arayüzüdür. "
            "Canlı skorlama, SQL görünümleri ve simülatör izole <code>{count}</code> poliçelik sentetik ortamda çalışır; "
            "doğrulama, yönetişim ve BI metrikleri tam <code>678,013</code> poliçelik gerçek <code>freMTPL2</code> koşumunu yansıtır. "
            "<code>estimated_premium</code> ve <code>policy_date</code> deterministik türetilmiş alanlardır."
        ),
    },
    "disclosure_real": {
        "EN": (
            "<strong>Methodology note:</strong> Aurelia Assurance is a fictional carrier interface powered by <code>freMTPL2</code>. "
            "Raw data omits insurer tariff premiums and policy dates; "
            "<code>estimated_premium</code> and <code>policy_date</code> (2023-2024) are deterministic derived enrichments."
        ),
        "TR": (
            "<strong>Metodoloji notu:</strong> Aurelia Assurance, <code>freMTPL2</code> verisiyle çalışan hayali bir sigorta şirketi arayüzüdür. "
            "Ham veride sigortacı tarife primi ve poliçe tarihi bulunmaz; "
            "<code>estimated_premium</code> ve <code>policy_date</code> (2023-2024) deterministik türetilmiş alanlardır."
        ),
    },
    "init_demo": {
        "EN": "Initializing Aurelia Assurance demo workspace...",
        "TR": "Aurelia Assurance demo çalışma alanı hazırlanıyor...",
    },
    # Sidebar
    "dark_mode": {"EN": "Obsidian Dark Mode", "TR": "Obsidyen Karanlık Mod"},
    "presets_title": {"EN": "##### Risk Profile Presets", "TR": "##### Risk Profili Önayarları"},
    "preset_safe": {"EN": "Low Risk", "TR": "Düşük Risk"},
    "preset_standard": {"EN": "Standard", "TR": "Standart"},
    "preset_high": {"EN": "High Risk", "TR": "Yüksek Risk"},
    "uw_title": {"EN": "##### Underwriting Parameters", "TR": "##### Risk Kabul Parametreleri"},
    "inp_driv_age": {"EN": "Driver Age", "TR": "Sürücü Yaşı"},
    "inp_bonus_malus": {"EN": "Bonus-Malus Index", "TR": "Bonus-Malus Endeksi"},
    "inp_veh_power": {"EN": "Vehicle Power Class", "TR": "Araç Güç Sınıfı"},
    "inp_veh_age": {"EN": "Vehicle Age (Years)", "TR": "Araç Yaşı (Yıl)"},
    "inp_density": {"EN": "Population Density", "TR": "Nüfus Yoğunluğu"},
    "inp_area_code": {"EN": "Area Density Tier", "TR": "Bölge Yoğunluk Kademesi"},
    "inp_veh_brand": {"EN": "Vehicle Brand", "TR": "Araç Markası"},
    "inp_veh_gas": {"EN": "Fuel Type", "TR": "Yakıt Tipi"},
    "inp_region_code": {"EN": "Region", "TR": "Bölge"},
    "inp_exposure": {"EN": "Policy Exposure (Years)", "TR": "Poliçe Maruziyeti (Yıl)"},
    "inp_loading": {"EN": "Expense & Profit Loading", "TR": "Gider & Kâr Yükü"},
    # Tabs
    "tab_score": {"EN": "Policy Pricing & SHAP", "TR": "Poliçe Fiyatlama & SHAP"},
    "tab_bi": {"EN": "Portfolio BI", "TR": "Portföy İş Zekâsı"},
    "tab_sim": {"EN": "Tariff Simulator", "TR": "Tarife Simülatörü"},
    "tab_gov": {"EN": "Governance & SIU", "TR": "Yönetişim & SIU"},
    "tab_model": {"EN": "Model Validation", "TR": "Model Doğrulama"},
    # Tab 1: Quote Cards & Scoring
    "sec_quotes": {"EN": "Comparative Technical Quotes", "TR": "Karşılaştırmalı Teknik Teklifler"},
    "quote_glm_kicker": {"EN": "Baseline", "TR": "Temel Model"},
    "quote_glm_pill": {"EN": "Regulatory GLM", "TR": "Regülatif GLM"},
    "quote_glm_name": {"EN": "GLM Two-Stage", "TR": "GLM İki Aşamalı"},
    "quote_glm_desc": {"EN": "Poisson frequency x Gamma severity", "TR": "Poisson frekans x Gamma şiddet"},
    "quote_xgb_kicker": {"EN": "Aurelia Recommended", "TR": "Aurelia Önerisi"},
    "quote_xgb_name": {"EN": "XGBoost Two-Stage", "TR": "XGBoost İki Aşamalı"},
    "quote_xgb_desc": {
        "EN": "Poisson x Gamma | Best test Gini (0.3490)",
        "TR": "Poisson x Gamma | En iyi test Gini (0.3490)",
    },
    "quote_tw_kicker": {"EN": "Single-Stage", "TR": "Tek Aşamalı"},
    "quote_tw_pill": {"EN": "Tweedie p=1.5", "TR": "Tweedie p=1.5"},
    "quote_tw_name": {"EN": "XGBoost Tweedie", "TR": "XGBoost Tweedie"},
    "quote_tw_desc": {"EN": "Direct compound pure-premium model", "TR": "Doğrudan bileşik saf prim modeli"},
    "quote_sub": {"EN": "Exp {exp:.2f} | Loading {load:.0f}%", "TR": "Maruziyet {exp:.2f} | Yük {load:.0f}%"},
    "q_ann_freq": {"EN": "Annual Frequency", "TR": "Yıllık Frekans"},
    "q_claim_prob": {"EN": "Claim Probability", "TR": "Hasar Olasılığı"},
    "q_exp_sev": {"EN": "Expected Severity", "TR": "Beklenen Şiddet"},
    "q_pure_prem": {"EN": "Annual Pure Premium", "TR": "Yıllık Saf Prim"},
    "q_model_struct": {"EN": "Model Structure", "TR": "Model Yapısı"},
    "q_direct_tweedie": {"EN": "Direct Tweedie", "TR": "Doğrudan Tweedie"},
    "q_exp_loss": {"EN": "Expected Loss", "TR": "Beklenen Hasar"},
    "q_ref_gini": {"EN": "Ref. Test Gini", "TR": "Ref. Test Gini"},
    "sec_local_shap": {"EN": "Local SHAP Contributions", "TR": "Yerel SHAP Katkıları"},
    "sec_local_shap_sub": {
        "EN": "Top 10 frequency log-margin drivers (XGBoost two-stage model)",
        "TR": "En etkili 10 frekans log-marj bileşeni (XGBoost iki aşamalı model)",
    },
    "shap_x_title": {
        "EN": "SHAP contribution (red: risk increase, green: risk reduction)",
        "TR": "SHAP katkısı (kırmızı: risk artışı, yeşil: risk azalışı)",
    },
    "sec_breakdown": {"EN": "Model Breakdown", "TR": "Model Kırılımı"},
    "sec_breakdown_sub": {
        "EN": "Side-by-side underwriting estimate summary",
        "TR": "Yan yana risk kabul tahmin özeti",
    },
    "col_metric": {"EN": "Metric", "TR": "Metrik"},
    "col_feature": {"EN": "Feature", "TR": "Değişken"},
    "col_value": {"EN": "Value", "TR": "Değer"},
    "row_ann_freq": {"EN": "Annual Frequency", "TR": "Yıllık Frekans"},
    "row_claim_prob": {"EN": "Claim Probability", "TR": "Hasar Olasılığı"},
    "row_exp_sev": {"EN": "Expected Severity", "TR": "Beklenen Şiddet"},
    "row_pure_prem": {"EN": "Pure Premium", "TR": "Saf Prim"},
    "row_exp_loss": {"EN": "Expected Loss", "TR": "Beklenen Hasar"},
    "row_tech_quote": {"EN": "Technical Quote", "TR": "Teknik Teklif"},
    "exp_all_shap": {"EN": "View all feature SHAP values", "TR": "Tüm değişken SHAP değerlerini göster"},
    # Tab 2: Portfolio BI
    "kpi_policies": {"EN": "Policies", "TR": "Poliçe Adedi"},
    "kpi_policies_delta": {"EN": "Star schema DW", "TR": "Yıldız şema DW"},
    "kpi_exposure": {"EN": "Total Exposure", "TR": "Toplam Maruziyet"},
    "kpi_exposure_delta": {"EN": "Policy-years", "TR": "Poliçe-yıl"},
    "kpi_freq": {"EN": "Claim Frequency", "TR": "Hasar Frekansı"},
    "kpi_freq_delta": {"EN": "{claims:,} claims", "TR": "{claims:,} hasar"},
    "kpi_sev": {"EN": "Claim Severity", "TR": "Hasar Şiddeti"},
    "kpi_sev_delta": {"EN": "Pure prem €{pp:,.2f}", "TR": "Saf prim €{pp:,.2f}"},
    "kpi_lr": {"EN": "Loss Ratio", "TR": "Hasar/Prim Oranı"},
    "kpi_lr_delta": {"EN": "{diff:+.1f} pp vs 85%", "TR": "85% hedefine {diff:+.1f} pp"},
    "ch_monthly_title": {
        "EN": "Monthly Claim Volume & Rolling 3M Loss Ratio",
        "TR": "Aylık Hasar Hacmi & 3A Hareketli H/P Oranı",
    },
    "leg_claim_amt": {"EN": "Claim Amount (€M)", "TR": "Hasar Tutarı (€M)"},
    "leg_rolling_lr": {"EN": "Rolling 3M LR (%)", "TR": "3A Hareketli H/P (%)"},
    "ax_lr_pct": {"EN": "LR (%)", "TR": "H/P (%)"},
    "ch_ytd_title": {"EN": "YTD Cumulative Claims (YoY)", "TR": "YTD Kümülatif Hasarlar (Yıllık)"},
    "ax_month": {"EN": "Month", "TR": "Ay"},
    "ax_cum_m": {"EN": "Cumulative (€M)", "TR": "Kümülatif (€M)"},
    "flt_regions": {"EN": "Filter regions", "TR": "Bölgeleri filtrele"},
    "ch_reg_lr_title": {"EN": "Regional Loss Ratio Ranking (%)", "TR": "Bölgesel Hasar/Prim Sıralaması (%)"},
    "ax_loss_ratio_pct": {"EN": "Loss Ratio (%)", "TR": "Hasar/Prim Oranı (%)"},
    "ch_bub_title": {
        "EN": "Frequency vs. Severity (Size = Exposure Share)",
        "TR": "Frekans vs. Şiddet (Boyut = Maruziyet Payı)",
    },
    "ax_freq_pct": {"EN": "Claim Frequency (%)", "TR": "Hasar Frekansı (%)"},
    "ax_sev_eur": {"EN": "Claim Severity (€)", "TR": "Hasar Şiddeti (€)"},
    "ch_hf_title": {"EN": "Risk Matrix: Claim Frequency (%)", "TR": "Risk Matrisi: Hasar Frekansı (%)"},
    "ch_hl_title": {"EN": "Risk Matrix: Loss Ratio (%)", "TR": "Risk Matrisi: Hasar/Prim Oranı (%)"},
    "ax_bm_band": {"EN": "Bonus-Malus Band", "TR": "Bonus-Malus Bandı"},
    "ax_driv_age": {"EN": "Driver Age", "TR": "Sürücü Yaşı"},
    # Tab 3: Tariff Simulator
    "sec_sim": {
        "EN": "What-If Tariff &amp; Price Elasticity Simulator",
        "TR": "What-If Tarife &amp; Fiyat Elastikiyeti Simülatörü",
    },
    "sim_d10": {"EN": "Decile 10 Rate (%)", "TR": "Desil 10 Oranı (%)"},
    "sim_d9": {"EN": "Decile 9 Rate (%)", "TR": "Desil 9 Oranı (%)"},
    "sim_young": {"EN": "Young Driver <25 (%)", "TR": "Genç Sürücü <25 (%)"},
    "sim_malus": {"EN": "Malus >=100 (%)", "TR": "Malus >=100 (%)"},
    "sim_elast": {"EN": "Price Elasticity", "TR": "Fiyat Elastikiyeti"},
    "kpi_base_lr": {"EN": "Baseline Loss Ratio", "TR": "Mevcut H/P Oranı"},
    "kpi_target_lr": {"EN": "Target 85.0%", "TR": "Hedef %85.0"},
    "kpi_sim_lr": {"EN": "Simulated Loss Ratio", "TR": "Simüle H/P Oranı"},
    "kpi_retention": {"EN": "Retention Rate", "TR": "Poliçe Yenileme Oranı"},
    "kpi_ret_delta": {"EN": "{exp:,.0f} exposure", "TR": "{exp:,.0f} maruziyet"},
    "kpi_margin": {"EN": "Underwriting Margin", "TR": "Teknik Kâr Marjı"},
    "kpi_margin_delta": {"EN": "Base €{base:,.0f}", "TR": "Mevcut €{base:,.0f}"},
    "ch_sim_title": {
        "EN": "Loss Ratio by Risk Decile (Baseline vs. Simulated)",
        "TR": "Risk Desiline Göre H/P Oranı (Mevcut vs. Simüle)",
    },
    "leg_base_lr": {"EN": "Baseline LR (%)", "TR": "Mevcut H/P (%)"},
    "leg_sim_lr": {"EN": "Simulated LR (%)", "TR": "Simüle H/P (%)"},
    "ax_decile": {"EN": "Risk Decile", "TR": "Risk Desili"},
    "col_decile": {"EN": "Decile", "TR": "Desil"},
    "col_base_lr": {"EN": "Baseline LR", "TR": "Mevcut H/P"},
    "col_sim_lr": {"EN": "Simulated LR", "TR": "Simüle H/P"},
    "col_delta": {"EN": "Delta", "TR": "Fark"},
    # Tab 4: Governance & SIU
    "kpi_psi_temp": {"EN": "2023-2024 Score PSI", "TR": "2023-2024 Skor PSI"},
    "kpi_psi_stress": {"EN": "Stress-Shift Score PSI", "TR": "Stres Kayması Skor PSI"},
    "kpi_siu_high": {"EN": "SIU High Priority", "TR": "SIU Yüksek Öncelik"},
    "kpi_siu_med": {"EN": "Medium: {n:,}", "TR": "Orta: {n:,}"},
    "kpi_siu_vol": {"EN": "SIU Exposure Volume", "TR": "SIU Risk Tutarı"},
    "kpi_siu_claims": {"EN": "{n:,} claims", "TR": "{n:,} hasar"},
    "ch_psi_title": {"EN": "Score PSI & Feature CSI Monitor", "TR": "Skor PSI & Değişken CSI İzleme"},
    "leg_2023_2024": {"EN": "2023 vs 2024", "TR": "2023 vs 2024"},
    "leg_stress": {"EN": "Stress Shift", "TR": "Stres Kayması"},
    "ch_cal_title": {
        "EN": "Segment A/E Calibration (Driver Age Band)",
        "TR": "Segment G/B Kalibrasyonu (Sürücü Yaş Bandı)",
    },
    "ax_ae": {"EN": "A/E Ratio", "TR": "G/B Oranı"},
    "sec_siu": {
        "EN": "SIU Anomaly Triage Queue (Top 15 High-Priority Claims)",
        "TR": "SIU Anomali İnceleme Kuyruğu (İlk 15 Yüksek Öncelikli Hasar)",
    },
    "col_policy_id": {"EN": "Policy ID", "TR": "Poliçe No"},
    "col_region": {"EN": "Region", "TR": "Bölge"},
    "col_age": {"EN": "Age", "TR": "Yaş"},
    "col_bm": {"EN": "Bonus-Malus", "TR": "Bonus-Malus"},
    "col_claims": {"EN": "Claims", "TR": "Hasar"},
    "col_actual_loss": {"EN": "Actual Loss", "TR": "Gerçek Hasar"},
    "col_pred_sev": {"EN": "Pred. Severity", "TR": "Tah. Şiddet"},
    "col_ratio": {"EN": "Ratio", "TR": "Oran"},
    "col_tier": {"EN": "Tier", "TR": "Kademe"},
    "sec_cal_audit": {
        "EN": "Segment Calibration Audit (Driver Age Band)",
        "TR": "Segment Kalibrasyon Denetimi (Sürücü Yaş Bandı)",
    },
    "col_segment": {"EN": "Segment", "TR": "Segment"},
    "col_policies": {"EN": "Policies", "TR": "Poliçe"},
    "col_exposure": {"EN": "Exposure", "TR": "Maruziyet"},
    "col_pred_loss": {"EN": "Predicted Loss", "TR": "Tahmini Hasar"},
    "col_status": {"EN": "Status", "TR": "Durum"},
    # Tab 5: Model Validation
    "sec_pp_comp": {
        "EN": "Portfolio Pure-Premium Comparison (Held-Out Test Set)",
        "TR": "Portföy Saf Prim Karşılaştırması (Ayrılmış Test Seti)",
    },
    "col_model": {"EN": "Model", "TR": "Model"},
    "col_actual_tot": {"EN": "Actual Total", "TR": "Gerçek Toplam"},
    "col_pred_tot": {"EN": "Predicted Total", "TR": "Tahmini Toplam"},
    "col_tweedie_dev": {"EN": "Tweedie Dev.", "TR": "Tweedie Sapma"},
    "col_norm_gini": {"EN": "Norm. Gini", "TR": "Norm. Gini"},
    "ch_dl_title": {"EN": "Double-Lift Chart: XGBoost vs. GLM", "TR": "Double-Lift Grafiği: XGBoost vs. GLM"},
    "leg_actual": {"EN": "Actual", "TR": "Gerçek"},
    "ax_ratio_bucket": {"EN": "XGB / GLM Ratio Bucket", "TR": "XGB / GLM Oran Dilimi"},
    "ax_pp_eur": {"EN": "Pure Premium (€)", "TR": "Saf Prim (€)"},
    "ch_lor_title": {"EN": "Lorenz Curves & Normalized Gini", "TR": "Lorenz Eğrileri & Normalize Gini"},
    "leg_random": {"EN": "Random (0.000)", "TR": "Rastgele (0.000)"},
    "ax_cum_exp": {"EN": "Cumulative Exposure Share", "TR": "Kümülatif Maruziyet Payı"},
    "ax_cum_loss": {"EN": "Cumulative Loss Share", "TR": "Kümülatif Hasar Payı"},
    "ch_lift_title": {"EN": "Decile Lift (7.21x D10 / D1)", "TR": "Desil Kaldıracı (7.21x D10 / D1)"},
    "leg_actual_pp": {"EN": "Actual PP", "TR": "Gerçek SP"},
    "leg_pred_pp": {"EN": "Predicted PP", "TR": "Tahmini SP"},
    "shap_freq": {"EN": "Frequency", "TR": "Frekans"},
    "shap_sev": {"EN": "Severity", "TR": "Şiddet"},
    "ch_gs_title": {"EN": "Global SHAP Top 10 ({target})", "TR": "Global SHAP İlk 10 ({target})"},
    "ax_mean_shap": {"EN": "Mean |SHAP|", "TR": "Ortalama |SHAP|"},
    "sec_freq_models": {"EN": "Frequency Models", "TR": "Frekans Modelleri"},
    "sec_sev_models": {"EN": "Severity Models", "TR": "Şiddet Modelleri"},
    "col_poisson_dev": {"EN": "Poisson Dev.", "TR": "Poisson Sapma"},
    "col_gamma_dev": {"EN": "Gamma Dev.", "TR": "Gamma Sapma"},
    "sec_cv": {
        "EN": "5-Fold Cross-Validation Stability (Train Only)",
        "TR": "5-Katlı Çapraz Doğrulama Kararlılığı (Yalnızca Eğitim)",
    },
    "col_folds": {"EN": "Folds", "TR": "Kat"},
    "col_poisson_full": {"EN": "Poisson Deviance", "TR": "Poisson Sapma"},
}


def t(key: str, lang: str = "EN", **kwargs: object) -> str:
    """Look up a localized UI string and apply optional format arguments."""
    code = normalize_lang(lang)
    entry = TEXTS.get(key)
    if entry is None:
        return key
    template = entry.get(code, entry["EN"])
    return template.format(**kwargs) if kwargs else template


def translate_status(value: str, lang: str = "EN") -> str:
    """Translate canonical English risk/governance status labels."""
    code = normalize_lang(lang)
    entry = STATUS_LABELS.get(value)
    if entry is None:
        return value
    return entry.get(code, value)


def translate_fuel(value: str, lang: str = "EN") -> str:
    """Translate fuel option labels for display without altering model inputs."""
    code = normalize_lang(lang)
    entry = FUEL_LABELS.get(value)
    if entry is None:
        return value
    return entry.get(code, value)
