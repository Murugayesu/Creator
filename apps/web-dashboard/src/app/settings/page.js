'use client';
import { useHealth } from '@/hooks/useData';
import {
  Settings as SettingsIcon, Cpu, Key, Database, Globe,
  CheckCircle, AlertCircle, Eye, EyeOff, Save
} from 'lucide-react';
import { useState } from 'react';

const MODEL_OPTIONS = [
  { id: 'default/general', name: 'Llama 3.1 (8B)', provider: 'Ollama', local: true },
  { id: 'default/code', name: 'DeepSeek Coder v2', provider: 'Ollama', local: true },
  { id: 'default/large', name: 'Llama 3.1 (70B)', provider: 'Ollama', local: true },
  { id: 'cloud/claude-sonnet', name: 'Claude Sonnet 4', provider: 'Anthropic', local: false },
  { id: 'cloud/claude-opus', name: 'Claude Opus 4', provider: 'Anthropic', local: false },
  { id: 'cloud/gpt-4.1', name: 'GPT-4.1', provider: 'OpenAI', local: false },
  { id: 'cloud/gemini-pro', name: 'Gemini 2.5 Pro', provider: 'Google', local: false },
  { id: 'cloud/mistral-large', name: 'Mistral Large', provider: 'Mistral', local: false },
];

const API_KEY_FIELDS = [
  { key: 'anthropic', label: 'Anthropic', placeholder: 'sk-ant-...' },
  { key: 'openai', label: 'OpenAI', placeholder: 'sk-...' },
  { key: 'google', label: 'Google', placeholder: 'AIza...' },
  { key: 'mistral', label: 'Mistral', placeholder: 'sk-...' },
];

function ApiKeyInput({ field }) {
  const [show, setShow] = useState(false);
  const [value, setValue] = useState('');

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
      <label className="text-sm font-medium" style={{ width: 80 }}>{field.label}</label>
      <div style={{ position: 'relative', flex: 1 }}>
        <input
          type={show ? 'text' : 'password'}
          placeholder={field.placeholder}
          value={value}
          onChange={e => setValue(e.target.value)}
          style={{ width: '100%', paddingRight: '2.5rem' }}
        />
        <button
          className="btn btn-ghost btn-sm"
          style={{ position: 'absolute', right: 4, top: '50%', transform: 'translateY(-50%)', padding: '0.25rem' }}
          onClick={() => setShow(!show)}
        >
          {show ? <EyeOff size={14} /> : <Eye size={14} />}
        </button>
      </div>
      <button className="btn btn-secondary btn-sm" disabled={!value.trim()}>
        <Save size={12} />
      </button>
    </div>
  );
}

export default function SettingsPage() {
  const { health } = useHealth();
  const [selectedModel, setSelectedModel] = useState('default/general');

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1 className="page-title">Settings</h1>
          <p className="page-subtitle">Configure models, API keys, and system preferences</p>
        </div>
      </div>

      {/* Model Selection */}
      <div className="section">
        <div className="card">
          <div className="card-header">
            <span className="card-title"><Cpu size={14} /> LLM Model</span>
            <span className="badge badge-blue">Current: {selectedModel}</span>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: '0.5rem' }}>
            {MODEL_OPTIONS.map(model => (
              <button
                key={model.id}
                className={`card ${selectedModel === model.id ? 'card-glow' : ''}`}
                onClick={() => setSelectedModel(model.id)}
                style={{
                  cursor: 'pointer', textAlign: 'left', padding: '0.75rem',
                  borderColor: selectedModel === model.id ? 'var(--accent-muted)' : undefined,
                  background: selectedModel === model.id ? 'var(--accent-glow)' : undefined,
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.25rem' }}>
                  <span className="text-sm font-medium">{model.name}</span>
                  {selectedModel === model.id && <CheckCircle size={14} style={{ color: 'var(--accent)' }} />}
                </div>
                <div className="text-xs text-muted">{model.provider}</div>
                <div style={{ marginTop: '0.35rem' }}>
                  <span className={`badge ${model.local ? 'badge-green' : 'badge-purple'}`}>
                    {model.local ? '🖥️ Local' : '☁️ Cloud'}
                  </span>
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* API Keys */}
      <div className="section">
        <div className="card">
          <div className="card-header">
            <span className="card-title"><Key size={14} /> API Keys</span>
            <span className="text-xs text-muted">Required only for cloud models</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            {API_KEY_FIELDS.map(field => (
              <ApiKeyInput key={field.key} field={field} />
            ))}
          </div>
        </div>
      </div>

      {/* System Info */}
      <div className="section">
        <div className="card">
          <div className="card-header">
            <span className="card-title"><Database size={14} /> System Info</span>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
            <div>
              <div className="text-xs text-muted" style={{ marginBottom: '0.25rem' }}>Database</div>
              <div className="text-sm" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                {health?.database === 'connected'
                  ? <><CheckCircle size={12} style={{ color: 'var(--green)' }} /> Connected</>
                  : <><AlertCircle size={12} style={{ color: 'var(--red)' }} /> {health?.database || 'Checking...'}</>
                }
              </div>
            </div>
            <div>
              <div className="text-xs text-muted" style={{ marginBottom: '0.25rem' }}>LLM Proxy</div>
              <div className="text-sm" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                {health?.llm_proxy === 'connected'
                  ? <><CheckCircle size={12} style={{ color: 'var(--green)' }} /> Connected</>
                  : <><AlertCircle size={12} style={{ color: 'var(--red)' }} /> {health?.llm_proxy || 'Checking...'}</>
                }
              </div>
            </div>
            <div>
              <div className="text-xs text-muted" style={{ marginBottom: '0.25rem' }}>Agent Server</div>
              <div className="text-sm">
                <a href="http://localhost:8000/docs" target="_blank" rel="noopener noreferrer">
                  <Globe size={12} style={{ verticalAlign: 'middle' }} /> localhost:8000
                </a>
              </div>
            </div>
            <div>
              <div className="text-xs text-muted" style={{ marginBottom: '0.25rem' }}>Langfuse</div>
              <div className="text-sm">
                <a href="http://localhost:3001" target="_blank" rel="noopener noreferrer">
                  <Globe size={12} style={{ verticalAlign: 'middle' }} /> localhost:3001
                </a>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
