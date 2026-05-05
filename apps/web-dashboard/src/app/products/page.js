'use client';
import { useProducts } from '@/hooks/useData';
import { STATUS_BADGE_MAP, PIPELINE_STAGES, STATUS_STAGE_MAP } from '@/lib/constants';
import { Package, Plus, Search, ArrowUpDown, ExternalLink, Clock } from 'lucide-react';
import Link from 'next/link';
import { useState, useMemo } from 'react';

function PipelineMini({ status }) {
  const activeIdx = STATUS_STAGE_MAP[status] ?? 0;
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 2 }}>
      {PIPELINE_STAGES.map((stage, i) => (
        <div
          key={stage.key}
          title={stage.label}
          style={{
            width: 18, height: 4, borderRadius: 2,
            background: i < activeIdx ? 'var(--green)'
              : i === activeIdx ? 'var(--accent)' : 'var(--bg-hover)',
            transition: 'background 0.3s',
          }}
        />
      ))}
    </div>
  );
}

export default function ProductsPage() {
  const { products, loading } = useProducts();
  const [search, setSearch] = useState('');
  const [sortBy, setSortBy] = useState('updated');

  const filtered = useMemo(() => {
    let list = [...(products || [])];
    if (search.trim()) {
      const q = search.toLowerCase();
      list = list.filter(p =>
        p.name.toLowerCase().includes(q) || p.description.toLowerCase().includes(q)
      );
    }
    list.sort((a, b) => {
      if (sortBy === 'updated') return new Date(b.updated_at) - new Date(a.updated_at);
      if (sortBy === 'name') return a.name.localeCompare(b.name);
      return b.priority - a.priority;
    });
    return list;
  }, [products, search, sortBy]);

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1 className="page-title">Products</h1>
          <p className="page-subtitle">{products?.length || 0} total products</p>
        </div>
        <Link href="/chat" className="btn btn-primary"><Plus size={14} /> New Product</Link>
      </div>

      {/* Filters */}
      <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1rem' }}>
        <div style={{ position: 'relative', flex: 1, maxWidth: 320 }}>
          <Search size={14} style={{
            position: 'absolute', left: '0.75rem', top: '50%', transform: 'translateY(-50%)',
            color: 'var(--text-muted)'
          }} />
          <input
            type="text"
            placeholder="Search products..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            style={{ width: '100%', paddingLeft: '2.25rem' }}
          />
        </div>
        <button className="btn btn-secondary btn-sm" onClick={() => setSortBy(s => s === 'updated' ? 'name' : s === 'name' ? 'priority' : 'updated')}>
          <ArrowUpDown size={12} /> {sortBy === 'updated' ? 'Recent' : sortBy === 'name' ? 'Name' : 'Priority'}
        </button>
      </div>

      {/* Product List */}
      {loading ? (
        <div className="card" style={{ padding: '3rem', textAlign: 'center', color: 'var(--text-muted)' }}>
          Loading products...
        </div>
      ) : filtered.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <Package size={36} className="empty-state-icon" />
            <div className="text-lg font-medium" style={{ color: 'var(--text-secondary)' }}>
              {search ? 'No matching products' : 'No products yet'}
            </div>
            <div className="text-sm text-muted">
              {search ? 'Try a different search term' : 'Start by describing a SaaS idea in the Chat'}
            </div>
          </div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
          {filtered.map(product => {
            const badge = STATUS_BADGE_MAP[product.status] || { label: product.status, variant: 'muted' };
            const updatedAt = new Date(product.updated_at).toLocaleDateString('en-US', {
              month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'
            });
            return (
              <Link key={product.id} href={`/products/${product.id}`} style={{ textDecoration: 'none' }}>
                <div className="card card-glow" style={{
                  display: 'flex', alignItems: 'center', gap: '1rem',
                  padding: '1rem 1.25rem', cursor: 'pointer'
                }}>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.35rem' }}>
                      <span className="text-base font-semibold">{product.name}</span>
                      <span className={`badge badge-${badge.variant}`}>{badge.label}</span>
                    </div>
                    <div className="text-sm text-muted" style={{
                      overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap'
                    }}>
                      {product.description}
                    </div>
                  </div>
                  <PipelineMini status={product.status} />
                  <div className="text-xs text-muted" style={{ flexShrink: 0, display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                    <Clock size={11} /> {updatedAt}
                  </div>
                  {product.deployment_url && (
                    <a href={product.deployment_url} target="_blank" rel="noopener noreferrer"
                      onClick={e => e.stopPropagation()}
                      className="btn btn-ghost btn-sm"
                    >
                      <ExternalLink size={12} />
                    </a>
                  )}
                </div>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
