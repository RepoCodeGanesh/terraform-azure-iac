-- =============================================================================
-- Microsoft Fabric Lakehouse SQL Analytics Endpoint (T-SQL)
-- Table: compliance_eval_gold (loaded from ADLS Gen2 gold/compliance_eval_gold.csv)
-- Demonstrates: CTEs, Window Functions (AVG OVER, DENSE_RANK, LAG), Lineage Audit
-- =============================================================================

-- 1. Category Quality Summary + Ranking (CTE + DENSE_RANK + Running Delta)
WITH category_metrics AS (
    SELECT
        category,
        COUNT(*) AS total_cases,
        ROUND(AVG(CAST(groundedness AS FLOAT)), 3) AS avg_groundedness,
        ROUND(AVG(CAST(citation_integrity AS FLOAT)), 3) AS avg_citation_integrity,
        ROUND(AVG(CAST(relevance AS FLOAT)), 3) AS avg_relevance,
        ROUND(AVG(CAST(avg_ragas_score AS FLOAT)), 3) AS avg_ragas_score,
        SUM(CAST(needs_human_review AS INT)) AS review_flagged_count,
        ROUND(100.0 * SUM(CAST(security_passed AS INT)) / NULLIF(COUNT(*), 0), 1) AS security_pass_pct
    FROM compliance_eval_gold
    GROUP BY category
)
SELECT
    category,
    total_cases,
    avg_groundedness,
    avg_citation_integrity,
    avg_relevance,
    avg_ragas_score,
    review_flagged_count,
    security_pass_pct,
    DENSE_RANK() OVER (ORDER BY avg_ragas_score DESC) AS quality_rank,
    ROUND(avg_ragas_score - AVG(avg_ragas_score) OVER (), 3) AS delta_vs_overall_avg
FROM category_metrics
ORDER BY quality_rank ASC, category ASC;

-- 2. Case-Level Lineage & Risk Audit (Window Function LAG + Traceability)
SELECT
    case_id,
    category,
    risk_tier,
    avg_ragas_score,
    ROUND(avg_ragas_score - LAG(avg_ragas_score) OVER (ORDER BY case_id), 3) AS score_delta_prev_case,
    needs_human_review,
    pii_redactions,
    LEFT(bronze_sha256, 12) AS bronze_sha_prefix,
    transform_run_id,
    trace_id,
    git_commit
FROM compliance_eval_gold
ORDER BY avg_ragas_score ASC, case_id ASC;

-- 3. Executive Data Quality Gate (Must return 0 rows with null lineage or failed security)
SELECT
    COUNT(*) AS total_gold_rows,
    SUM(CASE WHEN bronze_sha256 IS NULL OR LEN(bronze_sha256) <> 64 THEN 1 ELSE 0 END) AS missing_lineage_rows,
    SUM(CASE WHEN security_passed = 0 THEN 1 ELSE 0 END) AS security_failures,
    SUM(CASE WHEN needs_human_review = 1 THEN 1 ELSE 0 END) AS human_review_queue
FROM compliance_eval_gold;
