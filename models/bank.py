"""Profile of "Örnek Banka", the synthetic bank used in this project.

Every number here is an assumption. See docs/assumptions.md for the reasons.
"""

from dataclasses import dataclass, field

THOUSAND_TO_BILLION = 1e-6  # EVDS reports sector deposits in TRY thousand.


@dataclass(frozen=True)
class Bucket:
    """One deposit maturity bucket offered by the bank."""

    name: str
    market_rate: str  # column of the weekly market table with the market average rate
    weeks: float  # average maturity in weeks
    share: float  # share of the bank's time deposits in this bucket


DEFAULT_BUCKETS = (
    Bucket("1m", "deposit_rate_1m", weeks=4.3, share=0.50),
    Bucket("3m", "deposit_rate_3m", weeks=13.0, share=0.35),
    Bucket("6m", "deposit_rate_6m", weeks=26.0, share=0.10),
    Bucket("1y", "deposit_rate_1y", weeks=52.0, share=0.05),
)


@dataclass(frozen=True)
class BankProfile:
    name: str = "Örnek Banka"
    market_share: float = 0.02  # share of sector TL deposits
    time_deposit_share: float = 0.75  # share of the bank's TL deposits that are time deposits
    buckets: tuple[Bucket, ...] = field(default=DEFAULT_BUCKETS)

    def __post_init__(self):
        total = sum(bucket.share for bucket in self.buckets)
        if abs(total - 1.0) > 1e-9:
            raise ValueError(f"Bucket shares must add up to 1, not {total}.")

    def time_deposits(self, sector_tl_deposits_thousand: float) -> dict[str, float]:
        """The bank's time deposit stock per bucket, in TRY billion."""
        total = sector_tl_deposits_thousand * THOUSAND_TO_BILLION * self.market_share
        time = total * self.time_deposit_share
        return {bucket.name: time * bucket.share for bucket in self.buckets}

    def weekly_maturing(self, sector_tl_deposits_thousand: float) -> dict[str, float]:
        """Deposits that mature in an average week, per bucket, in TRY billion.

        These customers decide every week whether to renew at the bank or leave.
        """
        stock = self.time_deposits(sector_tl_deposits_thousand)
        return {bucket.name: stock[bucket.name] / bucket.weeks for bucket in self.buckets}


if __name__ == "__main__":
    import pandas as pd

    weekly = pd.read_csv("data/weekly_market.csv", parse_dates=["week_end"], index_col="week_end")
    sector = weekly["sector_tl_deposits"].dropna()
    profile = BankProfile()

    print(f"{profile.name}, using sector TL deposits of {sector.index[-1].date()}")
    print(f"Sector TL deposits: {sector.iloc[-1] * THOUSAND_TO_BILLION:,.0f} billion TRY")
    stock = profile.time_deposits(sector.iloc[-1])
    maturing = profile.weekly_maturing(sector.iloc[-1])
    print(pd.DataFrame({"stock_bn": stock, "maturing_per_week_bn": maturing}).round(1))
    print(f"Total time deposits: {sum(stock.values()):,.1f} billion TRY")