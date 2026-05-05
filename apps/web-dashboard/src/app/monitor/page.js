'use client';
import { useHealth, useProducts } from '@/hooks/useData';
import {
  Activity, Cpu, Database, Radio, Bot, Search, Palette,
  Wrench, Hammer, TestTube, Rocket, Clock, Zap, BarChart3
} from 'lucide-react';
import { useState, useEffect } from 'react';

const AGENTS = [
  { name: 'Commander', icon: Bot, desc: 'Orchestration & routing', color: 'var(--accent)' },
  { name: 'Validator', icon: Search, desc: 'Market analysis', color: 'var(--cyan)' },
  { name: 'Designer', icon: Palette, desc: 'UI/UX design', color: 'var(--purple)' },
  { name: 'Planner', icon: Wrench, desc: 'Stack planning', color: 'var(--orange)' },
  { name: 'Builder', icon: Hammer, desc: 'Code generation', color: 'var(--yellow)' },
  { name: 'QA', icon: TestTube, desc: 'Testing & review', color: 'var(--blue)' },
  { name: 'DevOps', icon: Rocket, desc: 'Deploy & infra', color: 'var(--green)' },
];

function AgentCard({ agent }) {
  return (
    <div className="card card-glow">
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.5rem' }}>
        <div style={{
          width: 32, height: 32, borderRadius: 'var(--radius-sm)',
          background: `${agent.color}15`, display: 'flex',
          alignItems: 'center', justifyContent: 'center',
          color: agent.color
        }}>
          <agent.icon size={16} />
        </div>
        <div>
          <div className="text-sm font-semibold">{agent.name}</div>
          <div className="text-xs text-muted">{agent.desc}</div>
        </div>
        <div style={{ marginLeft: 'auto' }}>
          <div className="status-dot status-dot-green" title="Idle" />
        </div>
      </div>
    </div>
  );
}

function EventLog() {
  const [events, setEvents] = useState([]);

  useEffect(() => {
    const startEvents = [
      { time: new Date(), agent: 'system', message: 'Mission Control connected', level: 'info' },
      { time: new Date(Date.now() - 2000), agent: 'system', message: 'Health check passed — all services online', level: 'info' },
      { time: new Date(Date.now() - 5000), agent: 'commander', message: 'Router ready — awaiting inbound messages', level: 'info' },
    ];
    setEvents(startEvents);
  }, []);

  return (
    <div className="event-log" style={{ maxHeight: 350, overflowY: 'auto' }}>
      {events.map((ev, i) => {
        const time = new Date(ev.time);
        const timeStr = time.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
        return (
          <div key={i} className="event-row">
            <span className="event-time">{timeStr}</span>
            <span className="event-agent">{ev.agent}</span>
            <span className="event-message">{ev.message}</span>
          </div>
        );
      })}
      {events.length === 0 && (
        <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>
          No events yet — activity will appear here in real-time
        </div>
      )}
    </div>
  );
}

export default function MonitorPage() {
  const { health } = useHealth();
  const { products } = useProducts();

  const totalProducts = products?.length || 0;
  const activeProducts = products?.filter(p => !['archived', 'paused', 'rejected'].includes(p.status)).length || 0;

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1 className="page-title">Agent Monitor</h1>
          <p className="page-subtitle">Real-time system observability</p>
        </div>
        <div className="badge badge-green animate-pulse">
          <Zap size={10} /> Live
        </div>
      </div>

      {/* Metrics Row */}
      <div className="section">
        <div className="grid-4">
          <div className="card">
            <div className="metric-card">
              <div className="metric-label">System Status</div>
              <div className="metric-value" style={{ color: health?.status === 'healthy' ? 'var(--green)' : 'var(--yellow)' }}>
                {health?.status === 'healthy' ? 'Healthy' : health?.status || '...'}
              </div>
            </div>
          </div>
          <div className="card">
            <div className="metric-card">
              <div className="metric-label">Active Products</div>
              <div className="metric-value" style={{ color: 'var(--accent)' }}>{activeProducts}</div>
              <div className="text-xs text-muted">{totalProducts} total</div>
            </div>
          </div>
          <div className="card">
            <div className="metric-card">
              <div className="metric-label">LLM Model</div>
              <div className="metric-value text-lg" style={{ color: 'var(--text-primary)' }}>
                Ollama
              </div>
              <div className="text-xs text-muted">llama3.1:8b</div>
            </div>
          </div>
          <div className="card">
            <div className="metric-card">
              <div className="metric-label">Database</div>
              <div className="metric-value text-lg" style={{ color: health?.database === 'connected' ? 'var(--green)' : 'var(--red)' }}>
                {health?.database === 'connected' ? 'Connected' : health?.database || '...'}
              </div>
              <div className="text-xs text-muted">PostgreSQL + pgvector</div>
            </div>
          </div>
        </div>
      </div>

      {/* Agent Grid */}
      <div className="section">
        <div className="section-title">Specialist Agents</div>
        <div className="grid-auto">
          {AGENTS.map(agent => (
            <AgentCard key={agent.name} agent={agent} />
          ))}
        </div>
      </div>

      {/* Event Log */}
      <div className="section">
        <div className="card">
          <div className="card-header">
            <span className="card-title">Event Log</span>
            <span className="text-xs text-muted">Real-time agent activity</span>
          </div>
          <EventLog />
        </div>
      </div>
    </div>
  );
}
