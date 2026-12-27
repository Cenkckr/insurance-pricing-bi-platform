# CONST.md — Değişmez Proje Gerçekleri ve Sistem Sabitleri

> [!NOTE]
> Bu dosya projenin teknik mimarisini, değiştirilemez kurallarını, sistem sabitlerini ve temel kısıtlarını tanımlar.
> Bu dosyadaki kurallar ve sınırlar kullanıcı onayı olmaksızın gevşetilemez veya çiğnenemez.

---

## 1. Proje Kimliği ve Temel Amaç
- **Proje Adı:** sigortafiyatlandırma (`End-to-End Insurance Pricing, Claim Data Warehouse & Executive BI Platform`)
- **Oluşturulma Tarihi:** 2026-12-27 14:26
- **Açıklama:** Açık motor sigortası poliçe ve hasar verisi (`freMTPL2`) üzerinde yıldız şema veri ambarı, SQL KPI katmanı, veri sızıntısız aktüeryal frekans/şiddet modelleme (GLM Baseline, Random Forest, XGBoost), SHAP XAI, Power BI DAX ölçü seti ve Streamlit karar destek arayüzünü tek repoda sunan portföy projesidir.

---

## 2. Değişmez Mimari Kurallar ve Kısıtlar
- **Birincil Veri Seti ve Test Modu:** Ana veri seti OpenML French MTPL (`freMTPL2freq` ID `41214` + `freMTPL2sev` ID `41215`) verisidir. Hızlı CI/pytest için deterministik sentetik fallback (`--mode synthetic`) her zaman çalışır durumda tutulur.
- **Veritabanı Uyumluluğu:** Hedef veri ambarı PostgreSQL 16'dır (`docker-compose.yml`). Yerel geliştirme ve otomatik testler için SQLite 3 fallback kullanılır. `sql/schema.sql` ve `sql/kpi_views.sql` **hem PostgreSQL hem SQLite üzerinde hatasız** çalışacak ANSI SQL sözdizimiyle yazılır.
- **Aktüeryal Şeffaflık & Anti-Halüsinasyon:** Hiçbir model metriği, satır sayısı veya iş etkisi yüzdesi uydurulmaz; ölçülmemiş değerler `"ölçülmedi"` olarak işaretlenir. Ham `freMTPL2` verisinde sigortacı tarife primi ve takvim tarihi bulunmadığından `estimated_premium` (deterministik teknik prim yaklaşımı) ve `policy_date` (2023–2024 deterministik poliçe dönemi) türetilmiş zenginleştirme olarak her raporda ve README'de açıkça belirtilir.
- **Modelleme Disiplini (Veri Sızıntısız Pipeline):** Tüm ön işleme adımları (`ColumnTransformer` / `Pipeline`) yalnızca eğitim setinde `fit` edilir; train/test ayrımı öncesinde hedef sızıntısı yasaktır. Büyük hasar kırpma yüklemesi (`large_loss_loading`) ve portföy A/E balance kalibrasyonu da **yalnızca eğitim setinden** hesaplanır.
- **Model Yönetişimi & İzleme (v1.1):** 2023 vs 2024 PSI/CSI drift izleme, sentetik stress-shift doğrulaması, segment A/E kalibrasyonu ve `IsolationForest` tabanlı SIU hasar anomali kuyruğu düzenli raporlanır.

---

## 3. Sistem Sabitleri ve Konfigürasyon Sınırları
- `EXPOSURE_CAP = 1.0` (yıllık maksimum maruziyet sınırı)
- `CLAIM_NB_CAP = 4` (poliçe başı maksimum hasar adedi kırpma eşiği)
- `SYNTHETIC_DEFAULT_N = 5000` (sentetik mod varsayılan poliçe sayısı)
- `RANDOM_SEED = 42`
- `OPENML_FREQ_ID = 41214` (`freMTPL2freq`)
- `OPENML_SEV_ID = 41215` (`freMTPL2sev`)
- `LARGE_LOSS_CAP = 50000.0` (eğitim seti büyük hasar kırpma eşiği, €)
- `TWEEDIE_POWER = 1.5` (doğrudan saf prim Tweedie varyans gücü)
- `PSI_AMBER_THRESHOLD = 0.10` / `PSI_RED_THRESHOLD = 0.25` (drift eşikleri)
- `DEFAULT_PRICE_ELASTICITY = -0.35` (What-If tarife simülatörü varsayılan elastikiyeti)
- **Yıldız Şema Tabloları:** `dim_region`, `dim_date`, `dim_policy`, `fact_claims`
- **SQL KPI Görünümleri:** `vw_portfolio_kpi_summary`, `vw_region_kpi`, `vw_monthly_kpi_trend`, `vw_risk_segment_kpi`

---

## 4. AGENTS.md (SSOT) Referansı
- Bu dosyada tanımlanan sabitler ve kurallar, `AGENTS.md` dosyasındaki tek kaynak ajan yönergelerinin ayrılmaz bir parçasıdır. Ajan, aldığı her kararda bu dosyadaki değişmez kısıtlarla çelişmediğini teyit etmek zorundadır.
