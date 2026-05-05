'use client';
import { useProducts } from '@/hooks/useData';
import { apiPost } from '@/lib/api';
import { Send, Plus, MessageSquare, Loader2, ArrowRight } from 'lucide-react';
import Link from 'next/link';
import { useState } from 'react';

export default function ChatPage() {
  const { products, refetch } = useProducts();
  const [mode, setMode] = useState('new'); // 'new' or product id
  const [idea, setIdea] = useState('');
  const [sending, setSending] = useState(false);
  const [result, setResult] = useState(null);

  const handleSubmitIdea = async () => {
    if (!idea.trim() || sending) return;
    setSending(true);
    setResult(null);
    try {
      const name = idea.slice(0, 60).trim();
      const product = await apiPost('/api/v1/products', { name, description: idea });
      const chatResult = await apiPost('/api/v1/chat/message', {
        content: idea, product_id: product.id
      });
      setResult({ product, response: chatResult.response, stage: chatResult.stage });
      await refetch();
      setIdea('');
    } catch (e) {
      setResult({ error: e.message });
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1 className="page-title">Chat</h1>
          <p className="page-subtitle">Talk to the Commander Agent</p>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '280px 1fr', gap: '1rem', minHeight: 'calc(100vh - 160px)' }}>
        {/* Product Selector */}
        <div className="card" style={{ padding: '0.75rem', display: 'flex', flexDirection: 'column', gap: '2px' }}>
          <button
            className={`btn ${mode === 'new' ? 'btn-primary' : 'btn-ghost'}`}
            style={{ justifyContent: 'flex-start', width: '100%', marginBottom: '0.5rem' }}
            onClick={() => { setMode('new'); setResult(null); }}
          >
            <Plus size={14} /> New Product
          </button>
          <div style={{ borderBottom: '1px solid var(--border)', margin: '0.25rem 0 0.5rem' }} />
          <div className="text-xs text-muted font-medium" style={{ padding: '0.25rem 0.5rem', marginBottom: '0.25rem' }}>
            EXISTING PRODUCTS
          </div>
          {(products || []).map(p => (
            <Link
              key={p.id}
              href={`/products/${p.id}`}
              className="btn btn-ghost btn-sm"
              style={{ justifyContent: 'flex-start', width: '100%', textAlign: 'left' }}
            >
              <MessageSquare size={12} />
              <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', flex: 1 }}>
                {p.name}
              </span>
            </Link>
          ))}
          {(!products || products.length === 0) && (
            <div className="text-xs text-muted" style={{ padding: '0.5rem', textAlign: 'center' }}>
              No products yet
            </div>
          )}
        </div>

        {/* Main Chat Area */}
        <div className="card" style={{ display: 'flex', flexDirection: 'column', padding: '0' }}>
          {mode === 'new' ? (
            <div style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
              {/* Result Display */}
              <div style={{ flex: 1, overflow: 'auto', padding: '1.5rem' }}>
                {!result && !sending && (
                  <div className="empty-state" style={{ height: '100%', justifyContent: 'center' }}>
                    <div style={{
                      width: 56, height: 56, borderRadius: 'var(--radius-lg)',
                      background: 'linear-gradient(135deg, var(--accent), #8b5cf6)',
                      display: 'flex', alignItems: 'center', justifyContent: 'center',
                      fontSize: '1.5rem', marginBottom: '0.5rem'
                    }}>
                      💡
                    </div>
                    <div className="text-lg font-semibold" style={{ color: 'var(--text-secondary)' }}>
                      Describe your SaaS idea
                    </div>
                    <div className="text-sm text-muted" style={{ maxWidth: 400 }}>
                      Be as detailed as you&apos;d like. The Commander Agent will analyze your idea, 
                      validate the market, design the UI, and guide you through building it.
                    </div>
                  </div>
                )}
                {sending && (
                  <div className="empty-state" style={{ height: '100%', justifyContent: 'center' }}>
                    <Loader2 size={32} style={{ color: 'var(--accent)', animation: 'spin 1s linear infinite' }} />
                    <div className="text-sm text-muted">Processing your idea...</div>
                  </div>
                )}
                {result && !result.error && (
                  <div className="animate-fade-in">
                    <div style={{
                      display: 'flex', alignItems: 'center', gap: '0.75rem',
                      marginBottom: '1rem', paddingBottom: '1rem',
                      borderBottom: '1px solid var(--border)'
                    }}>
                      <div className="badge badge-green">Created</div>
                      <span className="text-base font-semibold">{result.product.name}</span>
                    </div>
                    <div className="chat-bubble chat-bubble-ai" style={{ maxWidth: '100%' }}>
                      <div style={{ fontSize: '0.6875rem', color: 'var(--accent-text)', fontWeight: 600, marginBottom: '0.25rem' }}>
                        🤖 Commander
                      </div>
                      <div style={{ whiteSpace: 'pre-wrap' }}>{result.response}</div>
                    </div>
                    <div style={{ marginTop: '1rem' }}>
                      <Link
                        href={`/products/${result.product.id}`}
                        className="btn btn-primary"
                      >
                        Continue in Product View <ArrowRight size={14} />
                      </Link>
                    </div>
                  </div>
                )}
                {result?.error && (
                  <div className="card" style={{ background: 'var(--red-bg)', borderColor: 'var(--red)' }}>
                    <div className="text-sm" style={{ color: 'var(--red)' }}>Error: {result.error}</div>
                  </div>
                )}
              </div>

              {/* Input Area */}
              <div className="chat-input-area">
                <textarea
                  className="chat-input"
                  placeholder="Describe your SaaS idea... (e.g., An AI-powered resume screener for HR teams)"
                  value={idea}
                  onChange={e => setIdea(e.target.value)}
                  onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSubmitIdea(); } }}
                  rows={2}
                  disabled={sending}
                  style={{ minHeight: 60 }}
                />
                <button
                  className="btn btn-primary btn-lg"
                  onClick={handleSubmitIdea}
                  disabled={!idea.trim() || sending}
                  style={{ flexShrink: 0, alignSelf: 'flex-end' }}
                >
                  <Send size={16} />
                </button>
              </div>
            </div>
          ) : (
            <div className="empty-state" style={{ flex: 1 }}>
              <div className="text-muted">Select a product from the sidebar to chat</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
