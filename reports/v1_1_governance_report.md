# v1.1 Model Governance, PSI/CSI Drift & SIU Fraud Triage Raporu

## 1. Zamansal Drift (2023 vs 2024) ve Stress-Shift Doğrulaması

| Metrik / Özellik | 2023 vs 2024 PSI/CSI | Durum | Stress Cohort PSI/CSI | Durum |
|---|---:|---|---:|---|
| **Predicted Pure Premium (Score PSI)** | `0.00003` | Stable | `2.41643` | Significant Drift |
| `veh_power` | `0.00001` | Stable | `0.00001` | Stable |
| `veh_age` | `0.00005` | Stable | `0.00005` | Stable |
| `driv_age` | `0.00002` | Stable | `0.33964` | Significant Drift |
| `bonus_malus` | `0.00001` | Stable | `9.96376` | Significant Drift |
| `density` | `0.00004` | Stable | `0.00004` | Stable |

## 2. Test Seti Segment Kalibrasyonu (A/E Oranı — `driv_age_band`)

| Segment | Poliçe | Exposure | Gerçek Hasar | Tahmini Hasar | A/E | Bayrak |
|---|---:|---:|---:|---:|---:|---|
| `18-24` | 6,130 | 2,567.44 | 705,065.40 | 1,030,264.82 | 0.6844 | Review |
| `25-34` | 28,266 | 12,905.64 | 2,170,689.00 | 1,760,267.43 | 1.2332 | Review |
| `35-49` | 50,360 | 26,026.25 | 3,595,698.41 | 3,161,823.50 | 1.1372 | OK |
| `50-64` | 36,304 | 20,409.34 | 2,565,034.72 | 2,409,524.17 | 1.0645 | OK |
| `65+` | 14,543 | 9,552.80 | 1,249,009.79 | 1,073,068.00 | 1.1640 | OK |

## 3. Hasar Anomali / SIU Fraud Triage Özeti (`IsolationForest`, contamination=`2%`)

| Metrik | Değer |
|---|---:|
| İncelenen Hasarlı Poliçe | 24,944 |
| Yüksek Öncelikli (SIU) Vaka | 465 |
| Orta Öncelikli Vaka | 316 |
| Yüksek Öncelikli Toplam Hasar Tutarı | €23,105,743.18 |

### En Yüksek Öncelikli İlk 5 Anomali Kaydı

| `policy_id` | Bölge | Sürücü Yaşı | Bonus-Malus | Hasar Adedi | Gerçek Tutar | Tahmini Şiddet | Oran |
|---:|---|---:|---:|---:|---:|---:|---:|
| 4169019 | `R82` | 27 | 100 | 1 | €276,643.00 | €2,017.09 | 137.15x |
| 4138268 | `R53` | 70 | 50 | 1 | €181,204.00 | €1,412.04 | 128.33x |
| 3122016 | `R82` | 40 | 63 | 1 | €774,411.50 | €11,188.36 | 69.22x |
| 1096763 | `R24` | 27 | 90 | 1 | €255,013.03 | €3,798.67 | 67.13x |
| 2206511 | `R24` | 31 | 51 | 1 | €241,171.16 | €3,748.00 | 64.35x |
