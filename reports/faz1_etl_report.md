# Faz 1 ETL & Veri Ambarı Doğrulama Raporu

- **Veri Modu:** `real`
- **Veritabanı:** `SQLite fallback`

> [!NOTE] Türetilmiş Zenginleştirme Şeffaflığı
> Ham `freMTPL2` veri seti sigortacı tarife primi ve poliçe takvim tarihi içermez.
> `estimated_premium` (deterministik aktüeryal teknik prim yaklaşımı) ve `policy_date` (2023–2024 deterministik dönem ataması) KPI/trend görünümleri için türetilmiş alanlardır.

## 1. Veri Kalitesi & Mutabakat (Gerçek Ölçümler)

| Metrik | Değer |
|---|---|
| `raw_freq_rows` | 678,013 |
| `raw_sev_rows` | 26,639 |
| `duplicate_policy_rows_dropped` | 0 |
| `non_positive_exposure_dropped` | 0 |
| `exposure_capped_count` | 1,224 |
| `claimnb_capped_count` | 9 |
| `sev_orphan_policies` | 6 |
| `freq_claims_without_sev` | 9,116 |
| `zero_claimnb_with_sev` | 0 |
| `clean_policy_rows` | 678,013 |
| `total_exposure` | 358,360.11 |
| `total_claims_reconciled` | 26,406 |
| `claim_policy_count` | 24,944 |
| `total_claim_amount` | 59,909,216.50 |
| `total_estimated_premium` | 63,607,761.61 |

## 2. Yıldız Şema Tablo Satır Sayıları

| Tablo | Satır Sayısı |
|---|---|
| `dim_region` | 22 |
| `dim_date` | 731 |
| `dim_policy` | 678,013 |
| `fact_claims` | 678,013 |

## 3. Portföy KPI Özeti (`vw_portfolio_kpi_summary`)

| KPI | Değer |
|---|---|
| Poliçe Sayısı | 678,013 |
| Toplam Maruziyet (Exposure) | 358,360.10 |
| Toplam Hasar Adedi (Mutabık) | 26,406 |
| Hasarlı Poliçe Sayısı | 24,944 |
| Toplam Hasar Tutarı | 59,909,216.50 |
| Toplam Tahmini Prim | 63,607,761.61 |
| Hasar Frekansı | 0.0737 |
| Hasar Şiddeti (Ort. Hasar) | 2,268.77 |
| Saf Prim (Pure Premium) | 167.18 |
| Hasar / Prim Oranı (Loss Ratio) | 0.9419 |

## 4. En Yüksek Hasar/Prim Oranlı İlk 5 Bölge (`vw_region_kpi`)

| Sıra | Bölge | Poliçe | Frekans | Şiddet | Loss Ratio | Hasar Payı |
|---:|---|---:|---:|---:|---:|---:|
| 1 | R21 (Champagne-Ardenne) | 3,026 | 0.0639 | 6,249.98 | 2.3089 | 0.80% |
| 2 | R94 (Corse) | 4,516 | 0.0747 | 3,519.56 | 1.4912 | 0.78% |
| 3 | R82 (Rhône-Alpes) | 84,752 | 0.0934 | 2,428.14 | 1.2077 | 17.16% |
| 4 | R24 (Centre-Val de Loire) | 160,601 | 0.0630 | 2,945.92 | 1.1567 | 31.84% |
| 5 | R93 (Provence-Alpes-Côte d'Azur) | 79,315 | 0.0835 | 2,301.85 | 1.0246 | 11.47% |

## 5. Aylık KPI Trend Örneği — Son 6 Ay (`vw_monthly_kpi_trend`)

| Yıl-Ay | Poliçe | Hasar Tutarı | YTD Hasar | 3A Ort. Loss Ratio | YoY % |
|---|---:|---:|---:|---:|---:|
| 2024-07 | 28,879 | 2,723,352.89 | 19,947,381.45 | 0.8966 | +37.23% |
| 2024-08 | 28,691 | 1,862,468.91 | 21,809,850.36 | 0.8574 | +1.02% |
| 2024-09 | 27,768 | 1,904,825.76 | 23,714,676.12 | 0.8104 | -3.05% |
| 2024-10 | 28,869 | 2,009,639.22 | 25,724,315.34 | 0.7216 | -15.65% |
| 2024-11 | 27,605 | 4,257,436.55 | 29,981,751.89 | 1.0390 | +149.32% |
| 2024-12 | 28,751 | 3,083,009.07 | 33,064,760.96 | 1.1746 | +56.37% |
