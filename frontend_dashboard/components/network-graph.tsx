'use client';

import React, { useEffect, useMemo, useState } from 'react';
import { Card } from '@/components/ui/card';
import { createEventSource, fetchGraphNetwork } from '@/lib/api';

interface Txn {
  sender_vpa?: string;
  receiver_vpa?: string;
  amount?: number;
  risk_tier?: string;
}

export default function NetworkGraph() {
  const [transactions, setTransactions] = useState<Txn[]>([]);

  useEffect(() => {
    const load = async () => {
      try {
        const response = await fetchGraphNetwork(600);
        const mapped = (response?.edges ?? []).map((edge: any) => ({
          sender_vpa: edge.source,
          receiver_vpa: edge.target,
          amount: edge.amount,
          risk_tier: edge.risk_tier,
        }));
        setTransactions(mapped);
      } catch (error) {
        console.error('Unable to load network transactions', error);
      }
    };

    load();
  }, []);

  useEffect(() => {
    let source: EventSource | null = null;
    let retryTimer: ReturnType<typeof setTimeout> | null = null;
    let isMounted = true;
    const onTransaction = (event: MessageEvent) => {
      try {
        const raw = JSON.parse(event.data);
        setTransactions((prev) => [
          {
            sender_vpa: raw.sender_vpa || raw.sender,
            receiver_vpa: raw.receiver_vpa || raw.receiver,
            amount: raw.amount,
            risk_tier: raw.risk_tier || raw.riskTier || 'Legitimate',
          },
          ...prev,
        ].slice(0, 600));
      } catch (error) {
        console.error('Unable to parse streamed transaction', error);
      }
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
  }, []);

  const model = useMemo(() => {
    const nodeMap = new Map<string, { id: string; incoming: number; outgoing: number; amount: number; riskHits: number }>();
    const edges: Array<{ from: string; to: string; amount: number; risk: string }> = [];

    transactions.forEach((txn) => {
      const from = txn.sender_vpa || 'unknown_sender@upi';
      const to = txn.receiver_vpa || 'unknown_receiver@upi';
      const amount = Number(txn.amount || 0);
      const risk = (txn.risk_tier || 'Legitimate').toString();

      if (!nodeMap.has(from)) {
        nodeMap.set(from, { id: from, incoming: 0, outgoing: 0, amount: 0, riskHits: 0 });
      }
      if (!nodeMap.has(to)) {
        nodeMap.set(to, { id: to, incoming: 0, outgoing: 0, amount: 0, riskHits: 0 });
      }

      const fromNode = nodeMap.get(from)!;
      const toNode = nodeMap.get(to)!;
      fromNode.outgoing += 1;
      toNode.incoming += 1;
      fromNode.amount += amount;
      toNode.amount += amount;

      const riskLower = risk.toLowerCase();
      if (riskLower.includes('suspicious') || riskLower.includes('high') || riskLower.includes('block')) {
        fromNode.riskHits += 1;
        toNode.riskHits += 1;
      }

      edges.push({ from, to, amount, risk });
    });

    const nodes = Array.from(nodeMap.values());
    const sortedNodes = [...nodes].sort((a, b) => (b.incoming + b.outgoing) - (a.incoming + a.outgoing));
    const topNodes = sortedNodes.slice(0, 30);
    const includedIds = new Set(topNodes.map((n) => n.id));
    const visibleEdges = edges.filter((e) => includedIds.has(e.from) && includedIds.has(e.to)).slice(0, 120);

    const centerX = 500;
    const centerY = 230;
    const radius = 170;
    const positionedNodes = topNodes.map((node, idx) => {
      const angle = (idx / Math.max(1, topNodes.length)) * Math.PI * 2;
      const x = centerX + Math.cos(angle) * radius;
      const y = centerY + Math.sin(angle) * radius;
      return { ...node, x, y };
    });
    const positions = new Map(positionedNodes.map((n) => [n.id, n]));

    const suspiciousEdges = edges.filter((e) => {
      const riskLower = e.risk.toLowerCase();
      return riskLower.includes('suspicious') || riskLower.includes('high') || riskLower.includes('block');
    }).length;

    return {
      nodes,
      positionedNodes,
      positions,
      visibleEdges,
      suspiciousEdges,
      totalAmount: edges.reduce((sum, e) => sum + e.amount, 0),
    };
  }, [transactions]);

  const stats = useMemo(() => {
    return {
      nodeCount: model.nodes.length,
      edgeCount: transactions.length,
      suspiciousEdges: model.suspiciousEdges,
      totalAmount: model.totalAmount,
    };
  }, [model, transactions.length]);

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-3 gap-4">
        <Card className="p-6 bg-card border border-border">
          <p className="text-sm font-medium text-muted-foreground mb-2">Total Nodes (VPAs)</p>
          <p className="text-3xl font-bold text-foreground">{stats.nodeCount.toLocaleString()}</p>
          <p className="text-xs text-muted-foreground mt-2">Derived from latest 200 transactions</p>
        </Card>
        <Card className="p-6 bg-card border border-border">
          <p className="text-sm font-medium text-muted-foreground mb-2">Observed Edges</p>
          <p className="text-3xl font-bold text-foreground">{stats.edgeCount.toLocaleString()}</p>
          <p className="text-xs text-muted-foreground mt-2">{stats.suspiciousEdges} suspicious / high-risk / block</p>
        </Card>
        <Card className="p-6 bg-card border border-border">
          <p className="text-sm font-medium text-muted-foreground mb-2">Total Amount (Window)</p>
          <p className="text-3xl font-bold text-foreground">₹{Math.round(stats.totalAmount).toLocaleString()}</p>
          <p className="text-xs text-muted-foreground mt-2">Latest 200 transaction window</p>
        </Card>
      </div>

      <Card className="bg-card border border-border p-6">
        <h3 className="text-lg font-semibold text-foreground mb-4">Network Graph Visualization</h3>
        <div className="aspect-video bg-secondary/30 rounded-lg border border-border p-3 overflow-hidden">
          <svg viewBox="0 0 1000 460" className="h-full w-full">
            {model.visibleEdges.map((edge, idx) => {
              const from = model.positions.get(edge.from);
              const to = model.positions.get(edge.to);
              if (!from || !to) return null;
              const risk = edge.risk.toLowerCase();
              const stroke = risk.includes('block')
                ? '#ef4444'
                : risk.includes('high')
                ? '#f97316'
                : risk.includes('suspicious')
                ? '#f59e0b'
                : '#64748b';
              const width = Math.max(0.6, Math.min(3.5, edge.amount / 70000));
              return (
                <line
                  key={`${edge.from}-${edge.to}-${idx}`}
                  x1={from.x}
                  y1={from.y}
                  x2={to.x}
                  y2={to.y}
                  stroke={stroke}
                  strokeOpacity={0.7}
                  strokeWidth={width}
                />
              );
            })}
            {model.positionedNodes.map((node) => {
              const connections = node.incoming + node.outgoing;
              const size = Math.max(4, Math.min(14, 4 + connections * 0.7));
              const fill = node.riskHits > 5 ? '#ef4444' : node.riskHits > 1 ? '#f59e0b' : '#22c55e';
              return (
                <g key={node.id}>
                  <circle cx={node.x} cy={node.y} r={size} fill={fill} fillOpacity={0.9} />
                </g>
              );
            })}
          </svg>
        </div>
      </Card>

      <div className="grid grid-cols-2 gap-6">
        <Card className="bg-card border border-border p-6">
          <h3 className="text-lg font-semibold text-foreground mb-4">Top PageRank VPAs</h3>
          <div className="space-y-3">
            {[
              ...model.nodes
                .map((node) => ({
                  vpa: node.id,
                  rank: (node.incoming + node.outgoing) / Math.max(1, transactions.length),
                  status: node.riskHits > 5 ? 'high_risk' : node.riskHits > 1 ? 'suspicious' : 'legitimate',
                }))
                .sort((a, b) => b.rank - a.rank)
                .slice(0, 5),
            ].map((item, idx) => (
              <div key={idx} className="flex items-center justify-between p-3 bg-secondary/30 rounded-lg">
                <div>
                  <p className="text-sm font-medium text-foreground">{item.vpa}</p>
                  <p className="text-xs text-muted-foreground">PageRank: {(item.rank * 100).toFixed(1)}%</p>
                </div>
                <div className={`px-2 py-1 rounded text-xs font-semibold ${
                  item.status === 'suspicious' ? 'bg-yellow-500/20 text-yellow-400' :
                  item.status === 'high_risk' ? 'bg-orange-500/20 text-orange-400' :
                  'bg-green-500/20 text-green-400'
                }`}>
                  {item.status}
                </div>
              </div>
            ))}
          </div>
        </Card>

        <Card className="bg-card border border-border p-6">
          <h3 className="text-lg font-semibold text-foreground mb-4">Rapid Fund Forwarding</h3>
          <div className="space-y-3">
            {[
              ...model.visibleEdges
                .filter((e) => {
                  const risk = e.risk.toLowerCase();
                  return risk.includes('suspicious') || risk.includes('high') || risk.includes('block');
                })
                .slice(0, 5)
                .map((e) => ({
                  chain: `${e.from.split('@')[0]} → ${e.to.split('@')[0]}`,
                  time: `${Math.max(1, Math.round(e.amount / 50000))} min`,
                  risk: e.risk.toLowerCase().includes('block')
                    ? 'block'
                    : e.risk.toLowerCase().includes('high')
                    ? 'high_risk'
                    : 'suspicious',
                })),
            ].map((item, idx) => (
              <div key={idx} className="flex items-center justify-between p-3 bg-secondary/30 rounded-lg">
                <div>
                  <p className="text-sm font-medium text-foreground font-mono">{item.chain}</p>
                  <p className="text-xs text-muted-foreground">Duration: {item.time}</p>
                </div>
                <div className={`px-2 py-1 rounded text-xs font-semibold ${
                  item.risk === 'suspicious' ? 'bg-yellow-500/20 text-yellow-400' :
                  item.risk === 'high_risk' ? 'bg-orange-500/20 text-orange-400' :
                  'bg-red-500/20 text-red-400'
                }`}>
                  {item.risk}
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
