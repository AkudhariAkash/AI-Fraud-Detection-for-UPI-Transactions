'use client';

import React, { useEffect, useState } from 'react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { fetchTransactionDetail, searchTransactions, submitAnalystAction } from '@/lib/api';

type SearchRow = {
  txn_id: string;
  sender_vpa: string;
  receiver_vpa: string;
  amount: number;
  timestamp: string;
  risk_score: number;
  risk_tier: string;
};

export default function InvestigatorScreen() {
  const [query, setQuery] = useState('');
  const [deviceId, setDeviceId] = useState('');
  const [rows, setRows] = useState<SearchRow[]>([]);
  const [selectedTxnId, setSelectedTxnId] = useState<string>('');
  const [detail, setDetail] = useState<any>(null);
  const [notes, setNotes] = useState('');

  useEffect(() => {
    const bootstrap = async () => {
      try {
        const result = await searchTransactions({ limit: 40 });
        const data = result?.data ?? [];
        setRows(data);
        if (data.length > 0) {
          setSelectedTxnId(data[0].txn_id);
        }
      } catch (error) {
        console.error('Unable to load investigator search', error);
      }
    };
    bootstrap();
  }, []);

  useEffect(() => {
    if (!selectedTxnId) return;
    const load = async () => {
      try {
        const payload = await fetchTransactionDetail(selectedTxnId);
        setDetail(payload);
      } catch (error) {
        console.error('Unable to load transaction detail', error);
      }
    };
    load();
  }, [selectedTxnId]);

  const doSearch = async () => {
    try {
      const result = await searchTransactions({
        q: query || undefined,
        device_id: deviceId || undefined,
        limit: 80,
      });
      const data = result?.data ?? [];
      setRows(data);
      if (data.length > 0) {
        setSelectedTxnId(data[0].txn_id);
      }
    } catch (error) {
      console.error('Investigator search failed', error);
    }
  };

  const saveNotes = async () => {
    if (!selectedTxnId || !notes.trim()) return;
    try {
      await submitAnalystAction({
        txn_id: selectedTxnId,
        action: 'ESCALATE',
        notes,
      });
      setNotes('');
      const payload = await fetchTransactionDetail(selectedTxnId);
      setDetail(payload);
    } catch (error) {
      console.error('Unable to save analyst note', error);
    }
  };

  return (
    <div className="space-y-6">
      <Card className="p-5">
        <div className="grid grid-cols-4 gap-3">
          <input
            className="rounded-lg border border-border bg-background px-3 py-2 text-sm"
            placeholder="Search by txn ID / VPA"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <input
            className="rounded-lg border border-border bg-background px-3 py-2 text-sm"
            placeholder="Device ID"
            value={deviceId}
            onChange={(e) => setDeviceId(e.target.value)}
          />
          <Button onClick={doSearch}>Search</Button>
          <div className="text-sm text-muted-foreground self-center">{rows.length} results</div>
        </div>
      </Card>

      <div className="grid grid-cols-3 gap-6">
        <Card className="col-span-1 p-4">
          <h3 className="font-semibold mb-3">Transactions</h3>
          <div className="max-h-[560px] overflow-auto space-y-2">
            {rows.map((item) => (
              <button
                key={item.txn_id}
                className={`w-full rounded-lg border p-3 text-left text-sm ${
                  selectedTxnId === item.txn_id ? 'border-primary bg-primary/10' : 'border-border'
                }`}
                onClick={() => setSelectedTxnId(item.txn_id)}
              >
                <p className="font-mono text-xs mb-1">{item.txn_id}</p>
                <p className="truncate">{item.sender_vpa} → {item.receiver_vpa}</p>
                <p className="text-muted-foreground">₹{Number(item.amount || 0).toLocaleString()} · {item.risk_tier}</p>
              </button>
            ))}
          </div>
        </Card>

        <Card className="col-span-2 p-6">
          <h3 className="font-semibold mb-3">Transaction Detail</h3>
          {detail?.transaction ? (
            <div className="space-y-5">
              <div className="grid grid-cols-3 gap-3 text-sm">
                <div className="rounded-lg border border-border p-3">
                  <p className="text-muted-foreground">Txn ID</p>
                  <p className="font-mono">{detail.transaction.txn_id}</p>
                </div>
                <div className="rounded-lg border border-border p-3">
                  <p className="text-muted-foreground">Amount</p>
                  <p>₹{Number(detail.transaction.amount || 0).toLocaleString()}</p>
                </div>
                <div className="rounded-lg border border-border p-3">
                  <p className="text-muted-foreground">Risk Tier</p>
                  <p>{detail.transaction?.model_outputs?.risk_tier || 'Legitimate'}</p>
                </div>
              </div>

              <div>
                <h4 className="font-medium mb-2">Timeline (same sender)</h4>
                <div className="space-y-2 max-h-44 overflow-auto">
                  {(detail.timeline || []).map((item: any) => (
                    <div key={item.txn_id} className="flex items-center justify-between rounded-md border border-border px-3 py-2 text-sm">
                      <span className="font-mono text-xs">{item.txn_id}</span>
                      <span>₹{Number(item.amount || 0).toLocaleString()}</span>
                      <span>{item.risk_tier}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <h4 className="font-medium mb-2">Analyst Notes</h4>
                <textarea
                  className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm min-h-[90px]"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Document findings and rationale..."
                />
                <div className="mt-2">
                  <Button onClick={saveNotes}>Save Note</Button>
                </div>
              </div>

              <div>
                <h4 className="font-medium mb-2">Recent Analyst Actions</h4>
                <div className="space-y-2 max-h-36 overflow-auto">
                  {(detail.actions || []).map((item: any) => (
                    <div key={item.id} className="rounded-md border border-border px-3 py-2 text-sm">
                      <p className="font-semibold">{item.action}</p>
                      <p className="text-muted-foreground">{item.notes || 'No note'}</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">Select a transaction to inspect full details.</p>
          )}
        </Card>
      </div>
    </div>
  );
}
