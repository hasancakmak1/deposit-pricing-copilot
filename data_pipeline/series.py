"""EVDS series used in the project. See docs/data_sources.md for details."""

SERIES = {
    "deposit_rate_1m": "TP.TRY.MT01",
    "deposit_rate_3m": "TP.TRY.MT02",
    "deposit_rate_6m": "TP.TRY.MT03",
    "deposit_rate_1y": "TP.TRY.MT04",
    "deposit_rate_1y_plus": "TP.TRY.MT05",
    "funding_cost": "TP.APIFON4",
    "tlref": "TP.BISTTLREF.ORAN",
    "sector_tl_deposits": "TP.HPBITABLO3.1",
}

# Series published every business day. All other series are weekly (Friday).
DAILY_SERIES = {"funding_cost", "tlref"}