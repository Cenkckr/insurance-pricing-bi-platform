# PROGRESS.md — Oturum ve İlerleme Raporu

Bu dosya; seanslar boyunca tamamlanan kilometre taşlarını, mimari kararları, doğrulama kanıtlarını ve `backlog.md` `Done` bölümünden rotasyona uğrayan eski görev kayıtlarını kalıcı olarak belgeler.

---

## [2026-12-27 14:26] — Proje Başlangıç Kurulumu
- **Durum:** Tamamlandı
- **Kapsam:**
  - `AGENTS.md` tek kaynak (SSOT) ve `GEMINI.md` / `CLAUDE.md` ince yönlendiricileri kuruldu.
  - `@CONST.md` değişmez kurallar ve sistem sabitleri kütüğü oluşturuldu.
  - `@backlog.md` Anti-Half-Done kalkanı ve `@backlog-log.md` çalışma logu bağlandı.
  - `reports/` dizini merkezi analiz ve rapor arama merkezi olarak tayin edildi.
  - `.env` gizlilik koruması `.gitignore` ile sağlandı.
  - Yerel Git deposu başlatıldı ve ilk sürüm commit'lendi.

---

## [2026-12-27 14:37] — Faz 0 & Faz 1: Yönetişim, Yıldız Şema Veri Ambarı & ETL
- **Durum:** Tamamlandı
- **Değişen / Oluşturulan Dosyalar:**
  - `AGENTS.md`, `CONST.md`, `.gitignore`, `.env.example`, `backlog.md`, `backlog-log.md`
  - `requirements.txt`, `docker-compose.yml`
  - `sql/schema.sql`, `sql/kpi_views.sql`
  - `src/__init__.py`, `src/config.py`, `src/data_loader.py`, `src/etl.py`
  - `tests/test_etl_sql.py`
  - `reports/faz1_etl_report.md`
- **Doğrulama Çıktıları:**
  - `pytest -v`: `3 passed in 0.78s`
  - `ruff check src tests`: `0 remaining`
  - `python -m src.etl --mode real --report reports/faz1_etl_report.md`: `678,013` poliçe yüklendi (`dim_region`: 22, `dim_date`: 731, `dim_policy`: 678,013, `fact_claims`: 678,013); Portföy Frekans: `0.0737`, Şiddet: `2,268.77`, Saf Prim: `167.18`, Loss Ratio: `0.9419`.
- **Rapor:** [faz1_etl_report.md](faz1_etl_report.md)

---

## [2026-12-27 14:42] — Faz 2: Modelleme (GLM / RF / XGBoost), SHAP XAI & EDA
- **Durum:** Tamamlandı
- **Değişen / Oluşturulan Dosyalar:**
  - `AGENTS.md`, `backlog.md`, `backlog-log.md`, `src/config.py`
  - `src/train.py`, `src/explain.py`, `notebooks/01_eda_fremtpl2.ipynb`, `tests/test_ml_xai.py`
  - `reports/faz2_modeling_report.md`, `reports/model_metrics.json`, `reports/shap_top_features.json`
  - `reports/figures/*.png` (5 SHAP ve Decile Lift grafiği)
- **Doğrulama Çıktıları:**
  - GitHub repo oluşturuldu ve Faz 0–1 push edildi: `https://github.com/Cenkckr/insurance-pricing-bi-platform`
  - `ruff check src tests`: `All checks passed!`
  - `pytest -v`: `5 passed in 4.20s`
  - Tam `freMTPL2` (`542,410` train / `135,603` test):
    - `glm_poisson` PoissonDev `0.45980`, ROC-AUC `0.69089`, PR-AUC `0.09131`
    - `random_forest` PoissonDev `0.45093`, ROC-AUC `0.70450`, PR-AUC `0.11182`
    - `xgboost_poisson` PoissonDev `0.44857`, ROC-AUC `0.70935`, PR-AUC `0.11589`
    - `glm_gamma` GammaDev `1.45210`, MAE `1,911.68`, RMSE `6,607.66`
    - `xgboost_gamma` GammaDev `1.45684`, MAE `1,548.16`, RMSE `6,599.95`
    - XGBoost Decile 10 / Decile 1 Lift: **`7.21x`** (`61.48` -> `443.05`)
  - SHAP Top 3: Frekans (`bonus_malus`, `driv_age`, `density`), Şiddet (`driv_age`, `veh_age`, `bonus_malus`)
- **Rapor:** [faz2_modeling_report.md](faz2_modeling_report.md)

---

## [2026-12-27 14:46] — Faz 3: Power BI DAX, BI Export & Yönetici KPI Görselleri
- **Durum:** Tamamlandı
- **Değişen / Oluşturulan Dosyalar:**
  - `AGENTS.md`, `backlog.md`, `backlog-log.md`, `src/config.py`
  - `bi/dax_measures.md`, `src/bi_export.py`, `tests/test_bi_export.py`
  - `bi/screenshots/01_executive_kpi_overview.png`
  - `bi/screenshots/02_regional_loss_ratio_map.png`
  - `bi/screenshots/03_risk_segment_heatmap.png`
  - `reports/faz3_bi_report.md`
- **Doğrulama Çıktıları:**
  - Faz 2 (`a957fde`) GitHub `origin/main` dalına push edildi.
  - `ruff check src tests`: `All checks passed!`
  - `pytest -v`: `7 passed, 1 warning in 5.33s`
  - `python -m src.bi_export --report reports/faz3_bi_report.md`: `7` CSV export (`data/processed/bi_export/`), `3` PNG (`bi/screenshots/`) — görsel QA yapıldı, eksen çakışması ve `R82` etiket boşluğu düzeltilip yeniden render edildi.
- **Rapor:** [faz3_bi_report.md](faz3_bi_report.md)

---

## [2026-12-27 14:54] — Faz 4: Ürünleştirme, Streamlit, E2E Testler, README & `@verifier`
- **Durum:** Tamamlandı
- **Değişen / Oluşturulan Dosyalar:**
  - `AGENTS.md`, `backlog.md`, `backlog-log.md`, `README.md`
  - `src/etl.py`, `src/train.py`, `src/explain.py` (test izolasyonu iyileştirmeleri)
  - `src/scoring.py`, `src/pipeline.py`, `app/streamlit_app.py`, `tests/test_app_e2e.py`
  - `reports/model_metrics.json`, `reports/shap_top_features.json` (gerçek `freMTPL2` metrikleri geri yüklendi)
- **Doğrulama Çıktıları:**
  - Faz 3 (`92972ce`) GitHub `origin/main` dalına push edildi.
  - `ruff check src tests app`: `All checks passed!`
  - `pytest -v`: `9 passed, 2 warnings in 11.80s` (izole E2E + Streamlit `AppTest` dahil)
  - Test izolasyonu doğrulaması: `reports/model_metrics.json` `total_policies=678013`, `reports/shap_top_features.json` `n_freq_sample=2000`.
  - Bağımsız `@verifier`: 6 README bölümü PASS, metrik/SHAP paritesi PASS, 8 görsel yolu PASS, sır/credential taraması PASS, test hijyeni PASS.

---

## [2026-12-27 15:10] — v1.1 Yükseltme: Aktüeryal Derinlik, Governance/Fraud, What-If & PostgreSQL 16 CI
- **Durum:** Tamamlandı
- **Değişen / Oluşturulan Dosyalar:**
  - `CONST.md`, `AGENTS.md`, `backlog.md`, `backlog-log.md`, `README.md`, `src/config.py`
  - `src/train.py`, `src/explain.py`, `src/monitoring.py`, `src/simulator.py`, `src/scoring.py`, `src/pipeline.py`, `src/verify_postgres.py`
  - `.github/workflows/ci.yml`, `.streamlit/config.toml`, `bi/POWERBI_BUILD_CHECKLIST.md`
  - `app/streamlit_app.py` (5 sekme + tek tık demo bootstrap)
  - `tests/test_v1_1_upgrades.py`, `tests/test_ml_xai.py`, `tests/test_app_e2e.py`
  - `reports/faz2_modeling_report.md`, `reports/v1_1_governance_report.md`, `reports/model_metrics.json`, `reports/governance_metrics.json`
  - `reports/figures/double_lift_glm_vs_xgb.png`, `lorenz_gini_curves.png`, `governance_psi_and_calibration.png`
- **Doğrulama Çıktıları:**
  - `ruff check src tests app`: `All checks passed!`
  - `pytest -v`: `12 passed, 2 warnings in 14.36s`
  - Tam `freMTPL2`: `XGBoost Calibrated (Large-Loss + Balance)` TweedieDev **`75.3467`**, Norm. Gini **`0.3490`**; 5-Fold CV `xgboost_poisson` ROC-AUC **`0.70630 ± 0.00397`**; 2023→2024 Score PSI `0.00003` (`Stable`), Stress Score PSI `2.41643` (`Significant Drift`); SIU High Priority **`465`** vaka (`€23,105,743.18`).
  - Bağımsız `@verifier`: **PASS** (0 tutarsızlık, 11/11 PNG diskte, 0 sır, 0 skip/mock).
- **Rapor:** [v1_1_governance_report.md](v1_1_governance_report.md)

---

## [2026-12-27 15:23] — Son Rötuş: CI `pythonpath` Düzeltmesi, Repo Temizliği & CV-Bot Kaydı
- **Durum:** Tamamlandı
- **Değişen / Silinen Dosyalar:**
  - `pyproject.toml` (eklendi: `pythonpath = ["."]`, `testpaths = ["tests"]`)
  - `.github/workflows/ci.yml` (`run: python -m pytest -v`)
  - `sigorta_fiyatlandirma.txt` (public repodan kaldırıldı)
  - `backlog.md`, `backlog-log.md`, `reports/PROGRESS.md`
- **Bulgular:** İlk CI koşumunda (`#52107600396`) `postgres-integration` **success** geçti, `lint-and-test` yalnızca `pytest`'in `src` paketini bulamaması nedeniyle fail olmuştu (`pyproject.toml` ile düzeltildi).

---

## [2026-12-27 15:32] — Streamlit Community Cloud Sıfır-Tık Auto-Bootstrap & Windows Başlatıcı
- **Durum:** Tamamlandı
- **Değişen / Oluşturulan Dosyalar:**
  - `src/pipeline.py` (`bootstrap_cloud_demo()`), `app/streamlit_app.py` (otomatik cloud demo modu)
  - `.streamlit/config.toml` (`gatherUsageStats = false`), `uygulamayi_ac.bat` (çift tık başlatıcı)
  - `tests/test_app_e2e.py` (`test_bootstrap_cloud_demo_isolated`), `README.md` (tek tık deploy linki)
  - `backlog.md`, `backlog-log.md`, `reports/PROGRESS.md`

---

## [2026-12-27 16:35] — Canlı Streamlit Community Cloud Demo Yayını & Kısayol
- **Durum:** Tamamlandı
- **Canlı Adres:** `https://cenkckr-insurance-pricing-bi-platform-appstreamlit-app-pvwtsd.streamlit.app/` (5 sekmenin tamamı 0 exception ile tarayıcıda doğrulandı)
- **Değişen / Eklenen Dosyalar:** `README.md` (Live Demo rozeti), `Canli_Web_App.url` (çift tık canlı kısayol), `backlog.md` (8 Done sınırı korunarak en eski kayıt rotasyona uğradı), `backlog-log.md`, `reports/PROGRESS.md`.

---

## [2026-12-27 16:40] — UI Makyajı & Karanlık Mod (Akur8 × Sigortam.net)
- **Durum:** Tamamlandı
- **Benchmark:** `akur8.com` (koyu lacivert/camgöbeği kurumsal aktüeryal hero, trust pill'ler) ve `sigortam.net` (3'lü karşılaştırmalı teklif kartları, vurgulu önerilen kart, sıcak turuncu rozetler, Inter tipografi).
- **Değişen / Oluşturulan Dosyalar:** `app/theme.py` (LIGHT/DARK token + CSS + HTML kart bileşenleri + `style_plotly_fig`), `app/streamlit_app.py` (Karanlık Mod toggle, 3 hızlı risk profili, kırpılmasız KPI/Teklif kartları, 5 sekmede tam tema uyumu), `.streamlit/config.toml`, `tests/test_app_e2e.py`.

---

## [2026-12-27 16:53] — Bespoke Editorial UI Refactor (Zero Emoji & 100% Native Plotly)
- **Durum:** Tamamlandı
- **Değişen Dosyalar:** `app/theme.py`, `app/streamlit_app.py`, `tests/test_app_e2e.py`.
- **Özet:** Tüm emojiler ve gömülü statik PNG ekran görüntüleri kaldırıldı; `Plus Jakarta Sans` + `Inter` + `JetBrains Mono` tipografi, minimal SVG marka işareti, tek satır editoryal başlık, tüm 5 sekmede %100 canlı interaktif Light/Dark Plotly grafikleri ve temalı HTML tablolar (`render_data_table_html`) ile gerçek ürün görünümüne geçildi.

---

## [2026-12-27 17:30] — Aurelia Assurance Heritage Teması, Tipografi & Üst EN/TR Dil Seçicisi
- **Durum:** Tamamlandı
- **Değişen / Oluşturulan Dosyalar:**
  - `app/i18n.py` (yeni: EN/TR sözlük, durum ve yakıt çeviri yardımcıları)
  - `app/theme.py` (Alabaster/Alpine Emerald/Burnished Brass & Forest Obsidian paleti, `Fraunces` + `DM Sans` + `IBM Plex Mono` fontları, özel SVG kalkan/elmas arma, `render_topbar_brand_html`, i18n uyumlu kart/tablo bileşenleri)
  - `app/streamlit_app.py` (üst `st.segmented_control` EN/TR seçici, 5 sekmenin ve tüm Plotly/tablo/sidebar bileşenlerinin çift dilli hale getirilmesi, Alpine Emerald frekans ısı haritası)
  - `.streamlit/config.toml` (Aurelia Assurance Light paleti ile hizalandı)
  - `tests/test_app_e2e.py` (font/palet doğrulaması, EN/TR builder testleri ve TR `AppTest` geçiş testi)
- **Doğrulama Çıktıları:**
  - `ruff check src tests app`: `All checks passed!`
  - `python -m pytest -v`: `14 passed, 2 warnings in 16.37s`
