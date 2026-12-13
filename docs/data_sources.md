# Data Sources

All market data comes from the Central Bank of the Republic of Türkiye (CBRT)
Electronic Data Delivery System (EVDS): https://evds3.tcmb.gov.tr

Web service base URL: `https://evds3.tcmb.gov.tr/igmevdsms-dis/`
(the API key is sent in the `key` HTTP header, never in the URL).
A single request returns at most 1000 observations.

| ID | Purpose | Series name (EVDS) | Code | Data group | Frequency | Unit | Start date |
|----|---------|--------------------|------|------------|-----------|------|------------|
| A1 | Market deposit rate, up to 1 month | 1 Aya Kadar Vadeli (TL Mevduat, Akım, %) | TP.TRY.MT01 | bie_mt100h | Weekly (Friday) | % (weighted average) | 04-01-2002 |
| A2 | Market deposit rate, up to 3 months | 3 Aya Kadar Vadeli (TL Mevduat, Akım, %) | TP.TRY.MT02 | bie_mt100h | Weekly (Friday) | % (weighted average) | 04-01-2002 |
| A3 | Market deposit rate, up to 6 months | 6 Aya Kadar Vadeli (TL Mevduat, Akım, %) | TP.TRY.MT03 | bie_mt100h | Weekly (Friday) | % (weighted average) | 04-01-2002 |
| A4 | Market deposit rate, up to 1 year | 1 Yıla Kadar Vadeli (TL Mevduat, Akım, %) | TP.TRY.MT04 | bie_mt100h | Weekly (Friday) | % (weighted average) | 04-01-2002 |
| A5 | Market deposit rate, 1 year and longer | 1 Yıl ve Daha Uzun Vadeli (TL Mevduat, Akım, %) | TP.TRY.MT05 | bie_mt100h | Weekly (Friday) | % (weighted average) | 04-01-2002 |
| B  | Policy rate (one-week repo) | MPC decisions, maintained by hand | – | `data/policy_rate_decisions.csv` (to be created) | Per MPC decision | % | – |
| C  | CBRT weighted average funding cost | TCMB Ağırlıklı Ortalama Fonlama Maliyeti | TP.APIFON4 | bie_apifon | Business day | % | 03-01-2011 |
| D  | Reference rate for FTP (TLREF) | BIST TLREF - Türk Lirası Gecelik Referans Faiz Oranı | TP.BISTTLREF.ORAN | bie_bisttlref | Business day | % | 28-12-2018 |
| E  | Banking sector total TL deposits | 1.TOPLAM TL MEVDUAT | TP.HPBITABLO3.1 | bie_hpbitablo3 | Weekly (Friday) | TRY thousand | 28-06-2024 |

All series were checked on the EVDS website on 13-12-2026 (latest
observations: 04-12-2026 for weekly series, 11-12-2026 for daily series).

## Notes

- **A1–A5** are "flow" rates: weighted averages of deposits opened or renewed
  in that week, not of the whole deposit stock. The same data group also
  contains USD, EUR, savings-only (`TRYTAS`) and commercial-only (`TRYTIC`)
  breakdowns; we only use the total TL series.
- **A5 is noisy:** week-to-week jumps of 10+ percentage points are common
  (for example 23.47% on 29-05-2026 versus 43.11% a week later), likely
  because few long-term deposits are opened each week. It may need smoothing
  or may be left out of the model.
- **B (policy rate):** EVDS 3 has no dedicated daily series for the one-week
  repo rate, so we keep a small hand-maintained file of Monetary Policy
  Committee (MPC) decisions (date, rate) taken from the CBRT website.
- **C (funding cost):** In 2026 the CBRT temporarily suspended one-week repo
  auctions and funded banks at the overnight lending rate, so the actual
  funding cost moved while the policy rate stayed the same. This is why we
  track the funding cost separately from the policy rate.
  Public holidays appear as empty values (for example 29-10-2026).
- **D (TLREF):** An overnight rate. It is a simplified FTP proxy; longer
  tenors would normally use a yield curve.
- **E:** Values are in TRY thousand, not TRY million
  (20,646,249,558 thousand TRY ≈ 20.6 trillion TRY on 04-12-2026).
  This series only starts in mid-2024, so it gives a short history.
- **F:** Requests over 1000 observations do not fail: EVDS silently returns only the most recent 1000.
- **Empty values:** EVDS returns rows with empty values for dates before a
  series starts and for public holidays. The pipeline does not store them.
