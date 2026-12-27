# backlog.md — Yarım Kalan İş Kalkanı (Anti-Half-Done Shield)

> [!IMPORTANT] **Anti-Half-Done & Hafif Pano Kuralı**
> - Ne zaman bir görev oturum sonuna kadar yetişmez, engellenir veya yarıda bırakılırsa; nerede kalındığını, nelerin tamamlandığını ve bir sonraki somut kabul kriterini buraya yazmak ZORUNLUDUR.
> - `✅ Tamamlanan Görevler Arşivi (Done)` bölümünde **yalnızca son 8 görev** (her biri 1–2 satır) tutulur; daha eski ve detaylı kayıtlar `reports/PROGRESS.md` dosyasına taşınır (hedef tavan: `<= 150 satır / 15 KB`).

---

## 🚀 Aktif / Yürütülen Görev (In Progress)
*(Şu an üzerinde çalışılan tek odak görevi)*

- **Aktif Görev:** Yok (v1.1 yükseltmesi dahil tüm fazlar tamamlandı ve `@verifier` tarafından 0 bulgu ile doğrulandı).
- **Sonraki Odak:** Yok (Proje GitHub'a push edilmeye ve portföy paylaşımına hazır).

---

## 🛑 Yarım Kalan İş / Askıdaki Görevler (Anti-Half-Done Checkpoint)
*(Oturum biterken veya kesinti anında doldurulan alan)*

- **Beklemede Olan Görev:** Yok

<!--
Örnek format:
### [Görev Adı] — Durdurulma Tarihi: YYYY-MM-DD HH:MM
- **Tamamlanan Kısımlar:** Yapılan işlerin özeti ve dosya yolları.
- **Kaldığı Yer & Blokaj:** Hangi fonksiyon/test aşamasında kesildi, neden durdu?
- **Doğrulama Durumu:** Testler geçti mi, hata mesajı var mı?
- **Sonraki Somut Kabul Kriteri (Next Action):** Bir sonraki oturumda yapılacak ilk 1-2 net eylem.
-->

---

## 📋 Bekleyen Görevler (Backlog Items)
*(Öncelik sırasına göre planlanan geliştirmeler)*

- *(Tüm planlı görevler tamamlandı.)*

---

## ✅ Tamamlanan Görevler Arşivi (Done)
*(Yalnızca son 8 görev — detaylar ve eskiler `reports/PROGRESS.md` içinde)*

- [x] **[2026-12-27 16:35] Canlı Web App Rozeti & Kısayol:** Python 3.12 Streamlit Cloud yayını (`pvwtsd.streamlit.app`) 5 sekmede 0 hata ile doğrulandı; `README.md` başına **Live Demo** rozeti ve `Canli_Web_App.url` kısayolu eklendi.
- [x] **[2026-12-27 15:32] Streamlit Cloud Sıfır-Tık Auto-Bootstrap & Başlatıcı:** `bootstrap_cloud_demo()` (`src/pipeline.py`), `app/streamlit_app.py` otomatik demo modu, `.streamlit/config.toml` (`gatherUsageStats = false`), `uygulamayi_ac.bat` ve `README.md` tek tık deploy linki eklendi; `ruff` 0 hata, `pytest` 13/13 PASS.
- [x] **[2026-12-27 15:23] CI Düzeltmesi, Repo Temizliği & CV-Bot Kaydı:** `pyproject.toml` (`pythonpath = ["."]`) eklendi, `.github/workflows/ci.yml` (`python -m pytest -v`) düzeltildi, `sigorta_fiyatlandirma.txt` repodan kaldırıldı ve proje `cv-bot` ana CV'lerine eklendi.
- [x] **[2026-12-27 15:10] v1.1 Yükseltme — Tweedie, Large-Loss/Balance, Double-Lift/Lorenz, 5-Fold CV, PSI/Fraud Governance, What-If & PG16 CI:** `src/train.py`, `src/explain.py`, `src/monitoring.py`, `src/simulator.py`, `src/verify_postgres.py`, `.github/workflows/ci.yml`, `.streamlit/config.toml`, 5 sekmeli `app/streamlit_app.py`, `bi/POWERBI_BUILD_CHECKLIST.md`, `tests/test_v1_1_upgrades.py` ve `README.md` güncellendi; `ruff` 0 hata, `pytest` 12/12, `@verifier` 0 bulgu PASS.
- [x] **[2026-12-27 14:54] Faz 4 — Ürünleştirme, E2E Testler, README & `@verifier`:** Test izolasyonu düzeltildi, `src/scoring.py`, `src/pipeline.py`, `app/streamlit_app.py`, `tests/test_app_e2e.py` ve 6 başlıklı `README.md` oluşturuldu; `pytest` 9/9, `ruff` 0 hata ve bağımsız `@verifier` denetimi PASS.
- [x] **[2026-12-27 14:46] Faz 3 — Power BI DAX, BI Export & Yönetici Görselleri:** `bi/dax_measures.md`, `src/bi_export.py`, `tests/test_bi_export.py` oluşturuldu; 7 Power BI CSV (`data/processed/bi_export/`) ve görsel QA'dan geçmiş 3 KPI dashboard PNG (`bi/screenshots/`) üretildi, pytest 7/7 ve ruff 0 hata ile geçti (`reports/faz3_bi_report.md`).
- [x] **[2026-12-27 14:42] Faz 2 — Modelleme, SHAP XAI & EDA:** `src/train.py`, `src/explain.py`, `notebooks/01_eda_fremtpl2.ipynb`, `tests/test_ml_xai.py` eklendi; tam `freMTPL2` (542,410 train / 135,603 test) üzerinde GLM/RF/XGBoost eğitildi (`xgboost_poisson` ROC-AUC `0.70935`, Decile 10/1 Lift `7.21x`), 5 SHAP/Lift grafiği üretildi, pytest 5/5 ve ruff 0 hata ile geçti (`reports/faz2_modeling_report.md`).
- [x] **[2026-12-27 14:37] Faz 0 & Faz 1 — Yönetişim, Yıldız Şema Veri Ambarı & ETL:** `.venv` kuruldu, `AGENTS.md`/`CONST.md`/`.gitignore`/`.env.example` güncellendi, `sql/schema.sql`, `sql/kpi_views.sql`, `src/data_loader.py`, `src/etl.py`, `tests/test_etl_sql.py` yazıldı; gerçek `freMTPL2` (678,013 poliçe) yüklendi, pytest 3/3 ve ruff 0 hata ile geçti (`reports/faz1_etl_report.md`).
