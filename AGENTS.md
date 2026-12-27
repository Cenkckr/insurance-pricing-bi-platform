# sigortafiyatlandırma — Proje Yönergeleri ve Ajan Kuralları

> [!IMPORTANT] **Tek Kaynak (Single Source of Truth)**
> - Bu dosya (`AGENTS.md`) projenin tüm yapay zeka ajan kurallarının, komutlarının, sahiplik sınırlarının ve tamamlanma standartlarının **tek yetkili kaynağıdır**.
> - `GEMINI.md` ve `CLAUDE.md` yalnızca bu dosyaya yönlendirme yapar; kuralları 3 dosyaya birden kopyalama, güncellemeleri yalnızca `AGENTS.md` içinde yap.

---

## 1. Proje Özeti

**sigortafiyatlandırma** (*End-to-End Insurance Pricing, Claim Data Warehouse & Executive BI Platform*), elementer/motor sigorta poliçe ve hasar verisi (`freMTPL2` OpenML + sentetik test modu) üzerinde yıldız şema veri ambarı (PostgreSQL / SQLite fallback), SQL KPI görünümleri (CTE & window function), veri sızıntısız frekans-şiddet modelleme (GLM Baseline, Random Forest, XGBoost), SHAP açıklanabilir yapay zeka (XAI), Power BI DAX ölçü dokümantasyonu ve interaktif Streamlit arayüzünü birleştiren uçtan uca portföy projesidir.

---

## 2. Komutlar (Commands — İzin Sormadan Çalıştırılabilir)

Ajanlar aşağıdaki doğrulama ve geliştirme komutlarını kullanıcı onayı sormadan çalıştırabilir:

- **install:** `python -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt`
- **etl (real):** `.\.venv\Scripts\python.exe -m src.etl --mode real --report reports/faz1_etl_report.md`
- **etl (synthetic):** `.\.venv\Scripts\python.exe -m src.etl --mode synthetic`
- **train:** `.\.venv\Scripts\python.exe -m src.train --report reports/faz2_modeling_report.md`
- **explain:** `.\.venv\Scripts\python.exe -m src.explain --report reports/faz2_modeling_report.md`
- **monitor:** `.\.venv\Scripts\python.exe -m src.monitoring --report reports/v1_1_governance_report.md`
- **pipeline (full):** `.\.venv\Scripts\python.exe -m src.pipeline --mode real`
- **bi:** `.\.venv\Scripts\python.exe -m src.bi_export --report reports/faz3_bi_report.md`
- **dev:** `.\.venv\Scripts\streamlit.exe run app/streamlit_app.py`
- **test:** `.\.venv\Scripts\python.exe -m pytest -v`
- **lint:** `.\.venv\Scripts\ruff.exe check src tests app`

---

## 3. Model Mimarisi, Thinking ve Delegasyon

- **Varsayılan (Orchestrator):** Planlama, mimari karar, kök neden analizi ve son onay için `Gemini 4 Neon (High)`; rutin uygulama ve dosya düzenlemeleri için `Gemini 4 Hydrogen` kullanılır.
- **Thinking Disiplini:** Günlük işlerde `high` ile başla; `xhigh` seviyesini yalnızca inatçı hata ayıklama, kritik mimari karar veya derin değerlendirmeler için aç. Gemini 4 modellerine prompt başına manuel *"adım adım düşün / chain-of-thought"* kalıbı ekleme (yerleşik `thinking_level` zaten aktiftir).
- **`/swarm` ve Paralel Alt Ajan Eşiği:** `/swarm` veya paralel alt ajanları yalnızca birbirinden bağımsız, çakışmayan dosya/modül kulvarlarında (ör. çok alanlı salt-okunur denetim, bağımsız API route'ları) kullan. Sıkı bağlı tek bir özellikte tek **Orchestrator** ile ilerle.
- **Bağımsız Doğrulayıcı (`@verifier`):** Kritik değişikliklerde ve çoklu ajan koşumlarında son doğrulamayı taze bağlamlı `@verifier` ajanına (mümkünse `/swarm` içinde çalışanlardan farklı bir modelle) devret.

---

## 4. Sahiplik ve Kritik Yollar (Ownership)

Paralel çalışmada her worker yalnızca atandığı kulvara yazar:

- `sql/`, `src/data_loader.py`, `src/etl.py`, `src/config.py` → `@data` (Veri ambarı & ETL)
- `src/train.py`, `src/explain.py`, `src/monitoring.py`, `src/simulator.py`, `src/scoring.py`, `src/pipeline.py`, `notebooks/` → `@ml` (Modelleme, XAI & Yönetişim)
- `bi/`, `app/`, `src/bi_export.py` → `@bi` (Power BI DAX & Streamlit UI)
- `tests/` → `@tests` (Doğrulama & QA)
- **Korumalı Yollar:** `CONST.md`, `.env*`, `auth/`, `billing/`, `migrations/` ve altyapı/CI dosyaları `@verifier` veya kullanıcı onayı olmadan değiştirilemez.

---

## 5. Tamamlanma ve Kanıt Standardı (Done Means)

Aşağıdaki koşullar sağlanmadan hiçbir görev tamamlandı sayılmaz:

- İlgili `test`, `typecheck` ve `lint` komutları gerçekten çalıştırılmış ve geçmiş olmalıdır.
- Rapordaki her bulgu ve iddia `repo-relative dosya yolu + 1-tabanlı satır numarası` içermelidir.
- Çalıştırılan doğrulama komutlarının **son 10–20 satır gerçek çıktısı** paylaşılmalıdır.
- Ölçülmeyen veya çalıştırılmayan her değer açıkça **`"ölçülmedi"`** olarak işaretlenir; uydurma istatistik, sabitlenmiş (hardcoded) sonuç veya sessiz `skip`/mock yasaktır.
- Çoklu ajan / `/swarm` koşumlarında iş bitince `@verifier [done]` etiketiyle en fazla 15 satırlık, sıfatsız, olgusal özet paylaşılır.
- **Push Hatırlatması:** Anlamlı bir değişiklik doğrulanıp yerel `git commit` alındıktan sonra, ana ajan/koordinatör oturum sonunda pushlamayı unutmamak için kullanıcıya branch ve commit hash'ini belirterek *"Uzak depoya `git push` yapayım mı?"* diye açıkça sorar.

---

## 6. Asla Yapma (Never) ve Güvenlik

- **Otomatik `git push` veya deploy yapma:** Doğrulama sonrası yerel `git commit` alınabilir; ancak alt ajanlar ve `/swarm` worker'ları asla `git push` atamaz. Uzak depoya push yalnızca ana ajanın kullanıcıya sorması ve **açık kullanıcı onayı** almasıyla yapılır.
- **Sır Koruması (`.env`):** `.env` ve gizli anahtarlar asla git'e eklenmez, sohbet/konsol çıktısına basılmaz. `.gitignore` ile korunur, örnekler `.env.example` içinde tutulur.
- **Kapsam Dışı Düzenleme Yapma:** Atanan `Ownership` sınırları dışındaki dosyalara `@coordinator` veya kullanıcı onayı olmadan dokunma.
- **Ölçmeden Teorileştirme:** Performans, gecikme veya kararsız hata ayıklamada önce aşamaları ölçüp tablola, sonra düzelt.

---

## 7. Zorunlu Proje Dosyaları ve Yaşam Döngüsü

- **`@CONST.md`:** Değişmez mimari gerçekler ve sistem sabitleri (kullanıcı onayı olmadan esnetilemez).
- **`@notes.md`:** Yalnızca henüz karara/göreve dönüşmemiş **açık/ham fikirler** (hedef tavan: `<= 60 satır / 6 KB`). Fikir olgunlaşıp `backlog.md`, `CONST.md` veya İkinci Beyin'e aktarıldığında aynı oturumda buradan budanır.
- **`@backlog.md`:** **Anti-Half-Done Kalkanı** ve canlı görev panosu (`Aktif Görev`, `Sonraki Odak`, `Askıdaki Görevler`, `Bekleyen Görevler`, ve `Done` bölümünde **yalnızca son 8 görev**, her biri 1–2 satır; hedef tavan: `<= 150 satır / 15 KB`). Daha eski/detaylı kayıtlar `reports/PROGRESS.md` dosyasına taşınır.
- **`@backlog-log.md`:** Aktif görev yürütülürken kullanılan tek kanonik karalama/debug defteri. Görev tamamlanıp doğrulandığında 4 satırlık temiz özetle sıfırlanır (yalnızca görev yarıda kalırsa `backlog.md` Checkpoint kanıtı olarak korunur).
- **`reports/PROGRESS.md`:** Kalıcı kronolojik kilometre taşı günlüğü ve `backlog.md`'den rotasyona uğrayan eski `Done` kayıtlarının kayıpsız arşivi.
- **`reports/` Dizini:** Analizler, test/oturum raporları doğrudan `reports/` altına yazılır ve buradan okunur.
- **Belge Yapısı Koruma Kuralı (Template & Header Preservation):** Yapısal belgelerin üst başlık ve amaç blokları korunur; güncellemeler dosyanın tamamını ezmek yerine ilgili alt başlığa yapılır.

### Zorunlu 4'lü Kapanış Kuralı
Bir görev tamamlanıp doğrulandığında şu 4 güncelleme **birlikte ve eksiksiz** yapılır:
1. **`backlog.md`:** Görev 1–2 satırlık kompakt özetle `Done` başına eklenir; `Done` içinde 8'den fazla kayıt varsa eskiler `reports/PROGRESS.md`'ye kayıpsız taşınır; `Bekleyen Görevler`, `Aktif Görev: Yok` ve `Sonraki Odak` güncellenir.
2. **`notes.md`:** Tamamlanan veya terfi eden ham fikirler budanır.
3. **`backlog-log.md`:** Üstteki amaç/kural bloğu korunarak güncel tarih + tek satırlık kapanış özeti + `Durum: Hazır / Temiz` ile sıfırlanır.
4. **`reports/PROGRESS.md`:** Değişen dosyalar, doğrulama komut çıktısı ve varsa `reports/<rapor>.md` bağlantısı ile kalıcı kilometre taşı kaydı eklenir.

### Oturum ve Hijyen Komutları
- **`/oturum-ac`:** Oturum başında belgeleri, git durumunu ve İkinci Beyin bağını okuyup 10–15 satırlık net açılış brifingi çıkarır.
- **`/oturum-kapat`:** Görev kapanışında Zorunlu 4'lü Kapanış'ı (veya yarıda kaldıysa Checkpoint'i), `/proje-kontrol` doğrulamasını ve yerel `git commit` + push sorusunu yürütür.
- **`/proje-kontrol`:** Belge hijyeni, boyut bütçeleri, senkronizasyon ve güvenlik denetimini çalıştırır.
- **`/proje-yukselt`:** Eski şablonlu projeleri kayıpsız biçimde v2.0 standardına yükseltir.

---

## İkinci Beyin Entegrasyonu (`D:\ai\ikinci-beyin`)
- Kalıcı mimari kararlar, vaka gözlemleri ve projeler arası öğrenimler `D:\ai\ikinci-beyin` kasasıyla senkron tutulur.
- Bu klasörün gerçek bağlantı durumunu `beyin.py durum` (veya `/proje-kontrol`) ile doğrula; bağlı değilse kullanıcı onayıyla `/beyin-bagla` kullan.
