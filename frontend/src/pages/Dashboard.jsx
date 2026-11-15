import { useEffect, useState } from 'react';
import { useSignals } from '@preact/signals-react/runtime';
import { 
  ShieldAlert, 
  AlertTriangle, 
  Activity, 
  Network, 
  Users, 
  MessageSquare, 
  Send, 
  CheckCircle2, 
  Clock, 
  Cpu, 
  Sparkles,
  Info
} from 'lucide-react';
import { motion } from 'framer-motion';
import { GlassCard } from '../shared/components/GlassCard';
import { RiskMeter } from '../shared/components/RiskMeter';
import { RadarChart } from '../shared/components/RadarChart';
import { AnimatedCounter } from '../shared/components/AnimatedCounter';
import { ThreatBadge } from '../shared/components/ThreatBadge';
import { globalRiskScore, activeThreatsCount, scannedItemsCount, agentsActive } from '../state/appState';
import { startGlobalStream } from '../services/MockStreamService';

let streamStarted = false;

export default function Dashboard() {
  useSignals();

  // State for SMS Spam Detector demo
  const [smsInput, setSmsInput] = useState('');
  const [smsResult, setSmsResult] = useState(null);
  const [smsLoading, setSmsLoading] = useState(false);
  const [smsError, setSmsError] = useState(null);

  useEffect(() => {
    if (!streamStarted) {
      startGlobalStream();
      streamStarted = true;
    }
  }, []);

  const handleScanSMS = async () => {
    const text = smsInput.trim();
    if (!text) {
      setSmsError("Please enter an SMS message to scan.");
      return;
    }

    setSmsLoading(true);
    setSmsError(null);
    setSmsResult(null);

    try {
      const response = await fetch('http://localhost:8000/api/detect-message', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text })
      });

      if (!response.ok) {
        let errorMsg = `Server returned status ${response.status}`;
        try {
          const errData = await response.json();
          if (errData && errData.detail) {
            errorMsg = Array.isArray(errData.detail)
              ? errData.detail.map(d => d.msg || JSON.stringify(d)).join(', ')
              : errData.detail;
          }
        } catch (_) {}
        throw new Error(errorMsg);
      }

      const data = await response.json();
      setSmsResult(data);
    } catch (err) {
      console.error("SMS scan error:", err);
      setSmsError(err.message || "Failed to connect to backend at http://localhost:8000");
    } finally {
      setSmsLoading(false);
    }
  };

  const loadSample = (type) => {
    setSmsError(null);
    if (type === 'spam') {
      setSmsInput("URGENT! You have won a guaranteed £1,000 cash prize! Call 09061701461 now to claim. T&Cs apply.");
    } else {
      setSmsInput("Hey! Are we still meeting for lunch at 12:30 today?");
    }
  };

  const mockThreats = [
    { id: 1, type: "Coordinated Propaganda", source: "Botnet-Alpha", severity: "critical", time: "2m ago" },
    { id: 2, type: "Phishing Wave", source: "Unknown Entity", severity: "high", time: "15m ago" },
    { id: 3, type: "Election Misinformation", source: "Social Array C", severity: "high", time: "42m ago" },
    { id: 4, type: "Rage Bait Campaign", source: "Ad Network X", severity: "medium", time: "1h ago" },
  ];

  const containerVariants = {
    hidden: { opacity: 0 },
    show: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1
      }
    }
  };

  return (
    <motion.div 
      variants={containerVariants}
      initial="hidden"
      animate="show"
      className="p-6 md:p-8 max-w-7xl mx-auto space-y-6"
    >
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-4xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-white to-slate-400 tracking-tight">SOC Dashboard</h1>
          <p className="text-[#00e5ff] mt-2 tracking-wide text-sm font-medium">REAL-TIME COGNITIVE THREAT MONITORING</p>
        </div>
        <div className="flex items-center gap-3 bg-[#0a0a0f] border border-white/5 px-4 py-2 rounded-full">
          <span className="relative flex h-3 w-3">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#00ffa2] opacity-75"></span>
            <span className="relative inline-flex rounded-full h-3 w-3 bg-[#00ffa2]"></span>
          </span>
          <span className="text-sm font-bold font-mono text-[#00ffa2] uppercase tracking-widest">Live Sync</span>
        </div>
      </div>

      {/* Top Stats Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <GlassCard delay={0.1} className="p-6 flex items-center justify-between" glow={globalRiskScore.value > 70}>
          <div>
            <p className="text-slate-400 text-xs uppercase tracking-widest font-bold mb-2">Global Risk Level</p>
            <div className="text-4xl font-bold text-white tracking-tighter">
              <AnimatedCounter value={globalRiskScore.value} /> <span className="text-xl text-slate-600">/ 100</span>
            </div>
          </div>
          <Activity className="text-[#00e5ff] opacity-50" size={32} />
        </GlassCard>
        
        <GlassCard delay={0.2} className="p-6 flex items-center justify-between">
          <div>
            <p className="text-slate-400 text-xs uppercase tracking-widest font-bold mb-2">Active Threats</p>
            <div className="text-4xl font-bold text-[#ff003c] tracking-tighter drop-shadow-[0_0_10px_rgba(255,0,60,0.5)]">
              <AnimatedCounter value={activeThreatsCount.value} />
            </div>
          </div>
          <AlertTriangle className="text-[#ff003c] opacity-50" size={32} />
        </GlassCard>

        <GlassCard delay={0.3} className="p-6 flex items-center justify-between">
          <div>
            <p className="text-slate-400 text-xs uppercase tracking-widest font-bold mb-2">Items Scanned</p>
            <div className="text-4xl font-bold text-white tracking-tighter">
              <AnimatedCounter value={scannedItemsCount.value} />
            </div>
          </div>
          <ShieldAlert className="text-[#00ffa2] opacity-50" size={32} />
        </GlassCard>

        <GlassCard delay={0.4} className="p-6 flex items-center justify-between">
          <div>
            <p className="text-slate-400 text-xs uppercase tracking-widest font-bold mb-2">Agents Active</p>
            <div className="text-4xl font-bold text-[#b000ff] tracking-tighter drop-shadow-[0_0_10px_rgba(176,0,255,0.5)]">
              <AnimatedCounter value={agentsActive.value} />
            </div>
          </div>
          <Network className="text-[#b000ff] opacity-50" size={32} />
        </GlassCard>
      </div>

      {/* DEDICATED SMS SPAM DETECTION SECTION (PyTorch BiLSTM) */}
      <GlassCard delay={0.5} className="p-6 border-[#00e5ff]/20">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-white/10 mb-6">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-[#00e5ff]/10 rounded-xl border border-[#00e5ff]/30">
              <MessageSquare className="text-[#00e5ff]" size={22} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-xl font-bold text-white tracking-tight">SMS Spam Classifier</h2>
                <span className="text-[10px] font-mono font-bold tracking-widest uppercase bg-[#00e5ff]/10 text-[#00e5ff] px-2 py-0.5 rounded border border-[#00e5ff]/30">
                  PyTorch BiLSTM
                </span>
              </div>
              <p className="text-xs text-slate-400 font-mono mt-0.5">
                Endpoint: <span className="text-slate-300">POST /api/detect-message</span> • In-Memory (Zero External APIs)
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-400 font-mono">Sample:</span>
            <button
              type="button"
              onClick={() => loadSample('spam')}
              className="px-2.5 py-1 text-xs font-mono font-bold bg-[#ff003c]/10 text-[#ff003c] border border-[#ff003c]/30 rounded-lg hover:bg-[#ff003c]/20 transition-all"
            >
              Spam Demo
            </button>
            <button
              type="button"
              onClick={() => loadSample('ham')}
              className="px-2.5 py-1 text-xs font-mono font-bold bg-[#00ffa2]/10 text-[#00ffa2] border border-[#00ffa2]/30 rounded-lg hover:bg-[#00ffa2]/20 transition-all"
            >
              Ham Demo
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Input Console (Col 1-7) */}
          <div className="lg:col-span-7 flex flex-col gap-3">
            <label className="text-xs font-bold font-mono uppercase tracking-wider text-slate-400 flex items-center justify-between">
              <span>Message Payload</span>
              <span className="text-slate-500 font-normal">{smsInput.length}/1000 characters</span>
            </label>
            <textarea
              value={smsInput}
              onChange={(e) => setSmsInput(e.target.value)}
              placeholder="Paste or type SMS message here (e.g., 'URGENT! You have won £1,000 cash. Call 09061701461 to claim.')..."
              rows={4}
              maxLength={1000}
              className="w-full bg-[#0a0a0f]/90 border border-white/10 rounded-xl p-4 text-slate-200 focus:outline-none focus:border-[#00e5ff] focus:ring-1 focus:ring-[#00e5ff] focus:shadow-[0_0_20px_rgba(0,229,255,0.15)] resize-none transition-all placeholder:text-slate-600 font-mono text-sm leading-relaxed"
              disabled={smsLoading}
            />

            <button
              type="button"
              onClick={handleScanSMS}
              disabled={smsLoading || !smsInput.trim()}
              className="w-full py-3.5 rounded-xl bg-gradient-to-r from-[#00e5ff] to-[#06b6d4] text-[#05050A] font-bold tracking-widest uppercase hover:shadow-[0_0_25px_rgba(0,229,255,0.4)] disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-2.5 text-sm"
            >
              {smsLoading ? (
                <>
                  <div className="w-4 h-4 border-2 border-[#05050A] border-t-transparent rounded-full animate-spin"></div>
                  <span>Evaluating with PyTorch BiLSTM...</span>
                </>
              ) : (
                <>
                  <Send size={16} />
                  <span>Scan SMS Message</span>
                </>
              )}
            </button>
          </div>

          {/* Results Panel (Col 8-12) */}
          <div className="lg:col-span-5 flex flex-col justify-between rounded-xl bg-[#0a0a0f]/80 border border-white/10 p-5">
            <div>
              <div className="flex items-center justify-between pb-3 border-b border-white/5 mb-3">
                <span className="text-xs font-bold font-mono tracking-wider text-slate-400 uppercase">Live Model Prediction</span>
                <span className="text-[11px] font-mono text-[#00e5ff]">PyTorch 288K Weights</span>
              </div>

              {/* Error State */}
              {smsError && (
                <div className="p-3.5 rounded-lg bg-[#ff003c]/10 border border-[#ff003c]/30 text-[#ff003c] text-xs flex items-start gap-2.5">
                  <AlertTriangle size={16} className="shrink-0 mt-0.5" />
                  <div>
                    <p className="font-bold">Scan Error</p>
                    <p className="mt-0.5 text-slate-300">{smsError}</p>
                  </div>
                </div>
              )}

              {/* Loading State */}
              {smsLoading && (
                <div className="py-8 flex flex-col items-center justify-center text-center space-y-3">
                  <div className="w-8 h-8 border-2 border-[#00e5ff] border-t-transparent rounded-full animate-spin"></div>
                  <p className="text-xs font-mono text-slate-400">Running forward pass & max-pooling...</p>
                </div>
              )}

              {/* Empty / Idle State */}
              {!smsLoading && !smsError && !smsResult && (
                <div className="py-8 text-center text-slate-500 space-y-2">
                  <Cpu size={32} className="mx-auto opacity-30 text-[#00e5ff]" />
                  <p className="text-xs font-mono">No scan initiated yet.</p>
                  <p className="text-[11px] text-slate-600">Enter text or click a sample to see live model output.</p>
                </div>
              )}

              {/* Actual Result State */}
              {!smsLoading && !smsError && smsResult && (
                <div className="space-y-4">
                  {/* Verdict Badge Card */}
                  <div className={`p-4 rounded-xl border flex items-center justify-between ${
                    smsResult.is_spam 
                      ? 'bg-[#ff003c]/10 border-[#ff003c]/40 text-[#ff003c] shadow-[0_0_20px_rgba(255,0,60,0.15)]' 
                      : 'bg-[#00ffa2]/10 border-[#00ffa2]/40 text-[#00ffa2] shadow-[0_0_20px_rgba(0,255,162,0.15)]'
                  }`}>
                    <div className="flex items-center gap-3">
                      {smsResult.is_spam ? (
                        <ShieldAlert size={28} className="shrink-0 text-[#ff003c]" />
                      ) : (
                        <CheckCircle2 size={28} className="shrink-0 text-[#00ffa2]" />
                      )}
                      <div>
                        <div className="text-xs font-mono uppercase tracking-wider opacity-75">Predicted Class</div>
                        <div className="text-xl font-bold tracking-tight">
                          {smsResult.label} {smsResult.is_spam ? '(SPAM)' : '(LEGITIMATE)'}
                        </div>
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-xs font-mono opacity-75">Class ID</div>
                      <div className="text-lg font-bold font-mono">{smsResult.label_id}</div>
                    </div>
                  </div>

                  {/* Quantitative Metrics Grid */}
                  <div className="grid grid-cols-3 gap-2 text-center">
                    <div className="p-2.5 rounded-lg bg-white/5 border border-white/5">
                      <div className="text-[10px] font-mono text-slate-400 uppercase">Spam Score</div>
                      <div className="text-base font-bold text-white font-mono mt-0.5">{smsResult.spam_score} <span className="text-xs text-slate-500">/ 100</span></div>
                    </div>
                    <div className="p-2.5 rounded-lg bg-white/5 border border-white/5">
                      <div className="text-[10px] font-mono text-slate-400 uppercase">Confidence</div>
                      <div className="text-base font-bold text-[#00e5ff] font-mono mt-0.5">{smsResult.confidence}%</div>
                    </div>
                    <div className="p-2.5 rounded-lg bg-white/5 border border-white/5">
                      <div className="text-[10px] font-mono text-slate-400 uppercase">Latency</div>
                      <div className="text-base font-bold text-[#00ffa2] font-mono mt-0.5 flex items-center justify-center gap-1">
                        <Clock size={12} />
                        {smsResult.inference_time_ms} ms
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Clear Model Scope / Limitation Notice */}
            <div className="mt-4 pt-3 border-t border-white/5 flex items-start gap-2 text-[11px] text-slate-400 font-mono leading-relaxed">
              <Info size={14} className="shrink-0 text-[#00e5ff] mt-0.5" />
              <span>
                <strong>Scope Notice:</strong> This classifier is trained specifically on SMS short messages (UCI benchmark). It detects unsolicited promos, prize scams, and fraud lures. It does <em>not</em> evaluate full webpage truthfulness, factual accuracy, or cognitive manipulation.
              </span>
            </div>
          </div>
        </div>
      </GlassCard>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Radar Chart */}
        <GlassCard delay={0.6} className="p-6 lg:col-span-1 h-[400px] flex flex-col">
          <h2 className="text-lg font-bold text-white mb-4 border-b border-white/10 pb-3">Global Manipulation Radar</h2>
          <div className="flex-1 -mx-4">
            <RadarChart data={[60, 45, 80, 50, 30, 20]} />
          </div>
        </GlassCard>

        {/* Live Threat Feed */}
        <GlassCard delay={0.7} className="p-6 lg:col-span-2 h-[400px] flex flex-col">
          <div className="flex items-center justify-between mb-6 border-b border-white/10 pb-3">
            <h2 className="text-lg font-bold text-white">Live Threat Feed</h2>
            <button className="text-xs font-bold tracking-widest uppercase text-[#00e5ff] hover:text-white transition-colors">View All</button>
          </div>
          <div className="flex-1 overflow-y-auto pr-2 space-y-3 scrollbar-hide">
            {mockThreats.map((threat, i) => (
              <motion.div 
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.6 + i * 0.1 }}
                key={threat.id} 
                className="p-4 rounded-xl bg-[#0f0f15]/80 border border-white/5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 hover:bg-[#151520] hover:border-[#00e5ff]/30 transition-all group"
              >
                <div className="flex items-start gap-4">
                  <div className={`p-3 rounded-xl shadow-inner ${threat.severity === 'critical' ? 'bg-[#ff003c]/10 text-[#ff003c]' : 'bg-[#ff8c00]/10 text-[#ff8c00]'}`}>
                    <AlertTriangle size={20} />
                  </div>
                  <div>
                    <h3 className="font-bold text-white group-hover:text-[#00e5ff] transition-colors">{threat.type}</h3>
                    <p className="text-xs text-slate-400 mt-1 flex items-center gap-1 font-mono">
                      <Users size={12} className="text-slate-500" /> Source: {threat.source}
                    </p>
                  </div>
                </div>
                <div className="flex sm:flex-col items-center sm:items-end justify-between gap-3">
                  <ThreatBadge level={threat.severity} />
                  <span className="text-xs text-[#00e5ff] font-mono opacity-60">{threat.time}</span>
                </div>
              </motion.div>
            ))}
          </div>
        </GlassCard>
      </div>
    </motion.div>
  );
}
