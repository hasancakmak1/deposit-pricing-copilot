"""Tests for models.bank."""

import pytest

from models.bank import BankProfile, Bucket

SECTOR_THOUSAND = 20_000_000_000  # 20 trillion TRY, written in TRY thousand like EVDS


def test_time_deposits_follow_market_share_and_mix():
    profile = BankProfile()

    stock = profile.time_deposits(SECTOR_THOUSAND)

    # 20,000 bn * 2% market share * 75% time deposits = 300 bn
    assert sum(stock.values()) == pytest.approx(300.0)
    assert stock["1m"] == pytest.approx(150.0)


def test_weekly_maturing_is_stock_divided_by_maturity():
    profile = BankProfile()

    maturing = profile.weekly_maturing(SECTOR_THOUSAND)

    assert maturing["3m"] == pytest.approx(300.0 * 0.35 / 13.0)


def test_bucket_shares_must_add_up_to_one():
    buckets = (Bucket("1m", "deposit_rate_1m", 4.3, 0.6), Bucket("3m", "deposit_rate_3m", 13.0, 0.6))
    with pytest.raises(ValueError):
        BankProfile(buckets=buckets)