# backlog.md — Yarım Kalan İş Kalkanı (Anti-Half-Done Shield)

> [!IMPORTANT] **Anti-Half-Done & Hafif Pano Kuralı**
> - Ne zaman bir görev oturum sonuna kadar yetişmez, engellenir veya yarıda bırakılırsa; nerede kalındığını, nelerin tamamlandığını ve bir sonraki somut kabul kriterini buraya yazmak ZORUNLUDUR.
> - `✅ Tamamlanan Görevler Arşivi (Done)` bölümünde **yalnızca son 8 görev** (her biri 1–2 satır) tutulur; daha eski ve detaylı kayıtlar `reports/PROGRESS.md` dosyasına taşınır (hedef tavan: `<= 150 satır / 15 KB`).

---

## 🚀 Aktif / Yürütülen Görev (In Progress)
*(Şu an üzerinde çalışılan tek odak görevi)*

- **Aktif Görev:** Yok (Faz 0 & Faz 1 tamamlandı ve doğrulandı).
- **Sonraki Odak:** Faz 2 — Veri sızıntısız frekans/şiddet modelleme (GLM Baseline, Random Forest, XGBoost) ve SHAP XAI çıktıları.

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

- [ ] 1. Faz 2 — Modelleme (GLM Baseline, Random Forest, XGBoost) ve SHAP XAI
- [ ] 2. Faz 3 — Power BI DAX Ölçüleri, Hazır Export ve Yönetici KPI Görselleri (`bi/screenshots/`)
- [ ] 3. Faz 4 — Streamlit Uygulaması, Uçtan Uca Testler, `README.md` ve `@verifier` Doğrulaması

---

## ✅ Tamamlanan Görevler Arşivi (Done)
*(Yalnızca son 8 görev — detaylar ve eskiler `reports/PROGRESS.md` içinde)*

- [x] **[2026-12-27 14:37] Faz 0 & Faz 1 — Yönetişim, Yıldız Şema Veri Ambarı & ETL:** `.venv` kuruldu, `AGENTS.md`/`CONST.md`/`.gitignore`/`.env.example` güncellendi, `sql/schema.sql`, `sql/kpi_views.sql`, `src/data_loader.py`, `src/etl.py`, `tests/test_etl_sql.py` yazıldı; gerçek `freMTPL2` (678,013 poliçe) yüklendi, pytest 3/3 ve ruff 0 hata ile geçti (`reports/faz1_etl_report.md`).
- [x] **[2026-12-27 14:26] Proje başlangıç kurulumu:** `AGENTS.md` (SSOT), `GEMINI.md`/`CLAUDE.md` yönlendiricileri, `CONST.md`, `notes.md`, `backlog.md`, `backlog-log.md`, `reports/` ve yerel Git deposu oluşturuldu.
