# Databricks notebook source
# COMMAND ----------
# Task 1: Medallion Gold Schema, Lineage & Security Gate (PySpark)
# Uses ABFSS over ADLS Gen2 (sthtdatppcin01) — zero static keys in production

dbutils.widgets.text("storage_account", "sthtdatppcin01")
dbutils.widgets.text("container", "gold")
dbutils.widgets.text("file_name", "compliance_eval_gold.csv")

storage_account = dbutils.widgets.get("storage_account")
container = dbutils.widgets.get("container")
file_name = dbutils.widgets.get("file_name")

path = f"abfss://{container}@{storage_account}.dfs.core.windows.net/{file_name}"
df = (
    spark.read
    .option("header", "true")
    .option("inferSchema", "true")
    .csv(path)
)

from pyspark.sql import functions as F

total_rows = df.count()
missing_lineage = df.filter(F.col("bronze_sha256").isNull() | (F.length(F.col("bronze_sha256")) != 64)).count()
security_failures = df.filter(F.col("security_passed") == 0).count()

summary_df = (
    df.groupBy("category")
    .agg(
        F.count("*").alias("total_cases"),
        F.round(F.avg("avg_ragas_score"), 3).alias("avg_ragas_score"),
        F.sum("needs_human_review").alias("review_queue"),
    )
    .orderBy(F.desc("avg_ragas_score"))
)

display(summary_df)
assert missing_lineage == 0, f"Lineage gate failed: {missing_lineage} rows missing valid 64-char SHA-256"
assert security_failures == 0, f"Security gate failed: {security_failures} rows failed security check"

dbutils.jobs.taskValues.set(key="total_rows", value=total_rows)
dbutils.jobs.taskValues.set(key="gold_path", value=path)
print(f"PASS: total_rows={total_rows}, missing_lineage=0, security_failures=0")
