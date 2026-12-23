"""Warehouse tests for the Stage 2 warehouse (2016 to 2025, six core
components; NO2 daily means derived from the hourly scope).

These run against the built DuckDB warehouse. Row count relations are
asserted instead of hard coded totals, except the metadata counts that the
UBA API itself defines (12 components, 6 scopes, 2,404 stations) and the
two historically verified PM10 breach station-years in Q13.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def count(con, sql):
    return con.execute(sql).fetchone()[0]


def test_metadata_counts(con):
    assert count(con, "SELECT COUNT(*) FROM gold.dim_component") == 12
    assert count(con, "SELECT COUNT(*) FROM gold.dim_station") == 2404


def test_fact_matches_silver(con):
    """Fact (daily) = Silver daily-scope rows + derived NO2 daily rows."""
    silver_daily = count(
        con, "SELECT COUNT(*) FROM silver.measurements WHERE scope_id = 1")
    no2_daily = count(con, "SELECT COUNT(*) FROM silver.no2_daily_from_hourly")
    assert count(con, "SELECT COUNT(*) FROM gold.fact_measurements") == \
        silver_daily + no2_daily


def test_fact_8h_matches_silver(con):
    silver_8h = count(
        con, "SELECT COUNT(*) FROM silver.measurements WHERE scope_id = 5")
    assert count(con, "SELECT COUNT(*) FROM gold.fact_measurements_8h") == silver_8h


def test_no_null_or_negative_values(con):
    assert count(con, "SELECT COUNT(*) FROM gold.fact_measurements WHERE value IS NULL") == 0
    assert count(con, "SELECT COUNT(*) FROM gold.fact_measurements WHERE value < 0") == 0


def test_dimension_keys_unique(con):
    assert count(con, "SELECT COUNT(*) FROM (SELECT station_key FROM gold.dim_station GROUP BY 1 HAVING COUNT(*) > 1)") == 0
    assert count(con, "SELECT COUNT(*) FROM (SELECT date_key FROM gold.dim_date GROUP BY 1 HAVING COUNT(*) > 1)") == 0


def test_fact_referential_integrity(con):
    orphans = count(con, """
        SELECT COUNT(*) FROM gold.fact_measurements f
        LEFT JOIN gold.dim_station ds ON ds.station_key = f.station_key
        WHERE ds.station_key IS NULL""")
    assert orphans == 0


def test_analytics_queries_run(con):
    """All 22 analytics queries must execute and return rows on the full
    Stage 2 warehouse (Stage 1: 19 returned rows; Q06, Q07 and Q13 waited
    on the Stage 2 components and years)."""
    runnable = ["01_annual_mean_rank_per_land.sql", "02_pm10_exceedance_days_by_land.sql",
                "03_monthly_trend_moving_average.sql", "04_top10_worst_stations.sql",
                "05_traffic_vs_background.sql", "06_no2_annual_limit_breaches.sql",
                "07_ozone_summer_peaks.sql", "08_station_data_completeness.sql",
                "09_lockdown_2020_comparison.sql", "10_yoy_change_per_station.sql",
                "11_weekend_effect.sql", "12_seasonal_pattern.sql",
                "13_stations_breaching_35_exceedance_days.sql",
                "14_worst_pollution_days_national.sql", "15_land_ranking_annual.sql",
                "16_same_month_yoy.sql", "17_first_vs_last_quarter.sql",
                "18_component_coverage_by_year.sql", "19_exceedance_hotspot_months.sql",
                "20_completeness_by_land.sql", "21_traffic_background_correlation.sql",
                "22_percentiles_by_land.sql"]
    for name in runnable:
        rows = con.execute((ROOT / "sql" / "analytics" / name).read_text()).fetchall()
        assert len(rows) > 0, f"{name} returned no rows"


def test_breach_query_finds_the_two_historic_breaches(con):
    """Q13 lists stations with more than 35 PM10 exceedance days. On the
    full 2016 to 2025 warehouse exactly two station-years qualify, both
    Stuttgart Am Neckartor (2016: 60 days, 2017: 43 days)."""
    rows = con.execute(
        (ROOT / "sql" / "analytics" / "13_stations_breaching_35_exceedance_days.sql").read_text()
    ).fetchall()
    assert len(rows) == 2
    assert {r[0] for r in rows} == {2016, 2017}
    assert all("Neckartor" in r[1] for r in rows)


def test_pm10_exceedance_query_sane(con):
    rows = con.execute(
        (ROOT / "sql" / "analytics" / "02_pm10_exceedance_days_by_land.sql").read_text()
    ).fetchall()
    lands = {r[1] for r in rows}
    assert "Bavaria" in lands and "Berlin" in lands
    assert all(r[3] >= 0 for r in rows)
