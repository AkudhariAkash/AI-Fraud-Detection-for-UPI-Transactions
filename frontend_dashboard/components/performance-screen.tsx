'use client';

import React, { useEffect, useMemo, useState } from 'react';
import { Card } from '@/components/ui/card';
import { Slider } from '@/components/ui/slider';
import { fetchPerformanceSummary } from '@/lib/api';
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

type PerformanceResponse = {
  threshold: number;
  confusion_matrix: {
    tp: number;
    tn: number;
    fp: number;
    fn: number;
    precision: number;
    recall: number;
    false_positive_rate: number;
  };
  model_catch_rate: {
    isolation_forest: number;
    autoencoder: number;
    xgboost: number;
  };
  model_performance: {
    isolation_forest: {
      model: string;
      threshold: number;
      tp: number;
      fp: number;
      tn: number;
      fn: number;
      precision: number;
      recall: number;
      false_positive_rate: number;
    };
    autoencoder: {
      model: string;
      threshold: number;
      tp: number;
      fp: number;
      tn: number;
      fn: number;
      precision: number;
      recall: number;
      false_positive_rate: number;
    };
    xgboost: {
      model: string;
      threshold: number;
      tp: number;
      fp: number;
      tn: number;
      fn: number;
      precision: number;
      recall: number;
      false_positive_rate: number;
    };
  };
  drift: {
    catch_rate_1h: number;
    baseline_7d: number;
    drift_percent: number;
  };
  shap_summary: Array<{ feature: string; importance: number }>;
  model_leaderboard: Array<{
    model_name: string;
    precision: number;
    recall: number;
    accuracy: number;
    f1: number;
    f2: number;
    auc: number;
    pr_auc: number;
    selection_score: number;
  }>;
  model_selection: {
    selected_model: string | null;
    selection_score: number;
    weights: { recall: number; f2: number; auc: number };
    reason: string;
  };
  data_health?: {
    total_transactions: number;
    fraud_labeled_transactions: number;
    has_live_data: boolean;
  };
};

const EMPTY_PERF: PerformanceResponse = {
  threshold: 0.7,
  confusion_matrix: { tp: 0, tn: 0, fp: 0, fn: 0, precision: 0, recall: 0, false_positive_rate: 0 },
  model_catch_rate: { isolation_forest: 0, autoencoder: 0, xgboost: 0 },
  model_performance: {
    isolation_forest: { model: 'Isolation Forest', threshold: 0.5, tp: 0, fp: 0, tn: 0, fn: 0, precision: 0, recall: 0, false_positive_rate: 0 },
    autoencoder: { model: 'Autoencoder', threshold: 0.5, tp: 0, fp: 0, tn: 0, fn: 0, precision: 0, recall: 0, false_positive_rate: 0 },
    xgboost: { model: 'XGBoost', threshold: 0.5, tp: 0, fp: 0, tn: 0, fn: 0, precision: 0, recall: 0, false_positive_rate: 0 },
  },
  drift: { catch_rate_1h: 0, baseline_7d: 0, drift_percent: 0 },
  shap_summary: [],
  model_leaderboard: [],
  model_selection: {
    selected_model: null,
    selection_score: 0,
    weights: { recall: 0.5, f2: 0.3, auc: 0.2 },
    reason: '',
  },
  data_health: {
    total_transactions: 0,
    fraud_labeled_transactions: 0,
    has_live_data: false,
  },
};

export default function PerformanceScreen() {
  const [threshold, setThreshold] = useState(0.7);
  const [performance, setPerformance] = useState<PerformanceResponse>(EMPTY_PERF);
  const [loadError, setLoadError] = useState('');

  const sanitizePayload = (payload: any): PerformanceResponse => {
    const toNum = (value: unknown, fallback = 0) => {
      const n = Number(value);
      return Number.isFinite(n) ? n : fallback;
    };

    const perf = payload || {};
    const confusion = perf.confusion_matrix || {};
    const rates = perf.model_catch_rate || {};
    const modelPerf = perf.model_performance || {};
    const drift = perf.drift || {};
    const normalizeModel = (item: any, label: string) => ({
      model: String(item?.model || label),
      threshold: toNum(item?.threshold, 0.5),
      tp: toNum(item?.tp),
      fp: toNum(item?.fp),
      tn: toNum(item?.tn),
      fn: toNum(item?.fn),
      precision: toNum(item?.precision),
      recall: toNum(item?.recall),
      false_positive_rate: toNum(item?.false_positive_rate),
    });

    return {
      threshold: toNum(perf.threshold, threshold),
      confusion_matrix: {
        tp: toNum(confusion.tp),
        tn: toNum(confusion.tn),
        fp: toNum(confusion.fp),
        fn: toNum(confusion.fn),
        precision: toNum(confusion.precision),
        recall: toNum(confusion.recall),
        false_positive_rate: toNum(confusion.false_positive_rate),
      },
      model_catch_rate: {
        isolation_forest: toNum(rates.isolation_forest),
        autoencoder: toNum(rates.autoencoder),
        xgboost: toNum(rates.xgboost),
      },
      model_performance: {
        isolation_forest: normalizeModel(modelPerf.isolation_forest, 'Isolation Forest'),
        autoencoder: normalizeModel(modelPerf.autoencoder, 'Autoencoder'),
        xgboost: normalizeModel(modelPerf.xgboost, 'XGBoost'),
      },
      drift: {
        catch_rate_1h: toNum(drift.catch_rate_1h),
        baseline_7d: toNum(drift.baseline_7d),
        drift_percent: toNum(drift.drift_percent),
      },
      shap_summary: Array.isArray(perf.shap_summary)
        ? perf.shap_summary.map((item: any) => ({
            feature: String(item?.feature || 'unknown_feature'),
            importance: toNum(item?.importance),
          }))
        : [],
      model_leaderboard: Array.isArray(perf.model_leaderboard)
        ? perf.model_leaderboard.map((item: any) => ({
            model_name: String(item?.model_name || 'unknown_model'),
            precision: toNum(item?.precision),
            recall: toNum(item?.recall),
            accuracy: toNum(item?.accuracy),
            f1: toNum(item?.f1),
            f2: toNum(item?.f2),
            auc: toNum(item?.auc),
            pr_auc: toNum(item?.pr_auc),
            selection_score: toNum(item?.selection_score),
          }))
        : [],
      model_selection: {
        selected_model: perf?.model_selection?.selected_model || null,
        selection_score: toNum(perf?.model_selection?.selection_score),
        weights: {
          recall: toNum(perf?.model_selection?.weights?.recall, 0.5),
          f2: toNum(perf?.model_selection?.weights?.f2, 0.3),
          auc: toNum(perf?.model_selection?.weights?.auc, 0.2),
        },
        reason: String(perf?.model_selection?.reason || ''),
      },
      data_health: {
        total_transactions: toNum(perf?.data_health?.total_transactions),
        fraud_labeled_transactions: toNum(perf?.data_health?.fraud_labeled_transactions),
        has_live_data: Boolean(perf?.data_health?.has_live_data),
      },
    };
  };

  useEffect(() => {
    const load = async () => {
      try {
        const payload = await fetchPerformanceSummary(threshold);
        setPerformance(sanitizePayload(payload));
        setLoadError('');
      } catch (error) {
        console.error('Unable to load performance summary', error);
        setLoadError('Live performance API is currently unavailable.');
      }
    };
    load();
  }, [threshold]);

  useEffect(() => {
    const interval = setInterval(async () => {
      try {
        const payload = await fetchPerformanceSummary(threshold);
        setPerformance(sanitizePayload(payload));
        setLoadError('');
      } catch (error) {
        console.error('Unable to refresh performance summary', error);
        setLoadError('Live performance API is currently unavailable.');
      }
    }, 12000);
    return () => clearInterval(interval);
  }, [threshold]);

  const confusionData = useMemo(
    () => [
      { name: 'TP', value: performance.confusion_matrix.tp },
      { name: 'TN', value: performance.confusion_matrix.tn },
      { name: 'FP', value: performance.confusion_matrix.fp },
      { name: 'FN', value: performance.confusion_matrix.fn },
    ],
    [performance.confusion_matrix],
  );

  const modelData = useMemo(() => {
    const primary = [
      { name: 'IsolationForest', rate: performance.model_catch_rate.isolation_forest },
      { name: 'Autoencoder', rate: performance.model_catch_rate.autoencoder },
      { name: 'XGBoost', rate: performance.model_catch_rate.xgboost },
    ];
    const hasPrimary = primary.some((item) => Number(item.rate) > 0);
    if (hasPrimary) {
      return primary;
    }

    if (performance.model_leaderboard.length > 0) {
      return performance.model_leaderboard.slice(0, 3).map((row) => ({
        name: row.model_name.toUpperCase(),
        rate: Math.max(0, Math.min(100, row.recall * 100)),
      }));
    }

    return primary;
  }, [performance.model_catch_rate, performance.model_leaderboard]);

  const hasCatchRateData = modelData.some((item) => Number(item.rate) > 0);

  const thresholdSensitivity = useMemo(() => {
    const baseRecall = performance.confusion_matrix.recall;
    const basePrecision = performance.confusion_matrix.precision;
    return [0.4, 0.5, 0.6, 0.7, 0.8, 0.9].map((value) => {
      const delta = value - threshold;
      return {
        threshold: value,
        precision: Math.max(10, Math.min(99, basePrecision + delta * 35)),
        recall: Math.max(10, Math.min(99, baseRecall - delta * 30)),
      };
    });
  }, [performance.confusion_matrix, threshold]);

  const isDriftAlert = Math.abs(performance.drift.drift_percent) > 10;
  const hasLiveData = Boolean(performance.data_health?.has_live_data);
  const unsupervisedCards = useMemo(
    () => [
      performance.model_performance.isolation_forest,
      performance.model_performance.autoencoder,
    ],
    [performance.model_performance],
  );

  return (
    <div className="space-y-6">
      {loadError && (
        <Card className="border-amber-500/40 bg-amber-500/10 p-4 text-sm text-amber-300">
          {loadError}
        </Card>
      )}
      {!hasLiveData && !loadError && (
        <Card className="border-cyan-500/30 bg-cyan-500/10 p-4 text-sm text-cyan-200">
          Live performance metrics will appear after transactions are persisted to Postgres. Ensure `simulator`,
          `feature-service`, `model-service`, and `ensemble-service` are running and processing new events.
        </Card>
      )}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Card className="p-5">
          <p className="text-sm text-muted-foreground">Precision</p>
          <p className="text-3xl font-bold">{performance.confusion_matrix.precision.toFixed(1)}%</p>
        </Card>
        <Card className="p-5">
          <p className="text-sm text-muted-foreground">Recall</p>
          <p className="text-3xl font-bold">{performance.confusion_matrix.recall.toFixed(1)}%</p>
        </Card>
        <Card className="p-5">
          <p className="text-sm text-muted-foreground">False Positive Rate</p>
          <p className="text-3xl font-bold">{performance.confusion_matrix.false_positive_rate.toFixed(1)}%</p>
        </Card>
        <Card className="p-5">
          <p className="text-sm text-muted-foreground">Model Drift</p>
          <p className={`text-3xl font-bold ${isDriftAlert ? 'text-red-400' : 'text-green-400'}`}>
            {performance.drift.drift_percent.toFixed(1)}%
          </p>
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <Card className="p-6">
          <h3 className="text-lg font-semibold mb-4">Confusion Matrix</h3>
          <div className="grid grid-cols-2 gap-3 mb-5">
            <div className="rounded-lg bg-green-500/20 p-4"><p className="text-xs">TP</p><p className="text-2xl font-bold">{performance.confusion_matrix.tp}</p></div>
            <div className="rounded-lg bg-blue-500/20 p-4"><p className="text-xs">TN</p><p className="text-2xl font-bold">{performance.confusion_matrix.tn}</p></div>
            <div className="rounded-lg bg-red-500/20 p-4"><p className="text-xs">FP</p><p className="text-2xl font-bold">{performance.confusion_matrix.fp}</p></div>
            <div className="rounded-lg bg-orange-500/20 p-4"><p className="text-xs">FN</p><p className="text-2xl font-bold">{performance.confusion_matrix.fn}</p></div>
          </div>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={confusionData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="value" fill="#38bdf8" radius={[8, 8, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>

        <Card className="p-6">
          <h3 className="text-lg font-semibold mb-4">Threshold Tuner</h3>
          <p className="text-sm text-muted-foreground mb-4">
            Operating threshold: <span className="font-semibold text-foreground">{threshold.toFixed(2)}</span>
          </p>
          <Slider
            min={0.35}
            max={0.95}
            step={0.01}
            value={[threshold]}
            onValueChange={(v) => setThreshold(Number(v[0].toFixed(2)))}
            className="mb-8"
          />
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={thresholdSensitivity}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="threshold" />
              <YAxis domain={[0, 100]} />
              <Tooltip />
              <Line type="monotone" dataKey="precision" stroke="#22c55e" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="recall" stroke="#f59e0b" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <Card className="p-6">
          <h3 className="text-lg font-semibold mb-4">Model Catch Rates</h3>
          {hasCatchRateData ? (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={modelData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis domain={[0, 100]} />
                <Tooltip />
                <Bar dataKey="rate" fill="#818cf8" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex h-[260px] items-center justify-center rounded-lg border border-dashed border-border text-sm text-muted-foreground">
              Model catch-rate bars will appear after fraud-labelled transactions are available.
            </div>
          )}
        </Card>

        <Card className="p-6">
          <h3 className="text-lg font-semibold mb-4">SHAP Summary (Top Drivers)</h3>
          <div className="space-y-3">
            {performance.shap_summary.map((item) => (
              <div key={item.feature}>
                <div className="flex justify-between text-sm mb-1">
                  <span>{item.feature}</span>
                  <span>{item.importance.toFixed(2)}</span>
                </div>
                <div className="h-2 rounded bg-secondary">
                  <div
                    className="h-2 rounded bg-cyan-500"
                    style={{ width: `${Math.min(100, item.importance * 12)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <Card className="p-6">
        <h3 className="text-lg font-semibold mb-4">Isolation Forest & Autoencoder Performance</h3>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {unsupervisedCards.map((model) => (
            <div key={model.model} className="rounded-lg border border-border p-4">
              <p className="text-sm text-muted-foreground">{model.model}</p>
              <p className="mt-1 text-xs text-muted-foreground">Threshold: {model.threshold.toFixed(3)}</p>
              <div className="mt-3 grid grid-cols-3 gap-2 text-sm">
                <div>
                  <p className="text-muted-foreground">Precision</p>
                  <p className="font-semibold">{model.precision.toFixed(1)}%</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Recall</p>
                  <p className="font-semibold">{model.recall.toFixed(1)}%</p>
                </div>
                <div>
                  <p className="text-muted-foreground">FPR</p>
                  <p className="font-semibold">{model.false_positive_rate.toFixed(1)}%</p>
                </div>
              </div>
              <div className="mt-3 grid grid-cols-4 gap-2 text-xs text-muted-foreground">
                <div>TP: <span className="text-foreground font-semibold">{model.tp}</span></div>
                <div>FP: <span className="text-foreground font-semibold">{model.fp}</span></div>
                <div>TN: <span className="text-foreground font-semibold">{model.tn}</span></div>
                <div>FN: <span className="text-foreground font-semibold">{model.fn}</span></div>
              </div>
            </div>
          ))}
        </div>
      </Card>

      <Card className="p-6">
        <h3 className="text-lg font-semibold mb-4">Supervised Model Leaderboard</h3>
        {performance.model_selection?.selected_model && (
          <div className="mb-4 rounded-lg border border-primary/40 bg-primary/10 p-4">
            <p className="text-sm">
              Selected model: <span className="font-semibold">{performance.model_selection.selected_model}</span>
              {' '}| Score: <span className="font-semibold">{performance.model_selection.selection_score.toFixed(4)}</span>
            </p>
            <p className="mt-1 text-xs text-muted-foreground">{performance.model_selection.reason}</p>
            <p className="mt-1 text-xs text-muted-foreground">
              Weights used: Recall {performance.model_selection.weights.recall}, F2 {performance.model_selection.weights.f2}, AUC {performance.model_selection.weights.auc}
            </p>
          </div>
        )}
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border text-left text-muted-foreground">
                <th className="py-2 pr-3">Model</th>
                <th className="py-2 pr-3">Accuracy</th>
                <th className="py-2 pr-3">Precision</th>
                <th className="py-2 pr-3">Recall</th>
                <th className="py-2 pr-3">F1</th>
                <th className="py-2 pr-3">F2</th>
                <th className="py-2 pr-3">AUC</th>
                <th className="py-2 pr-3">PR-AUC</th>
                <th className="py-2 pr-3">Selection Score</th>
              </tr>
            </thead>
            <tbody>
              {performance.model_leaderboard.map((row) => {
                const selected = row.model_name === performance.model_selection?.selected_model;
                const fmtPct = (value: number) => `${(value * 100).toFixed(2)}%`;
                return (
                  <tr key={row.model_name} className={`border-b border-border/60 ${selected ? 'bg-primary/5' : ''}`}>
                    <td className="py-2 pr-3 font-semibold">{row.model_name}</td>
                    <td className="py-2 pr-3">{fmtPct(row.accuracy)}</td>
                    <td className="py-2 pr-3">{fmtPct(row.precision)}</td>
                    <td className="py-2 pr-3">{fmtPct(row.recall)}</td>
                    <td className="py-2 pr-3">{fmtPct(row.f1)}</td>
                    <td className="py-2 pr-3">{fmtPct(row.f2)}</td>
                    <td className="py-2 pr-3">{fmtPct(row.auc)}</td>
                    <td className="py-2 pr-3">{fmtPct(row.pr_auc)}</td>
                    <td className="py-2 pr-3 font-mono">{row.selection_score.toFixed(4)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
