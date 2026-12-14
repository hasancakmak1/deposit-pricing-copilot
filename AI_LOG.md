# AI Log

This file records mistakes I found in AI-generated code and how I fixed them.

| Date | File | What the AI got wrong | How I noticed | Fix |
|------|------|-----------------------|---------------|-----|
| 2026-12-13 | data_pipeline/storage.py | `last_date` used `fetchone()`, which leaves the DuckDB query unfinished; the next `register` call failed (DuckDB 2.x) | `test_last_date_of_a_series` failed with ResourceInUseException | Use `fetchall()[0][0]` so the result is fully consumed |
| 2026-12-14 | models/optimizer.py | When several constraints failed, the message named only the first one (said "funding need" while the term share also failed) | Scenario analysis: at 30% growth both constraint gaps were negative | List every violated constraint in the message; new test `test_every_violated_constraint_is_named` |
| 2026-12-14 | tests/test_api.py | Used `httpx` for the FastAPI `TestClient`; the new Starlette version warns that this is deprecated | pytest showed a `StarletteDeprecationWarning` | Installed `httpx2`; the test suite runs without warnings |
| 2026-12-14 | dashboard/app.py | The scenario chart used `st.line_chart`, whose y-axis starts at 0; a 2-point change looked like a flat line | On the dashboard the lines did not move, although the table showed +1.94 points | Drew the chart with Altair and `zero=False`, so the axis covers only the data |
