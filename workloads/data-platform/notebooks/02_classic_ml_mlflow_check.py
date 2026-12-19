# Databricks notebook source
# COMMAND ----------
# Task 2: Classic MLOps Training & MLflow Experiment Logging (AI-300)
# Reads the validated Gold CSV passed from Task 1 and logs to Databricks MLflow

import mlflow
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

gold_path = dbutils.jobs.taskValues.get(
    taskKey="medallion_lineage_check",
    key="gold_path",
    default=f"abfss://{dbutils.widgets.get('container')}@{dbutils.widgets.get('storage_account')}.dfs.core.windows.net/{dbutils.widgets.get('file_name')}",
)

pdf = (
    spark.read
    .option("header", "true")
    .option("inferSchema", "true")
    .csv(gold_path)
    .toPandas()
)

feature_cols = ["groundedness", "citation_integrity", "relevance", "query_length_chars"]
X = pdf[feature_cols].astype(float)
y = pdf["needs_human_review"].astype(int)

mlflow.set_experiment("/Shared/ht-data-platform-classic-mlops")
with mlflow.start_run(run_name="databricks-review-classifier"):
    model = LogisticRegression(random_state=42, max_iter=500)
    model.fit(X, y)
    preds = model.predict(X)
    acc = float(accuracy_score(y, preds))
    f1 = float(f1_score(y, preds, zero_division=0))

    mlflow.log_params({"model_type": "LogisticRegression", "num_rows": len(pdf), "features": ",".join(feature_cols)})
    mlflow.log_metrics({"accuracy": round(acc, 4), "f1_score": round(f1, 4)})
    mlflow.sklearn.log_model(model, artifact_path="model")

print(f"MLflow run completed: accuracy={acc:.4f}, f1={f1:.4f}, rows={len(pdf)}")
