'use client';

import React, { useState, useEffect } from 'react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { AlertCircle, AlertTriangle, XCircle, ChevronRight } from 'lucide-react';
import { createEventSource, fetchDashboardAlerts, fetchGenAIExplanation, submitAnalystAction } from '@/lib/api';

interface Alert {
  id: string;
  txnId: string;
  vpa: string;
  amount: number;
  riskLevel: 'suspicious' | 'high_risk' | 'block';
  reason: string;
  timestamp: string;
  action?: string;
  ensembleScore?: number;
  fraudPattern?: string;
  topShapFeatures?: Array<{ feature: string; value: number }>;
  ageSeconds?: number;
}

function getRiskBadge(level: string) {
  switch (level) {
    case 'suspicious':
      return { color: 'bg-yellow-500/20 text-yellow-400', icon: AlertCircle };
    case 'high_risk':
      return { color: 'bg-orange-500/20 text-orange-400', icon: AlertTriangle };
    case 'block':
      return { color: 'bg-red-500/20 text-red-400', icon: XCircle };
    default:
      return { color: 'bg-gray-500/20 text-gray-400', icon: AlertCircle };
  }
}

export default function AlertQueue({ expanded = false }) {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [selectedAlert, setSelectedAlert] = useState<Alert | null>(null);
  const [explanation, setExplanation] = useState('');
  const [isExplaining, setIsExplaining] = useState(false);
  const [explainError, setExplainError] = useState('');

  useEffect(() => {
    let source: EventSource | null = null;
    let retryTimer: ReturnType<typeof setTimeout> | null = null;
    let isMounted = true;

    const normalizeRiskLevel = (value?: string): Alert['riskLevel'] => {
      const normalized = (value || '').toLowerCase().replace(/\s+/g, '_');
      if (normalized === 'block') return 'block';
      if (normalized === 'high_risk') return 'high_risk';
      return 'suspicious';
    };

    const mapAlert = (raw: any): Alert => {
      const riskLevel = raw.risk_tier
        ? normalizeRiskLevel(raw.risk_tier)
        : raw.alert_type?.toLowerCase().includes('block')
        ? 'block'
        : raw.alert_type?.toLowerCase().includes('high')
        ? 'high_risk'
        : 'suspicious';

      return {
        id: raw.alert_id || raw.id || `ALT-${raw.txn_id || raw.txnId || Math.random().toString(36).slice(2, 6)}`,
        txnId: raw.txn_id || raw.txnId || 'unknown',
        vpa: raw.sender_vpa || raw.vpa || raw.sender || 'unknown@upi',
        amount: raw.amount ?? raw.value ?? 0,
        riskLevel,
        reason: raw.reason || raw.alert_type || 'Suspicious behavior detected',
        timestamp: raw.timestamp || 'now',
        action: raw.action || (riskLevel === 'block' ? 'Block & Escalate' : 'Review'),
        ensembleScore: Number(raw.ensemble_score ?? raw.ensembleScore ?? 0),
        fraudPattern: raw.fraud_pattern || 'VELOCITY_SPIKE',
        topShapFeatures: raw.top_shap_features || [],
        ageSeconds: Number(raw.age_seconds ?? 0),
      };
    };

    const loadAlerts = async () => {
      try {
        const result = await fetchDashboardAlerts(8);
        if (result?.data) {
          setAlerts(result.data.map(mapAlert));
        }
      } catch (error) {
        console.error('Alert load failed', error);
        setAlerts([
          {
            id: 'ALT001',
            txnId: 'TXN002',
            vpa: 'john.doe@ibl',
            amount: 150000,
            riskLevel: 'high_risk',
            reason: 'Unusual amount + new device',
            timestamp: '4 min ago',
            action: 'Hold Transaction',
          },
        ]);
      }
    };

    loadAlerts();

    const onAlert = (event: MessageEvent) => {
      const raw = JSON.parse(event.data);
      setAlerts((prev) => [mapAlert(raw), ...prev].slice(0, 8));
    };

    const connect = () => {
      if (!isMounted) return;
      source = createEventSource();
      source.addEventListener('alert', onAlert);
      source.addEventListener('error', () => {
        source?.close();
        if (isMounted) {
          retryTimer = setTimeout(connect, 2000);
        }
      });
    };

    connect();

    return () => {
      isMounted = false;
      if (retryTimer) clearTimeout(retryTimer);
      source?.removeEventListener('alert', onAlert);
      source?.close();
    };
  }, []);

  const handleAction = async (alert: Alert, action: 'CONFIRM_FRAUD' | 'MARK_LEGITIMATE' | 'ESCALATE') => {
    try {
      await submitAnalystAction({
        txn_id: alert.txnId,
        action,
        notes: `Actioned from alert queue (${action})`,
      });
      setAlerts((prev) => prev.filter((item) => item.id !== alert.id));
    } catch (error) {
      console.error('Unable to submit analyst action', error);
    }
  };

  const explainAlert = async (alert: Alert) => {
    setSelectedAlert(alert);
    setExplanation('');
    setExplainError('');
    setIsExplaining(true);

    try {
      const stream = await fetchGenAIExplanation({
        txn_id: alert.txnId,
        sender_vpa: alert.vpa,
        amount: alert.amount,
        risk_tier: alert.riskLevel,
        ensemble_score: alert.ensembleScore,
        fraud_pattern: alert.fraudPattern,
      });

      if (!stream) {
        throw new Error('No stream');
      }

      const reader = stream.getReader();
      const decoder = new TextDecoder();
      let done = false;
      while (!done) {
        const { value, done: readDone } = await reader.read();
        if (value) {
          setExplanation((prev) => prev + decoder.decode(value, { stream: !readDone }));
        }
        done = readDone;
      }
    } catch (error) {
      console.error('Alert explanation failed', error);
      setExplainError('Unable to stream explanation right now.');
    } finally {
      setIsExplaining(false);
    }
  };

  return (
    <Card className="bg-card border border-border h-full">
      <div className="p-6 border-b border-border">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-foreground">Alert Queue</h2>
            <p className="text-sm text-muted-foreground mt-1">{alerts.length} active alerts</p>
          </div>
          <div className="w-8 h-8 rounded-lg bg-red-500/20 text-red-400 flex items-center justify-center">
            <span className="text-sm font-bold">{alerts.length}</span>
          </div>
        </div>
      </div>

      <div className="space-y-3 p-6">
        {alerts.map((alert) => {
          const { color, icon: Icon } = getRiskBadge(alert.riskLevel);
          return (
            <div
              key={alert.id}
              className={`p-4 rounded-lg border border-border bg-secondary/30 hover:bg-secondary/50 transition-colors cursor-pointer group`}
              onClick={() => explainAlert(alert)}
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-start gap-3">
                    <div className={`p-2 rounded-lg flex-shrink-0 ${color}`}>
                      <Icon className="w-4 h-4" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <p className="text-sm font-semibold text-foreground truncate">{alert.vpa}</p>
                        <span className="text-xs px-2 py-1 bg-primary/20 text-primary rounded">₹{alert.amount.toLocaleString()}</span>
                      </div>
                      <p className="text-xs text-muted-foreground line-clamp-2">{alert.reason}</p>
                      <div className="mt-2 flex items-center gap-2">
                        <span className="text-[11px] px-2 py-1 rounded bg-primary/20 text-primary">
                          Score {(Math.min(1, Math.max(0, alert.ensembleScore || 0)) * 100).toFixed(1)}%
                        </span>
                        <span className="text-[11px] px-2 py-1 rounded bg-red-500/20 text-red-300">
                          {alert.fraudPattern}
                        </span>
                      </div>
                      {alert.topShapFeatures && alert.topShapFeatures.length > 0 && (
                        <p className="text-[11px] text-muted-foreground mt-2">
                          SHAP: {alert.topShapFeatures.slice(0, 3).map((f) => `${f.feature} (${Number(f.value).toFixed(2)})`).join(', ')}
                        </p>
                      )}
                      <p className="text-xs text-muted-foreground mt-1">{alert.timestamp}</p>
                      {typeof alert.ageSeconds === 'number' && alert.ageSeconds > 0 && (
                        <p className="text-[11px] text-muted-foreground">Raised {Math.floor(alert.ageSeconds / 60)}m ago</p>
                      )}
                    </div>
                  </div>
                </div>
                <ChevronRight className="w-5 h-5 text-muted-foreground group-hover:text-foreground transition-colors flex-shrink-0" />
              </div>
              {alert.action && (
                <div className="mt-3 pt-3 border-t border-border flex gap-2">
                  <Button variant="outline" size="sm" className="text-xs flex-1" onClick={(e) => { e.stopPropagation(); handleAction(alert, 'CONFIRM_FRAUD'); }}>
                    Confirm Fraud
                  </Button>
                  <Button variant="outline" size="sm" className="text-xs flex-1" onClick={(e) => { e.stopPropagation(); handleAction(alert, 'MARK_LEGITIMATE'); }}>
                    Mark Legitimate
                  </Button>
                  <Button variant="outline" size="sm" className="text-xs flex-1" onClick={(e) => { e.stopPropagation(); handleAction(alert, 'ESCALATE'); }}>
                    Escalate
                  </Button>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {selectedAlert && (
        <div className="px-6 pb-6">
          <div className="rounded-xl border border-border bg-background p-4">
            <div className="mb-2 flex items-center justify-between">
              <h3 className="text-sm font-semibold">GenAI Explanation</h3>
              <span className="text-xs text-muted-foreground">{selectedAlert.txnId}</span>
            </div>
            {isExplaining ? (
              <p className="text-sm text-muted-foreground">Streaming explanation...</p>
            ) : explainError ? (
              <p className="text-sm text-red-400">{explainError}</p>
            ) : (
              <pre className="whitespace-pre-wrap text-xs leading-5">{explanation || 'Select an alert to start explanation stream.'}</pre>
            )}
          </div>
        </div>
      )}

      {expanded && (
        <div className="p-6 border-t border-border text-center">
          <Button variant="outline" className="w-full">
            View All Alerts
          </Button>
        </div>
      )}
    </Card>
  );
}
