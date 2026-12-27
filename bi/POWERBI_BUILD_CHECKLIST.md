# Power BI Desktop `.pbix` Oluşturma Kontrol Listesi

Bu proje açık ve tekrarlanabilir biçimde yıldız şema CSV dışa aktarımı (`data/processed/bi_export/`) ve eksiksiz DAX ölçü kütüphanesi ([dax_measures.md](dax_measures.md)) sunar. İkili `.pbix` dosyası Git'te şişkinlik yaratmaması için isteğe bağlıdır; aşağıdaki adımlarla 5 dakikada oluşturulabilir:

1. **Veri Hazırlama:**
   ```powershell
   .\.venv\Scripts\python.exe -m src.bi_export --report reports/faz3_bi_report.md
   ```
2. **Power BI Desktop → Get Data → Text/CSV:**
   - `data/processed/bi_export/dim_region.csv`
   - `data/processed/bi_export/dim_date.csv`
   - `data/processed/bi_export/dim_policy.csv`
   - `data/processed/bi_export/fact_claims.csv`
3. **Model Görünümü (İlişkiler):**
   - `dim_policy[policy_id]` `1:1` `fact_claims[policy_id]` (Single)
   - `dim_region[region_key]` `1:*` `fact_claims[region_key]` (Single)
   - `dim_date[date_key]` `1:*` `fact_claims[date_key]` (Single)
   - `dim_date` tablosunu **Mark as Date Table** (`dim_date[full_date]`) olarak işaretleyin.
4. **DAX Ölçülerini Ekleme:**
   - **Enter Data** ile boş `_Measures` tablosu oluşturun ve [dax_measures.md](dax_measures.md) içindeki 2–5. bölümlerdeki tüm ölçüleri ekleyin.
5. **Sayfa Şablonu (3 Sayfa):**
   - *Page 1 — Executive Overview:* 5 KPI Card + Monthly Claim/Rolling 3M LR combo chart + YTD YoY line chart.
   - *Page 2 — Regional Performance:* Ranked Loss Ratio bar chart + Frequency vs Severity bubble scatter.
   - *Page 3 — Risk Segmentation:* `driv_age_band` × `bonus_malus_band` Matrix (conditional formatting: Claim Frequency & Loss Ratio).
