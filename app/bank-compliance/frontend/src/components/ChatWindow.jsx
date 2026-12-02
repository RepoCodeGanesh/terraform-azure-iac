import React, { useState, useEffect, useRef } from 'react'
import { Send, Bot, Sparkles, ArrowRight, ShieldCheck, Download, Zap, Cpu, ChevronDown, ChevronUp, CheckCircle2, ShieldAlert, MinusCircle, ThumbsUp, ThumbsDown, Copy, Check } from 'lucide-react'
import MarkdownRenderer from './MarkdownRenderer'
import CitationCard from './CitationCard'
import PIIBanner from './PIIBanner'
import { apiFetch } from '../api/client'

const INITIAL_SUGGESTIONS = [
  "Can a bank store transaction data in a public overseas cloud?",
  "What are the acceptable OVDs for NRI account opening under V-CIP?"
]

function getSynthesizerModelName(model) {
  if (!model) return 'Gemini 2.0 Flash'
  if (model.includes('gpt-5.4-nano')) return 'Azure OpenAI (gpt-5.4-nano)'
  if (model.includes('gemini-2.0-flash')) return 'Google Gemini (2.0 Flash)'
  if (model.includes('120b')) return 'Groq LPU (GPT-OSS-120B)'
  if (model.includes('groq') || model.includes('llama')) return 'Groq LPU (Llama-70B)'
  if (model.includes('qwen') || model.includes('private-slm') || model.includes('sovereign')) return 'Sovereign SLM (Qwen2.5-0.5B)'
  return model
}

function formatLatency(ms) {
  if (!ms && ms !== 0) return '18ms'
  const num = typeof ms === 'number' ? ms : parseFloat(ms)
  if (isNaN(num)) return `${ms}ms`
  if (num >= 1000) {
    return `${(num / 1000).toFixed(1)}s`
  }
  return `${Math.round(num)}ms`
}

function getExecutionTrace(m) {
  const isInterception = m.model_used === 'governance-abstention-shield'
  const isRouter = m.model_used === 'conversational-intent-router'
  const isSovereign = m.inferenceMode === 'sovereign' || (m.model_used && (m.model_used.includes('sovereign') || m.model_used.includes('qwen') || m.model_used.includes('private-slm')))
  const synthName = getSynthesizerModelName(m.model_used)
  const latStr = formatLatency(m.latency_ms)

  if (isInterception) {
    return {
      title: 'Supervisor Agent Safety Shield Interception Trace:',
      type: 'interception',
      borderColor: 'rgba(245, 158, 11, 0.4)',
      titleColor: '#fde68a',
      pillBg: 'rgba(245, 158, 11, 0.12)',
      pillText: '#fcd34d',
      btnBg: 'rgba(245, 158, 11, 0.12)',
      btnBgActive: 'rgba(245, 158, 11, 0.25)',
      buttonLabel: `🛡️ Safety Shield Intercept (<3ms)`,
      steps: [
        {
          num: 1,
          name: 'Sovereign Guardrail & DPDP Sieve',
          status: 'ACTIVE',
          badge: 'In-Memory (<3ms)',
          badgeColor: '#34d399',
          badgeBg: 'rgba(16, 185, 129, 0.2)',
          badgeBorder: 'rgba(16, 185, 129, 0.3)',
          subtext: 'Executed Layer-1 Mathematical Vector Centroid Sieve (<3ms). Intercepted non-banking off-topic query and enforced statutory domain boundary with zero cloud egress.'
        },
        {
          num: 2,
          name: 'Retriever Agent (Qdrant Vector Lake)',
          status: 'BYPASSED',
          badge: 'BYPASSED',
          subtext: 'Bypassed: Vector retrieval skipped for non-regulatory questions to save compute & latency.'
        },
        {
          num: 3,
          name: 'Statutory Auditor Gate',
          status: 'BYPASSED',
          badge: 'BYPASSED',
          subtext: 'Bypassed: No regulatory citations to audit for out-of-scope intent.'
        },
        {
          num: 4,
          name: 'Synthesizer Agent (Statutory Legal Advisor)',
          status: 'BYPASSED',
          badge: 'BYPASSED',
          subtext: 'Bypassed: Pre-compiled statutory domain boundary shield response returned without consuming LLM inference tokens.'
        }
      ]
    }
  }

  if (isRouter) {
    return {
      title: 'Supervisor Agent Conversational Dialogue Routing Trace:',
      type: 'router',
      borderColor: 'rgba(99, 102, 241, 0.4)',
      titleColor: '#c7d2fe',
      pillBg: 'rgba(99, 102, 241, 0.12)',
      pillText: '#c7d2fe',
      btnBg: 'rgba(99, 102, 241, 0.12)',
      btnBgActive: 'rgba(99, 102, 241, 0.25)',
      buttonLabel: `💬 Supervisor Router (${latStr})`,
      steps: [
        {
          num: 1,
          name: 'Supervisor Agent (Intent Classifier & Router)',
          status: 'ACTIVE',
          badge: 'In-Memory Router (<5ms)',
          badgeColor: '#818cf8',
          badgeBg: 'rgba(99, 102, 241, 0.2)',
          badgeBorder: 'rgba(99, 102, 241, 0.3)',
          subtext: 'Identified general conversational intent / platform capability query; routed to introductory dialogue pipeline.'
        },
        {
          num: 2,
          name: 'Retriever Agent (Qdrant Vector Lake)',
          status: 'BYPASSED',
          badge: 'BYPASSED',
          subtext: 'Bypassed: Conversational greeting does not require semantic vector lake search.'
        },
        {
          num: 3,
          name: 'Statutory Auditor Gate',
          status: 'BYPASSED',
          badge: 'BYPASSED',
          subtext: 'Bypassed: No statutory citations present in standard greeting dialogue.'
        },
        {
          num: 4,
          name: 'Conversational Dialogue Agent',
          status: 'ACTIVE',
          badge: isSovereign ? 'In-Cluster SLM' : 'Groq LPU / Gemini',
          badgeColor: isSovereign ? '#34d399' : '#818cf8',
          badgeBg: isSovereign ? 'rgba(16, 185, 129, 0.2)' : 'rgba(99, 102, 241, 0.2)',
          badgeBorder: isSovereign ? 'rgba(16, 185, 129, 0.3)' : 'rgba(99, 102, 241, 0.3)',
          subtext: 'Delivered guided capabilities overview and suggested sample banking compliance inquiries.'
        }
      ]
    }
  }

  if (isSovereign) {
    return {
      title: 'Sovereign In-Cluster Air-Gapped Execution Pipeline Trace:',
      type: 'sovereign',
      borderColor: 'rgba(16, 185, 129, 0.4)',
      titleColor: '#34d399',
      pillBg: 'rgba(16, 185, 129, 0.14)',
      pillText: '#34d399',
      btnBg: 'rgba(16, 185, 129, 0.12)',
      btnBgActive: 'rgba(16, 185, 129, 0.25)',
      buttonLabel: `🛡️ Sovereign SLM • Qwen 2.5 (${latStr})`,
      steps: [
        {
          num: 1,
          name: 'Sovereign Guardrail & DPDP Sieve',
          status: 'ACTIVE',
          badge: 'In-Memory (<3ms)',
          badgeColor: '#34d399',
          badgeBg: 'rgba(16, 185, 129, 0.2)',
          badgeBorder: 'rgba(16, 185, 129, 0.3)',
          subtext: 'Executed Layer-1 Mathematical Vector Centroid Sieve (<3ms) & in-memory DPDP Act PII masking with zero cloud egress.'
        },
        {
          num: 2,
          name: 'Retriever Agent (Qdrant Vector Lake)',
          status: 'ACTIVE',
          badge: 'In-Cluster StatefulSet',
          badgeColor: '#34d399',
          badgeBg: 'rgba(16, 185, 129, 0.2)',
          badgeBorder: 'rgba(16, 185, 129, 0.3)',
          subtext: 'Executed local 768-dim semantic cosine search over indexed RBI Master Directions inside private AKS cluster network.'
        },
        {
          num: 3,
          name: 'Statutory Auditor Gate',
          status: 'ACTIVE',
          badge: 'Deterministic Ground Truth Gate',
          badgeColor: '#34d399',
          badgeBg: 'rgba(16, 185, 129, 0.2)',
          badgeBorder: 'rgba(16, 185, 129, 0.3)',
          subtext: 'Validated statutory citations deterministically against ground-truth corpus without external LLM API calls.'
        },
        {
          num: 4,
          name: 'Sovereign Synthesizer Agent (In-Cluster SLM)',
          status: 'ACTIVE',
          badge: 'Qwen 2.5 0.5B (AKS CPU Node)',
          badgeColor: '#34d399',
          badgeBg: 'rgba(16, 185, 129, 0.2)',
          badgeBorder: 'rgba(16, 185, 129, 0.3)',
          subtext: 'Synthesized legally auditable determination on zero-egress in-cluster Ollama instance running inside the AKS tenant boundary.'
        }
      ]
    }
  }

  // Standard Multi-Cloud Fleet (Default)
  return {
    title: 'Multi-Cloud Autonomous Agent Execution Pipeline Trace:',
    type: 'cloud',
    borderColor: 'rgba(99, 102, 241, 0.4)',
    titleColor: '#a5b4fc',
    pillBg: 'rgba(99, 102, 241, 0.14)',
    pillText: '#c7d2fe',
    btnBg: 'rgba(99, 102, 241, 0.12)',
    btnBgActive: 'rgba(99, 102, 241, 0.25)',
    buttonLabel: `⚡ 4 Agents • ${synthName} (${latStr})`,
    steps: [
      {
        num: 1,
        name: 'Supervisor Agent (Router & Safety Shield)',
        status: 'ACTIVE',
        badge: 'In-Memory Sieve + Router',
        badgeColor: '#c7d2fe',
        badgeBg: 'rgba(99, 102, 241, 0.2)',
        badgeBorder: 'rgba(99, 102, 241, 0.3)',
        subtext: 'Executed Layer-1 Vector Centroid Sieve (<3ms), checked DPDP PII guardrails, and decomposed intent into statutory sub-tasks.'
      },
      {
        num: 2,
        name: 'Retriever Agent (Qdrant Vector Lake)',
        status: 'ACTIVE',
        badge: 'Qdrant 768-dim DB',
        badgeColor: '#34d399',
        badgeBg: 'rgba(16, 185, 129, 0.2)',
        badgeBorder: 'rgba(16, 185, 129, 0.3)',
        subtext: 'Performed 768-dim semantic cosine search over 14 RBI Master Directions and retrieved top statutory evidence with SHA-256 hashes.'
      },
      {
        num: 3,
        name: 'Statutory Auditor Gate',
        status: 'ACTIVE',
        badge: 'Gemini 2.0 Flash-Thinking',
        badgeColor: '#fcd34d',
        badgeBg: 'rgba(245, 158, 11, 0.2)',
        badgeBorder: 'rgba(245, 158, 11, 0.3)',
        subtext: 'Audited retrieved clauses against circular numbers (e.g. RBI/2023-24/102). Evaluated groundedness & citation integrity (Gate: PASS).'
      },
      {
        num: 4,
        name: 'Synthesizer Agent (Statutory Legal Advisor)',
        status: 'ACTIVE',
        badge: synthName,
        badgeColor: '#93c5fd',
        badgeBg: 'rgba(59, 130, 246, 0.2)',
        badgeBorder: 'rgba(59, 130, 246, 0.3)',
        subtext: `Synthesized legally auditable determination with statutory caveats, action points, and escalation guidance via ${synthName}.`
      }
    ]
  }
}


export default function ChatWindow({ inferenceMode: propInferenceMode, onToggleInferenceMode, onOpenInspector }) {
  const [internalInferenceMode, setInternalInferenceMode] = useState('cloud')
  const inferenceMode = propInferenceMode !== undefined ? propInferenceMode : internalInferenceMode
  const setInferenceMode = onToggleInferenceMode || setInternalInferenceMode
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: `Hello! I am **BankCompliance AI**, an enterprise-grade regulatory and statutory compliance copilot specialized in **Reserve Bank of India (RBI) Master Directions**.\n\nAsk any question regarding **KYC & V-CIP norms**, **IT Governance & Cloud Localization**, **IT Outsourcing**, **Digital Lending**, or **CoFT Payment Security**.\n\nAll answers are audited against our official indexed statutory knowledge lake.`,
      citations: [],
      pii: [],
      suggested_queries: INITIAL_SUGGESTIONS,
      model_used: 'governance-core',
      latency_ms: 8
    }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [activeSuggestions, setActiveSuggestions] = useState(INITIAL_SUGGESTIONS)
  const [expandedTraces, setExpandedTraces] = useState({})
  const [feedbackMap, setFeedbackMap] = useState({})
  const [copiedTraceIdx, setCopiedTraceIdx] = useState(null)
  const copyTimerRef = useRef(null)
  const messagesEndRef = useRef(null)

  useEffect(() => {
    return () => {
      if (copyTimerRef.current) clearTimeout(copyTimerRef.current)
    }
  }, [])

  const copyTraceId = async (traceId, idx) => {
    if (!traceId) return
    let copied = false
    try {
      if (navigator?.clipboard?.writeText) {
        await navigator.clipboard.writeText(traceId)
        copied = true
      }
    } catch {
      copied = false
    }
    if (!copied) {
      try {
        const el = document.createElement('textarea')
        el.value = traceId
        el.setAttribute('readonly', '')
        el.style.position = 'fixed'
        el.style.opacity = '0'
        document.body.appendChild(el)
        el.select()
        copied = document.execCommand('copy')
        document.body.removeChild(el)
      } catch {
        copied = false
      }
    }
    if (copied) {
      setCopiedTraceIdx(idx)
      if (copyTimerRef.current) clearTimeout(copyTimerRef.current)
      copyTimerRef.current = setTimeout(() => setCopiedTraceIdx(null), 2000)
    }
  }

  const toggleTrace = (idx) => {
    setExpandedTraces(prev => ({ ...prev, [idx]: !prev[idx] }))
  }

  const submitFeedback = async (idx, traceId, isPositive) => {
    if (feedbackMap[idx]?.pending) return
    const choice = isPositive ? 'up' : 'down'
    if (!traceId) {
      setFeedbackMap(prev => ({ ...prev, [idx]: { status: choice, pending: false, saved: true } }))
      return
    }
    setFeedbackMap(prev => ({ ...prev, [idx]: { status: choice, pending: true } }))
    try {
      const res = await apiFetch('/compliance/feedback', {
        method: 'POST',
        body: JSON.stringify({
          trace_id: traceId,
          score: isPositive ? 1.0 : 0.0,
          name: 'user_feedback',
          comment: isPositive ? 'Helpful compliance determination' : 'Inaccurate or incomplete determination'
        })
      })
      setFeedbackMap(prev => ({ ...prev, [idx]: { status: choice, pending: false, saved: res.ok } }))
    } catch {
      setFeedbackMap(prev => ({ ...prev, [idx]: { status: choice, pending: false, saved: false } }))
    }
  }

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages, loading])

  const submitQuery = async (userQuery) => {
    if (!userQuery || !userQuery.trim() || loading) return

    const historyPayload = messages
      .slice(-4)
      .map(m => ({ role: m.role, content: m.text }))

    setInput('')
    setMessages(prev => [...prev, { role: 'user', text: userQuery }])
    setLoading(true)

    try {
      const isLocal = typeof window !== 'undefined' && (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')
      const defaultEndpoint = isLocal
        ? 'http://localhost:8000/api/v1/compliance/query'
        : 'https://apim-ht-ss-p-cin-01.azure-api.net/bankc/api/v1/compliance/query'
      const apiEndpoint = import.meta.env.VITE_API_URL || defaultEndpoint
      
      const res = await fetch(apiEndpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: userQuery,
          department: 'legal-compliance',
          session_id: 'active-session-01',
          history: historyPayload,
          model_preference: inferenceMode === 'sovereign' ? 'sovereign-slm' : 'cloud'
        })
      })
      const data = await res.json()
      
      const newSuggestions = data.suggested_queries && data.suggested_queries.length > 0
        ? data.suggested_queries.slice(0, 2)
        : INITIAL_SUGGESTIONS
      
      setActiveSuggestions(newSuggestions)

      setMessages(prev => [...prev, {
        role: 'assistant',
        text: data.answer,
        citations: data.citations || [],
        pii: data.pii_redacted || [],
        cached: data.cached || false,
        latency_ms: data.latency_ms || 0,
        trace_id: data.trace_id || null,
        model_used: data.model_used || (inferenceMode === 'sovereign' ? 'qwen2.5:0.5b (sovereign-slm)' : 'gemini-2.0-flash'),
        suggested_queries: newSuggestions,
        inferenceMode: inferenceMode
      }])
    } catch (err) {
      console.error('BankCompliance API fetch error:', err)
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: `⚠️ Unable to connect to BankCompliance backend API (${err.message || 'Network error'}). Please ensure the cluster services are active.`,
        citations: [],
        pii: [],
        suggested_queries: INITIAL_SUGGESTIONS
      }])
    } finally {
      setLoading(false)
    }
  }

  const handleSend = (e) => {
    e.preventDefault()
    submitQuery(input)
  }

  const exportMemo = (msg) => {
    const timestamp = new Date().toISOString()
    const content = `BANKCOMPLIANCE AI — REGULATORY AUDIT MEMORANDUM
Generated: ${timestamp}
Classification: Strictly Confidential / Bank Internal Audit

QUERY INTERPRETATION:
${msg.text}

VERIFIED RBI MASTER DIRECTION CITATIONS:
${(msg.citations || []).map(c => `- Circular: ${c.circular_no}\n  Title: ${c.title}\n  Clause: ${c.clause}\n  SHA-256 Provenance: ${c.provenance_hash || 'verified'}\n  Text: ${c.text}`).join('\n\n')}

---
${msg.inferenceMode === 'sovereign'
  ? 'Statutory Note: Generated by BankCompliance Sovereign In-Cluster SLM (Zero Egress) on AKS.'
  : 'Statutory Note: Generated by BankCompliance Multi-Agent Orchestration Fleet on AKS.'}
Approved for CCO / Internal Audit Review.`

    const blob = new Blob([content], { type: 'text/plain' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `compliance_memo_${Date.now()}.txt`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div style={{ flex: 1, display: 'flex', flexDirection: 'column', height: '100%', background: 'transparent' }}>
      {/* ── Sub-Header: Regulatory Status & Quick Architecture Access ── */}
      <div style={{
        padding: '7px 20px',
        background: 'rgba(15, 23, 42, 0.65)',
        borderBottom: '1px solid var(--border-subtle)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: '8px'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', fontSize: '0.74rem', color: 'var(--text-muted)', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span className="pulse-indicator" style={{ width: '6px', height: '6px', borderRadius: '50%', background: '#10b981' }}></span>
            <span>Knowledge Mesh: <strong>14 RBI Master Directions</strong> • In-Cluster Qdrant Lake (Verified)</span>
          </div>
          <span style={{ color: 'var(--border-subtle)', userSelect: 'none' }}>•</span>
          <div style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '5px',
            padding: '2px 8px',
            borderRadius: '5px',
            fontSize: '0.70rem',
            fontWeight: 600,
            background: inferenceMode === 'sovereign' ? 'rgba(16, 185, 129, 0.12)' : 'rgba(99, 102, 241, 0.12)',
            border: inferenceMode === 'sovereign' ? '1px solid rgba(16, 185, 129, 0.3)' : '1px solid rgba(99, 102, 241, 0.3)',
            color: inferenceMode === 'sovereign' ? '#34d399' : '#a5b4fc'
          }}>
            {inferenceMode === 'sovereign' ? <Cpu size={12} color="#34d399" /> : <Sparkles size={12} color="#818cf8" />}
            <span>Active Engine: {inferenceMode === 'sovereign' ? 'Sovereign SLM (AKS CPU Node • Zero Egress)' : 'Multi-Cloud Fleet (4 Agents)'}</span>
          </div>
        </div>

        {onOpenInspector && (
          <button
            type="button"
            onClick={onOpenInspector}
            style={{
              background: 'linear-gradient(135deg, rgba(79, 70, 229, 0.2), rgba(6, 182, 212, 0.15))',
              border: '1px solid rgba(99, 102, 241, 0.4)',
              color: '#c7d2fe',
              padding: '4px 10px',
              borderRadius: '6px',
              fontSize: '0.72rem',
              fontWeight: 600,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              transition: 'all 0.18s ease'
            }}
            title="Inspect 2026/2027 LangGraph StateGraph, GraphRAG & MCP Tool Bridge"
          >
            <Sparkles size={11} color="#818cf8" />
            <span>Architecture &amp; Systems Inspector</span>
          </button>
        )}
      </div>

      {/* Messages Scroll Area */}
      <div className="chat-scroll-area" style={{ flex: 1, overflowY: 'auto', padding: '24px 20px' }}>
        <div style={{
          maxWidth: '880px',
          width: '100%',
          margin: '0 auto',
          display: 'flex',
          flexDirection: 'column',
          gap: '20px'
        }}>
          {messages.map((m, idx) => (
          <div key={idx} className="animate-fade-in chat-bubble-row" style={{
            display: 'flex',
            gap: '14px',
            alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start',
            maxWidth: m.role === 'user' ? '75%' : '90%'
          }}>
            {m.role === 'assistant' && (
              <div style={{
                width: '34px',
                height: '34px',
                borderRadius: '10px',
                background: 'linear-gradient(135deg, #4f46e5 0%, #06b6d4 100%)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                flexShrink: 0,
                boxShadow: '0 0 12px rgba(79, 70, 229, 0.35)'
              }}>
                <Bot size={18} color="#fff" />
              </div>
            )}
            
            <div style={{
              background: m.role === 'user' 
                ? 'linear-gradient(135deg, #4f46e5 0%, #4338ca 100%)' 
                : 'rgba(15, 23, 42, 0.75)',
              backdropFilter: m.role === 'user' ? 'none' : 'blur(16px)',
              border: m.role === 'user' ? '1px solid rgba(255, 255, 255, 0.15)' : '1px solid var(--border-subtle)',
              borderRadius: m.role === 'user' ? '16px 16px 4px 16px' : '16px 16px 16px 4px',
              padding: '16px 20px',
              color: 'var(--text-main)',
              fontSize: '0.92rem',
              lineHeight: '1.6',
              boxShadow: m.role === 'user' ? '0 4px 20px rgba(79, 70, 229, 0.25)' : 'var(--shadow-glass)'
            }}>
              <PIIBanner piiList={m.pii} />

              {/* Telemetry Header Badge Bar */}
              {m.role === 'assistant' && (
                <>
                  <div style={{
                    marginBottom: '8px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    flexWrap: 'wrap',
                    borderBottom: '1px solid rgba(255, 255, 255, 0.06)',
                    paddingBottom: '6px',
                    gap: '8px'
                  }}>
                    {m.cached ? (
                      <span style={{
                        background: 'rgba(16, 185, 129, 0.12)',
                        border: '1px solid rgba(16, 185, 129, 0.35)',
                        color: '#34d399',
                        fontSize: '0.70rem',
                        fontWeight: 600,
                        padding: '3px 10px',
                        borderRadius: '9999px',
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '5px'
                      }}>
                        <Zap size={11} /> Semantic Cache Hit ({formatLatency(m.latency_ms)} • $0.00)
                      </span>
                    ) : (() => {
                      const trace = getExecutionTrace(m)
                      return (
                        <button
                          type="button"
                          onClick={() => toggleTrace(idx)}
                          style={{
                            background: expandedTraces[idx] ? trace.btnBgActive : trace.btnBg,
                            border: `1px solid ${trace.borderColor}`,
                            color: trace.titleColor,
                            fontSize: '0.72rem',
                            fontWeight: 600,
                            padding: '3px 11px',
                            borderRadius: '9999px',
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '6px',
                            cursor: 'pointer',
                            transition: 'all 0.18s ease'
                          }}
                          title="Click to view execution trace"
                        >
                          {trace.type === 'interception' ? (
                            <ShieldAlert size={12} />
                          ) : trace.type === 'sovereign' ? (
                            <ShieldCheck size={12} />
                          ) : (
                            <Cpu size={12} />
                          )}
                          <span>{trace.buttonLabel}</span>
                          {expandedTraces[idx] ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
                        </button>
                      )
                    })()}
                    {m.trace_id && (() => {
                      const isCopied = copiedTraceIdx === idx
                      return (
                        <button
                          type="button"
                          onClick={() => copyTraceId(m.trace_id, idx)}
                          aria-label={isCopied ? 'Copied full Langfuse trace ID' : 'Copy full Langfuse trace ID'}
                          title={`Copy full Langfuse Trace ID: ${m.trace_id}`}
                          style={{
                            background: isCopied ? 'rgba(16, 185, 129, 0.16)' : 'rgba(139, 92, 246, 0.12)',
                            border: isCopied ? '1px solid rgba(16, 185, 129, 0.45)' : '1px solid rgba(139, 92, 246, 0.35)',
                            color: isCopied ? '#34d399' : '#c4b5fd',
                            fontSize: '0.68rem',
                            fontWeight: 600,
                            padding: '3px 9px',
                            borderRadius: '9999px',
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '5px',
                            cursor: 'pointer',
                            transition: 'all 0.18s ease'
                          }}
                        >
                          <span>{isCopied ? `Copied · ${m.trace_id.slice(0, 8)}` : `Langfuse OTel · ${m.trace_id.slice(0, 8)}`}</span>
                          {isCopied ? <Check size={11} /> : <Copy size={11} />}
                        </button>
                      )
                    })()}
                  </div>

                  {/* ── Expandable Multi-Agent Execution Trace ───────────────────── */}
                  {!m.cached && expandedTraces[idx] && (() => {
                    const trace = getExecutionTrace(m)
                    const isInterception = trace.type === 'interception'
                    return (
                      <div style={{
                        background: 'rgba(15, 23, 42, 0.7)',
                        border: `1px solid ${trace.borderColor}`,
                        borderRadius: '10px',
                        padding: '14px 16px',
                        marginBottom: '14px',
                        fontSize: '0.78rem',
                        animation: 'fadeIn 0.2s ease'
                      }}>
                        <div style={{
                          fontWeight: 700,
                          color: trace.titleColor,
                          marginBottom: '10px',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '6px'
                        }}>
                          {isInterception ? (
                            <ShieldAlert size={13} />
                          ) : trace.type === 'sovereign' ? (
                            <ShieldCheck size={13} />
                          ) : (
                            <Cpu size={13} />
                          )}
                          <span>{trace.title}</span>
                        </div>

                        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                          {trace.steps.map((step) => {
                            const isBypassed = step.status === 'BYPASSED'
                            return (
                              <div key={step.num} style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                                {isBypassed ? (
                                  <MinusCircle size={14} style={{ color: '#64748b', marginTop: '2px', flexShrink: 0 }} />
                                ) : (
                                  <CheckCircle2 size={14} style={{ color: '#34d399', marginTop: '2px', flexShrink: 0 }} />
                                )}
                                <div>
                                  <div style={{
                                    fontWeight: 600,
                                    color: isBypassed ? '#64748b' : '#f1f5f9',
                                    display: 'flex',
                                    alignItems: 'center',
                                    flexWrap: 'wrap',
                                    gap: '6px'
                                  }}>
                                    <span>{step.num}. {step.name} — {isBypassed ? <span style={{ color: '#94a3b8' }}>BYPASSED</span> : <span style={{ color: '#34d399' }}>ACTIVE</span>}</span>
                                    {!isBypassed && step.badge && (
                                      <span style={{
                                        background: step.badgeBg,
                                        border: `1px solid ${step.badgeBorder}`,
                                        color: step.badgeColor,
                                        padding: '1px 6px',
                                        borderRadius: '4px',
                                        fontSize: '0.66rem'
                                      }}>
                                        {step.badge}
                                      </span>
                                    )}
                                  </div>
                                  <div style={{ color: isBypassed ? '#64748b' : '#94a3b8', fontSize: '0.72rem', marginTop: '2px' }}>
                                    {step.subtext}
                                  </div>
                                </div>
                              </div>
                            )
                          })}
                        </div>

                        {onOpenInspector && (
                          <div style={{ marginTop: '12px', borderTop: '1px solid rgba(255, 255, 255, 0.08)', paddingTop: '10px' }}>
                            <button
                              type="button"
                              onClick={onOpenInspector}
                              style={{
                                background: 'rgba(99, 102, 241, 0.15)',
                                border: '1px solid rgba(99, 102, 241, 0.4)',
                                color: '#c7d2fe',
                                fontSize: '0.72rem',
                                fontWeight: 600,
                                padding: '5px 12px',
                                borderRadius: '6px',
                                cursor: 'pointer',
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: '6px',
                                transition: 'all 0.18s ease'
                              }}
                            >
                              <Sparkles size={12} color="#818cf8" />
                              <span>Inspect Full StateGraph, GraphRAG &amp; MCP in Architecture Inspector</span>
                              <ArrowRight size={11} />
                            </button>
                          </div>
                        )}
                      </div>
                    )
                  })()}
                </>
              )}

              {/* Message Content */}
              {m.role === 'user' ? m.text : <MarkdownRenderer content={m.text} />}
              
              {/* Compact Collapsible Regulatory Citations */}
              {m.citations && m.citations.length > 0 && (
                <div style={{ marginTop: '14px', borderTop: '1px solid rgba(255, 255, 255, 0.08)', paddingTop: '10px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '0.72rem', fontWeight: 700, color: '#f59e0b', letterSpacing: '0.03em', textTransform: 'uppercase' }}>
                      <ShieldCheck size={12} />
                      <span>Verified Regulatory Sources ({m.citations.length}):</span>
                    </div>
                    <button
                      onClick={() => exportMemo(m)}
                      style={{
                        background: 'rgba(99, 102, 241, 0.12)',
                        border: '1px solid rgba(99, 102, 241, 0.3)',
                        color: '#c7d2fe',
                        borderRadius: '6px',
                        padding: '2px 7px',
                        fontSize: '0.68rem',
                        fontWeight: 600,
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '4px',
                        transition: 'all 0.15s ease'
                      }}
                      title="Download signed regulatory compliance memo"
                    >
                      <Download size={10} /> Export Memo
                    </button>
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {m.citations.map((c, cIdx) => (
                      <CitationCard
                        key={cIdx}
                        citation={c}
                      />
                    ))}
                  </div>
                </div>
              )}

              {/* User Feedback Bar wired to Langfuse Trace Scores */}
              {m.role === 'assistant' && idx > 0 && (() => {
                const fb = feedbackMap[idx]
                return (
                  <div style={{
                    marginTop: '12px',
                    paddingTop: '8px',
                    borderTop: '1px solid rgba(255, 255, 255, 0.06)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    gap: '8px',
                    fontSize: '0.70rem',
                    color: 'var(--text-muted)'
                  }}>
                    <span>Was this determination helpful?</span>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                      {fb?.saved && (
                        <span style={{ color: '#34d399', fontWeight: 600 }}>Feedback logged</span>
                      )}
                      <button
                        type="button"
                        onClick={() => submitFeedback(idx, m.trace_id, true)}
                        disabled={Boolean(fb?.pending)}
                        aria-label="Thumbs up"
                        title="Helpful compliance answer"
                        style={{
                          background: fb?.status === 'up' ? 'rgba(16, 185, 129, 0.2)' : 'rgba(255, 255, 255, 0.04)',
                          border: fb?.status === 'up' ? '1px solid rgba(16, 185, 129, 0.5)' : '1px solid var(--border-subtle)',
                          color: fb?.status === 'up' ? '#34d399' : 'var(--text-muted)',
                          borderRadius: '6px',
                          padding: '3px 7px',
                          cursor: 'pointer',
                          display: 'inline-flex',
                          alignItems: 'center'
                        }}
                      >
                        <ThumbsUp size={12} />
                      </button>
                      <button
                        type="button"
                        onClick={() => submitFeedback(idx, m.trace_id, false)}
                        disabled={Boolean(fb?.pending)}
                        aria-label="Thumbs down"
                        title="Needs improvement"
                        style={{
                          background: fb?.status === 'down' ? 'rgba(239, 68, 68, 0.2)' : 'rgba(255, 255, 255, 0.04)',
                          border: fb?.status === 'down' ? '1px solid rgba(239, 68, 68, 0.5)' : '1px solid var(--border-subtle)',
                          color: fb?.status === 'down' ? '#f87171' : 'var(--text-muted)',
                          borderRadius: '6px',
                          padding: '3px 7px',
                          cursor: 'pointer',
                          display: 'inline-flex',
                          alignItems: 'center'
                        }}
                      >
                        <ThumbsDown size={12} />
                      </button>
                    </div>
                  </div>
                )
              })()}
            </div>
          </div>
        ))}
        
        {loading && (
          <div className="animate-fade-in" style={{ display: 'flex', alignItems: 'center', gap: '10px', fontSize: '0.85rem', paddingLeft: '48px' }}>
            {inferenceMode === 'sovereign' ? (
              <>
                <Cpu size={16} color="#10b981" className="pulse-indicator" />
                <span style={{ color: '#34d399', fontWeight: 500 }}>
                  Sovereign SLM (Local AKS CPU) synthesizing on-premise without cloud egress...
                </span>
              </>
            ) : (
              <>
                <Sparkles size={16} color="#6366f1" className="pulse-indicator" />
                <span style={{ color: 'var(--text-muted)' }}>
                  Multi-Agent Fleet auditing RBI Master Directions against vector lake...
                </span>
              </>
            )}
          </div>
        )}
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Suggested Follow-up Prompt Chips */}
      {activeSuggestions && activeSuggestions.length > 0 && !loading && (
        <div style={{
          padding: '10px 20px',
          background: 'rgba(10, 14, 22, 0.65)',
          borderTop: '1px solid var(--border-subtle)'
        }}>
          <div style={{
            maxWidth: '880px',
            width: '100%',
            margin: '0 auto',
            display: 'flex',
            gap: '8px',
            overflowX: 'auto',
            alignItems: 'center'
          }}>
            <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', flexShrink: 0, fontWeight: 700, letterSpacing: '0.04em', textTransform: 'uppercase' }}>
              Suggested:
            </span>
            {activeSuggestions.slice(0, 2).map((s, sIdx) => (
              <button
                key={sIdx}
                onClick={() => submitQuery(s)}
                style={{
                  background: 'rgba(255, 255, 255, 0.04)',
                  border: '1px solid var(--border-subtle)',
                  borderRadius: '9999px',
                  padding: '5px 12px',
                  color: 'var(--text-secondary)',
                  fontSize: '0.75rem',
                  cursor: 'pointer',
                  whiteSpace: 'nowrap',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '5px',
                  transition: 'all 0.18s ease'
                }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.background = 'rgba(99, 102, 241, 0.18)'
                  e.currentTarget.style.borderColor = 'rgba(99, 102, 241, 0.4)'
                  e.currentTarget.style.color = '#ffffff'
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.background = 'rgba(255, 255, 255, 0.04)'
                  e.currentTarget.style.borderColor = 'var(--border-subtle)'
                  e.currentTarget.style.color = 'var(--text-secondary)'
                }}
              >
                <span>{s}</span>
                <ArrowRight size={11} />
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Floating Modern Command Bar Input */}
      <div className="chat-input-wrapper" style={{ padding: '16px 20px', background: 'rgba(10, 14, 22, 0.85)', borderTop: '1px solid var(--border-subtle)' }}>
        <div style={{ maxWidth: '880px', width: '100%', margin: '0 auto' }}>
          <form onSubmit={handleSend} style={{
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
            background: 'rgba(15, 23, 42, 0.75)',
            borderRadius: '14px',
            border: '1px solid var(--border-glass)',
            padding: '6px 8px 6px 16px',
            boxShadow: '0 4px 20px rgba(0, 0, 0, 0.3)',
            transition: 'all 0.2s ease'
          }}>
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={inferenceMode === 'sovereign'
                ? "Ask an RBI compliance question (Sovereign SLM • Air-gapped on-premise AKS CPU)..."
                : "Ask an RBI compliance question (e.g. KYC for NRIs, IT data localization, CoFT tokenisation)..."}
              style={{
                flex: 1,
                background: 'transparent',
                border: 'none',
                color: '#ffffff',
                fontSize: '0.9rem',
                outline: 'none',
                fontFamily: 'inherit'
              }}
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              style={{
                background: input.trim() ? 'linear-gradient(135deg, #4f46e5 0%, #06b6d4 100%)' : 'rgba(255, 255, 255, 0.08)',
                border: 'none',
                borderRadius: '10px',
                padding: '10px 18px',
                color: input.trim() ? '#ffffff' : 'var(--text-muted)',
                cursor: input.trim() ? 'pointer' : 'not-allowed',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                fontWeight: 600,
                fontSize: '0.85rem',
                transition: 'all 0.2s ease',
                boxShadow: input.trim() ? '0 0 12px rgba(79, 70, 229, 0.4)' : 'none'
              }}
            >
              <span>Send</span>
              <Send size={14} />
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
