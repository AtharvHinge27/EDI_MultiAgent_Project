import React, { useState, useEffect } from 'react';
import {
  Boxes,
  Cpu,
  Sparkles,
  RefreshCw,
  Activity,
  ShieldAlert,
  Server,
  Sun,
  Moon
} from 'lucide-react';
import EcommerceLeft from './components/EcommerceLeft';
import AgentDashboard from './components/AgentDashboard';
import InspectionModal from './components/InspectionModal';
import './App.css';

const API_BASE_URL = 'http://localhost:8000';

export default function App() {
  const [activeScenario, setActiveScenario] = useState('fraud_mismatch');
  const [scenarios, setScenarios] = useState([]);
  const [pipelineData, setPipelineData] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [backendHealthy, setBackendHealthy] = useState(false);
  const [aiEngineName, setAiEngineName] = useState('Local Deterministic Fallback');
  const [geminiModelName, setGeminiModelName] = useState('Gemini 3.5 Flash Lite');
  const [isLiveAI, setIsLiveAI] = useState(false);
  const [showKeyModal, setShowKeyModal] = useState(false);
  const [apiKeyInput, setApiKeyInput] = useState('');
  const [keySaveMsg, setKeySaveMsg] = useState(null);
  const [inspectModal, setInspectModal] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);
  const [theme, setTheme] = useState(() => localStorage.getItem('edi_theme') || 'dark');
  const [executionHistory, setExecutionHistory] = useState(() => {
    try {
      const saved = localStorage.getItem('edi_execution_history');
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('edi_theme', theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'));
  };

  // Check backend health & fetch scenario metadata on mount
  useEffect(() => {
    checkHealth();
    fetchScenarios();
  }, []);

  const checkHealth = async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/health`);
      if (res.ok) {
        const data = await res.json();
        setBackendHealthy(true);
        if (data.gemini_model) {
          setGeminiModelName(data.gemini_model);
        }
        setAiEngineName(data.ai_engine || 'Local Deterministic Fallback');
        setIsLiveAI(!!data.live_ai_active);
        setErrorMsg(null);
      } else {
        setBackendHealthy(false);
      }
    } catch {
      setBackendHealthy(false);
    }
  };

  const handleSaveApiKey = async (e) => {
    e.preventDefault();
    try {
      const res = await fetch(`${API_BASE_URL}/api/set-api-key`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ api_key: apiKeyInput })
      });
      if (res.ok) {
        const data = await res.json();
        setIsLiveAI(data.live_ai_active);
        if (data.gemini_model) {
          setGeminiModelName(data.gemini_model);
        }
        setAiEngineName(data.engine);
        setKeySaveMsg('Key saved! Live Gemini AI agents activated.');
        setTimeout(() => {
          setKeySaveMsg(null);
          setShowKeyModal(false);
        }, 1500);
      }
    } catch (err) {
      setKeySaveMsg(`Failed to save key: ${err.message}`);
    }
  };

  const fetchScenarios = async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/scenarios`);
      if (res.ok) {
        const data = await res.json();
        setScenarios(data);
      }
    } catch (err) {
      console.warn('Failed to load preset scenarios:', err);
    }
  };

  const handleSelectScenario = (scenarioId) => {
    setActiveScenario(scenarioId);
  };

  const handleSubmitClaim = async (formData) => {
    setIsLoading(true);
    setErrorMsg(null);
    try {
      const response = await fetch(`${API_BASE_URL}/api/verify-return`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(formData)
      });

      if (!response.ok) {
        throw new Error(`Server returned status ${response.status}: ${response.statusText}`);
      }

      const result = await response.json();
      setPipelineData(result);
      setExecutionHistory((prev) => {
        const next = [result, ...prev.filter((r) => r.transaction_id !== result.transaction_id)].slice(0, 20);
        try {
          localStorage.setItem('edi_execution_history', JSON.stringify(next));
        } catch {
          // Ignore storage quota errors
        }
        return next;
      });
      const visionAgent = result?.agents_output?.find(a => a.modality === 'vision');
      if (visionAgent && (visionAgent.status === 'ERROR' || visionAgent.extracted_facts?.error)) {
        setErrorMsg(visionAgent.extracted_facts?.error || visionAgent.summary || 'Vision analysis failed.');
      }
    } catch (err) {
      console.error('API Error:', err);
      setErrorMsg(`Backend connection error: ${err.message}. Ensure FastAPI backend is running on port 8000.`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleClearHistory = () => {
    setExecutionHistory([]);
    localStorage.removeItem('edi_execution_history');
  };

  const handleInspectJSON = (agentName, agentData) => {
    const subtitle = agentData?.modality
      ? `Modality: ${agentData.modality.toUpperCase()} • Confidence: ${(agentData.confidence * 100).toFixed(0)}%`
      : `Transaction: ${agentData?.transaction_id || 'Execution Payload'}`;
    setInspectModal({
      title: `${agentName} Raw Output Schema`,
      subtitle,
      data: agentData
    });
  };

  const handleInspectNode = (node) => {
    if (!node) return;
    setInspectModal({
      title: `DAG Node: ${node.label}`,
      subtitle: `Stage: ${node.stage} • Status: ${node.status}`,
      data: {
        node_id: node.id,
        stage: node.stage,
        details: node.details,
        payload_data: node.data
      }
    });
  };

  const hasPipelineRun = !!(pipelineData?.agents_output && pipelineData.agents_output.length > 0);
  const isActualLive = hasPipelineRun
    ? pipelineData.agents_output.some(a => a.mode === 'LIVE API' || a.extracted_facts?.mode === 'LIVE API')
    : isLiveAI;

  const currentDisplayModel = hasPipelineRun
    ? (pipelineData.overall_model || pipelineData.agents_output[0]?.model || (isActualLive ? geminiModelName : 'Local Deterministic Fallback'))
    : (isLiveAI ? geminiModelName : 'Local Deterministic Fallback');

  const topBadgeText = hasPipelineRun
    ? (isActualLive
      ? `${currentDisplayModel} (Live AI Active)`
      : 'Model: Local Deterministic Fallback (Mode: FALLBACK)')
    : (isLiveAI
      ? `${geminiModelName} (Key Configured)`
      : 'Model: Local Deterministic Fallback (Mode: FALLBACK)');

  return (
    <div className="app-container">
      {/* Top Application Header */}
      <header className="top-header">
        <div className="header-brand">
          <div className="brand-icon-box">
            <Boxes size={22} color="#fff" />
          </div>
          <div>
            <div className="brand-title">
              Domain-Agnostic Multi-Agent Verification Architecture
            </div>
            <div className="brand-subtitle">
              EDI Semester 3 Project • Prototype Testbed: E-Commerce Return & Exchange Fraud Detection
            </div>
          </div>
        </div>

        <div className="header-actions">
          {/* Active AI Engine Badge */}
          <div
            className="glow-pill"
            style={{
              background: isActualLive ? 'rgba(168, 85, 247, 0.15)' : 'rgba(255, 255, 255, 0.05)',
              color: isActualLive ? '#c084fc' : 'var(--text-secondary)',
              border: `1px solid ${isActualLive ? 'rgba(168, 85, 247, 0.4)' : 'var(--border-subtle)'}`,
              cursor: 'pointer'
            }}
            onClick={() => setShowKeyModal(true)}
            title="Click to configure Gemini API Key"
          >
            <Cpu size={13} color={isActualLive ? '#c084fc' : '#9ca3af'} />
            {topBadgeText}
          </div>

          {/* Backend Health Badge */}
          <div
            className="glow-pill"
            style={{
              background: backendHealthy ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)',
              color: backendHealthy ? '#10b981' : '#ef4444',
              border: `1px solid ${backendHealthy ? 'rgba(16, 185, 129, 0.3)' : 'rgba(239, 68, 68, 0.3)'}`
            }}
          >
            <Server size={12} />
            {backendHealthy ? 'FastAPI Online (:8000)' : 'Connecting to Backend...'}
          </div>

          <button
            type="button"
            className="scenario-btn"
            onClick={checkHealth}
            title="Refresh backend status"
          >
            <RefreshCw size={13} />
          </button>

          <button
            type="button"
            className="scenario-btn theme-toggle-btn"
            onClick={toggleTheme}
            title={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} theme`}
            aria-label={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} theme`}
          >
            {theme === 'dark' ? <Sun size={14} color="#f59e0b" /> : <Moon size={14} color="#6366f1" />}
            {theme === 'dark' ? 'Light' : 'Dark'}
          </button>
        </div>
      </header>

      {/* Global Connection Warning If Backend Down */}
      {errorMsg && (
        <div style={{
          background: 'rgba(239, 68, 68, 0.15)',
          borderBottom: '1px solid rgba(239, 68, 68, 0.3)',
          padding: '8px 24px',
          color: '#ef4444',
          fontSize: '0.8rem',
          display: 'flex',
          alignItems: 'center',
          gap: '8px'
        }}>
          <ShieldAlert size={16} />
          {errorMsg}
        </div>
      )}

      {/* 50 / 50 Split Screen Workspace */}
      <main className="split-workspace">
        {/* LEFT 50%: E-Commerce Customer Experience */}
        <section className="pane pane-left">
          <div className="pane-header">
            <div>
              <div className="pane-title">
                <Sparkles size={18} color="#6366f1" />
                Customer Portal: E-Commerce Return Application
              </div>
              <div className="pane-desc">
                Realistic shopper interface for submitting return claims with multi-modal evidence.
              </div>
            </div>
            <span className="glow-pill" style={{ background: 'rgba(255, 255, 255, 0.05)', color: 'var(--text-secondary)' }}>
              Left 50%
            </span>
          </div>

          <EcommerceLeft
            onSubmitClaim={handleSubmitClaim}
            isLoading={isLoading}
            activeScenario={activeScenario}
            onSelectScenario={handleSelectScenario}
            scenarios={scenarios}
          />
        </section>

        {/* RIGHT 50%: Multi-Agent AI Engine Internals */}
        <section className="pane pane-right">
          <div className="pane-header">
            <div>
              <div className="pane-title">
                <Cpu size={18} color="#10b981" />
                Multi-Agent AI Engine Architecture (Live Internals)
              </div>
              <div className="pane-desc">
                Domain-agnostic parallel agents, cross-modal verification, divergence math & lineage DAG.
              </div>
            </div>
            <span className="glow-pill" style={{ background: 'rgba(16, 185, 129, 0.1)', color: '#10b981' }}>
              Right 50%
            </span>
          </div>

          <AgentDashboard
            pipelineData={pipelineData}
            executionHistory={executionHistory}
            onClearHistory={handleClearHistory}
            isLoading={isLoading}
            onInspectNode={handleInspectNode}
            onInspectJSON={handleInspectJSON}
          />
        </section>
      </main>

      {/* Inspection Modal for JSON & DAG payloads */}
      <InspectionModal
        modalData={inspectModal}
        onClose={() => setInspectModal(null)}
      />

      {/* Gemini API Key Modal */}
      {showKeyModal && (
        <div className="modal-backdrop" onClick={() => setShowKeyModal(false)}>
          <div className="modal-content" style={{ maxWidth: '480px' }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div className="modal-title" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Cpu size={18} color="#a855f7" />
                Live Gemini AI Agents Configuration
              </div>
              <button type="button" className="modal-close-btn" onClick={() => setShowKeyModal(false)}>
                &times;
              </button>
            </div>
            <form onSubmit={handleSaveApiKey} className="modal-body" style={{ gap: '14px' }}>
              <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', lineHeight: '1.4' }}>
                Enter your free Google Gemini API key to activate live multimodal vision, audio, OCR, and text agents.
                If left empty or offline, the system safely operates in <strong>Deterministic Fallback Mode</strong>.
              </p>

              <div className="form-group">
                <label className="form-label">
                  <span>Gemini API Key</span>
                  <a
                    href="https://aistudio.google.dev/app/apikey"
                    target="_blank"
                    rel="noreferrer"
                    style={{ color: '#6366f1', fontSize: '0.7rem' }}
                  >
                    Get Free Key ↗
                  </a>
                </label>
                <input
                  type="password"
                  className="form-select"
                  placeholder="AIzaSy..."
                  value={apiKeyInput}
                  onChange={(e) => setApiKeyInput(e.target.value)}
                  style={{ width: '100%' }}
                />
              </div>

              {keySaveMsg && (
                <div style={{ fontSize: '0.75rem', color: '#10b981', fontWeight: 600 }}>
                  {keySaveMsg}
                </div>
              )}

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '6px' }}>
                <button
                  type="button"
                  className="scenario-btn"
                  onClick={() => setShowKeyModal(false)}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="scenario-btn active"
                  style={{ background: '#a855f7', boxShadow: '0 2px 10px rgba(168, 85, 247, 0.4)' }}
                >
                  Save & Activate Live AI
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
