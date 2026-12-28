"""PySpark version of the A&E aggregation (portfolio example).

Same question as sql/02_winter_pressure.sql, written the way a Spark job
would do it on a large extract: read CSV, derive season, group, aggregate.
Requires Java + pyspark (pip install pyspark); not part of the main pipeline,
which uses pandas/SQLite. Run: python src/pyspark_example.py
"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def main():
    from pyspark.sql import SparkSession, functions as F
    spark = SparkSession.builder.appName("nhs-ae-winter-pressure").master("local[*]").getOrCreate()
    ae = spark.read.csv(str(ROOT / "data/processed/ae_clean.csv"), header=True, inferSchema=True)
    local = ae.filter(F.col("is_local") == True)  # noqa: E712
    result = (local.withColumn("season", F.when(F.month("month").isin(12, 1, 2), "Winter")
                               .otherwise("Rest of year"))
              .groupBy("season")
              .agg(F.sum("within_4h_type1").alias("within"),
                   F.sum("attendances_type1").alias("attendances"),
                   F.avg("attendances_type1").alias("avg_attendances_per_trust_month"))
              .withColumn("pct_within_4h", 100 * F.col("within") / F.col("attendances")))
    result.show()
    spark.stop()
if __name__ == "__main__":
    main()
