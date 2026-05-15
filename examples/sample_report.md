# Sample Impact Report — BreakScan

## Change Analyzed
Remove `lag_7` from `FEATURE_COLS` in `lib/predict_forecast.py`

## Results

### Direct Breaks (8)
- lib/predict_forecast.py:generate_forecast() — Feature array will have 9 elements instead of 10, causing shape mismatch
- lib/predict_forecast.py:compute_metrics() — 9 features but models expect 10
- lib/predict_forecast.py:get_feature_importances() — mismatched indices
- api/forecast.py:post_forecast() — calls broken generate_forecast()
- api/importance.py:get_importance() — incorrect feature-to-name mapping
- lib/inventory.py:calculate_inventory() — calls generate_forecast() which crashes
- api/inventory.py — calls calculate_inventory() which crashes
- scripts/train_forecast.py:train_product() — model incompatibility

### Indirect Breaks (9)
- lib/preprocess.py:build_future_features() — still computes lag_7 but it won't be in FEATURE_COLS
- tests/test_preprocess.py — will pass but not match production
- tests/test_preprocess_pbt.py — same
- tests/test_api_handlers.py — mock data includes lag_7
- tests/test_inventory.py — same
- tests/test_anomaly_pbt.py — same
- tests/smoke.py — same
- scripts/preprocess.py — generates features but doesn't reference FEATURE_COLS
- models/*.pkl — incompatible with new 9-feature code

### Safe (20+)
- api/products.py, api/anomalies.py, api/simulation.py
- lib/predict_anomaly.py, scripts/train_anomaly.py
- server.py, frontend/, data/clean.json

## Summary
Removing lag_7 breaks all 3 forecast API endpoints, invalidates 
all 60 trained models, and creates silent test failures across 
7 test files that will pass but not catch the production bug.
