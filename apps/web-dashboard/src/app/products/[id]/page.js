'use client';
import { useProduct, useChat } from '@/hooks/useData';
import { PIPELINE_STAGES, STATUS_STAGE_MAP, STATUS_BADGE_MAP } from '@/lib/constants';
import {
  ArrowLeft, Send, CheckCircle, XCircle, PenLine,
  RotateCcw, Rocket, Code, Loader2, Info
} from 'lucide-react';
import Link from 'next/link';
import { useState } from 'react';
import { use } from 'react';

function PipelineProgress({ status }) {
  const activeIdx = STATUS_STAGE_MAP[status] ?? 0;
  return (
    <div className="pipeline">
      {PIPELINE_STAGES.map((stage, i) => (
        <div key={stage.key} className="pipeline-step">
          {i > 0 && (
            <div className={`pipeline-line ${i <= activeIdx ? 'pipeline-line-done' : ''}`} />
          )}
          <div className={`pipeline-dot ${
            i < activeIdx ? 'pipeline-dot-done'
            : i === activeIdx ? 'pipeline-dot-active'
            : 'pipeline-dot-pending'
          }`}>
            {i < activeIdx ? '✓' : stage.emoji}
          </div>
          <span className={`pipeline-label ${i === activeIdx ? 'pipeline-label-active' : ''}`}>
            {stage.label}
          </span>
        </div>
      ))}
    </div>
  );
}

function ChatPanel({ productId, product }) {
  const { messages, sending, sendMessage, messagesEndRef } = useChat(productId);
  const [input, setInput] = useState('');

  const handleSend = () => {
    if (!input.trim() || sending) return;
    sendMessage(input);
    setInput('');
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // Stage-based action buttons
  const stage = product?.status || 'intake';
  const actions = [];
  if (['intake', 'idea'].includes(stage)) {
    actions.push({ label: 'Validate', icon: CheckCircle, intent: 'approve', variant: 'primary' });
  } else if (['validation_review'].includes(stage)) {
    actions.push({ label: 'Build It', icon: Rocket, intent: 'approve', variant: 'primary' });
    actions.push({ label: 'Pivot', icon: RotateCcw, intent: 'revise', variant: 'secondary' });
    actions.push({ label: 'Skip', icon: XCircle, intent: 'reject', variant: 'secondary' });
  } else if (['design_review', 'design_iterating'].includes(stage)) {
    actions.push({ label: 'Approve', icon: CheckCircle, intent: 'approve', variant: 'primary' });
    actions.push({ label: 'Tweak', icon: PenLine, intent: 'revise', variant: 'secondary' });
    actions.push({ label: 'Redo', icon: RotateCcw, intent: 'reject', variant: 'secondary' });
  } else if (['plan_review'].includes(stage)) {
    actions.push({ label: 'Use Recommended', icon: CheckCircle, intent: 'approve', variant: 'primary' });
    actions.push({ label: 'Customize', icon: PenLine, intent: 'revise', variant: 'secondary' });
  } else if (['approval'].includes(stage)) {
    actions.push({ label: 'Deploy', icon: Rocket, intent: 'approve', variant: 'primary' });
    actions.push({ label: 'View Code', icon: Code, intent: 'chat', variant: 'secondary' });
    actions.push({ label: 'Revise', icon: PenLine, intent: 'revise', variant: 'secondary' });
  }

  return (
    <div className="chat-container" style={{ height: 'calc(100vh - 260px)', minHeight: 400 }}>
      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="chat-bubble-system">
            Send a message to talk to the Commander Agent about this product
          </div>
        )}
        {messages.map((msg, i) => (
          <div key={i} className={`chat-bubble chat-bubble-${msg.role === 'user' ? 'user' : msg.role === 'system' ? 'system' : 'ai'}`}>
            {msg.role !== 'user' && msg.role !== 'system' && (
              <div style={{ fontSize: '0.6875rem', color: 'var(--accent-text)', fontWeight: 600, marginBottom: '0.25rem' }}>
                🤖 Commander
              </div>
            )}
            <div style={{ whiteSpace: 'pre-wrap' }}>{msg.content}</div>
          </div>
        ))}
        {sending && (
          <div className="chat-bubble chat-bubble-system">
            <Loader2 size={14} style={{ animation: 'spin 1s linear infinite' }} /> Thinking...
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Action Buttons */}
      {actions.length > 0 && (
        <div style={{
          display: 'flex', gap: '0.4rem', padding: '0.5rem 1rem',
          borderTop: '1px solid var(--border)', background: 'var(--bg-surface)',
          flexWrap: 'wrap'
        }}>
          {actions.map(a => (
            <button
              key={a.label}
              className={`btn btn-${a.variant} btn-sm`}
              onClick={() => sendMessage(a.label, a.intent)}
              disabled={sending}
            >
              <a.icon size={12} /> {a.label}
            </button>
          ))}
        </div>
      )}

      <div className="chat-input-area">
        <textarea
          className="chat-input"
          placeholder="Type a message..."
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          rows={1}
          disabled={sending}
        />
        <button
          className="btn btn-primary"
          onClick={handleSend}
          disabled={!input.trim() || sending}
          style={{ flexShrink: 0 }}
        >
          <Send size={14} />
        </button>
      </div>
    </div>
  );
}

function ContextPanel({ product }) {
  if (!product) return null;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
      {/* Validation Report */}
      {product.validation_report && (
        <div className="card">
          <div className="card-header">
            <span className="card-title">🔍 Validation</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', fontSize: '0.8125rem' }}>
            {Object.entries(product.validation_report).map(([k, v]) => (
              <div key={k} style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span className="text-muted" style={{ textTransform: 'capitalize' }}>{k.replace(/_/g, ' ')}</span>
                <span className="font-medium">{typeof v === 'object' ? JSON.stringify(v) : String(v)}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Design Assets */}
      {product.design_assets && (
        <div className="card">
          <div className="card-header">
            <span className="card-title">🎨 Design</span>
          </div>
          <div className="text-sm text-muted">Design spec available</div>
        </div>
      )}

      {/* Stack Config */}
      {product.stack_config && (
        <div className="card">
          <div className="card-header">
            <span className="card-title">🔧 Stack</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem', fontSize: '0.8125rem' }}>
            {Object.entries(product.stack_config).map(([k, v]) => (
              <div key={k} style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span className="text-muted">{k}</span>
                <span className="font-medium">{String(v)}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Info */}
      <div className="card">
        <div className="card-header">
          <span className="card-title"><Info size={12} /> Details</span>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem', fontSize: '0.75rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span className="text-muted">ID</span>
            <span className="text-mono text-muted">{product.id?.slice(0, 8)}...</span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span className="text-muted">Created</span>
            <span>{new Date(product.created_at).toLocaleDateString()}</span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span className="text-muted">Updated</span>
            <span>{new Date(product.updated_at).toLocaleDateString()}</span>
          </div>
          {product.preferred_model && (
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span className="text-muted">Model</span>
              <span>{product.preferred_model}</span>
            </div>
          )}
          {product.deployment_url && (
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span className="text-muted">URL</span>
              <a href={product.deployment_url} target="_blank" rel="noopener">{product.deployment_url}</a>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default function ProductDetailPage({ params }) {
  const { id } = use(params);
  const { product, loading, error } = useProduct(id);
  const badge = STATUS_BADGE_MAP[product?.status] || { label: '...', variant: 'muted' };

  if (loading) {
    return (
      <div className="page" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '60vh' }}>
        <div className="text-muted">Loading product...</div>
      </div>
    );
  }

  if (error || !product) {
    return (
      <div className="page">
        <Link href="/products" className="btn btn-ghost btn-sm" style={{ marginBottom: '1rem' }}>
          <ArrowLeft size={14} /> Back to Products
        </Link>
        <div className="card" style={{ padding: '3rem', textAlign: 'center', color: 'var(--text-muted)' }}>
          Product not found
        </div>
      </div>
    );
  }

  return (
    <div className="page">
      {/* Header */}
      <div style={{ marginBottom: '1rem' }}>
        <Link href="/products" className="btn btn-ghost btn-sm" style={{ marginBottom: '0.75rem', display: 'inline-flex' }}>
          <ArrowLeft size={14} /> Products
        </Link>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <h1 className="page-title">{product.name}</h1>
          <span className={`badge badge-${badge.variant}`}>{badge.label}</span>
        </div>
        <p className="page-subtitle">{product.description}</p>
      </div>

      {/* Pipeline */}
      <div className="card" style={{ marginBottom: '1rem', padding: '1rem 1.5rem' }}>
        <PipelineProgress status={product.status} />
      </div>

      {/* Main Content: Chat + Context */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 320px', gap: '1rem' }}>
        <ChatPanel productId={id} product={product} />
        <ContextPanel product={product} />
      </div>
    </div>
  );
}
