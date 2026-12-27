# Uçtan Uca Sigorta Fiyatlandırma, Hasar Veri Ambarı ve Yönetici BI Platformu

[![CI](https://github.com/Cenkckr/insurance-pricing-bi-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Cenkckr/insurance-pricing-bi-platform/actions/workflows/ci.yml)
[![Live Demo](https://img.shields.io/badge/Streamlit-Live%20Demo-FF4B4B?logo=streamlit&logoColor=white)](https://cenkckr-insurance-pricing-bi-platform-appstreamlit-app-pvwtsd.streamlit.app/)

*End-to-End Insurance Pricing, Claim Data Warehouse, Governance & Executive BI Platform*

Açık motor/elementer sigorta poliçe ve hasar verisi (`freMTPL2` OpenML) üzerinde **yıldız şema veri ambarı (PostgreSQL 16 / SQLite fallback)**, **SQL KPI görünümleri (CTE & window function)**, **veri sızıntısız frekans–şiddet ve Tweedie saf prim modelleme (GLM Baseline, Random Forest, XGBoost, Large-Loss/Balance Kalibrasyonu, 5-Fold CV)**, **SHAP açıklanabilir yapay zeka (XAI)**, **PSI/CSI Drift & SIU Fraud Triage Yönetişimi**, **Power BI DAX ölçü dokümantasyonu**, **What-If Tarife Simülatörü** ve **5 sekmeli interaktif Streamlit arayüzünü** tek repoda birleştiren portföy projesidir.

> [!NOTE] Aktüeryal Şeffaflık & Anti-Halüsinasyon Bildirimi
> - Bu README'deki tüm satır sayıları, veri kalitesi metrikleri, model doğrulama skorları, drift/fraud çıktıları ve görseller **gerçekte çalıştırılmış kodun çıktılarıdır**.
> - Ham `freMTPL2` veri setinde sigortacı tarife primi ve poliçe takvim tarihi bulunmadığından `estimated_premium` (deterministik aktüeryal teknik prim yaklaşımı) ve `policy_date` (2023–2024 deterministik dönem ataması) türetilmiş zenginleştirmelerdir.
> - Hızlı test / CI için deterministik sentetik veri modu (`--mode synthetic`) mevcuttur.

---

## 1. Problem Tanımı ve İş Amacı

Motor/elementer sigorta portföylerinde fiyatlandırma (pricing), model yönetişimi ve kârlılık kararları üç temel soruyu güvenilir biçimde yanıtlamayı gerektirir:

1. **Veri & KPI Yönetişimi:** Dağınık poliçe ve hasar kayıtlarını tekil yıldız şema (`dim_region`, `dim_date`, `dim_policy`, `fact_claims`) altında birleştirerek frekans, şiddet, saf prim ve hasar/prim oranını (`Loss Ratio`) bölge, dönem ve risk segmenti kırılımında izlemek.
2. **Aktüeryal Risk Modelleme & Kalibrasyon:** Sıfır-şişkinlikli hasar frekansını (`Poisson`) ve sağa çarpık ağır kuyruklu hasar şiddetini (`Gamma` + `€50,000` büyük hasar kırpma yüklemesi) klasik **GLM** baseline, **Random Forest**, **XGBoost Two-Stage** ve tek aşamalı **Tweedie (`p=1.5`)** modelleriyle kıyaslamak; **Double-Lift**, **Lorenz/Gini** ve **5-Fold CV** ile kararlılığını doğrulamak.
3. **Açıklanabilirlik, Drift/Fraud İzleme & Karar Desteği:** Model kararlarını **SHAP** (global/lokal) ile şeffaflaştırmak, **PSI/CSI drift + segment A/E kalibrasyonu + `IsolationForest` SIU hasar anomali kuyruğu** üretmek, **What-If Tarife Simülatörü** ve **Power BI DAX** ölçüleriyle yönetici aksiyonuna bağlamak.

---

## 2. Veri Seti ve EDA

- **Birincil Veri Seti:** OpenML French MTPL — `freMTPL2freq` (ID `41214`, `678,013` poliçe) ve `freMTPL2sev` (ID `41215`, `26,639` hasar kaydı).
- **Sentetik Fallback Modu:** Gerçek veri indirmeden uçtan uca test için `--mode synthetic` (`src/data_loader.py`).
- **EDA Notebook:** [notebooks/01_eda_fremtpl2.ipynb](notebooks/01_eda_fremtpl2.ipynb).

### Veri Kalitesi & Frekans–Şiddet Mutabakatı (`reports/faz1_etl_report.md`)

| Metrik | Gerçek Ölçüm |
|---|---:|
| Ham Poliçe Satırı (`freMTPL2freq`) | `678,013` |
| Ham Hasar Satırı (`freMTPL2sev`) | `26,639` |
| Temiz Poliçe Satırı (`fact_claims`) | `678,013` |
| Sıfır-Hasarlı Poliçe Oranı | `96.3210%` (`653,069` poliçe) |
| Hasarlı Poliçe Sayısı (`claim_amount > 0`) | `24,944` |
| Mutabık Toplam Hasar Adedi | `26,406` |
| `exposure_capped_count` (`<= 1.0`) | `1,224` |
| `claimnb_capped_count` (`<= 4`) | `9` |
| `freq_claims_without_sev` (`ClaimNb > 0`, tutar `0`) | `9,116` |
| `sev_orphan_policies` (`freq` tablosunda yok) | `6` |
| Toplam Maruziyet (`exposure`) | `358,360.11` |
| Toplam Hasar Tutarı | `59,909,216.50` |
| Toplam Tahmini Prim (`estimated_premium`) | `63,607,761.61` |

### Sağa Çarpık Hasar Şiddeti Dağılımı (`claim_amount > 0`, `n = 24,944`)

- **Medyan (P50):** `€1,172.00`
- **P75:** `€1,346.40` | **P90:** `€3,000.00` | **P95:** `€5,026.20`
- **P99:** `€18,278.38` | **Maksimum:** `€4,075,400.56`

### Portföy SQL KPI Özeti (`vw_portfolio_kpi_summary`)

| KPI | Değer |
|---|---:|
| Hasar Frekansı | `0.0737` (`7.37%`) |
| Hasar Şiddeti (Ort. Hasar) | `€2,268.77` |
| Saf Prim (`Pure Premium`) | `€167.18` |
| Hasar / Prim Oranı (`Loss Ratio`) | `0.9419` (`94.19%`) |

---

## 3. Modelleme ve Gerçek Metrik Tablosu

Tüm modeller **80/20 `policy_id` kesişimsiz, `has_claim` tabakalı ayrım** üzerinde (`542,410` train / `135,603` test; şiddet alt kümesi `19,955` train / `4,989` test, `seed = 42`) ve `sklearn.pipeline.Pipeline` içinde yalnızca eğitim setinde `fit` edilerek çalıştırılmıştır ([reports/faz2_modeling_report.md](reports/faz2_modeling_report.md)).

- **Büyük Hasar Kırpma & Kalibrasyon (Eğitim Seti İçi):** `LARGE_LOSS_CAP = €50,000`, eğitim setinde `68` büyük hasar, büyük hasar yükleme faktörü `1.3283x`, Two-Stage Balance kalibrasyon çarpanı `1.0693x`.

### 3.1 Frekans Modelleri (`target = claim_count / exposure`, weight = `exposure`)

| Model | Poisson Deviance | RMSE | MAE | PR-AUC | ROC-AUC | Gini |
|---|---:|---:|---:|---:|---:|---:|
| `glm_poisson` | `0.45980` | `0.20343` | `0.07292` | `0.09131` | `0.69089` | `0.38178` |
| `random_forest` | `0.45093` | `0.20208` | `0.07230` | `0.11182` | `0.70450` | `0.40899` |
| `xgboost_poisson` | **`0.44857`** | **`0.20180`** | **`0.07191`** | **`0.11589`** | **`0.70935`** | **`0.41870`** |

### 3.2 Şiddet Modelleri (`target = claim_amount / claim_count`, weight = `claim_count`)

| Model | Gamma Deviance | RMSE | MAE | Median AE | Ort. Tahmin | Ort. Gerçek |
|---|---:|---:|---:|---:|---:|---:|
| `glm_gamma` | **`1.45210`** | `6,607.66` | `1,911.68` | `1,225.32` | `2,255.29` | `1,942.49` |
| `random_forest_log` | `2.07318` | `6,646.92` | `1,247.08` | `341.95` | `970.38` | `1,942.49` |
| `xgboost_gamma` | `1.45684` | `6,599.95` | `1,548.16` | `769.11` | `1,772.17` | `1,942.49` |
| `xgboost_gamma_capped` | `1.45963` | **`6,590.28`** | `1,463.90` | `676.18` | `1,652.62` | `1,942.49` |

### 3.3 Bileşik Saf Prim, Tweedie (`p=1.5`) & Normalize Gini (Test Seti)

| Portföy Modeli | Gerçek Toplam Hasar | Tahmini Toplam Hasar | A/E Oranı | Tweedie Dev. | Norm. Gini | MAE | RMSE |
|---|---:|---:|---:|---:|---:|---:|---:|
| `GLM Baseline (Poisson x Gamma)` | `10,285,497.32` | `12,039,902.43` | `0.8543` | `77.2552` | `0.2562` | `153.21` | `1,532.60` |
| `XGBoost (Poisson x Gamma)` | `10,285,497.32` | `9,434,947.91` | `1.0901` | `75.3864` | `0.3439` | `135.19` | `1,530.83` |
| `XGBoost Calibrated (Large-Loss + Balance)` | `10,285,497.32` | `12,424,935.91` | `0.8278` | **`75.3467`** | **`0.3490`** | `154.13` | **`1,530.26`** |
| `GLM Tweedie (p=1.5)` | `10,285,497.32` | `12,458,706.48` | `0.8256` | `77.4554` | `0.2665` | `155.64` | `1,538.33` |
| `XGBoost Tweedie (p=1.5)` | `10,285,497.32` | `8,196,715.86` | `1.2548` | `77.2446` | `0.3248` | **`127.58`** | `1,530.89` |

- **XGBoost Decile 10 / Decile 1 Lift Oranı:** **`7.21x`** (`€61.48` → `€443.05` gerçek saf prim).
- **5-Fold CV Kararlılığı (Eğitim İçi):** `glm_poisson` PoissonDev `0.45805 ± 0.00157` / ROC-AUC `0.68807 ± 0.00295` | `xgboost_poisson` PoissonDev **`0.44699 ± 0.00172`** / ROC-AUC **`0.70630 ± 0.00397`**.
- **SHAP Global Top 3:** Frekans (`bonus_malus`, `driv_age`, `density`) | Şiddet (`driv_age`, `veh_age`, `bonus_malus`).

### 3.4 Model Yönetişimi, PSI/CSI Drift & SIU Fraud Triage (`reports/v1_1_governance_report.md`)

- **Zamansal Drift (2023 → 2024):** Predicted Pure Premium **Score PSI = `0.00003`** (`Stable`).
- **Stress-Shift Doğrulaması:** Kontrollü risk kayması kohortunda (`bonus_malus * 1.25`, `driv_age - 8`) **Score PSI = `2.41643`** (`Significant Drift` alarmı doğrulandı).
- **SIU Hasar Anomali Kuyruğu (`IsolationForest`, contamination=`2%`):** `24,944` hasarlı poliçeden **`465` Yüksek Öncelikli (SIU)** (`€23,105,743.18`) ve `316` Orta Öncelikli vaka ayrıştırıldı.

---

## 4. Görsel/SHAP Çıktıları

### Power BI DAX & Yönetici Dashboard Görselleri (`bi/`)
- DAX Ölçü Dokümantasyonu: [bi/dax_measures.md](bi/dax_measures.md)
- Power BI `.pbix` Kurulum Kontrol Listesi: [bi/POWERBI_BUILD_CHECKLIST.md](bi/POWERBI_BUILD_CHECKLIST.md)

![Executive KPI Overview](bi/screenshots/01_executive_kpi_overview.png)
![Regional Loss Ratio](bi/screenshots/02_regional_loss_ratio_map.png)
![Risk Segment Heatmap](bi/screenshots/03_risk_segment_heatmap.png)

### Aktüeryal Doğrulama, SHAP & Governance (`reports/figures/`)

![Double-Lift GLM vs XGBoost](reports/figures/double_lift_glm_vs_xgb.png)
![Lorenz Curves & Normalized Gini](reports/figures/lorenz_gini_curves.png)
![Governance PSI & Calibration](reports/figures/governance_psi_and_calibration.png)
![SHAP Frequency Summary](reports/figures/shap_freq_summary_bar.png)
![SHAP Frequency Beeswarm](reports/figures/shap_freq_beeswarm.png)
![SHAP Severity Summary](reports/figures/shap_sev_summary_bar.png)
![SHAP Local Waterfall](reports/figures/shap_local_high_risk_waterfall.png)
![Pure Premium Decile Lift](reports/figures/pure_premium_decile_lift.png)

---

## 5. Kurulum & Tek Komut Çalıştırma

### Ortam Kurulumu
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
# (Yalnızca Streamlit uygulaması için: pip install -r requirements.txt)
```

### Opsiyonel: PostgreSQL 16 (Varsayılan Otomatik SQLite Fallback)
```powershell
docker compose up -d
# .env içine ekleyin:
# DATABASE_URL=postgresql+psycopg2://insurance_user:changeme@localhost:5432/insurance_dw
```

### Tek Komut Uçtan Uca Boru Hattı (ETL → Modelleme → SHAP → Governance → BI)
```powershell
# Gerçek OpenML freMTPL2 veri setiyle (678,013 poliçe)
.\.venv\Scripts\python.exe -m src.pipeline --mode real

# Hızlı deterministik sentetik test modu
.\.venv\Scripts\python.exe -m src.pipeline --mode synthetic
```

### 5 Sekmeli Streamlit Uygulaması (Canlı Demo Desteği Dahil), Testler ve Lint
```powershell
.\.venv\Scripts\streamlit.exe run app/streamlit_app.py
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\ruff.exe check src tests app
```

- **Canlı Web App (Streamlit Community Cloud):** **[https://cenkckr-insurance-pricing-bi-platform-appstreamlit-app-pvwtsd.streamlit.app/](https://cenkckr-insurance-pricing-bi-platform-appstreamlit-app-pvwtsd.streamlit.app/)** (5 sekmenin tamamı sıfır hata ile canlıda çalışır; yerelde kısayol için `Canli_Web_App.url`).
- **Windows Yerel Başlatıcı:** Yerelde tam `678,013` poliçelik sürümü çift tıklayarak açmak için kök dizindeki `uygulamayi_ac.bat` dosyasını kullanabilirsiniz.
- **GitHub Actions CI:** Her `push`/`PR`'da `ruff`, `python -m pytest` **ve canlı `postgres:16-alpine` service container** üzerinde yıldız şema + 4 SQL KPI görünümü doğrulaması (`.github/workflows/ci.yml`) otomatik çalışır.

---

## 6. Proje Yapısı

```text
insurance-pricing-bi-platform/
├── .github/workflows/ci.yml        # Ruff, pytest & PostgreSQL 16 CI pipeline
├── .streamlit/config.toml          # Kurumsal Streamlit tema & sunucu ayarları
├── app/
│   └── streamlit_app.py            # 5 sekmeli Pricing, BI, What-If, Governance & SHAP UI
├── bi/
│   ├── dax_measures.md             # Power BI DAX ölçüleri ve yıldız şema rehberi
│   ├── POWERBI_BUILD_CHECKLIST.md  # 5 dakikalık .pbix oluşturma rehberi
│   └── screenshots/                # 3 yönetici KPI dashboard PNG çıktısı
├── data/                           # Ham/işlenmiş veri (gitignore'da)
├── notebooks/
│   └── 01_eda_fremtpl2.ipynb       # Keşifsel veri analizi (EDA)
├── reports/
│   ├── figures/                    # 8 SHAP, Lift, Double-Lift, Lorenz & Governance PNG
│   ├── faz1_etl_report.md          # Veri kalitesi & SQL KPI raporu
│   ├── faz2_modeling_report.md     # Model karşılaştırma, Tweedie, CV & SHAP raporu
│   ├── faz3_bi_report.md           # BI CSV export & dashboard raporu
│   ├── v1_1_governance_report.md   # PSI/CSI drift, kalibrasyon & SIU Fraud raporu
│   ├── model_metrics.json          # Gerçek model JSON metrikleri
│   ├── governance_metrics.json     # Gerçek drift/kalibrasyon/fraud JSON metrikleri
│   ├── shap_top_features.json      # Gerçek top-10 SHAP önem skorları
│   └── PROGRESS.md                 # Kalıcı proje ilerleme günlüğü
├── sql/
│   ├── schema.sql                  # PostgreSQL / SQLite yıldız şema
│   └── kpi_views.sql               # CTE & window function KPI görünümleri
├── src/
│   ├── config.py                   # Sabitler, yollar ve DB bağlantısı
│   ├── data_loader.py              # OpenML freMTPL2 & sentetik veri üretici
│   ├── etl.py                      # Temizleme, mutabakat & DW yükleyici
│   ├── train.py                    # GLM/RF/XGBoost, Tweedie, Large-Loss, CV & Lift
│   ├── explain.py                  # SHAP, Decile Lift, Double-Lift & Lorenz grafikleri
│   ├── monitoring.py               # PSI/CSI drift, A/E kalibrasyon & SIU Fraud Triage
│   ├── simulator.py                # What-If tarife ve fiyat elastikiyeti simülatörü
│   ├── scoring.py                  # Canlı poliçe skorlama & lokal SHAP
│   ├── bi_export.py                # Power BI CSV export & PNG dashboard renderer
│   ├── verify_postgres.py          # Canlı PostgreSQL 16 şema & KPI doğrulayıcı
│   └── pipeline.py                 # Tek komut uçtan uca orkestratör
├── tests/
│   ├── test_etl_sql.py             # ETL, FK ve SQL KPI doğrulama testleri
│   ├── test_ml_xai.py              # Modelleme, serileştirme & SHAP testleri
│   ├── test_bi_export.py           # DAX dokümanı, BI CSV & PNG testleri
│   ├── test_v1_1_upgrades.py       # Tweedie, PSI/CSI, Fraud & Simulator testleri
│   └── test_app_e2e.py             # Uçtan uca pipeline & Streamlit AppTest
├── docker-compose.yml              # Yerel PostgreSQL 16 servisi
├── requirements.txt
└── README.md
```
