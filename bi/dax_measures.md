# Power BI DAX Ölçü Dokümantasyonu (`sigortafiyatlandırma`)

Bu doküman, `sql/schema.sql` yıldız şeması üzerinde Power BI Desktop'ta kullanılacak tüm kurumsal **DAX ölçülerini**, tablo ilişkilerini ve veri bağlantı adımlarını tanımlar.

> [!NOTE] Türetilmiş Zenginleştirme Şeffaflığı
> Ham OpenML `freMTPL2` veri setinde sigortacı tarife primi ve poliçe takvim tarihi bulunmaz.
> `fact_claims[estimated_premium]` (deterministik aktüeryal teknik prim yaklaşımı) ve `dim_date[full_date]` (2023–2024 deterministik dönem ataması) zaman istihbaratı ve Hasar/Prim Oranı (`Loss Ratio`) analizleri için türetilmiş alanlardır.

---

## 1. Yıldız Şema İlişki Mimarisi

```mermaid
erDiagram
    dim_policy ||--|| fact_claims : "policy_id (1:1)"
    dim_region ||--o{ fact_claims : "region_key (1:*)"
    dim_date ||--o{ fact_claims : "date_key (1:*)"

    dim_policy {
        int policy_id PK
        text area_code
        int veh_power
        int veh_age
        int driv_age
        text driv_age_band
        int bonus_malus
        text bonus_malus_band
        text veh_brand
        text veh_gas
        double density
    }
    dim_region {
        int region_key PK
        text region_code
        text region_name
        double avg_density
    }
    dim_date {
        int date_key PK
        text full_date
        int year
        int quarter
        int month
        text month_name
        text year_month
    }
    fact_claims {
        int claim_fact_id PK
        int policy_id FK
        int region_key FK
        int date_key FK
        double exposure
        int claim_count
        int has_claim
        double claim_amount
        double estimated_premium
    }
```

| İlişki | Kardinalite | Filtre Yönü |
|---|---|---|
| `dim_policy[policy_id]` → `fact_claims[policy_id]` | `1:1` | Single (`dim_policy` → `fact_claims`) |
| `dim_region[region_key]` → `fact_claims[region_key]` | `1:*` | Single (`dim_region` → `fact_claims`) |
| `dim_date[date_key]` → `fact_claims[date_key]` | `1:*` | Single (`dim_date` → `fact_claims`) |

> Power BI Model görünümünde `dim_date` tablosunu **Mark as Date Table** olarak işaretleyin (`dim_date[full_date]`, veri tipi: `Date`).

---

## 2. Temel Toplamsal Ölçüler (Core Additive Measures)

```dax
Total Policies =
COUNTROWS(fact_claims)

Total Exposure =
SUM(fact_claims[exposure])

Total Claims =
SUM(fact_claims[claim_count])

Claim Policy Count =
SUM(fact_claims[has_claim])

Total Claim Amount =
SUM(fact_claims[claim_amount])

Total Estimated Premium =
SUM(fact_claims[estimated_premium])
```

---

## 3. Aktüeryal Fiyatlandırma ve Kârlılık KPI Ölçüleri

```dax
Claim Frequency =
DIVIDE([Total Claims], [Total Exposure], BLANK())

Claim Severity =
DIVIDE([Total Claim Amount], [Total Claims], BLANK())

Pure Premium =
DIVIDE([Total Claim Amount], [Total Exposure], BLANK())

Loss Ratio =
DIVIDE([Total Claim Amount], [Total Estimated Premium], BLANK())

Loss Ratio Target =
0.85

Loss Ratio Target Gap =
[Loss Ratio] - [Loss Ratio Target]

Underwriting RAG Status =
SWITCH(
    TRUE(),
    ISBLANK([Loss Ratio]), "No Data",
    [Loss Ratio] <= 0.85, "Green (Target Met)",
    [Loss Ratio] <= 1.00, "Amber (Watch)",
    "Red (Loss-Making)"
)
```

---

## 4. Zaman İstihbaratı Ölçüleri (Time Intelligence)

```dax
YTD Claim Amount =
TOTALYTD([Total Claim Amount], dim_date[full_date])

PY Claim Amount =
CALCULATE(
    [Total Claim Amount],
    SAMEPERIODLASTYEAR(dim_date[full_date])
)

YoY Claim Amount % =
DIVIDE(
    [Total Claim Amount] - [PY Claim Amount],
    [PY Claim Amount],
    BLANK()
)

Rolling 3M Loss Ratio =
CALCULATE(
    [Loss Ratio],
    DATESINPERIOD(
        dim_date[full_date],
        MAX(dim_date[full_date]),
        -3,
        MONTH
    )
)
```

---

## 5. Bölgesel Pay ve Sıralama Ölçüleri

```dax
Claim Amount Share % =
DIVIDE(
    [Total Claim Amount],
    CALCULATE([Total Claim Amount], ALLSELECTED(dim_region)),
    BLANK()
)

Exposure Share % =
DIVIDE(
    [Total Exposure],
    CALCULATE([Total Exposure], ALLSELECTED(dim_region)),
    BLANK()
)

Region Loss Ratio Rank =
RANKX(
    ALLSELECTED(dim_region[region_name]),
    [Loss Ratio],
    ,
    DESC,
    DENSE
)
```

---

## 6. Power BI Desktop Bağlantı Rehberi

### Seçenek A — Doğrudan PostgreSQL Bağlantısı
1. `docker compose up -d` ile PostgreSQL 16 veritabanını başlatın.
2. ETL'i PostgreSQL'e yönlendirin:
   ```powershell
   .\.venv\Scripts\python.exe -m src.etl --mode real --db-url "postgresql+psycopg2://insurance_user:changeme@localhost:5432/insurance_dw"
   ```
3. Power BI Desktop → **Get Data** → **PostgreSQL database** → `localhost:5432` / `insurance_dw` → `dim_policy`, `dim_region`, `dim_date`, `fact_claims` tablolarını seçin.

### Seçenek B — Hazır Yıldız Şema CSV Export İle Hızlı İçe Aktarım
1. Yıldız şema CSV dosyalarını üretin:
   ```powershell
   .\.venv\Scripts\python.exe -m src.bi_export --report reports/faz3_bi_report.md
   ```
2. Power BI Desktop → **Get Data** → **Text/CSV** → `data/processed/bi_export/` altındaki `dim_region.csv`, `dim_date.csv`, `dim_policy.csv`, `fact_claims.csv` dosyalarını yükleyin.
3. İlişkileri yukarıdaki 1. bölümdeki kardinalitelere göre bağlayın ve `_Measures` tablosuna 2–5. bölümlerdeki DAX ölçülerini ekleyin.
