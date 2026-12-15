# Deposit Pricing Copilot

[![Tests](https://github.com/hasancakmakk/deposit-pricing-copilot/actions/workflows/tests.yml/badge.svg)](https://github.com/hasancakmakk/deposit-pricing-copilot/actions/workflows/tests.yml)
[![Weekly data update](https://github.com/hasancakmakk/deposit-pricing-copilot/actions/workflows/pipeline.yml/badge.svg)](https://github.com/hasancakmakk/deposit-pricing-copilot/actions/workflows/pipeline.yml)
![Python 3.13](https://img.shields.io/badge/python-3.13-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

<details>
<summary><b>📌 Türkçe özet için tıklayın</b></summary>

**Ne yapıyor?** Bir bankanın mevduat faizlerini her hafta belirlemesine yardımcı olan bir karar destek uygulaması. Faizi kendisi belirlemiyor, **öneri** sunuyor.

**Nasıl çalışıyor?**
- Her cumartesi TCMB'nin herkese açık verilerini (EVDS) **otomatik** olarak indiriyor.
- Mevduat faizlerinin TCMB'nin fonlama maliyetini ne kadar ve ne hızla takip ettiğini tahmin ediyor.
- Bankanın ihtiyaç duyduğu fonu **en düşük maliyetle** toplayan faizleri (1 ay – 1 yıl vade) bir optimizasyon modeliyle hesaplıyor.
- Bilgisayarda yerel çalışan bir yapay zeka modeli öneriyi sade bir dille açıklıyor. Yapay zekanın yazdığı **her rakam, yön ve uyarı kodla kontrol ediliyor**; bir hata bulunursa her zaman doğru olan hazır metin gösteriliyor.

**Öne çıkan bulgular:** Fonlama maliyetindeki bir değişikliğin yaklaşık %64'ü aynı hafta, %93'ü üç hafta içinde 3 aylık mevduat faizine yansıyor. Bankalar faiz indirimlerini artışlardan daha hızlı yansıtıyor: bir hafta sonra indirimin %89'u, artışın ise %54'ü yansımış oluyor.

**Kullanılan araçlar:** Python, pandas, DuckDB, SciPy (optimizasyon), FastAPI, Streamlit, Ollama (yerel yapay zeka), GitHub Actions (otomatik veri güncelleme ve testler), 122 otomatik test.

**Canlı demo:** [deposit-pricing-copilot-hc.streamlit.app](https://deposit-pricing-copilot-hc.streamlit.app/)

Bağımsız ve eğitim amaçlı bir projedir. Sadece herkese açık veriler ve hayali bir banka kullanılmıştır; herhangi bir bankayla bağlantısı yoktur ve yatırım tavsiyesi değildir.

</details>

A tool that helps a bank choose its deposit rates every week.

It uses public data from the Central Bank of the Republic of Türkiye (CBRT).
It suggests a rate for each deposit term and explains the advice in simple English.
An AI model writes the explanation, and the code checks every number before anyone sees it.

**Live demo: [deposit-pricing-copilot-hc.streamlit.app](https://deposit-pricing-copilot-hc.streamlit.app/)**
The free host puts the app to sleep after 12 hours without visitors. If you see a sleep screen,
click the button and wait about a minute. The online demo has no AI model, so it shows the ready text.

![Dashboard](docs/images/dashboard.png)

> This is an independent, educational project. It uses only public data and a made-up bank
> ("Örnek Banka"). It is not connected to any bank and it is not financial advice.

## The problem

Every week a bank decides what interest rate to pay on deposits.

- **If the rate is too low,** customers take their money to other banks.
- **If the rate is too high,** the bank pays more interest than it needs to.

So the bank needs to know three things: where market rates are now, where they will go next,
and how customers react to its rates.

## Words used here

| Word | Meaning |
|---|---|
| Funding cost | The rate at which banks borrow from the central bank |
| Pass-through | How much of a change in the funding cost reaches deposit rates, and how fast |
| Spread | Our rate minus the market rate. +0.5 means 0.5 points above the market |
| Nowcast | An estimate of this week's market rate before the official number is published |

## What it does

| Step | What it answers | Method |
|---|---|---|
| 1. Data | What are market rates? | Weekly CBRT data since 2002, updated every Saturday automatically |
| 2. Pass-through model | How fast do deposit rates follow the funding cost? | Regression on weekly changes |
| 3. Nowcast | What is the market rate this week? | The same model |
| 4. Optimizer | Which rates bring in enough money at the lowest cost? | Optimization with a customer demand curve |
| 5. Scenarios | What if the funding cost goes up or down? | Model + optimizer |
| 6. AI explanation | How do we explain the advice? | Local AI model + a checker + a ready text as backup |
| 7. API and dashboard | How do people use it? | FastAPI + Streamlit |

![Scenario tab](docs/images/scenario.png)
*The Scenario tab: if the CBRT funding cost falls by 1 point, market deposit rates follow over the next
four weeks, and the recommended average rate drops from 43.57% to 42.80%.*

## Key findings

I studied 32 policy rate changes since 2011 and 15 years of weekly data.
Details are in [docs/analysis.md](docs/analysis.md).

- **Deposit rates follow the funding cost more closely than the policy rate.**
- **Deposit rates react fast.** About 64% of a change in the funding cost reaches the
  3-month deposit rate in the same week, and about 93% after three weeks.
- **Banks cut rates faster than they raise them.** One week after a decision,
  89% of a cut has reached deposit rates, but only 54% of a hike.
- **2021–2023 was different.** In those years, new rules (regulations), not the funding cost,
  moved deposit rates. The model leaves these years out.

## How it works

```mermaid
flowchart LR
    EVDS[CBRT data] --> P[Data pipeline]
    P --> M[Pass-through model]
    M --> O[Optimizer]
    O --> API[API]
    API --> AI[AI explanation<br/>+ checker]
    AI --> API
    API --> D[Dashboard]
```

The dashboard only talks to the API. All calculations happen in one place.

### Why the AI is checked

AI models can make up numbers. A wrong number in a bank report is a serious mistake.
So the AI text goes through a checker before anyone sees it. The checker asks three questions:

1. Is every number in the text correct?
2. Is every rate there, with the right direction (above or below the market)?
3. Is every warning there?

If the answer to any question is "no", the user sees a ready text that is always correct.
The rejected AI text and the reasons are saved.

**A real example:** in testing, the AI was told to mention every warning, but it left one out.
The checker caught it. This answer is now a test in [tests/test_validator.py](tests/test_validator.py).

The AI model runs on your own computer with [Ollama](https://ollama.com/). It is free,
and no data leaves the computer.

## Quick start

You need Python 3.13. The data is already in this repository, so you do not need an API key.

```bash
git clone https://github.com/hasancakmakk/deposit-pricing-copilot.git
cd deposit-pricing-copilot
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows (PowerShell)
# source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
```

Open two terminals. Start the API in the first one and the dashboard in the second one:

```bash
uvicorn api.main:app --reload               # API: http://127.0.0.1:8000/docs
python -m streamlit run dashboard/app.py    # Dashboard: http://localhost:8501
```

**AI explanation (optional):** install [Ollama](https://ollama.com/download) and run
`ollama pull llama3.2:3b` (about 2 GB). Without it, the dashboard shows the ready text.

**New data (optional):** get a free key from [EVDS](https://evds3.tcmb.gov.tr/), copy
`.env.example` to `.env`, add your key, and run `python -m data_pipeline.run`.

## API

| Method | Path | What you get |
|---|---|---|
| GET | `/market` | Market data for recent weeks |
| POST | `/recommend` | This week's advice (saved to the history) |
| GET | `/history` | Past advice, newest first |
| POST | `/scenario` | What happens if the funding cost changes |
| POST | `/explain` | The advice in simple English |

When the API is running, you can try every endpoint at `/docs`.

## Folders

```
data_pipeline/   downloads and stores CBRT data
models/          pass-through model, bank, demand curve, optimizer, scenarios
ai_layer/        facts, ready text, AI model, checker
api/             FastAPI app and history
dashboard/       Streamlit app
notebooks/       step-by-step analysis (01–06)
docs/            data sources, analysis, assumptions
tests/           120 tests
```

## Tests

There are 120 tests. They run automatically on GitHub after every change.
They do not need the internet or the AI model, because these are replaced by fakes in the tests.

```bash
python -m pytest
```

## Limits

- **The bank is made up.** Its size, its deposits and how its customers react are assumptions.
  Each one is listed with a reason in [docs/assumptions.md](docs/assumptions.md).
- **The model explains only part of the weekly moves** (R² 0.37). It is weaker for 6-month and
  1-year deposits, and the app shows a warning for them.
- **The past does not always repeat.** New rules can change how the market works, as in 2021–2023.

## Data and license

Data: CBRT Electronic Data Delivery System (EVDS), see [docs/data_sources.md](docs/data_sources.md).
Code: [MIT License](LICENSE).

## How this was built

I built this project as an Industrial Engineering student. An AI assistant helped me with the code
and explanations. I checked every step with tests and real data, and I recorded the mistakes I found
in the AI's code in [AI_LOG.md](AI_LOG.md).

**Author:** Hasan Çakmak, Industrial Engineering, Marmara University
