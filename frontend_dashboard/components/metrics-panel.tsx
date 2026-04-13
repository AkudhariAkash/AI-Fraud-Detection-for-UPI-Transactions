'use client';

import React, { useEffect, useState } from 'react';
import { TrendingUp, TrendingDown, AlertCircle, Activity } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { fetchDashboardSummary } from '@/lib/api';

interface MetricCardProps {
  title: string;
  value: string;
  change?: string;
  trend?: 'up' | 'down';
  status?: 'success' | 'warning' | 'critical';
  icon?: React.ReactNode;
}

function MetricCard({ title, value, change, trend, status, icon }: MetricCardProps) {
  const statusColors = {
    success: 'bg-green-500/20 text-green-400',
    warning: 'bg-yellow-500/20 text-yellow-400',
    critical: 'bg-red-500/20 text-red-400',
  };

  return (
    <Card className="p-6 bg-card border border-border">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-muted-foreground mb-2">{title}</p>
          <p className="text-3xl font-bold text-foreground">{value}</p>
          {change && (
            <div className={`text-sm mt-2 flex items-center gap-1 ${trend === 'up' ? 'text-red-400' : 'text-green-400'}`}>
              {trend === 'up' ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
              {change}
            </div>
          )}
        </div>
        {icon && <div className={`p-3 rounded-lg ${statusColors[status || 'success']}`}>{icon}</div>}
      </div>
    </Card>
  );
}

export default function MetricsPanel() {
  const [summary, setSummary] = useState({
    txns_per_second: 0,
    alerts_last_hour: 0,
    held_at_gateway: 0,
    false_positive_rate: 0,
  });

  useEffect(() => {
    const loadSummary = async () => {
      try {
        const data = await fetchDashboardSummary();
        setSummary(data);
      } catch (error) {
        console.error('Dashboard summary load failed', error);
      }
    };

    loadSummary();
    const interval = setInterval(loadSummary, 15000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="grid grid-cols-4 gap-4">
      <MetricCard
        title="Transactions/min"
        value={summary.txns_per_second.toLocaleString()}
        change="Live stream"
        trend="up"
        status="success"
        icon={<Activity className="w-6 h-6" />}
      />
      <MetricCard
        title="Fraud Alerts / hour"
        value={summary.alerts_last_hour.toLocaleString()}
        change="Real-time"
        trend="up"
        status="warning"
        icon={<AlertCircle className="w-6 h-6" />}
      />
      <MetricCard
        title="Held at gateway"
        value={summary.held_at_gateway.toLocaleString()}
        change="Current hold count"
        trend="down"
        status="critical"
        icon={<TrendingDown className="w-6 h-6" />}
      />
      <MetricCard
        title="False positive rate"
        value={`${Number(summary.false_positive_rate || 0).toFixed(1)}%`}
        change="Updated"
        status="success"
        icon={<TrendingUp className="w-6 h-6" />}
      />
    </div>
  );
}
