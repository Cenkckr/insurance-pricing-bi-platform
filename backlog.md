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

- [x] **[2026-12-27 17:30] Aurelia Assurance Heritage Teması, Tipografi & EN/TR Seçici:** Hayali İsviçre-Alp sigorta şirketi kimliği (**Aurelia Assurance**, Est. 1924 · Zurich) için Alabaster/Zümrüt/Pirinç & Obsidyen/Pirinç paleti, `Fraunces` + `DM Sans` + `IBM Plex Mono` fontları, özel SVG arma, `app/i18n.py` tam EN/TR çeviri katmanı ve üst `st.segmented_control` dil seçicisi eklendi; `ruff` 0 hata, `pytest` 14/14 PASS.
- [x] **[2026-12-27 16:53] Bespoke UI Refactor (Zero Emoji, 100% Native Plotly):** `app/theme.py` ve `app/streamlit_app.py` sade kurumsal fintech estetiğiyle (Stripe/Linear/Akur8) yeniden yazıldı; tüm statik PNG'ler canlı Plotly grafiklerine, tüm tablolar temalı HTML tablolara dönüştürüldü, Karanlık Mod widget uyumu güçlendirildi.
- [x] **[2026-12-27 16:40] UI Makyajı & Karanlık Mod (Akur8 × Sigortam.net):** `app/theme.py` ve 5 sekmeli `app/streamlit_app.py` yenilendi (hero banner, 3'lü karşılaştırmalı teklif kartları, hızlı risk profilleri, kırpılmasız KPI grid, Plotly tema uyumu ve Karanlık Mod toggle); `ruff` 0 hata, `pytest` 14/14 PASS.
- [x] **[2026-12-27 16:35] Canlı Web App Rozeti & Kısayol:** Python 3.12 Streamlit Cloud yayını (`pvwtsd.streamlit.app`) 5 sekmede 0 hata ile doğrulandı; `README.md` başına **Live Demo** rozeti ve `Canli_Web_App.url` kısayolu eklendi.
- [x] **[2026-12-27 15:32] Streamlit Cloud Sıfır-Tık Auto-Bootstrap & Başlatıcı:** `bootstrap_cloud_demo()` (`src/pipeline.py`), `app/streamlit_app.py` otomatik demo modu, `.streamlit/config.toml` (`gatherUsageStats = false`), `uygulamayi_ac.bat` ve `README.md` tek tık deploy linki eklendi; `ruff` 0 hata, `pytest` 13/13 PASS.
- [x] **[2026-12-27 15:23] CI Düzeltmesi, Repo Temizliği & CV-Bot Kaydı:** `pyproject.toml` (`pythonpath = ["."]`) eklendi, `.github/workflows/ci.yml` (`python -m pytest -v`) düzeltildi, `sigorta_fiyatlandirma.txt` repodan kaldırıldı ve proje `cv-bot` ana CV'lerine eklendi.
- [x] **[2026-12-27 15:10] v1.1 Yükseltme — Tweedie, Large-Loss/Balance, Double-Lift/Lorenz, 5-Fold CV, PSI/Fraud Governance, What-If & PG16 CI:** `src/train.py`, `src/explain.py`, `src/monitoring.py`, `src/simulator.py`, `src/verify_postgres.py`, `.github/workflows/ci.yml`, `.streamlit/config.toml`, 5 sekmeli `app/streamlit_app.py`, `bi/POWERBI_BUILD_CHECKLIST.md`, `tests/test_v1_1_upgrades.py` ve `README.md` güncellendi; `ruff` 0 hata, `pytest` 12/12, `@verifier` 0 bulgu PASS.
- [x] **[2026-12-27 14:54] Faz 4 — Ürünleştirme, E2E Testler, README & `@verifier`:** Test izolasyonu düzeltildi, `src/scoring.py`, `src/pipeline.py`, `app/streamlit_app.py`, `tests/test_app_e2e.py` ve 6 başlıklı `README.md` oluşturuldu; `pytest` 9/9, `ruff` 0 hata ve bağımsız `@verifier` denetimi PASS.
