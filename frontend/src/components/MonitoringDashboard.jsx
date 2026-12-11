import React, { useState } from 'react';
import {
  Activity,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  Clock,
  BarChart3,
  ShieldAlert,
  TrendingUp,
  Trash2,
  Eye
} from 'lucide-react';

export default function MonitoringDashboard({
  pipelineData,
  executionHistory = [],
  onClearHistory,
  onInspectJSON
}) {
  const [selectedRunId, setSelectedRunId] = useState('latest');
  const [agentFilter, setAgentFilter] = useState('ALL');

  const historyList = executionHistory.length > 0
    ? executionHistory
    : (pipelineData ? [pipelineData] : []);

  const activeRun =
    selectedRunId === 'latest'
      ? (pipelineData || historyList[0] || null)
      : (historyList.find((r) => r.transaction_id === selectedRunId) || pipelineData || null);

  if (!activeRun || !activeRun.agents_output) {
    return (
      <div className="empty-engine-state">
        <BarChart3 size={40} color="#10b981" style={{ marginBottom: '12px', opacity: 0.8 }} />
        <h3 style={{ color: 'var(--text-primary)', fontSize: '1rem', marginBottom: '6px' }}>
          AI Agent Monitoring Dashboard Ready
        </h3>
        <p style={{ maxWidth: '420px', fontSize: '0.8rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
          Run a verification claim from the left panel to populate real-time agent performance cards,
          confidence &amp; latency charts, API success/failure metrics, and reliability monitoring.
        </p>
      </div>
    );
  }

  const allAgents = activeRun.agents_output || [];
  const filteredAgents = allAgents.filter((a) =>
    agentFilter === 'ALL' ? true : a.agent_name === agentFilter
  );

  const getApiStatus = (agent) =>
    agent.gemini_trace?.api_status ||
    (agent.mode === 'LIVE API' ? 'Success' : agent.status === 'ERROR' ? 'Failed' : 'Fallback');

  const totalActive = filteredAgents.length;
  const successCount = filteredAgents.filter((a) => getApiStatus(a) === 'Success').length;
  const failedCount = filteredAgents.filter((a) => getApiStatus(a) === 'Failed').length;
  const fallbackCount = filteredAgents.filter((a) => getApiStatus(a) === 'Fallback').length;
  const avgConfidence = totalActive
    ? filteredAgents.reduce((sum, a) => sum + (Number(a.confidence) || 0), 0) / totalActive
    : 0;
  const avgTimeMs = totalActive
    ? filteredAgents.reduce((sum, a) => sum + (Number(a.execution_time_ms) || 0), 0) / totalActive
    : 0;
  const maxTimeMs = Math.max(1, ...filteredAgents.map((a) => Number(a.execution_time_ms) || 0));

  const verification = activeRun.verification || { matches_count: 0, mismatches_count: 0, total_comparisons: 0, comparisons: [], divergence_score: 0 };
  const decision = activeRun.decision || { decision: 'N/A', decision_badge_color: '#6366f1' };

  // Majority item across agents to determine agent alignment with consensus
  const itemCounts = {};
  allAgents.forEach((a) => {
    const val = String(a.extracted_facts?.item_name || 'N/A').trim().toLowerCase();
    itemCounts[val] = (itemCounts[val] || 0) + 1;
  });
  const majorityItem = Object.entries(itemCounts).sort((a, b) => b[1] - a[1])[0]?.[0] || '';

  const highConfAgents = filteredAgents.filter((a) => a.confidence >= 0.85);
  const lowConfAgents = filteredAgents.filter((a) => a.confidence < 0.70);
  const conflicts = (verification.comparisons || []).filter((c) => !c.is_match);

  // History trend (oldest -> newest, up to 10 runs)
  const trendRuns = [...historyList].slice(0, 10).reverse();

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
      {/* Filter & Execution Bar */}
      <div
        className="glass-panel"
        style={{
          padding: '10px 14px',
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
            Run:
          </span>
          <select
            className="form-select"
            style={{ padding: '5px 10px', fontSize: '0.74rem', width: 'auto' }}
            value={selectedRunId}
            onChange={(e) => setSelectedRunId(e.target.value)}
          >
            <option value="latest">Latest ({activeRun.transaction_id})</option>
            {historyList.map((run) => (
              <option key={run.transaction_id} value={run.transaction_id}>
                {run.transaction_id} • {run.decision?.decision || 'N/A'}
              </option>
            ))}
          </select>

          {executionHistory.length > 0 && onClearHistory && (
            <button
              type="button"
              className="scenario-btn"
              style={{ padding: '4px 8px', fontSize: '0.7rem', color: '#ef4444' }}
              onClick={onClearHistory}
              title="Clear stored execution history"
            >
              <Trash2 size={12} />
              Clear History
            </button>
          )}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '5px', flexWrap: 'wrap' }}>
          {['ALL', 'TextAgent', 'VisionAgent', 'DocumentAgent', 'AudioAgent'].map((name) => (
            <button
              key={name}
              type="button"
              className={`scenario-btn ${agentFilter === name ? 'active' : ''}`}
              style={{ padding: '4px 8px', fontSize: '0.7rem' }}
              onClick={() => setAgentFilter(name)}
            >
              {name === 'ALL' ? 'All' : name.replace('Agent', '')}
            </button>
          ))}
        </div>
      </div>

      {/* 1. Agent Performance Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, minmax(0, 1fr))', gap: '8px' }}>
        <div className="glass-panel" style={{ padding: '10px', boxShadow: 'none' }}>
          <div style={{ fontSize: '0.66rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Active Agents</div>
          <div style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--text-primary)', marginTop: '2px' }}>{totalActive}</div>
        </div>
        <div className="glass-panel" style={{ padding: '10px', boxShadow: 'none' }}>
          <div style={{ fontSize: '0.66rem', color: '#10b981', textTransform: 'uppercase', fontWeight: 700 }}>Gemini Success</div>
          <div style={{ fontSize: '1.25rem', fontWeight: 800, color: '#10b981', marginTop: '2px' }}>{successCount}</div>
        </div>
        <div className="glass-panel" style={{ padding: '10px', boxShadow: 'none' }}>
          <div style={{ fontSize: '0.66rem', color: '#ef4444', textTransform: 'uppercase', fontWeight: 700 }}>API Failed</div>
          <div style={{ fontSize: '1.25rem', fontWeight: 800, color: '#ef4444', marginTop: '2px' }}>
            {failedCount}
            <span style={{ fontSize: '0.68rem', color: '#f59e0b', fontWeight: 600, marginLeft: '4px' }}>
              ({fallbackCount} fb)
            </span>
          </div>
        </div>
        <div className="glass-panel" style={{ padding: '10px', boxShadow: 'none' }}>
          <div style={{ fontSize: '0.66rem', color: '#6366f1', textTransform: 'uppercase', fontWeight: 700 }}>Avg Confidence</div>
          <div style={{ fontSize: '1.25rem', fontWeight: 800, color: '#6366f1', marginTop: '2px' }}>{(avgConfidence * 100).toFixed(0)}%</div>
        </div>
        <div className="glass-panel" style={{ padding: '10px', boxShadow: 'none' }}>
          <div style={{ fontSize: '0.66rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Avg Time</div>
          <div style={{ fontSize: '1.15rem', fontWeight: 800, color: 'var(--text-primary)', marginTop: '2px' }}>{avgTimeMs.toFixed(0)} ms</div>
        </div>
      </div>

      {/* 2. Agent Performance Table */}
      <div className="glass-panel" style={{ padding: '12px 14px', boxShadow: 'none', overflowX: 'auto' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
          <span style={{ fontSize: '0.76rem', fontWeight: 700, color: 'var(--text-primary)', textTransform: 'uppercase' }}>
            Agent Performance Table
          </span>
          <span style={{ fontSize: '0.68rem', color: 'var(--text-muted)' }}>
            Ground-Truth Correctness: <strong style={{ color: '#f59e0b' }}>Not verified</strong>
          </span>
        </div>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.76rem' }}>
          <thead>
            <tr style={{ borderBottom: '1px solid var(--border-subtle)', color: 'var(--text-muted)', textAlign: 'left' }}>
              <th style={{ padding: '6px 8px' }}>Agent</th>
              <th style={{ padding: '6px 8px' }}>Gemini Status</th>
              <th style={{ padding: '6px 8px' }}>Confidence</th>
              <th style={{ padding: '6px 8px' }}>Processing Time</th>
              <th style={{ padding: '6px 8px' }}>Result</th>
              <th style={{ padding: '6px 8px' }}>Correctness</th>
            </tr>
          </thead>
          <tbody>
            {filteredAgents.map((agent) => {
              const apiStatus = getApiStatus(agent);
              const statusColor = apiStatus === 'Success' ? '#10b981' : apiStatus === 'Failed' ? '#ef4444' : '#f59e0b';
              return (
                <tr key={agent.agent_id} style={{ borderBottom: '1px solid var(--border-subtle)' }}>
                  <td style={{ padding: '7px 8px', fontWeight: 700, color: 'var(--text-primary)' }}>
                    {agent.agent_name.replace('Agent', '')}
                  </td>
                  <td style={{ padding: '7px 8px' }}>
                    <span style={{ color: statusColor, fontWeight: 700 }}>{apiStatus}</span>
                  </td>
                  <td style={{ padding: '7px 8px', fontFamily: 'var(--font-mono)', color: 'var(--text-primary)' }}>
                    {(agent.confidence * 100).toFixed(0)}%
                  </td>
                  <td style={{ padding: '7px 8px', fontFamily: 'var(--font-mono)', color: 'var(--text-secondary)' }}>
                    {agent.execution_time_ms} ms
                  </td>
                  <td style={{ padding: '7px 8px', color: 'var(--text-primary)' }}>
                    {agent.extracted_facts?.item_name || 'N/A'}
                    {agent.extracted_facts?.damage ? ` (${agent.extracted_facts.damage})` : ''}
                  </td>
                  <td style={{ padding: '7px 8px', color: 'var(--text-muted)', fontStyle: 'italic' }}>
                    Not verified
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* 3. Graphs & Charts Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
        {/* Confidence Comparison Chart */}
        <div className="glass-panel" style={{ padding: '12px', boxShadow: 'none' }}>
          <div style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '10px' }}>
            Confidence Score Comparison
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {filteredAgents.map((a) => (
              <div key={a.agent_id}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.72rem', marginBottom: '3px' }}>
                  <span style={{ color: 'var(--text-secondary)' }}>{a.agent_name.replace('Agent', '')}</span>
                  <span style={{ fontWeight: 700, color: 'var(--text-primary)' }}>{(a.confidence * 100).toFixed(0)}%</span>
                </div>
                <div style={{ height: '7px', borderRadius: '999px', background: 'var(--bg-subtle)', overflow: 'hidden' }}>
                  <div
                    style={{
                      width: `${Math.min(100, Math.max(0, a.confidence * 100))}%`,
                      height: '100%',
                      background: a.confidence >= 0.85 ? '#10b981' : a.confidence >= 0.7 ? '#6366f1' : '#ef4444',
                      borderRadius: '999px'
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Processing Time Comparison Chart */}
        <div className="glass-panel" style={{ padding: '12px', boxShadow: 'none' }}>
          <div style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '10px' }}>
            Processing Time Comparison (ms)
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {filteredAgents.map((a) => (
              <div key={a.agent_id}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.72rem', marginBottom: '3px' }}>
                  <span style={{ color: 'var(--text-secondary)' }}>{a.agent_name.replace('Agent', '')}</span>
                  <span style={{ fontWeight: 700, color: 'var(--text-primary)', fontFamily: 'var(--font-mono)' }}>{a.execution_time_ms} ms</span>
                </div>
                <div style={{ height: '7px', borderRadius: '999px', background: 'var(--bg-subtle)', overflow: 'hidden' }}>
                  <div
                    style={{
                      width: `${Math.min(100, (a.execution_time_ms / maxTimeMs) * 100)}%`,
                      height: '100%',
                      background: '#a855f7',
                      borderRadius: '999px'
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Gemini API Success vs Failure vs Fallback */}
        <div className="glass-panel" style={{ padding: '12px', boxShadow: 'none' }}>
          <div style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px' }}>
            Gemini API Success vs Failure
          </div>
          <div style={{ display: 'flex', height: '14px', borderRadius: '999px', overflow: 'hidden', background: 'var(--bg-subtle)', marginBottom: '10px' }}>
            {successCount > 0 && <div style={{ width: `${(successCount / totalActive) * 100}%`, background: '#10b981' }} />}
            {fallbackCount > 0 && <div style={{ width: `${(fallbackCount / totalActive) * 100}%`, background: '#f59e0b' }} />}
            {failedCount > 0 && <div style={{ width: `${(failedCount / totalActive) * 100}%`, background: '#ef4444' }} />}
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.71rem' }}>
            <span style={{ color: '#10b981', fontWeight: 600 }}>Success: {successCount}</span>
            <span style={{ color: '#f59e0b', fontWeight: 600 }}>Fallback: {fallbackCount}</span>
            <span style={{ color: '#ef4444', fontWeight: 600 }}>Failed: {failedCount}</span>
          </div>
        </div>

        {/* Verification Agreement / Disagreement */}
        <div className="glass-panel" style={{ padding: '12px', boxShadow: 'none' }}>
          <div style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px' }}>
            Cross-Modal Agreement vs Disagreement
          </div>
          <div style={{ display: 'flex', height: '14px', borderRadius: '999px', overflow: 'hidden', background: 'var(--bg-subtle)', marginBottom: '10px' }}>
            {verification.total_comparisons > 0 && (
              <>
                <div style={{ width: `${(verification.matches_count / verification.total_comparisons) * 100}%`, background: '#10b981' }} />
                <div style={{ width: `${(verification.mismatches_count / verification.total_comparisons) * 100}%`, background: '#ef4444' }} />
              </>
            )}
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.71rem' }}>
            <span style={{ color: '#10b981', fontWeight: 600 }}>Matches: {verification.matches_count}</span>
            <span style={{ color: '#ef4444', fontWeight: 600 }}>Mismatches: {verification.mismatches_count}</span>
            <span style={{ color: 'var(--text-secondary)' }}>Divergence: {verification.divergence_score.toFixed(3)}</span>
          </div>
        </div>
      </div>

      {/* 4. Execution History & Confidence Trend Chart */}
      <div className="glass-panel" style={{ padding: '12px 14px', boxShadow: 'none' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <TrendingUp size={15} color="#6366f1" />
            <span style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--text-primary)' }}>
              Execution History &amp; Average Confidence Trend ({trendRuns.length} runs)
            </span>
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'flex-end', gap: '8px', height: '68px', paddingTop: '6px' }}>
          {trendRuns.map((run) => {
            const runAgents = run.agents_output || [];
            const runAvg = runAgents.length
              ? runAgents.reduce((s, a) => s + (a.confidence || 0), 0) / runAgents.length
              : 0;
            const isSelected = run.transaction_id === activeRun.transaction_id;
            return (
              <div
                key={run.transaction_id}
                onClick={() => setSelectedRunId(run.transaction_id)}
                title={`${run.transaction_id}: Avg Conf ${(runAvg * 100).toFixed(0)}%, Decision: ${run.decision?.decision}`}
                style={{
                  flex: 1,
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  cursor: 'pointer',
                  gap: '3px'
                }}
              >
                <span style={{ fontSize: '0.64rem', color: 'var(--text-muted)' }}>{(runAvg * 100).toFixed(0)}%</span>
                <div
                  style={{
                    width: '100%',
                    maxWidth: '34px',
                    height: `${Math.max(8, runAvg * 42)}px`,
                    borderRadius: '4px 4px 0 0',
                    background: isSelected ? '#6366f1' : 'rgba(99, 102, 241, 0.45)',
                    border: isSelected ? '1px solid #a855f7' : 'none'
                  }}
                />
              </div>
            );
          })}
        </div>
      </div>

      {/* 5. Reliability Monitoring */}
      <div className="glass-panel" style={{ padding: '12px 14px', boxShadow: 'none', display: 'flex', flexDirection: 'column', gap: '10px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <ShieldAlert size={15} color="#f59e0b" />
          <span style={{ fontSize: '0.76rem', fontWeight: 700, color: 'var(--text-primary)', textTransform: 'uppercase' }}>
            Reliability Monitoring (Confidence ≠ Consistency ≠ Correctness)
          </span>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '8px', fontSize: '0.73rem' }}>
          <div style={{ padding: '8px', borderRadius: '8px', background: 'var(--bg-subtle)', border: '1px solid var(--border-subtle)' }}>
            <strong style={{ color: '#6366f1' }}>Confidence</strong>
            <div style={{ color: 'var(--text-secondary)', marginTop: '2px' }}>
              High (≥85%): {highConfAgents.length} • Low (&lt;70%): {lowConfAgents.length}
            </div>
          </div>
          <div style={{ padding: '8px', borderRadius: '8px', background: 'var(--bg-subtle)', border: '1px solid var(--border-subtle)' }}>
            <strong style={{ color: conflicts.length > 0 ? '#ef4444' : '#10b981' }}>Consistency</strong>
            <div style={{ color: 'var(--text-secondary)', marginTop: '2px' }}>
              {conflicts.length > 0 ? `${conflicts.length} pairwise conflict(s) detected` : 'Full cross-agent consensus'}
            </div>
          </div>
          <div style={{ padding: '8px', borderRadius: '8px', background: 'var(--bg-subtle)', border: '1px solid var(--border-subtle)' }}>
            <strong style={{ color: '#f59e0b' }}>Correctness</strong>
            <div style={{ color: 'var(--text-secondary)', marginTop: '2px' }}>
              Not verified (no ground-truth label)
            </div>
          </div>
        </div>

        {/* Agent Agreement with Consensus & Final Decision */}
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
          {filteredAgents.map((a) => {
            const item = String(a.extracted_facts?.item_name || '').trim().toLowerCase();
            const agrees = item === majorityItem && a.status !== 'ERROR';
            return (
              <span
                key={a.agent_id}
                className="glow-pill"
                style={{
                  background: agrees ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.12)',
                  color: agrees ? '#10b981' : '#ef4444',
                  border: `1px solid ${agrees ? 'rgba(16, 185, 129, 0.3)' : 'rgba(239, 68, 68, 0.35)'}`
                }}
              >
                {agrees ? <CheckCircle2 size={11} /> : <XCircle size={11} />}
                {a.agent_name.replace('Agent', '')}: {agrees ? 'Agrees with consensus' : 'Conflicts with consensus'}
              </span>
            );
          })}
        </div>

        {conflicts.length > 0 && (
          <div style={{ fontSize: '0.73rem', color: '#ef4444', background: 'rgba(239, 68, 68, 0.08)', padding: '8px 10px', borderRadius: '8px' }}>
            <strong>Highlighted Conflicts ({decision.decision}):</strong>{' '}
            {conflicts.map((c) => `${c.agent_a} (${c.val_a}) vs ${c.agent_b} (${c.val_b})`).join(' • ')}
          </div>
        )}

        {onInspectJSON && (
          <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
            <button
              type="button"
              className="inspect-json-btn"
              style={{ width: 'auto', padding: '5px 12px' }}
              onClick={() => onInspectJSON(`Execution ${activeRun.transaction_id}`, activeRun)}
            >
              <Eye size={13} />
              Inspect Full Execution JSON
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
