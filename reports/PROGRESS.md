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
