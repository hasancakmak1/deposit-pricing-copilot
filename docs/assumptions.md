# Assumptions

The project uses a synthetic bank, "Örnek Banka", because customer-level data
of a real bank is not public. Market data is real (EVDS); everything about the
bank itself is an assumption listed here. The values live in `models/bank.py`.

| ID | Assumption | Value | Reason |
|----|------------|-------|--------|
| A1 | Market share | 2% of sector TL deposits | A mid-sized bank; a round number so it does not copy any real bank. |
| A2 | Time deposit share | 75% of the bank's TL deposits | The rest are demand deposits, which pay no interest and are not priced. |
| A3 | Maturity mix of time deposits | 1m 50%, 3m 35%, 6m 10%, 1y 5% | Turkish deposits are mostly short-term. |
| A4 | Weekly maturing deposits | stock ÷ maturity in weeks | Assumes maturity dates are spread evenly over the weeks. These customers choose every week whether to renew at the bank. |
| A5 | Capture ratio at the market rate | 1.0 | A bank that pays the market rate keeps its market share. |
| A6 | Floor of the demand curve | 0.4 | About 40% of customers stay even at a much lower rate (salary accounts, habit, convenience). |
| A7 | Cap of the demand curve | 1.6 | Only a limited number of customers move their money for a better rate. |
| A8 | Steepness of the demand curve | 0.8 per point | +1 point of spread brings about 23% more deposits; the effect gets smaller after that. Same for all maturities. |
| A9 | Funding need | maturing deposits × (1 + growth), growth 0% by default | No loan plan is modelled, so the neutral target keeps the bank's size. |
| A10 | Minimum term share | 25% of collected deposits longer than 1 month | Limits rollover (liquidity) risk. At market rates the bank is at 21.4%. |
| A11 | Spread limit | ±3 points around the market rate | Blocks odd recommendations. A judgment call: public data has no bank-level dispersion. |

## How these could be improved with real data
- A2 could be calibrated from the demand / time deposit breakdown in the
  EVDS data group `bie_hpbitablo3`.
- A bank using this tool would replace A1–A4 with its own balance sheet data.
- A5–A8 (the demand curve) could be estimated from the bank's own data on
  which customers renew their deposits at which rates.
