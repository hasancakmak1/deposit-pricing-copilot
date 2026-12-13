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

## How these could be improved with real data
- A2 could be calibrated from the demand / time deposit breakdown in the
  EVDS data group `bie_hpbitablo3`.
- A bank using this tool would replace A1–A4 with its own balance sheet data.