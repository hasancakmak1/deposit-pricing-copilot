# Analysis: How deposit rates follow funding costs

This page summarises Phase 2. Details and charts are in the notebooks
(`notebooks/01` to `04`). The model code is in `models/passthrough.py`.

## Data
Weekly table built by the data pipeline (`data/weekly_market.csv`):
market deposit rates by maturity, CBRT funding cost, TLREF, policy rate and
sector TL deposits. See `docs/data_sources.md`.

## Data quality decisions (notebook 02)
- **Missing weeks:** two holiday weeks (2006-01-13, 2010-11-19) and the
  latest week (publication lag) have no deposit rates. They stay empty.
- **Noisy series:** the "1 year and longer" deposit rate jumps by up to
  20 points in a week, because few long-term deposits are opened. It is not
  used in the model.
- **Regimes:** between 2021-09-24 and 2023-06-23 deposit rates were driven
  mainly by regulations (FX-protected deposits, lira-ization targets), not by
  funding costs. This period is left out of the model.

## Event study around policy decisions (notebook 03)
32 policy rate changes of at least 1 point, 2011 onward, without 2021–23.

| Weeks after decision | Hikes passed on | Cuts passed on |
|---|---|---|
| 1 | 54% | 89% |
| 4 | 76% | 105% |

- **Cuts pass through faster than hikes.** Banks lower deposit rates
  quickly and raise them slowly, which protects their margin.
- **Deposit rates move before decisions.** About one third of the change
  happens in the 4 weeks before the decision.
- **Limit:** when decisions are only 4–5 weeks apart (2023–24), their
  effects mix. This is why a regression model is used next.

## Pass-through regression (notebook 04)
Weekly change in the deposit rate explained by this week's and the past
4 weeks' changes in the driver.

| Driver | Period | R² | Same week | After 3 weeks |
|---|---|---|---|---|
| **Funding cost** | **without 2021–23** | **0.37** | **64%** | **93%** |
| Funding cost | with 2021–23 | 0.21 | 55% | 69% |
| Policy rate | without 2021–23 | 0.33 | 16% | 80% |
| Policy rate | with 2021–23 | 0.18 | 14% | 61% |

- **Funding cost is a better driver than the policy rate.** Deposit rates
  follow banks' actual funding cost. In 2026, for example, deposit rates rose
  with the funding cost while the policy rate did not change.
- **Leaving out 2021–23 is supported by the data:** including it halves R².
- **Maturities differ:** 1-month rates react more slowly; 6-month and
  1-year rates are noisy (R² 0.15 and 0.12).

**Chosen model:** funding cost → 3-month deposit rate, 4 weekly lags,
2011 onward without 2021-09-24 – 2023-06-23.

## How the model is used
- **Nowcast:** EVDS publishes weekly deposit rates with a delay. The model
  estimates the current week's market rate from the funding cost, which is
  known earlier.
- **Scenarios:** expected path of market deposit rates after a change in the
  funding cost (for example +2.5 points).

## Limitations
- R² of 0.37 means most weekly movements come from other factors
  (competition, banks' own funding needs, regulation, noise).
- The model assumes the same speed for hikes and cuts, although the event
  study shows cuts pass through faster.
- Relationships learned from the past can break, as in 2021–23. New
  regulations would require the model to be checked again.
- The model describes the market average, not a single bank.

## Reproduce
    python -m data_pipeline.run --full
    python -m models.passthrough