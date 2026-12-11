import React, { useState } from 'react';
import { 
  Cpu, 
  CheckCircle, 
  XCircle, 
  AlertTriangle, 
  Code2, 
  GitBranch, 
  Layers, 
  Scale, 
  FileSearch, 
  FileText, 
  Eye, 
  Mic, 
  Type,
  ExternalLink,
  ChevronRight,
  Terminal,
  BarChart3
} from 'lucide-react';
import GeminiOutputViewer from './GeminiOutputViewer';
import MonitoringDashboard from './MonitoringDashboard';

export default function AgentDashboard({ 
  pipelineData, 
  executionHistory = [],
  onClearHistory,
  isLoading, 
  onInspectNode,
  onInspectJSON 
}) {
  const [activeTab, setActiveTab] = useState('pipeline'); // 'pipeline' | 'dag' | 'gemini' | 'monitoring'

  const renderTabBar = () => (
    <div style={{ display: 'flex', background: 'var(--bg-subtle)', padding: '3px', borderRadius: '8px', border: '1px solid var(--border-subtle)', flexWrap: 'wrap', gap: '3px' }}>
      <button
        type="button"
        className="scenario-btn"
        style={{
          padding: '4px 10px',
          fontSize: '0.7rem',
          background: activeTab === 'pipeline' ? '#6366f1' : 'transparent',
          color: activeTab === 'pipeline' ? '#fff' : 'var(--text-secondary)'
        }}
        onClick={() => setActiveTab('pipeline')}
      >
        Pipeline Flow
      </button>
      <button
        type="button"
        className="scenario-btn"
        style={{
          padding: '4px 10px',
          fontSize: '0.7rem',
          background: activeTab === 'dag' ? '#6366f1' : 'transparent',
          color: activeTab === 'dag' ? '#fff' : 'var(--text-secondary)'
        }}
        onClick={() => setActiveTab('dag')}
      >
        Causal DAG
      </button>
      <button
        type="button"
        className="scenario-btn"
        style={{
          padding: '4px 10px',
          fontSize: '0.7rem',
          background: activeTab === 'gemini' ? '#a855f7' : 'transparent',
          color: activeTab === 'gemini' ? '#fff' : 'var(--text-secondary)'
        }}
        onClick={() => setActiveTab('gemini')}
      >
        <Terminal size={12} />
        View Gemini Outputs
      </button>
      <button
        type="button"
        className="scenario-btn"
        style={{
          padding: '4px 10px',
          fontSize: '0.7rem',
          background: activeTab === 'monitoring' ? '#10b981' : 'transparent',
          color: activeTab === 'monitoring' ? '#fff' : 'var(--text-secondary)'
        }}
        onClick={() => setActiveTab('monitoring')}
      >
        <BarChart3 size={12} />
        Monitoring Dashboard
      </button>
    </div>
  );

  // If no execution yet (but still allow viewing Monitoring / Gemini Outputs if history exists)
  if (!pipelineData && !isLoading) {
    return (
      <div className="engine-container">
        <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: '-6px' }}>
          {renderTabBar()}
        </div>

        {activeTab === 'gemini' ? (
          <GeminiOutputViewer pipelineData={null} executionHistory={executionHistory} />
        ) : activeTab === 'monitoring' ? (
          <MonitoringDashboard
            pipelineData={null}
            executionHistory={executionHistory}
            onClearHistory={onClearHistory}
            onInspectJSON={onInspectJSON}
          />
        ) : (
        <div className="empty-engine-state">
          <Cpu size={48} color="#6366f1" style={{ marginBottom: '16px', opacity: 0.8 }} />
          <h3 style={{ color: 'var(--text-primary)', fontSize: '1.1rem', marginBottom: '8px' }}>
            Domain-Agnostic Multi-Agent Orchestrator Ready
          </h3>
          <p style={{ maxWidth: '440px', fontSize: '0.82rem', lineHeight: '1.5', color: 'var(--text-secondary)' }}>
            Submit a return request from the left panel to trigger live asynchronous agent execution, 
            6-way pairwise cross-modal verification, confidence-weighted divergence computation, 
            and causal DAG lineage.
          </p>
          <div style={{ marginTop: '20px', display: 'flex', gap: '8px' }}>
            <span className="glow-pill" style={{ background: 'rgba(99, 102, 241, 0.1)', color: '#6366f1', border: '1px solid rgba(99, 102, 241, 0.3)' }}>
              AsyncIO Parallel Execution
            </span>
            <span className="glow-pill" style={{ background: 'rgba(16, 185, 129, 0.1)', color: '#10b981', border: '1px solid rgba(16, 185, 129, 0.3)' }}>
              C(4,2) = 6 Pairwise Tests
            </span>
            <span className="glow-pill" style={{ background: 'rgba(245, 158, 11, 0.1)', color: '#f59e0b', border: '1px solid rgba(245, 158, 11, 0.3)' }}>
              Dynamic Divergence
            </span>
          </div>
        </div>
        )}
      </div>
    );
  }

  // During active loading state
  if (isLoading) {
    return (
      <div className="engine-container">
        <div className="empty-engine-state" style={{ borderColor: '#6366f1' }}>
          <div className="loading-spinner" style={{ width: '40px', height: '40px', borderWidth: '3px', marginBottom: '16px' }} />
          <h3 style={{ color: 'var(--text-primary)', fontSize: '1.05rem', marginBottom: '6px' }}>
            Executing Multi-Agent Pipeline...
          </h3>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
            Spawning 4 independent agents in parallel via Python asyncio.gather()
          </p>
        </div>
      </div>
    );
  }

  const { agents_output, verification, decision, lineage, transaction_id } = pipelineData;

  const getModalityIcon = (modality) => {
    switch (modality) {
      case 'text': return <Type size={14} color="#60a5fa" />;
      case 'vision': return <Eye size={14} color="#f43f5e" />;
      case 'document': return <FileText size={14} color="#10b981" />;
      case 'audio': return <Mic size={14} color="#a855f7" />;
      default: return <Layers size={14} color="#6366f1" />;
    }
  };

  return (
    <div className="engine-container">
      {/* Engine Status Sub-Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '-8px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ 
            width: '8px', 
            height: '8px', 
            borderRadius: '50%', 
            background: '#10b981', 
            boxShadow: '0 0 8px #10b981' 
          }} />
          <span style={{ fontSize: '0.74rem', color: '#10b981', fontWeight: 700, letterSpacing: '0.04em' }}>
            PIPELINE EXECUTION COMPLETE
          </span>
          <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>•</span>
          <span style={{ fontSize: '0.7rem', color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)' }}>
            {transaction_id}
          </span>
        </div>

        {/* View Switcher */}
        {renderTabBar()}
      </div>

      {activeTab === 'gemini' ? (
        <GeminiOutputViewer pipelineData={pipelineData} executionHistory={executionHistory} />
      ) : activeTab === 'monitoring' ? (
        <MonitoringDashboard
          pipelineData={pipelineData}
          executionHistory={executionHistory}
          onClearHistory={onClearHistory}
          onInspectJSON={onInspectJSON}
        />
      ) : activeTab === 'pipeline' ? (
        <>
          {/* STAGE 1: FOUR INDEPENDENT AGENTS (PARALLEL EXECUTION) */}
          <div className="stage-section">
            <div className="stage-title-bar">
              <div className="stage-title">
                <Cpu size={16} color="#6366f1" />
                Stage 1: Four Independent Agents
              </div>
              <span className="glow-pill" style={{ background: 'rgba(16, 185, 129, 0.12)', color: '#10b981' }}>
                ✓ 4 Agents Executed Independently (asyncio.gather)
              </span>
            </div>

            <div className="agents-grid">
              {agents_output.map((agent) => {
                const confPercent = Math.round(agent.confidence * 100);
                const isMismatchAgent = agent.extracted_facts.item_name !== 'Leather Jacket';

                return (
                  <div 
                    key={agent.agent_id} 
                    className="agent-card"
                    style={{
                      borderColor: isMismatchAgent ? 'rgba(239, 68, 68, 0.4)' : 'var(--border-subtle)'
                    }}
                  >
                    <div className="agent-card-header">
                      <div className="agent-name-box">
                        {getModalityIcon(agent.modality)}
                        <span className="agent-name">{agent.agent_name}</span>
                        <span className="agent-modality-badge">{agent.modality}</span>
                      </div>
                      <div 
                        className="confidence-chip"
                        style={{
                          background: confPercent >= 90 ? 'rgba(16, 185, 129, 0.15)' : 'rgba(99, 102, 241, 0.15)',
                          color: confPercent >= 90 ? '#10b981' : '#818cf8'
                        }}
                      >
                        ✓ {confPercent}%
                      </div>
                    </div>

                    <div className="agent-facts">
                      <div className="fact-row">
                        <span className="fact-label">Identified Item:</span>
                        <span className={`fact-val ${isMismatchAgent ? 'alert-val' : ''}`}>
                          {agent.extracted_facts.item_name}
                        </span>
                      </div>
                      {agent.extracted_facts.damage && (
                        <div className="fact-row">
                          <span className="fact-label">Damage Assessment:</span>
                          <span className="fact-val">{agent.extracted_facts.damage}</span>
                        </div>
                      )}

                      <div className="fact-row">
                        <span className="fact-label">Latency:</span>
                        <span style={{ color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                          {agent.execution_time_ms} ms
                        </span>
                      </div>
                    </div>


                    <button 
                      type="button"
                      className="inspect-json-btn"
                      onClick={() => onInspectJSON(agent.agent_name, agent)}
                    >
                      <Code2 size={13} />
                      Inspect Raw JSON
                    </button>
                  </div>
                );
              })}
            </div>
          </div>

          {/* STAGE 2: CROSS-MODAL VERIFIER (6 PAIRWISE COMPARISONS) */}
          <div className="stage-section">
            <div className="stage-title-bar">
              <div className="stage-title">
                <Scale size={16} color="#6366f1" />
                Stage 2: Cross-Modal Verifier
              </div>
              <span className="stage-badge">
                C(4,2) = 6 Pairwise Tests • {verification.mismatches_count} Conflicts
              </span>
            </div>

            <div className="verification-matrix">
              {verification.comparisons.map((pair, idx) => (
                <div 
                  key={idx} 
                  className={`pairwise-card ${pair.is_match ? 'is-match' : 'is-mismatch'}`}
                >
                  <div className="pair-agents">
                    <span style={{ color: 'var(--text-primary)' }}>{pair.agent_a}</span>
                    <span style={{ color: 'var(--text-muted)' }}>↔</span>
                    <span style={{ color: 'var(--text-primary)' }}>{pair.agent_b}</span>
                  </div>

                  <div className="pair-values">
                    <span className="val-tag">{pair.val_a}</span>
                    <span style={{ color: 'var(--text-muted)' }}>vs</span>
                    <span className={`val-tag ${!pair.is_match ? 'mismatch' : ''}`}>
                      {pair.val_b}
                    </span>
                  </div>

                  <div className="pair-math">
                    {pair.is_match ? (
                      <span>Match (Penalty: 0.000)</span>
                    ) : (
                      <span style={{ color: '#ef4444', fontWeight: 600 }}>
                        {pair.confidence_a.toFixed(2)} × {pair.confidence_b.toFixed(2)} = {pair.conflict_penalty.toFixed(3)} Penalty
                      </span>
                    )}
                  </div>

                  <div className={`match-badge ${pair.is_match ? 'match' : 'mismatch'}`}>
                    {pair.is_match ? (
                      <>
                        <CheckCircle size={12} />
                        MATCH
                      </>
                    ) : (
                      <>
                        <XCircle size={12} />
                        MISMATCH
                      </>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* STAGE 3: CONFIDENCE-WEIGHTED DIVERGENCE SCORE */}
          <div className="stage-section">
            <div className="stage-title-bar">
              <div className="stage-title">
                <Scale size={16} color="#6366f1" />
                Stage 3: Confidence-Weighted Divergence Calculation
              </div>
              <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                D = Σ(Mismatched c_i·c_j) / Σ(Total c_i·c_j)
              </span>
            </div>

            <div className="divergence-card">
              <div className="divergence-header">
                <div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                    Calculated Divergence Score (D)
                  </div>
                  <div 
                    className="divergence-score-big"
                    style={{
                      color: decision.divergence_score > 0.35 ? '#ef4444' : decision.divergence_score > 0.20 ? '#f59e0b' : '#10b981'
                    }}
                  >
                    {decision.divergence_score.toFixed(3)}
                    <span style={{ fontSize: '0.9rem', color: 'var(--text-muted)', marginLeft: '6px' }}>
                      ({(decision.divergence_score * 100).toFixed(1)}% Conflict)
                    </span>
                  </div>
                </div>

                <div style={{ textAlign: 'right', fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                  <div>Conflict Weight: <strong style={{ color: 'var(--text-primary)' }}>{verification.raw_conflict_weight.toFixed(3)}</strong></div>
                  <div>Total Potential: <strong style={{ color: 'var(--text-primary)' }}>{verification.total_potential_weight.toFixed(3)}</strong></div>
                </div>
              </div>

              {/* Visual Gauge Bar */}
              <div>
                <div className="gauge-track">
                  <div className="gauge-zone-green" title="Auto Approve (0.00 - 0.20)" />
                  <div className="gauge-zone-amber" title="Secondary Recheck (0.20 - 0.35)" />
                  <div className="gauge-zone-red" title="Escalate to Human (> 0.35)" />
                  <div 
                    className="gauge-indicator"
                    style={{ left: `${Math.min(decision.divergence_score * 100, 99)}%` }}
                  />
                </div>
                <div className="gauge-labels" style={{ marginTop: '6px' }}>
                  <span>0.00 (Perfect Match)</span>
                  <span style={{ color: '#10b981' }}>≤ 0.20 AUTO_APPROVE</span>
                  <span style={{ color: '#f59e0b' }}>0.35 RECHECK</span>
                  <span style={{ color: '#ef4444' }}>&gt; 0.35 ESCALATE</span>
                  <span>1.00</span>
                </div>
              </div>
            </div>
          </div>

          {/* STAGE 4: DECISION ENGINE DISPOSITION */}
          <div className="stage-section">
            <div className="stage-title-bar">
              <div className="stage-title">
                <FileSearch size={16} color="#6366f1" />
                Stage 4: Autonomous Decision Engine
              </div>
              <span className="stage-badge">Policy Matrix</span>
            </div>

            <div 
              className={`decision-banner ${
                decision.decision === 'ESCALATE_TO_HUMAN' ? 'escalate' : 
                decision.decision === 'SECONDARY_RECHECK' ? 'recheck' : 'approve'
              }`}
            >
              <div className="decision-text-box">
                <div className="decision-label">Calculated Pipeline Disposition</div>
                <div 
                  className="decision-state"
                  style={{ color: decision.decision_badge_color }}
                >
                  {decision.decision}
                </div>
              </div>

              <div>
                {decision.decision === 'ESCALATE_TO_HUMAN' && (
                  <AlertTriangle size={36} color="#ef4444" />
                )}
                {decision.decision === 'AUTO_APPROVE' && (
                  <CheckCircle size={36} color="#10b981" />
                )}
                {decision.decision === 'SECONDARY_RECHECK' && (
                  <Scale size={36} color="#f59e0b" />
                )}
              </div>
            </div>
          </div>

          {/* STAGE 5: DYNAMIC EXPLANATION (GENERATED FROM DETECTED MISMATCHES) */}
          <div className="stage-section">
            <div className="stage-title-bar">
              <div className="stage-title">
                <FileText size={16} color="#6366f1" />
                Stage 5: Generated Contradiction Explanation
              </div>
              <span style={{ fontSize: '0.68rem', color: 'var(--text-muted)' }}>
                Rule-Based Synthesis from Verification Graph
              </span>
            </div>

            <div className="explanation-card">
              <p style={{ marginBottom: '8px' }}>
                {decision.explanation}
              </p>

              {decision.contradictions_detected && decision.contradictions_detected.length > 0 && (
                <div style={{ marginTop: '8px', borderTop: '1px solid rgba(255, 255, 255, 0.08)', paddingTop: '8px' }}>
                  <span style={{ fontSize: '0.72rem', color: '#ef4444', fontWeight: 700, textTransform: 'uppercase' }}>
                    Active Contradictions Trace:
                  </span>
                  <ul style={{ paddingLeft: '18px', marginTop: '4px', fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
                    {decision.contradictions_detected.map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </div>
        </>
      ) : (
        /* STAGE 6 / CAUSAL LINEAGE DAG TAB */
        <div className="stage-section">
          <div className="stage-title-bar">
            <div className="stage-title">
              <GitBranch size={16} color="#6366f1" />
              Causal Lineage / Execution DAG
            </div>
            <span className="stage-badge">Click any node to inspect data</span>
          </div>

          <div className="dag-container">
            <div className="dag-flow">
              {/* Transaction Input Node */}
              <div 
                className="dag-node"
                onClick={() => onInspectNode(lineage.nodes.find(n => n.stage === 'INPUT'))}
              >
                <ShoppingBag size={14} color="#6366f1" />
                {lineage.nodes.find(n => n.stage === 'INPUT')?.label || 'Transaction Input'}
                <ChevronRight size={12} color="var(--text-muted)" />
              </div>

              <div className="dag-arrow">↓ parallel dispatch</div>

              {/* 4 Agent Nodes Row */}
              <div className="dag-row">
                {lineage.nodes.filter(n => n.stage === 'AGENT_EXECUTION').map(node => (
                  <div 
                    key={node.id} 
                    className="dag-node"
                    onClick={() => onInspectNode(node)}
                  >
                    {getModalityIcon(node.data.modality)}
                    {node.label}
                  </div>
                ))}
              </div>

              <div className="dag-arrow">↓ C(4,2) pairwise verification</div>

              {/* Verifier Node */}
              <div 
                className="dag-node"
                onClick={() => onInspectNode(lineage.nodes.find(n => n.stage === 'VERIFICATION'))}
              >
                <Scale size={14} color="#f59e0b" />
                {lineage.nodes.find(n => n.stage === 'VERIFICATION')?.label || 'Cross-Modal Verifier'}
                <ChevronRight size={12} color="var(--text-muted)" />
              </div>

              <div className="dag-arrow">↓ conflict penalty computation</div>

              {/* Divergence Node */}
              <div 
                className="dag-node"
                onClick={() => onInspectNode(lineage.nodes.find(n => n.stage === 'DIVERGENCE'))}
              >
                <Layers size={14} color="#06b6d4" />
                {lineage.nodes.find(n => n.stage === 'DIVERGENCE')?.label || 'Divergence Score'}
                <ChevronRight size={12} color="var(--text-muted)" />
              </div>

              <div className="dag-arrow">↓ threshold evaluation</div>

              {/* Decision Engine Node */}
              <div 
                className="dag-node"
                style={{
                  borderColor: decision.decision_badge_color,
                  boxShadow: `0 0 10px ${decision.decision_badge_color}33`
                }}
                onClick={() => onInspectNode(lineage.nodes.find(n => n.stage === 'DECISION'))}
              >
                <FileSearch size={14} color={decision.decision_badge_color} />
                <strong>{lineage.nodes.find(n => n.stage === 'DECISION')?.label || 'Decision Engine'}</strong>
                <ExternalLink size={12} />
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
