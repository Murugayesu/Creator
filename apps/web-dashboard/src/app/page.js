'use client';
import { useProducts, useHealth } from '@/hooks/useData';
import { KANBAN_COLUMNS, STATUS_BADGE_MAP } from '@/lib/constants';
import {
  Database, Cpu, Radio, Package, Plus, AlertCircle,
  CheckCircle, XCircle, Clock, ArrowRight, Zap
} from 'lucide-react';
import Link from 'next/link';
import { useState, useEffect } from 'react';

function StatusCard({ icon: Icon, label, value, status }) {
  const statusColor = status === 'connected' || status === 'healthy'
    ? 'green' : status === 'degraded' ? 'yellow' : 'red';
  const dotClass = `status-dot status-dot-${statusColor}`;

  return (
    <div className="card card-glow">
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <div style={{
            width: 36, height: 36, borderRadius: 'var(--radius-md)',
            background: 'var(--bg-hover)', display: 'flex',
            alignItems: 'center', justifyContent: 'center',
            color: 'var(--text-secondary)'
          }}>
            <Icon size={18} />
          </div>
          <div>
            <div className="text-sm font-medium">{label}</div>
            <div className="text-xs text-muted">{value}</div>
          </div>
        </div>
        <div className={dotClass} style={statusColor === 'green' ? { animation: 'pulse-dot 2s ease infinite' } : {}} />
      </div>
    </div>
  );
}

function KanbanCard({ product }) {
  const badge = STATUS_BADGE_MAP[product.status] || { label: product.status, variant: 'muted' };
  return (
    <Link href={`/products/${product.id}`} style={{ textDecoration: 'none' }}>
      <div className="kanban-card">
        <div className="kanban-card-name">{product.name}</div>
        <div className="kanban-card-desc">{product.description}</div>
        <div className="kanban-card-footer">
          <span className={`badge badge-${badge.variant}`}>{badge.label}</span>
          <ArrowRight size={12} style={{ color: 'var(--text-muted)' }} />
        </div>
      </div>
    </Link>
  );
}

function ActivityFeed() {
  const [events, setEvents] = useState([
    { time: 'now', agent: 'system', message: 'Mission Control online', type: 'info' },
  ]);

  useEffect(() => {
    const demoEvents = [
      { time: '2s ago', agent: 'commander', message: 'Router initialized — awaiting products' },
      { time: '5s ago', agent: 'system', message: 'Database connected, LLM proxy ready' },
    ];
    const timer = setTimeout(() => {
      setEvents(prev => [...demoEvents.reverse(), ...prev]);
    }, 1500);
    return () => clearTimeout(timer);
  }, []);

  return (
    <div className="event-log" style={{ maxHeight: 200, overflowY: 'auto' }}>
      {events.map((ev, i) => (
        <div key={i} className="event-row">
          <span className="event-time">{ev.time}</span>
          <span className="event-agent">{ev.agent}</span>
          <span className="event-message">{ev.message}</span>
        </div>
      ))}
    </div>
  );
}

export default function HomePage() {
  const { products, loading: productsLoading } = useProducts();
  const { health, loading: healthLoading } = useHealth();

  const healthStatus = health?.status || 'checking';
  const dbStatus = health?.database || 'checking';
  const llmStatus = health?.llm_proxy || 'checking';

  // Group products by kanban columns
  const grouped = {};
  KANBAN_COLUMNS.forEach(col => { grouped[col.key] = []; });
  (products || []).forEach(p => {
    const col = KANBAN_COLUMNS.find(c => c.statuses.includes(p.status));
    if (col) grouped[col.key].push(p);
  });

  const totalProducts = products?.length || 0;
  const activeProducts = products?.filter(p =>
    !['archived', 'paused', 'rejected'].includes(p.status)
  ).length || 0;
  const liveProducts = products?.filter(p => p.status === 'live').length || 0;

  return (
    <div className="page">
      {/* Header */}
      <div className="page-header">
        <div>
          <h1 className="page-title">Command Center</h1>
          <p className="page-subtitle">Real-time overview of your SaaS factory</p>
        </div>
        <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
          <div className={`badge badge-${healthStatus === 'healthy' ? 'green' : healthStatus === 'degraded' ? 'yellow' : 'red'}`}>
            {healthStatus === 'healthy' ? <CheckCircle size={10} /> : healthStatus === 'degraded' ? <AlertCircle size={10} /> : <XCircle size={10} />}
            {healthLoading ? 'Checking...' : healthStatus}
          </div>
          <Link href="/chat" className="btn btn-primary btn-sm">
            <Plus size={14} /> New Product
          </Link>
        </div>
      </div>

      {/* System Status Cards */}
      <div className="section">
        <div className="grid-4">
          <StatusCard icon={Database} label="Database" value="PostgreSQL + pgvector" status={dbStatus} />
          <StatusCard icon={Cpu} label="LLM Proxy" value="LiteLLM → Ollama" status={llmStatus} />
          <StatusCard icon={Radio} label="Queue" value="Redis + Celery" status={healthStatus === 'healthy' ? 'connected' : 'checking'} />
          <div className="card card-glow">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                <div style={{
                  width: 36, height: 36, borderRadius: 'var(--radius-md)',
                  background: 'var(--accent-glow)', display: 'flex',
                  alignItems: 'center', justifyContent: 'center',
                  color: 'var(--accent)'
                }}>
                  <Package size={18} />
                </div>
                <div>
                  <div className="text-sm font-medium">Products</div>
                  <div className="text-xs text-muted">{activeProducts} active / {liveProducts} live</div>
                </div>
              </div>
              <span className="metric-value" style={{ fontSize: '1.5rem', color: 'var(--accent)' }}>{totalProducts}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Kanban Board */}
      <div className="section">
        <div className="section-title">Product Pipeline</div>
        {productsLoading ? (
          <div className="card" style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>
            <Clock size={24} style={{ marginBottom: '0.5rem', opacity: 0.3 }} />
            <div>Loading products...</div>
          </div>
        ) : totalProducts === 0 ? (
          <div className="card" style={{ textAlign: 'center', padding: '3rem' }}>
            <div className="empty-state">
              <Zap size={36} className="empty-state-icon" />
              <div className="text-lg font-medium" style={{ color: 'var(--text-secondary)' }}>
                No products yet
              </div>
              <div className="text-sm text-muted">
                Send a product idea via the Chat page or Telegram to get started
              </div>
              <Link href="/chat" className="btn btn-primary" style={{ marginTop: '0.5rem' }}>
                <Plus size={14} /> Create First Product
              </Link>
            </div>
          </div>
        ) : (
          <div className="kanban">
            {KANBAN_COLUMNS.map(col => (
              <div key={col.key} className="kanban-column">
                <div className="kanban-column-header">
                  <span className="kanban-column-title">{col.title}</span>
                  <span className="kanban-count">{grouped[col.key].length}</span>
                </div>
                {grouped[col.key].map(p => (
                  <KanbanCard key={p.id} product={p} />
                ))}
                {grouped[col.key].length === 0 && (
                  <div style={{ padding: '1rem 0', textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                    No products
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Activity Feed */}
      <div className="section">
        <div className="card">
          <div className="card-header">
            <span className="card-title">Agent Activity</span>
            <span className="badge badge-green animate-pulse">
              <span className="status-dot status-dot-green" style={{ width: 6, height: 6 }} /> Live
            </span>
          </div>
          <ActivityFeed />
        </div>
      </div>
    </div>
  );
}
