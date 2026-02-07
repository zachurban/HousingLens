# Analytics Methodology

This document describes the statistical methods used by HousingLens to calculate friction scores, detect trends, and estimate costs.

## 1. Regulatory Friction Scoring

### Formula

```
Friction Score = Query Frequency × Mean Follow-ups × (1 - Mean Satisfaction)
```

**Components:**

| Component | Description | Range |
|-----------|-------------|-------|
| Query Frequency | Number of queries on this topic in the jurisdiction over the timeframe | 0–∞ |
| Mean Follow-ups | Average number of follow-up queries per interaction | 0–∞ |
| Mean Satisfaction | Average user satisfaction (thumbs_up=1.0, neutral=0.5, thumbs_down=0.0) | 0–1 |

**Interpretation:**

- Higher scores indicate greater regulatory friction
- A topic with many queries, high follow-ups, and low satisfaction scores highest
- A topic that users easily resolve (few follow-ups, high satisfaction) scores near zero even with high frequency

### Ranking

Friction scores are ranked within each jurisdiction, so "rank #1" means the highest-friction topic in that jurisdiction. National ranks compare the same topic across all jurisdictions.

### Timeframe

Default timeframe is 6 months (configurable). Shorter windows are more responsive to recent changes; longer windows provide more stable baselines.

## 2. Trend Detection

### Algorithm

1. **Weekly bucketing**: Group all queries for a topic into ISO-week buckets.
2. **Window split**: Separate into baseline (all weeks except the last N) and recent (last N weeks, default N=8).
3. **Statistical test**: Compare recent mean to baseline using Welch's t-test (unequal variances assumed).
4. **Threshold check**: Alert if recent mean > baseline mean + K × baseline std deviation (default K=2.0).

### Cross-Referencing

When a query spike is detected, HousingLens cross-references with:

- **Meeting transcripts** from Housing Policy Monitor: count of transcript mentions in the last 90 days
- **Federal Register** activity: presence of relevant federal documents

An alert is elevated to higher severity when multiple evidence sources confirm the trend.

### Severity Levels

| Severity | Criteria |
|----------|---------|
| Critical | ≥4 std deviations above baseline AND Federal Register activity |
| High | ≥3 std deviations OR (≥2 std deviations AND ≥10 meeting mentions) |
| Medium | ≥2.5 std deviations OR ≥5 meeting mentions |
| Low | ≥2 std deviations (threshold minimum) |

### Significance Testing

In addition to the Z-score threshold, HousingLens applies Welch's t-test for formal hypothesis testing. Results include:

- **t-statistic** and **p-value** (one-sided, greater)
- **Cohen's d** effect size for practical significance
- Default significance level: α = 0.05

## 3. Cost Estimation

### Per-Project Hours

Each regulatory topic has a baseline hour estimate derived from industry survey data (see `TOPIC_HOUR_ESTIMATES` in `cost_estimation.py`). This baseline is adjusted by two multipliers:

```
Adjusted Hours = Base Hours × Follow-up Multiplier × Dissatisfaction Multiplier
```

- **Follow-up Multiplier** = 1.0 + (mean_follow_ups × 0.3)
- **Dissatisfaction Multiplier** = 1.0 + ((1 - mean_satisfaction) × 0.5)

### Dollar Cost

```
Cost per Project = Adjusted Hours × Hourly Rate (default $250/hr)
Annual Industry Cost = Cost per Project × Affected Projects
```

Affected projects are approximated by counting distinct `unit_count` values in the jurisdiction within the timeframe.

### Limitations

- Hour baselines are heuristic; they should be calibrated with actual developer survey data
- Cost estimates assume a single consultant rate; in practice, rates vary by region and specialty
- "Affected projects" is an approximation — a proper count would require project-level tracking

## 4. Cross-Jurisdiction Benchmarking

Percentile ranks are computed using `scipy.stats.percentileofscore` with rank-based scoring. This tells users what percentage of jurisdictions have a lower friction score for a given topic.

## 5. Time-Series Decomposition

For advanced analysis, HousingLens provides additive decomposition of weekly query counts into:

- **Trend**: Centered moving average
- **Seasonal**: Period-averaged detrended component
- **Residual**: Unexplained variation

Default period is 4 weeks (monthly seasonality).

## 6. Anomaly Detection

Point anomalies in weekly counts are detected using Z-scores with a configurable threshold (default: 3.0). This complements the trend detection by flagging individual outlier weeks rather than sustained increases.
