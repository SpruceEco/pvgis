import polars as pl


def cooling_degree_days_aggregation(
    daily_average: pl.Expr,
    threshold: float,
    cutoff: float,
) -> list[pl.Expr]:
    """Aggregation expression for cooling degree days by (year, month)."""
    return [
        pl.when(daily_average >= threshold)
        .then(daily_average - cutoff)
        .otherwise(0.0)
        .sum()
        .alias("cooling_days"),
    ]
