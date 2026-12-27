# Faz 2 Modelleme & XAI Doğrulama Raporu (v1.1)

## 1. Eğitim / Test Ayrımı (Veri Sızıntısız)

| Metrik | Değer |
|---|---:|
| Toplam Poliçe | 678,013 |
| Eğitim Seti (80%) | 542,410 |
| Test Seti (20%) | 135,603 |
| Şiddet Eğitim Seti (`claim_amount > 0`) | 19,955 |
| Şiddet Test Seti (`claim_amount > 0`) | 4,989 |
| Özellik Sayısı | 9 |
| Büyük Hasar Kırpma Eşiği | €50,000 |
| Eğitim Seti Büyük Hasar Sayısı / Yükleme | 68 / `1.3283x` |
| Eğitim Seti Balance Kalibrasyon Faktörü | `1.0693x` |
| Seed | 42 |

> Tüm ön işleme adımları (`StandardScaler`, `OneHotEncoder`), büyük hasar yükleme faktörü ve balance kalibrasyon çarpanı yalnızca eğitim setinde `fit` edilmiştir; `policy_id` kesişimi `0` olarak doğrulanmıştır.

## 2. Frekans Modelleri (`target = claim_count / exposure`, weight=`exposure`)

| Model | Poisson Deviance | RMSE | MAE | PR-AUC | ROC-AUC | Gini |
|---|---:|---:|---:|---:|---:|---:|
| `glm_poisson` | 0.45980 | 0.20343 | 0.07292 | 0.09131 | 0.69089 | 0.38178 |
| `random_forest` | 0.45093 | 0.20208 | 0.07230 | 0.11182 | 0.70450 | 0.40899 |
| `xgboost_poisson` | 0.44857 | 0.20180 | 0.07191 | 0.11589 | 0.70935 | 0.41870 |

## 3. Şiddet Modelleri (`target = claim_amount / claim_count`, weight=`claim_count`)

| Model | Gamma Deviance | RMSE | MAE | Median AE | Ort. Tahmin | Ort. Gerçek |
|---|---:|---:|---:|---:|---:|---:|
| `glm_gamma` | 1.45210 | 6,607.66 | 1,911.68 | 1,225.32 | 2,255.29 | 1,942.49 |
| `random_forest_log` | 2.07318 | 6,646.92 | 1,247.08 | 341.95 | 970.38 | 1,942.49 |
| `xgboost_gamma` | 1.45684 | 6,599.95 | 1,548.16 | 769.11 | 1,772.17 | 1,942.49 |
| `xgboost_gamma_capped` | 1.45963 | 6,590.28 | 1,463.90 | 676.18 | 1,652.62 | 1,942.49 |

## 4. Bileşik Saf Prim Karşılaştırması, Tweedie & Decile Lift (Test Seti)

| Portföy Modeli | Gerçek Toplam Hasar | Tahmini Toplam Hasar | A/E Oranı | Tweedie Dev. | Norm. Gini | MAE | RMSE |
|---|---:|---:|---:|---:|---:|---:|---:|
| `GLM Baseline (Poisson x Gamma)` | 10,285,497.32 | 12,039,902.43 | 0.8543 | 77.2552 | 0.2562 | 153.21 | 1,532.60 |
| `XGBoost (Poisson x Gamma)` | 10,285,497.32 | 9,434,947.91 | 1.0901 | 75.3864 | 0.3439 | 135.19 | 1,530.83 |
| `XGBoost Calibrated (Large-Loss + Balance)` | 10,285,497.32 | 12,424,935.91 | 0.8278 | 75.3467 | 0.3490 | 154.13 | 1,530.26 |
| `GLM Tweedie (p=1.5)` | 10,285,497.32 | 12,458,706.48 | 0.8256 | 77.4554 | 0.2665 | 155.64 | 1,538.33 |
| `XGBoost Tweedie (p=1.5)` | 10,285,497.32 | 8,196,715.86 | 1.2548 | 77.2446 | 0.3248 | 127.58 | 1,530.89 |

**XGBoost Decile 10 / Decile 1 Lift Oranı:** `7.21x`

| Risk Dilimi (Decile) | Poliçe | Toplam Exposure | Gerçek Saf Prim | Tahmini Saf Prim |
|---:|---:|---:|---:|---:|
| 1 | 13,561 | 8,967.55 | 61.48 | 43.14 |
| 2 | 13,560 | 8,226.19 | 73.52 | 63.07 |
| 3 | 13,560 | 7,722.39 | 89.52 | 74.95 |
| 4 | 13,560 | 7,547.47 | 91.85 | 85.82 |
| 5 | 13,561 | 7,172.04 | 103.76 | 97.40 |
| 6 | 13,560 | 6,843.56 | 118.71 | 111.30 |
| 7 | 13,560 | 6,480.69 | 182.70 | 129.69 |
| 8 | 13,560 | 6,394.76 | 143.08 | 157.53 |
| 9 | 13,560 | 6,138.97 | 235.42 | 208.75 |
| 10 | 13,561 | 5,967.85 | 443.05 | 454.62 |

### 5-Fold Çapraz Doğrulama Kararlılığı (Eğitim Seti İçi)

| Model | Fold | Poisson Deviance (mean ± std) | ROC-AUC (mean ± std) |
|---|---:|---:|---:|
| `glm_poisson` | 5 | 0.45805 ± 0.00157 | 0.68807 ± 0.00295 |
| `xgboost_poisson` | 5 | 0.44699 ± 0.00172 | 0.70630 ± 0.00397 |

## 5. SHAP Açıklanabilirlik (XAI) Bulguları

Test setinden deterministik örneklem kullanılarak XGBoost Frekans (`n=2,000`) ve Şiddet (`n=2,000`) modelleri üzerinde global/lokal SHAP analizi üretilmiştir.

### En Etkili 10 Risk Faktörü (Global Ortalama |SHAP|)

| Sıra | Frekans Özelliği | Ortalama |SHAP| | Şiddet Özelliği | Ortalama |SHAP| |
|---:|---|---:|---|---:|
| 1 | `bonus_malus` | 0.40733 | `driv_age` | 0.12149 |
| 2 | `driv_age` | 0.12258 | `veh_age` | 0.07701 |
| 3 | `density` | 0.11414 | `bonus_malus` | 0.07596 |
| 4 | `veh_age` | 0.09584 | `density` | 0.06349 |
| 5 | `veh_brand_B12` | 0.06770 | `veh_power` | 0.03904 |
| 6 | `veh_gas_Diesel` | 0.06509 | `region_code_R93` | 0.02845 |
| 7 | `veh_power` | 0.04140 | `region_code_R24` | 0.02759 |
| 8 | `region_code_R82` | 0.03476 | `veh_brand_B2` | 0.01342 |
| 9 | `region_code_R93` | 0.01709 | `veh_brand_B11` | 0.01277 |
| 10 | `veh_gas_Regular` | 0.01393 | `region_code_R52` | 0.01083 |

### Üretilen Görseller (`reports/figures/`)
- `shap_freq_summary_bar.png` — Frekans XGBoost Global Özellik Önemi
- `shap_freq_beeswarm.png` — Frekans XGBoost SHAP Beeswarm Dağılımı
- `shap_sev_summary_bar.png` — Şiddet XGBoost Global Özellik Önemi
- `shap_local_high_risk_waterfall.png` — Yüksek Riskli Örnek Poliçe Lokal SHAP Waterfall
- `pure_premium_decile_lift.png` — Gerçek vs Tahmini Saf Prim Decile Lift
- `double_lift_glm_vs_xgb.png` — XGBoost vs GLM Double-Lift Karşılaştırması
- `lorenz_gini_curves.png` — Aktüeryal Lorenz Eğrileri & Normalize Gini
