# Monitoring & Logging (Phase 4)

## What was added

- Prometheus metrics at `/metrics` (FastAPI pod). Metrics include:
  - `legalfaq_requests_total{method,path,status}`
  - `legalfaq_request_latency_seconds{method,path,status}` (histogram)
  - `legalfaq_inference_latency_seconds{model_version}` (histogram)
  - `legalfaq_compliance_score{domain}` (histogram)
  - `legalfaq_compliance_warnings_total{domain}`
- Structured JSON logging to stdout with `request_id` for correlation.
- Kubernetes ServiceMonitor + PrometheusRule alerts (p95 latency and 5xx error rate).

## Local usage

```bash
# Run API (ensure MODEL_PATH points to your checkpoint)
uvicorn src.api.main:app --host 0.0.0.0 --port 8000

# Scrape metrics locally
curl http://localhost:8000/metrics
```

## Logging

- Output: JSON to stdout
- Fields: timestamp, logger, level, message, request_id
- Request ID is returned in `x-request-id` header for correlation.

## Kubernetes

- ServiceMonitor scrapes port `metrics` on path `/metrics` every 30s.
- PrometheusRule:
  - `LegalFaqHighLatencyP95`: p95 > 1s over 10m
  - `LegalFaqHighErrorRate`: 5xx rate > 5% over 5m
- Manifests: `kubernetes/inference-deployment.yml`

## Operational runbook (short)

1. Check health: `kubectl get pods -n legal-faq` and `curl /health`
2. Inspect latency/error alerts in Prometheus/Alertmanager
3. Correlate with logs using `request_id` (from response header)
4. If model not loaded: verify `MODEL_PATH` volume and pod events
5. If latency high: check node CPU/GPU usage, HPA events, and recent deploys
