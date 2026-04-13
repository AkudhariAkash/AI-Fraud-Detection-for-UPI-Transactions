'use client';

import React, { useState, useEffect } from 'react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { ArrowRight, AlertCircle, CheckCircle, AlertTriangle, XCircle } from 'lucide-react';
import { createEventSource, fetchTransactions, fetchGenAIExplanation } from '@/lib/api';

interface Transaction {
  id: string;
  sender: string;
  receiver: string;
  amount: number;
  timestamp: string;
  status: 'legitimate' | 'suspicious' | 'high_risk' | 'block';
  riskScore: number;
  ensembleScore: number;
  inferenceLatencyMs: number;
  [key: string]: any;
}

function getRiskColor(status: string) {
  switch (status) {
    case 'legitimate':
      return 'bg-green-500/20 text-green-400';
    case 'suspicious':
      return 'bg-yellow-500/20 text-yellow-400';
    case 'high_risk':
      return 'bg-orange-500/20 text-orange-400';
    case 'block':
      return 'bg-red-500/20 text-red-400';
    default:
      return 'bg-gray-500/20 text-gray-400';
  }
}

function getRiskIcon(status: string) {
  switch (status) {
    case 'legitimate':
      return <CheckCircle className="w-4 h-4" />;
    case 'suspicious':
      return <AlertCircle className="w-4 h-4" />;
    case 'high_risk':
      return <AlertTriangle className="w-4 h-4" />;
    case 'block':
      return <XCircle className="w-4 h-4" />;
    default:
      return null;
  }
}

export default function TransactionFeed({ expanded = false }) {
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedTransaction, setSelectedTransaction] = useState<Transaction | null>(null);
  const [explanation, setExplanation] = useState('');
  const [isExplaining, setIsExplaining] = useState(false);
  const [explainError, setExplainError] = useState('');

  const getLatencyTier = (ms: number) => {
    if (ms < 200) return 'text-green-400';
    if (ms <= 500) return 'text-yellow-400';
    return 'text-red-400';
  };

  const normalizeTransaction = (raw: any): Transaction => {
    const amount = raw.amount ?? raw.value ?? 0;
    const score = raw.score ?? raw.ensemble_score ?? raw.ensembleScore ?? raw.riskScore ?? 0;
    const status = raw.risk_tier
      ? raw.risk_tier.toString().toLowerCase().replace(/\s+/g, '_') as Transaction['status']
      : score >= 0.85
      ? 'block'
      : score >= 0.7
      ? 'high_risk'
      : score >= 0.45
      ? 'suspicious'
      : 'legitimate';

    const inferredLatency = Number(
      raw.inference_latency_ms ??
      raw.latency_ms ??
      Math.max(90, Math.min(900, (score * 480) + 120)),
    );

    return {
      id: raw.txn_id || raw.txnId || raw.id || `TXN-${Math.random().toString(36).slice(2, 8)}`,
      sender: raw.sender_vpa || raw.sender || 'unknown@upi',
      receiver: raw.receiver_vpa || raw.receiver || 'unknown@upi',
      amount,
      timestamp: raw.timestamp || raw.created_at || 'now',
      status,
      riskScore: score,
      ensembleScore: score,
      inferenceLatencyMs: inferredLatency,
      ...raw,
    };
  };

  useEffect(() => {
    const loadTransactions = async () => {
      try {
        const response = await fetchTransactions(expanded ? 200 : 10);
        setTransactions((response?.data ?? []).map(normalizeTransaction));
      } catch (error) {
        console.error('Unable to load transactions', error);
      } finally {
        setLoading(false);
      }
    };

    loadTransactions();
  }, [expanded]);

  useEffect(() => {
    let source: EventSource | null = null;
    let retryTimer: ReturnType<typeof setTimeout> | null = null;
    let isMounted = true;

    const parseEvent = (data: any) => normalizeTransaction(typeof data === 'string' ? JSON.parse(data) : data);

    const onTransaction = (event: MessageEvent) => {
      const txn = parseEvent(event.data);
      setTransactions((prev) => [txn, ...prev].slice(0, expanded ? 200 : 8));
    };

    const connect = () => {
      if (!isMounted) return;
      source = createEventSource();
      source.addEventListener('transaction', onTransaction);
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
      source?.removeEventListener('transaction', onTransaction);
      source?.close();
    };
  }, [expanded]);

  const explainTransaction = async (txn: Transaction) => {
    setSelectedTransaction(txn);
    setExplanation('');
    setExplainError('');
    setIsExplaining(true);

    try {
      const stream = await fetchGenAIExplanation(txn);
      if (!stream) {
        throw new Error('No stream available');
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
      console.error('GenAI explanation failed', error);
      setExplainError('Unable to generate fraud explanation at the moment.');
    } finally {
      setIsExplaining(false);
    }
  };

  return (
    <Card className="bg-card border border-border">
      <div className="p-6 border-b border-border flex items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-foreground">Real-Time Transaction Feed</h2>
          <p className="text-sm text-muted-foreground mt-1">Latest {expanded ? '200' : '8'} UPI transactions with risk assessment</p>
        </div>
        <div className="text-sm text-muted-foreground">{loading ? 'Loading transactions…' : `${transactions.length} records`}</div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full">
          <thead className="bg-secondary/50 border-b border-border">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-semibold text-muted-foreground">TXN ID</th>
              <th className="px-6 py-3 text-left text-xs font-semibold text-muted-foreground">From → To</th>
              <th className="px-6 py-3 text-right text-xs font-semibold text-muted-foreground">Amount</th>
              <th className="px-6 py-3 text-left text-xs font-semibold text-muted-foreground">Risk Score</th>
              <th className="px-6 py-3 text-left text-xs font-semibold text-muted-foreground">Status</th>
              <th className="px-6 py-3 text-left text-xs font-semibold text-muted-foreground">Time</th>
              <th className="px-6 py-3 text-left text-xs font-semibold text-muted-foreground">Latency</th>
              <th className="px-6 py-3 text-left text-xs font-semibold text-muted-foreground">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {transactions.map((txn) => (
              <tr key={txn.id} className="hover:bg-secondary/30 transition-colors">
                <td className="px-6 py-4 text-sm font-mono text-primary">{txn.id}</td>
                <td className="px-6 py-4 text-sm">
                  <div className="flex items-center gap-2">
                    <span className="text-foreground truncate max-w-[120px]" title={txn.sender}>{txn.sender.split('@')[0]}...</span>
                    <ArrowRight className="w-3 h-3 text-muted-foreground flex-shrink-0" />
                    <span className="text-foreground truncate max-w-[120px]" title={txn.receiver}>{txn.receiver.split('@')[0]}...</span>
                  </div>
                </td>
                <td className="px-6 py-4 text-sm text-right font-semibold text-foreground">₹{txn.amount.toLocaleString()}</td>
                <td className="px-6 py-4 text-sm">
                  <div className="flex flex-col">
                    <span className="text-foreground">{(txn.ensembleScore * 100).toFixed(1)}%</span>
                    <div className="w-full bg-secondary rounded-full h-1 mt-1">
                      <div
                        className={`h-1 rounded-full ${
                          txn.ensembleScore < 0.3
                            ? 'bg-green-500'
                            : txn.ensembleScore < 0.55
                            ? 'bg-yellow-500'
                            : txn.ensembleScore < 0.8
                            ? 'bg-orange-500'
                            : 'bg-red-500'
                        }`}
                        style={{ width: `${Math.min(1, txn.ensembleScore) * 100}%` }}
                      ></div>
                    </div>
                  </div>
                </td>
                <td className="px-6 py-4 text-sm">
                  <div className={`inline-flex items-center gap-2 px-3 py-1 rounded-lg ${getRiskColor(txn.status)}`}>
                    {getRiskIcon(txn.status)}
                    <span className="text-xs font-semibold capitalize">{txn.status.replace('_', ' ')}</span>
                  </div>
                </td>
                <td className="px-6 py-4 text-sm text-muted-foreground">{txn.timestamp}</td>
                <td className={`px-6 py-4 text-sm font-semibold ${getLatencyTier(txn.inferenceLatencyMs)}`}>
                  {Math.round(txn.inferenceLatencyMs)}ms
                </td>
                <td className="px-6 py-4 text-sm">
                  <Button size="sm" variant="outline" onClick={() => explainTransaction(txn)}>
                    Explain
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selectedTransaction && (
        <div className="p-6 border-t border-border bg-secondary/10">
          <div className="flex flex-col gap-3">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-semibold text-foreground">Fraud Explanation</h3>
              <Button size="sm" variant="ghost" onClick={() => setSelectedTransaction(null)}>
                Close
              </Button>
            </div>
            <div className="rounded-xl bg-background p-4 border border-border min-h-[140px]">
              {isExplaining ? (
                <p className="text-sm text-muted-foreground">Generating explanation…</p>
              ) : explainError ? (
                <p className="text-sm text-destructive">{explainError}</p>
              ) : explanation ? (
                <pre className="whitespace-pre-wrap text-sm leading-6 text-foreground">{explanation}</pre>
              ) : (
                <p className="text-sm text-muted-foreground">Select a transaction to request an analyst-ready fraud explanation.</p>
              )}
            </div>
          </div>
        </div>
      )}
    </Card>
  );
}
