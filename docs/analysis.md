# Analysis

This page summarises what the project found. Details and charts are in the
notebooks (`notebooks/01` to `06`).

- **Part 1, market:** how deposit rates follow funding costs (notebooks 01–04,
  `models/passthrough.py`).
- **Part 2, pricing:** what the synthetic bank should pay (notebooks 05–06,
  `models/optimizer.py`).
- **Part 3, AI checks:** what the validator found in the language model's text
  (`ai_layer/`).

# Part 1: How deposit rates follow funding costs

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

# Part 2: Pricing the synthetic bank

The bank and its customers are assumptions (see `docs/assumptions.md`).
Numbers below are for the week ending 2026-12-04 (notebook 06).

## The demand curve (notebook 05)
- At the market rate the bank collects exactly what matures (45.8 bn TRY a week).
- One point above the market in every term brings about 23% more deposits;
  one point below brings about 23% less.
- About 80% of the weekly volume is 1-month deposits, so the 1-month rate is
  the main pricing lever.
- **Steepness is the most important assumption.** One extra point brings
  12% to 40% more deposits, depending on it. Public data cannot measure it.

## What the optimizer recommends (notebook 06)
- **The usual advice:** a 1-month rate slightly below the market and longer
  terms above it. Paying a little less on the large 1-month volume saves money;
  paying more on longer terms meets the 25% term share.
- **Growth gets more expensive and has a limit.** The first 5% of growth adds
  0.22 points to the average rate; going from 20% to 25% adds 0.29. Above 25%
  the target cannot be met within the 3-point spread limit.
- **The term share policy is free up to about 20%, then costly.** Without the
  rule the optimizer already chooses 20.7%. A 25% minimum adds 0.05 points,
  30% adds 0.31 points, and above about 33% it cannot be met.
- **The direction of the advice is robust, its size is not.** With steepness
  0.4, 0.8 and 1.6 the advice always lowers the 1-month rate and raises the
  others, but the size changes about two-fold. The dashboard shows this range.

# Part 3: Checking the AI explanations

The local model (llama3.2:3b) receives only a list of facts and clear rules.
Its text is shown only if a validator finds no wrong number, no wrong
direction and no missing warning.

- **The rules are not enough.** In one run the model copied every number and
  direction correctly but left out the only warning (market rates were model
  estimates). The validator rejected the text and the template was shown.
  This answer is a test case in `tests/test_validator.py`.
- **The same question can get a different answer.** In a later run with the
  same settings and `temperature 0`, the model mentioned the warning and the
  text passed. Every answer must be checked, not only the first one.
- **The validator is strict on purpose.** Rejecting a good text only means the
  template is shown. Accepting a wrong text could put a wrong number in front
  of a decision maker.
