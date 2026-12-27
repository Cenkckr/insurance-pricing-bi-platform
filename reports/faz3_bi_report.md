# Faz 3 Power BI DAX, Export & Yönetici Dashboard Raporu

- **Veri Kaynağı:** `SQLite fallback`
- **DAX Ölçü Dokümantasyonu:** [bi/dax_measures.md](../bi/dax_measures.md)

## 1. Dashboard Kartlarında Kullanılan Gerçek KPI Değerleri

| KPI | Değer |
|---|---:|
| Poliçe Sayısı | 678,013 |
| Toplam Maruziyet (Exposure) | 358,360.10 |
| Toplam Hasar Adedi | 26,406 |
| Hasar Frekansı | 7.37% |
| Hasar Şiddeti (Ort. Hasar) | €2,268.77 |
| Saf Prim (Pure Premium) | €167.18 |
| Hasar / Prim Oranı (Loss Ratio) | 94.19% |

## 2. Power BI İçe Aktarım CSV Çıktıları (`data/processed/bi_export/`)

| Dosya | Satır Sayısı |
|---|---:|
| `dim_region.csv` | 22 |
| `dim_date.csv` | 731 |
| `dim_policy.csv` | 678,013 |
| `fact_claims.csv` | 678,013 |
| `kpi_region_summary.csv` | 22 |
| `kpi_monthly_trend.csv` | 24 |
| `kpi_risk_segments.csv` | 149 |

## 3. Üretilen Yönetici Dashboard Görselleri (`C:/Users/USER/Desktop/sigortafiyat/bi/screenshots`)
- `01_executive_kpi_overview.png` — Yönetici KPI kartları, aylık hasar/3A rolling Loss Ratio ve YTD YoY karşılaştırma
- `02_regional_loss_ratio_map.png` — En yüksek Loss Ratio'lu 15 bölge sıralaması ve Frekans vs Şiddet balon grafiği
- `03_risk_segment_heatmap.png` — Sürücü yaşı × Bonus-Malus hasar frekansı ve Loss Ratio ısı haritaları
