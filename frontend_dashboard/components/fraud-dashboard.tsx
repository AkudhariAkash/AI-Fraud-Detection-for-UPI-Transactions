'use client';

import React, { useState, useEffect } from 'react';
import { AlertCircle, TrendingUp, Activity, Shield, Network, Menu, X, Bell, Settings, LogOut, Sun, Moon, Search, Gauge } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { useTheme } from 'next-themes';
import MetricsPanel from './metrics-panel';
import TransactionFeed from './transaction-feed';
import AlertQueue from './alert-queue';
import NetworkGraph from './network-graph';
import PerformanceScreen from './performance-screen';
import InvestigatorScreen from './investigator-screen';
import ObservabilityScreen from './observability-screen';

export default function Dashboard() {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');
  const [timeRange, setTimeRange] = useState('1h');
  const [mounted, setMounted] = useState(false);
  const { theme, setTheme } = useTheme();

  useEffect(() => {
    setMounted(true);
  }, []);

  return (
    <div className="flex h-screen bg-background overflow-hidden">
      {/* Sidebar */}
      <div className={`${sidebarOpen ? 'w-64' : 'w-20'} bg-sidebar border-r border-sidebar-border transition-all duration-300 flex flex-col`}>
        <div className="p-4 border-b border-sidebar-border">
          <div className="flex items-center justify-between">
            {sidebarOpen && (
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
                  <Shield className="w-5 h-5 text-primary-foreground" />
                </div>
                <span className="font-bold text-sm text-sidebar-foreground">FraudShield</span>
              </div>
            )}
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="p-2 hover:bg-sidebar-accent rounded-lg transition-colors"
            >
              {sidebarOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
            </button>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-4 space-y-2">
          {[
            { id: 'overview', label: 'Overview', icon: Activity },
            { id: 'alerts', label: 'Alerts', icon: AlertCircle },
            { id: 'transactions', label: 'Transactions', icon: TrendingUp },
            { id: 'network', label: 'Network', icon: Network },
            { id: 'performance', label: 'Performance', icon: Shield },
            { id: 'investigator', label: 'Investigator', icon: Search },
            { id: 'observability', label: 'Observability', icon: Gauge },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg transition-colors ${
                  activeTab === item.id
                    ? 'bg-sidebar-primary text-sidebar-primary-foreground'
                    : 'text-sidebar-foreground hover:bg-sidebar-accent'
                }`}
              >
                <Icon className="w-5 h-5 flex-shrink-0" />
                {sidebarOpen && <span className="text-sm font-medium">{item.label}</span>}
              </button>
            );
          })}
        </nav>

        {/* Bottom Actions */}
        <div className="border-t border-sidebar-border p-4 space-y-2">
          {[
            { icon: Settings, label: 'Settings' },
            { icon: LogOut, label: 'Logout' },
          ].map((item, idx) => {
            const Icon = item.icon;
            return (
              <button
                key={idx}
                className="w-full flex items-center gap-3 px-4 py-2 rounded-lg text-sidebar-foreground hover:bg-sidebar-accent transition-colors"
              >
                <Icon className="w-4 h-4 flex-shrink-0" />
                {sidebarOpen && <span className="text-sm">{item.label}</span>}
              </button>
            );
          })}
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Header */}
        <div className="h-16 bg-card border-b border-border flex items-center justify-between px-8">
          <div>
            <h1 className="text-2xl font-bold text-foreground">Fraud Operations Centre</h1>
            <p className="text-sm text-muted-foreground">Real-time UPI Transaction Monitoring</p>
          </div>
          
          <div className="flex items-center gap-4">
            <select
              value={timeRange}
              onChange={(e) => setTimeRange(e.target.value)}
              className="px-4 py-2 bg-secondary text-foreground border border-border rounded-lg text-sm"
            >
              <option value="15m">Last 15m</option>
              <option value="1h">Last 1h</option>
              <option value="6h">Last 6h</option>
              <option value="24h">Last 24h</option>
            </select>
            
            <button
              onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
              className="p-2 hover:bg-secondary rounded-lg transition-colors"
            >
              {!mounted ? <Sun className="w-5 h-5" /> : theme === 'dark' ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
            </button>
            
            <button className="p-2 relative hover:bg-secondary rounded-lg transition-colors">
              <Bell className="w-5 h-5" />
              <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full"></span>
            </button>
          </div>
        </div>

        {/* Content Area */}
        <div className="flex-1 overflow-auto">
          {activeTab === 'overview' && (
            <div className="p-8 space-y-6">
              {/* Top Metrics */}
              <MetricsPanel />
              
              {/* Main Grid */}
              <div className="grid grid-cols-3 gap-6">
                <div className="col-span-2">
                  <TransactionFeed />
                </div>
                <div>
                  <AlertQueue />
                </div>
              </div>
            </div>
          )}

          {activeTab === 'alerts' && (
            <div className="p-8">
              <AlertQueue expanded />
            </div>
          )}

          {activeTab === 'transactions' && (
            <div className="p-8">
              <TransactionFeed expanded />
            </div>
          )}

          {activeTab === 'network' && (
            <div className="p-8">
              <NetworkGraph />
            </div>
          )}

          {activeTab === 'performance' && (
            <div className="p-8">
              <PerformanceScreen />
            </div>
          )}

          {activeTab === 'investigator' && (
            <div className="p-8">
              <InvestigatorScreen />
            </div>
          )}

          {activeTab === 'observability' && (
            <div className="p-8">
              <ObservabilityScreen />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
