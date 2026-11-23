import polars as pl


def heating_degree_days_aggregation(
    daily_average: pl.Expr,
    threshold: float,
    cutoff: float,
) -> list[pl.Expr]:
    """Aggregation expression for heating degree days by (year, month)."""
    return [
        pl.when(daily_average <= threshold)
        .then(cutoff - daily_average)
        .otherwise(0.0)
        .sum()
        .alias("heating_days"),
    ]
