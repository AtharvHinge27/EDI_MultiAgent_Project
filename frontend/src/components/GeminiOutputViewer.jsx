import React, { useState } from 'react';
import {
  CheckCircle2,
  XCircle,
  AlertTriangle,
  Sparkles,
  Clock,
  Cpu,
  FileCode2,
  ShieldCheck,
  Terminal
} from 'lucide-react';

export default function GeminiOutputViewer({ pipelineData, executionHistory = [] }) {
  const [selectedRunId, setSelectedRunId] = useState('latest');
  const [agentFilter, setAgentFilter] = useState('ALL');

  const activeRun =
    selectedRunId === 'latest'
      ? (pipelineData || executionHistory[0] || null)
      : (executionHistory.find((r) => r.transaction_id === selectedRunId) || pipelineData || null);

  if (!activeRun || !activeRun.agents_output) {
    return (
      <div className="empty-engine-state">
        <Terminal size={40} color="#6366f1" style={{ marginBottom: '12px', opacity: 0.8 }} />
        <h3 style={{ color: 'var(--text-primary)', fontSize: '1rem', marginBottom: '6px' }}>
          No Gemini Execution Captured Yet
        </h3>
        <p style={{ maxWidth: '420px', fontSize: '0.8rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
          Submit a claim on the left panel to inspect real prompts sent to Gemini, raw API responses,
          structured agent outputs, and final cross-modal verification results.
        </p>
      </div>
    );
  }

  const agents = activeRun.agents_output.filter((a) =>
    agentFilter === 'ALL' ? true : a.agent_name === agentFilter
  );

  const getStatusBadge = (status) => {
    if (status === 'Success') {
      return { bg: 'rgba(16, 185, 129, 0.14)', color: '#10b981', border: 'rgba(16, 185, 129, 0.35)', icon: <CheckCircle2 size={12} /> };
    }
    if (status === 'Failed') {
      return { bg: 'rgba(239, 68, 68, 0.14)', color: '#ef4444', border: 'rgba(239, 68, 68, 0.35)', icon: <XCircle size={12} /> };
    }
    return { bg: 'rgba(245, 158, 11, 0.14)', color: '#f59e0b', border: 'rgba(245, 158, 11, 0.35)', icon: <AlertTriangle size={12} /> };
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
      {/* Filter & Execution Selector Bar */}
      <div
        className="glass-panel"
        style={{
          padding: '12px 14px',
          display: 'flex',
          flexWrap: 'wrap',
          gap: '10px',
          alignItems: 'center',
          justifyContent: 'space-between',
          boxShadow: 'none'
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
          <span style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase' }}>
            Execution:
          </span>
          <select
            className="form-select"
            style={{ padding: '5px 10px', fontSize: '0.75rem', width: 'auto' }}
            value={selectedRunId}
            onChange={(e) => setSelectedRunId(e.target.value)}
          >
            <option value="latest">Latest Run ({activeRun.transaction_id})</option>
            {executionHistory.map((run) => (
              <option key={run.transaction_id} value={run.transaction_id}>
                {run.transaction_id} • {run.decision?.decision || 'N/A'}
              </option>
            ))}
          </select>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
          {['ALL', 'TextAgent', 'VisionAgent', 'DocumentAgent', 'AudioAgent'].map((name) => (
            <button
              key={name}
              type="button"
              className={`scenario-btn ${agentFilter === name ? 'active' : ''}`}
              style={{ padding: '4px 9px', fontSize: '0.7rem' }}
              onClick={() => setAgentFilter(name)}
            >
              {name === 'ALL' ? 'All Agents' : name.replace('Agent', '')}
            </button>
          ))}
        </div>
      </div>

      {/* Final Verification Result Banner (Clearly separated from Raw Gemini & Agent Outputs) */}
      {activeRun.verification && activeRun.decision && (
        <div
          className="glass-panel"
          style={{
            padding: '12px 14px',
            boxShadow: 'none',
            borderColor: 'rgba(99, 102, 241, 0.35)'
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <ShieldCheck size={16} color="#6366f1" />
              <span style={{ fontSize: '0.76rem', fontWeight: 700, color: 'var(--text-primary)', textTransform: 'uppercase' }}>
                Final Cross-Modal Verification Result
              </span>
            </div>
            <div style={{ display: 'flex', gap: '8px', alignItems: 'center', fontSize: '0.74rem' }}>
              <span className="glow-pill" style={{ background: 'rgba(99, 102, 241, 0.14)', color: '#6366f1' }}>
                Divergence: {activeRun.verification.divergence_score.toFixed(3)}
              </span>
              <span className="glow-pill" style={{ background: 'rgba(16, 185, 129, 0.12)', color: '#10b981' }}>
                Matches: {activeRun.verification.matches_count}/{activeRun.verification.total_comparisons}
              </span>
              <span
                className="glow-pill"
                style={{
                  background: `${activeRun.decision.decision_badge_color}22`,
                  color: activeRun.decision.decision_badge_color,
                  border: `1px solid ${activeRun.decision.decision_badge_color}55`
                }}
              >
                {activeRun.decision.decision}
              </span>
            </div>
          </div>
        </div>
      )}

      {/* Per-Agent Gemini Output Cards */}
      {agents.map((agent) => {
        const trace = agent.gemini_trace || {};
        const apiStatus = trace.api_status || (agent.mode === 'LIVE API' ? 'Success' : agent.status === 'ERROR' ? 'Failed' : 'Fallback');
        const badge = getStatusBadge(apiStatus);

        return (
          <div
            key={agent.agent_id}
            className="glass-panel"
            style={{ padding: '14px', boxShadow: 'none', display: 'flex', flexDirection: 'column', gap: '10px' }}
          >
            {/* Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Cpu size={15} color="#a855f7" />
                <strong style={{ fontSize: '0.88rem', color: 'var(--text-primary)' }}>{agent.agent_name}</strong>
                <span className="agent-modality-badge">{agent.modality}</span>
                {trace.model_used && (
                  <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                    {trace.model_used}
                  </span>
                )}
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                <span
                  className="glow-pill"
                  style={{ background: badge.bg, color: badge.color, border: `1px solid ${badge.border}` }}
                >
                  {badge.icon}
                  API Status: {apiStatus}
                </span>
                <span className="glow-pill" style={{ background: 'rgba(99, 102, 241, 0.12)', color: '#6366f1' }}>
                  Confidence: {(agent.confidence * 100).toFixed(0)}%
                </span>
                <span className="glow-pill" style={{ background: 'var(--bg-subtle)', color: 'var(--text-secondary)' }}>
                  <Clock size={11} />
                  {agent.execution_time_ms} ms
                </span>
              </div>
            </div>

            {/* Error Banner if any */}
            {trace.error_details && (
              <div
                style={{
                  padding: '8px 10px',
                  borderRadius: '8px',
                  background: apiStatus === 'Failed' ? 'rgba(239, 68, 68, 0.12)' : 'rgba(245, 158, 11, 0.12)',
                  border: `1px solid ${apiStatus === 'Failed' ? 'rgba(239, 68, 68, 0.35)' : 'rgba(245, 158, 11, 0.35)'}`,
                  color: apiStatus === 'Failed' ? '#ef4444' : '#d97706',
                  fontSize: '0.75rem'
                }}
              >
                <strong>{apiStatus === 'Failed' ? 'Error Details:' : 'Fallback Reason:'}</strong> {trace.error_details}
              </div>
            )}

            {/* 1. Input Data Received */}
            <div>
              <div style={{ fontSize: '0.7rem', fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '4px' }}>
                1. Input Received by Agent
              </div>
              <pre className="json-box" style={{ maxHeight: '110px', fontSize: '0.72rem', padding: '8px' }}>
                {JSON.stringify(trace.input_data || { note: 'Input metadata not captured for this legacy run.' }, null, 2)}
              </pre>
            </div>

            {/* 2. Exact Prompt / Request Sent to Gemini */}
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                <span style={{ fontSize: '0.7rem', fontWeight: 700, color: '#6366f1', textTransform: 'uppercase' }}>
                  2. Prompt / Request Sent to Gemini
                </span>
                {trace.media_attached && (
                  <span style={{ fontSize: '0.68rem', color: '#a855f7', fontFamily: 'var(--font-mono)' }}>
                    Media: {trace.media_attached}
                  </span>
                )}
              </div>
              <pre className="json-box" style={{ maxHeight: '130px', fontSize: '0.72rem', padding: '8px', whiteSpace: 'pre-wrap' }}>
                {trace.prompt || 'No Gemini API prompt sent (operated in Local Deterministic Fallback mode).'}
              </pre>
            </div>

            {/* 3. Raw Gemini Response vs 4. Processed Agent Output */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '0.7rem', fontWeight: 700, color: '#a855f7', textTransform: 'uppercase', marginBottom: '4px' }}>
                  <Sparkles size={12} />
                  3. Raw Gemini Response
                </div>
                <pre className="json-box" style={{ maxHeight: '160px', fontSize: '0.72rem', padding: '8px', whiteSpace: 'pre-wrap' }}>
                  {trace.raw_response || 'No raw Gemini response (API failed or fallback used).'}
                </pre>
              </div>

              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '0.7rem', fontWeight: 700, color: '#10b981', textTransform: 'uppercase', marginBottom: '4px' }}>
                  <FileCode2 size={12} />
                  4. Processed Agent Output
                </div>
                <pre className="json-box" style={{ maxHeight: '160px', fontSize: '0.72rem', padding: '8px' }}>
                  {JSON.stringify(
                    {
                      status: agent.status,
                      mode: agent.mode,
                      confidence: agent.confidence,
                      summary: agent.summary,
                      extracted_facts: agent.extracted_facts,
                    },
                    null,
                    2
                  )}
                </pre>
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
