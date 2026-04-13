'use client';

import React, { useEffect, useState } from 'react';
import { Card } from '@/components/ui/card';
import { fetchObservabilityMetrics } from '@/lib/api';

type Metrics = {
  inference_latency_ms: { p50: number; p95: number; p99: number };
  fraud_alert_rate: { per_minute: number; per_hour: number };
  false_positive_rate: number;
  fraud_catch_rate: number;
  ensemble_score_distribution: { mean_shift: number };
  gateway_webhook_latency_ms: number;
  gateway_webhook_failure_rate: number;
  kafka_consumer_lag: number;
  genai_rationale_first_token_ms: number;
  model_feature_drift_psi: number;
  throughput: { transactions_per_minute: number };
};

const EMPTY: Metrics = {
  inference_latency_ms: { p50: 0, p95: 0, p99: 0 },
  fraud_alert_rate: { per_minute: 0, per_hour: 0 },
  false_positive_rate: 0,
  fraud_catch_rate: 0,
  ensemble_score_distribution: { mean_shift: 0 },
  gateway_webhook_latency_ms: 0,
  gateway_webhook_failure_rate: 0,
  kafka_consumer_lag: 0,
  genai_rationale_first_token_ms: 0,
  model_feature_drift_psi: 0,
  throughput: { transactions_per_minute: 0 },
};

export default function ObservabilityScreen() {
  const [metrics, setMetrics] = useState<Metrics>(EMPTY);
  const [iframeFailed, setIframeFailed] = useState(false);

  useEffect(() => {
    const load = async () => {
      try {
        const payload = await fetchObservabilityMetrics();
        setMetrics(payload);
      } catch (error) {
        console.error('Unable to load observability metrics', error);
      }
    };
    load();
    const interval = setInterval(load, 10000);
    return () => clearInterval(interval);
  }, []);

  const grafanaUrl = process.env.NEXT_PUBLIC_GRAFANA_URL;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-4 gap-4">
        <Card className="p-4"><p className="text-xs text-muted-foreground">Inference p99</p><p className="text-2xl font-bold">{metrics.inference_latency_ms.p99} ms</p></Card>
        <Card className="p-4"><p className="text-xs text-muted-foreground">Kafka Lag</p><p className="text-2xl font-bold">{metrics.kafka_consumer_lag}</p></Card>
        <Card className="p-4"><p className="text-xs text-muted-foreground">False Positive Rate</p><p className="text-2xl font-bold">{metrics.false_positive_rate}%</p></Card>
        <Card className="p-4"><p className="text-xs text-muted-foreground">Fraud Catch Rate</p><p className="text-2xl font-bold">{metrics.fraud_catch_rate}%</p></Card>
      </div>

      <Card className="p-6">
        <h3 className="text-lg font-semibold mb-4">Operational Metrics</h3>
        <div className="grid grid-cols-2 gap-3 text-sm">
          <div className="rounded-lg border border-border p-3">Transactions/min: <span className="font-semibold">{metrics.throughput.transactions_per_minute}</span></div>
          <div className="rounded-lg border border-border p-3">Alert Rate/min: <span className="font-semibold">{metrics.fraud_alert_rate.per_minute}</span></div>
          <div className="rounded-lg border border-border p-3">Gateway Latency: <span className="font-semibold">{metrics.gateway_webhook_latency_ms} ms</span></div>
          <div className="rounded-lg border border-border p-3">Gateway Failure Rate: <span className="font-semibold">{metrics.gateway_webhook_failure_rate}%</span></div>
          <div className="rounded-lg border border-border p-3">GenAI First Token: <span className="font-semibold">{metrics.genai_rationale_first_token_ms} ms</span></div>
          <div className="rounded-lg border border-border p-3">Model Drift PSI: <span className="font-semibold">{metrics.model_feature_drift_psi}</span></div>
        </div>
      </Card>

      <Card className="p-6">
        <h3 className="text-lg font-semibold mb-3">Grafana Panels</h3>
        {grafanaUrl && !iframeFailed ? (
          <iframe
            title="Grafana Dashboard"
            src={grafanaUrl}
            className="h-[520px] w-full rounded-lg border border-border"
            onError={() => setIframeFailed(true)}
          />
        ) : (
          <div className="space-y-2 text-sm text-muted-foreground">
            <p>
              {iframeFailed
                ? 'Grafana dashboard failed to load. Confirm Grafana is running on port 3000 and the dashboard URL is correct.'
                : 'Set `NEXT_PUBLIC_GRAFANA_URL` in your environment to embed your live Grafana dashboard here.'}
            </p>
            <p className="font-mono text-xs">Expected URL: http://localhost:3000/d/upi-fraud/realtime-fraud-ops?orgId=1&kiosk</p>
          </div>
        )}
      </Card>
    </div>
  );
}
