'use client';

import Link from 'next/link';
import { useEffect, useState, useCallback, useRef } from 'react';
import {
  ShieldCheck,
  UserPlus,
  BarChart3,
  Zap,
  Target,
  RefreshCw,
  TrendingUp,
  ArrowRight,
  Activity,
  CheckCircle2,
  XCircle,
  FileText,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  ResponsiveContainer,
  Cell,
  AreaChart,
  Area,
} from 'recharts';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

/* ───────── Count-Up Hook ───────── */
function useCountUp(target: number, duration: number = 1000, decimals: number = 1) {
  const [value, setValue] = useState(0);

  useEffect(() => {
    let startTime: number | null = null;
    let animationFrame: number;
    let isActive = true;

    const animate = (timestamp: number) => {
      if (!isActive) return;
      if (!startTime) startTime = timestamp;
      
      const elapsed = timestamp - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      const currentVal = parseFloat((eased * target).toFixed(decimals));
      
      setValue(prev => (prev === currentVal ? prev : currentVal));

      if (progress < 1) {
        animationFrame = requestAnimationFrame(animate);
      } else {
        setValue(target);
      }
    };

    animationFrame = requestAnimationFrame(animate);

    return () => {
      isActive = false;
      if (animationFrame) cancelAnimationFrame(animationFrame);
    };
  }, [target, duration, decimals]);

  return value;
}

/* ───────── Animated Neural Network SVG ───────── */
function NeuralNetworkViz() {
  return (
    <div className="relative w-full h-full flex items-center justify-center overflow-hidden">
      {/* Glow backdrop */}
      <div
        className="absolute w-64 h-64 rounded-full blur-3xl opacity-20"
        style={{ background: 'transparent' }}
      />
      <svg
        viewBox="0 0 320 240"
        className="w-full h-full max-w-[320px]"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        {/* Connection lines with animation */}
        {[
          // Layer 1 → Layer 2
          { x1: 60, y1: 50, x2: 160, y2: 40 },
          { x1: 60, y1: 50, x2: 160, y2: 90 },
          { x1: 60, y1: 50, x2: 160, y2: 140 },
          { x1: 60, y1: 120, x2: 160, y2: 40 },
          { x1: 60, y1: 120, x2: 160, y2: 90 },
          { x1: 60, y1: 120, x2: 160, y2: 140 },
          { x1: 60, y1: 190, x2: 160, y2: 40 },
          { x1: 60, y1: 190, x2: 160, y2: 90 },
          { x1: 60, y1: 190, x2: 160, y2: 140 },
          { x1: 60, y1: 190, x2: 160, y2: 190 },
          // Layer 2 → Layer 3
          { x1: 160, y1: 40, x2: 260, y2: 80 },
          { x1: 160, y1: 40, x2: 260, y2: 160 },
          { x1: 160, y1: 90, x2: 260, y2: 80 },
          { x1: 160, y1: 90, x2: 260, y2: 160 },
          { x1: 160, y1: 140, x2: 260, y2: 80 },
          { x1: 160, y1: 140, x2: 260, y2: 160 },
          { x1: 160, y1: 190, x2: 260, y2: 80 },
          { x1: 160, y1: 190, x2: 260, y2: 160 },
        ].map((line, i) => (
          <line
            key={i}
            x1={line.x1}
            y1={line.y1}
            x2={line.x2}
            y2={line.y2}
            stroke="var(--accent-primary)"
            strokeWidth="0.8"
            strokeOpacity="0.3"
          >
            <animate
              attributeName="stroke-opacity"
              values="0.1;0.5;0.1"
              dur={`${2 + (i % 5) * 0.4}s`}
              repeatCount="indefinite"
              begin={`${(i % 7) * 0.3}s`}
            />
          </line>
        ))}
        {/* Data pulse traveling along paths */}
        {[
          { x1: 60, y1: 50, x2: 160, y2: 90 },
          { x1: 60, y1: 190, x2: 160, y2: 140 },
          { x1: 160, y1: 90, x2: 260, y2: 80 },
          { x1: 160, y1: 140, x2: 260, y2: 160 },
        ].map((line, i) => (
          <circle key={`pulse-${i}`} r="2.5" fill="var(--accent-secondary)">
            <animateMotion
              dur={`${1.5 + i * 0.3}s`}
              repeatCount="indefinite"
              begin={`${i * 0.6}s`}
              path={`M${line.x1},${line.y1} L${line.x2},${line.y2}`}
            />
            <animate
              attributeName="opacity"
              values="0;1;1;0"
              dur={`${1.5 + i * 0.3}s`}
              repeatCount="indefinite"
              begin={`${i * 0.6}s`}
            />
          </circle>
        ))}
        {/* Layer 1 nodes (Input) */}
        {[50, 120, 190].map((y, i) => (
          <g key={`l1-${i}`}>
            <circle cx="60" cy={y} r="12" fill="var(--bg-card)" stroke="var(--accent-primary)" strokeWidth="1.5">
              <animate
                attributeName="stroke-opacity"
                values="0.5;1;0.5"
                dur="3s"
                repeatCount="indefinite"
                begin={`${i * 0.5}s`}
              />
            </circle>
            <circle cx="60" cy={y} r="4" fill="var(--accent-primary)" opacity="0.8">
              <animate
                attributeName="r"
                values="3;5;3"
                dur="2s"
                repeatCount="indefinite"
                begin={`${i * 0.4}s`}
              />
            </circle>
          </g>
        ))}
        {/* Layer 2 nodes (Hidden) */}
        {[40, 90, 140, 190].map((y, i) => (
          <g key={`l2-${i}`}>
            <circle cx="160" cy={y} r="12" fill="var(--bg-card)" stroke="var(--accent-secondary)" strokeWidth="1.5">
              <animate
                attributeName="stroke-opacity"
                values="0.5;1;0.5"
                dur="3s"
                repeatCount="indefinite"
                begin={`${i * 0.3}s`}
              />
            </circle>
            <circle cx="160" cy={y} r="4" fill="var(--accent-secondary)" opacity="0.8">
              <animate
                attributeName="r"
                values="3;5;3"
                dur="2.5s"
                repeatCount="indefinite"
                begin={`${i * 0.35}s`}
              />
            </circle>
          </g>
        ))}
        {/* Layer 3 nodes (Output) */}
        {[80, 160].map((y, i) => (
          <g key={`l3-${i}`}>
            <circle cx="260" cy={y} r="14" fill="var(--bg-card)" stroke="var(--success)" strokeWidth="1.5">
              <animate
                attributeName="stroke-opacity"
                values="0.5;1;0.5"
                dur="3s"
                repeatCount="indefinite"
                begin={`${i * 0.6}s`}
              />
            </circle>
            <circle cx="260" cy={y} r="5" fill="var(--success)" opacity="0.8">
              <animate
                attributeName="r"
                values="3;6;3"
                dur="2s"
                repeatCount="indefinite"
                begin={`${i * 0.5}s`}
              />
            </circle>
          </g>
        ))}
        {/* Layer labels */}
        <text x="60" y="228" textAnchor="middle" fill="var(--text-muted)" fontSize="9" fontFamily="Inter, sans-serif">Input</text>
        <text x="160" y="228" textAnchor="middle" fill="var(--text-muted)" fontSize="9" fontFamily="Inter, sans-serif">Hidden</text>
        <text x="260" y="228" textAnchor="middle" fill="var(--text-muted)" fontSize="9" fontFamily="Inter, sans-serif">Output</text>
      </svg>
    </div>
  );
}

/* ───────── Generate mock data helpers ───────── */
function generateAccuracyData() {
  return [
    { day: 'Mon', value: 98.6 },
    { day: 'Tue', value: 98.9 },
    { day: 'Wed', value: 99.1 },
    { day: 'Thu', value: 98.8 },
    { day: 'Fri', value: 99.0 },
    { day: 'Sat', value: 99.3 },
    { day: 'Sun', value: 99.2 },
  ];
}

function generateLoadData() {
  return Array.from({ length: 8 }, (_, i) => ({
    name: `T-${8 - i}`,
    load: Math.floor(Math.random() * 60) + 30,
  }));
}

/* ───────── Main Component ───────── */
export default function Home() {
  const [systemStatus, setSystemStatus] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [loadData, setLoadData] = useState(generateLoadData);
  const [accuracyData] = useState(generateAccuracyData);

  useEffect(() => {
    const checkHealth = async () => {
      try {
        const response = await fetch(`${API_BASE}/health`);
        if (response.ok) {
          const data = await response.json();
          setSystemStatus(data);
        }
      } catch (error) {
        console.error('Health check failed:', error);
      } finally {
        setLoading(false);
      }
    };
    checkHealth();
  }, []);

  // Refresh load data every 10 seconds
  useEffect(() => {
    const interval = setInterval(() => {
      setLoadData(generateLoadData());
    }, 10000);
    return () => clearInterval(interval);
  }, []);

  const actionCards = [
    {
      title: "Quick Verification",
      description: "Upload a signature image for instant verification results with confidence scores and Grad-CAM explainability.",
      icon: ShieldCheck,
      href: "/verification",
      accent: "var(--accent-primary)",
      borderColor: "var(--accent-primary)",
    },
    {
      title: "User Enrollment",
      description: "Register new signatures with user IDs and verify against enrolled reference samples using hybrid CNN-RNN architecture.",
      icon: UserPlus,
      href: "/enrollment",
      accent: "var(--accent-secondary)",
      borderColor: "var(--accent-secondary)",
    },
    {
      title: "Model Info",
      description: "Review technical specifications, performance benchmarks, and comparisons of all available verification models.",
      icon: BarChart3,
      href: "/models",
      accent: "var(--success)",
      borderColor: "var(--success)",
    },
  ];

  const capabilities = [
    {
      title: "Real-time Processing",
      description: "Sub-250ms inference per signature with GPU-accelerated CNN-RNN pipelines",
      icon: Zap,
    },
    {
      title: "High Accuracy Detection",
      description: "98%+ forgery detection rate with multi-model ensemble verification",
      icon: Target,
    },
    {
      title: "Batch Processing",
      description: "Process entire signature queues with parallel inference and automated reporting",
      icon: RefreshCw,
    },
    {
      title: "Continuous Learning",
      description: "Model fine-tuning with new enrollment data and adaptive threshold calibration",
      icon: TrendingUp,
    },
  ];

  // Gradient colors for load bars
  const barColors = [
    'var(--accent-primary)', '#2563EB', '#3B82F6', '#60A5FA',
    'var(--accent-secondary)', '#93C5FD', '#BFDBFE', '#DBEAFE',
  ];

  const animatedAccuracy = useCountUp(99.2, 1200, 1);

  return (
    <div className="space-y-8">

      {/* ════════ HERO SECTION ════════ */}
      <div
        className="rounded-2xl p-8 md:p-10 relative overflow-hidden"
        style={{ background: 'var(--accent-light)', border: '1px solid var(--border-accent)' }}
      >
        {/* Subtle corner glow */}
        <div
          className="absolute -top-32 -right-32 w-80 h-80 rounded-full blur-3xl opacity-10 pointer-events-none"
          style={{ background: 'var(--accent-primary)' }}
        />
        <div
          className="absolute -bottom-24 -left-24 w-64 h-64 rounded-full blur-3xl opacity-[0.06] pointer-events-none"
          style={{ background: 'var(--accent-secondary)' }}
        />

        <div className="relative z-10 grid grid-cols-1 lg:grid-cols-5 gap-8 items-center">
          {/* Left Content — 3 cols */}
          <div className="lg:col-span-3 space-y-6">
            {/* Status pill */}
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full" style={{ background: 'rgba(37, 99, 235, 0.15)', border: '1px solid rgba(37, 99, 235, 0.3)' }}>
              <div className="w-2 h-2 rounded-full animate-pulse" style={{ background: 'var(--success)' }} />
              <span className="text-[11px] font-semibold uppercase tracking-[0.12em]" style={{ color: 'var(--accent-primary)' }}>
                Neural Engine Active
              </span>
            </div>

            {/* Heading */}
            <div>
              <h1 className="text-4xl md:text-5xl font-extrabold leading-[1.1]" style={{ color: 'var(--text-primary)', letterSpacing: '-0.04em' }}>
                Signature Verification
                <br />
                <span style={{ color: 'var(--accent-primary)' }}>Platform</span>
              </h1>
            </div>

            {/* Subtitle */}
            <p className="text-base md:text-lg max-w-xl leading-relaxed" style={{ color: 'var(--text-muted)' }}>
              Deep learning hybrid model for forensic-grade offline signature authentication
            </p>

            {/* CTA Buttons */}
            <div className="flex flex-wrap gap-3 pt-1">
              <Link href="/verification">
                <button
                  className="px-5 py-3 rounded-lg font-semibold text-sm flex items-center gap-2 transition-all duration-200"
                  style={{ background: 'var(--accent-primary)', color: '#FFFFFF', boxShadow: '0 4px 12px rgba(37, 99, 235, 0.30)' }}
                  onMouseEnter={(e) => { e.currentTarget.style.background = '#1D4ED8'; e.currentTarget.style.boxShadow = '0 6px 20px rgba(37, 99, 235, 0.40)'; }}
                  onMouseLeave={(e) => { e.currentTarget.style.background = 'var(--accent-primary)'; e.currentTarget.style.boxShadow = '0 4px 12px rgba(37, 99, 235, 0.30)'; }}
                >
                  <ShieldCheck className="w-4 h-4" strokeWidth={2} />
                  Launch New Batch
                </button>
              </Link>
              <button
                className="px-5 py-3 rounded-lg font-semibold text-sm flex items-center gap-2 transition-all duration-200"
                style={{ background: 'var(--accent-primary)', color: '#FFFFFF', boxShadow: '0 4px 12px rgba(37, 99, 235, 0.30)' }}
                onMouseEnter={(e) => { e.currentTarget.style.background = '#1D4ED8'; e.currentTarget.style.boxShadow = '0 6px 20px rgba(37, 99, 235, 0.40)'; }}
                onMouseLeave={(e) => { e.currentTarget.style.background = 'var(--accent-primary)'; e.currentTarget.style.boxShadow = '0 4px 12px rgba(37, 99, 235, 0.30)'; }}
              >
                <FileText className="w-4 h-4" strokeWidth={1.8} />
                View Reports
              </button>
            </div>
          </div>

          {/* Right — Neural Network Viz — 2 cols */}
          <div className="lg:col-span-2 hidden lg:block h-60">
            <NeuralNetworkViz />
          </div>
        </div>
      </div>

      {/* ════════ STATS ROW ════════ */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">

        {/* 1. Model Accuracy */}
        <div className="rounded-xl p-5" style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}>
          <p className="text-[10px] font-semibold uppercase tracking-[0.15em] mb-4" style={{ color: 'var(--text-muted)' }}>
            Model Accuracy
          </p>
          <div className="flex items-end justify-between mb-3">
            <span className="text-3xl font-bold tabular-nums font-mono" style={{ color: 'var(--success)' }}>{animatedAccuracy}%</span>
            <span
              className="text-xs font-semibold px-2 py-0.5 rounded-full"
              style={{ background: 'rgba(5, 150, 105, 0.12)', color: 'var(--success)' }}
            >
              ↑ 0.4%
            </span>
          </div>
          <div className="h-16 -mx-1 mt-2">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={accuracyData} margin={{ top: 2, right: 2, left: 2, bottom: 0 }}>
                <defs>
                  <linearGradient id="accGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="var(--success)" stopOpacity={0.3} />
                    <stop offset="100%" stopColor="var(--success)" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <Area
                  type="monotone"
                  dataKey="value"
                  stroke="var(--success)"
                  strokeWidth={1.5}
                  fill="url(#accGradient)"
                  dot={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 2. System Status */}
        <div className="rounded-xl p-5" style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}>
          <p className="text-[10px] font-semibold uppercase tracking-[0.15em] mb-4" style={{ color: 'var(--text-muted)' }}>
            System Status
          </p>
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm" style={{ color: 'var(--text-muted)' }}>API Health</span>
              <span className="inline-flex items-center gap-1.5">
                <span className="relative flex h-2.5 w-2.5">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full opacity-60" style={{ background: 'var(--success)' }} />
                  <span className="relative inline-flex rounded-full h-2.5 w-2.5" style={{ background: 'var(--success)' }} />
                </span>
                <span className="text-xs font-medium" style={{ color: 'var(--success)' }}>Active</span>
              </span>
            </div>
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-sm" style={{ color: 'var(--text-muted)' }}>Models Loaded</span>
                <span className="text-sm font-semibold font-mono" style={{ color: 'var(--text-primary)' }}>4/4</span>
              </div>
              <div className="w-full h-1.5 rounded-full overflow-hidden" style={{ background: 'var(--border)' }}>
                <div
                  className="h-full rounded-full transition-all duration-700"
                  style={{ width: '100%', background: 'var(--accent-primary)' }}
                />
              </div>
            </div>
          </div>
        </div>

        {/* 3. Queue Status */}
        <div className="rounded-xl p-5" style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}>
          <p className="text-[10px] font-semibold uppercase tracking-[0.15em] mb-4" style={{ color: 'var(--text-muted)' }}>
            Queue Status
          </p>
          <div className="flex items-end gap-3">
            <span className="text-4xl font-bold tabular-nums font-mono" style={{ color: 'var(--text-primary)' }}>0</span>
            <span
              className="text-xs font-medium px-2 py-0.5 rounded-full mb-1.5"
              style={{ background: 'rgba(5, 150, 105, 0.12)', color: 'var(--success)' }}
            >
              Clear
            </span>
          </div>
          <p className="text-xs mt-2" style={{ color: 'var(--text-muted)' }}>Items pending in verification queue</p>
        </div>

        {/* 4. Live Load */}
        <div className="rounded-xl p-5" style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}>
          <p className="text-[10px] font-semibold uppercase tracking-[0.15em] mb-4" style={{ color: 'var(--text-muted)' }}>
            Live Load
          </p>
          <div className="h-20 -mx-1 mt-2">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={loadData} margin={{ top: 0, right: 0, left: 0, bottom: 0 }} barCategoryGap="20%">
                <Bar dataKey="load" radius={[3, 3, 0, 0]}>
                  {loadData.map((_, index) => (
                    <Cell key={`cell-${index}`} fill={barColors[index % barColors.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="text-[10px] mt-2 text-right" style={{ color: 'var(--text-muted)' }}>
            Refreshes every 10s
          </p>
        </div>
      </div>

      {/* ════════ QUICK ACCESS SECTION ════════ */}
      <div>
        <h2 className="text-xl font-bold mb-5" style={{ color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
          Quick Access
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {actionCards.map((card) => {
            const Icon = card.icon;
            return (
              <Link key={card.href} href={card.href}>
                <div
                  className="rounded-xl p-6 cursor-pointer transition-all duration-300 h-full group relative overflow-hidden"
                  style={{
                    background: 'var(--bg-card)',
                    border: '1px solid var(--border)',
                    borderLeft: `3px solid ${card.borderColor}`,
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.borderColor = card.accent;
                    e.currentTarget.style.borderLeftColor = card.accent;
                    e.currentTarget.style.boxShadow = `0 4px 24px ${card.accent}15`;
                    e.currentTarget.style.transform = 'translateY(-2px)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.borderColor = 'var(--border)';
                    e.currentTarget.style.borderLeftColor = card.borderColor;
                    e.currentTarget.style.boxShadow = 'none';
                    e.currentTarget.style.transform = 'translateY(0)';
                  }}
                >
                  <div
                    className="flex items-center justify-center w-11 h-11 rounded-lg mb-4"
                    style={{ background: `${card.accent}15` }}
                  >
                    <Icon className="w-5 h-5" style={{ color: card.accent }} strokeWidth={1.8} />
                  </div>
                  <h3 className="text-base font-bold mb-2" style={{ color: 'var(--text-primary)' }}>
                    {card.title}
                  </h3>
                  <p className="text-sm leading-relaxed mb-4" style={{ color: 'var(--text-muted)' }}>
                    {card.description}
                  </p>
                  <div className="flex items-center gap-1.5 text-sm font-semibold" style={{ color: card.accent }}>
                    Access <ArrowRight className="w-3.5 h-3.5 transition-transform group-hover:translate-x-1" />
                  </div>
                </div>
              </Link>
            );
          })}
        </div>
      </div>

      {/* ════════ FRAMEWORK CAPABILITIES ════════ */}
      <div>
        <h2 className="text-xl font-bold mb-5" style={{ color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
          Framework Capabilities
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {capabilities.map((cap) => {
            const Icon = cap.icon;
            return (
              <div
                key={cap.title}
                className="rounded-xl p-5 transition-all duration-200"
                style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.borderColor = 'var(--accent-primary)';
                  e.currentTarget.style.transform = 'translateY(-2px)';
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.borderColor = 'var(--border)';
                  e.currentTarget.style.transform = 'translateY(0)';
                }}
              >
                <div
                  className="w-10 h-10 rounded-lg flex items-center justify-center mb-4"
                  style={{ background: 'var(--bg-input)' }}
                >
                  <Icon className="w-5 h-5" style={{ color: 'var(--accent-primary)' }} strokeWidth={1.8} />
                </div>
                <h3 className="font-semibold text-sm mb-1.5" style={{ color: 'var(--text-primary)' }}>{cap.title}</h3>
                <p className="text-xs leading-relaxed" style={{ color: 'var(--text-muted)' }}>{cap.description}</p>
              </div>
            );
          })}
        </div>
      </div>

      {/* ════════ RECENT VERIFICATION QUEUE ════════ */}
      <div className="rounded-xl overflow-hidden" style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}>
        <div className="px-6 py-4 flex items-center justify-between" style={{ borderBottom: '1px solid var(--border)' }}>
          <h2 className="text-base font-bold" style={{ color: 'var(--text-primary)' }}>Recent Verification Queue</h2>
          <a
            href="#"
            className="font-semibold text-xs uppercase tracking-wide transition-colors"
            style={{ color: 'var(--accent-primary)' }}
            onMouseEnter={(e) => { e.currentTarget.style.color = '#1D4ED8'; }}
            onMouseLeave={(e) => { e.currentTarget.style.color = 'var(--accent-primary)'; }}
          >
            View All Records
          </a>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead style={{ background: 'var(--accent-subtle)' }}>
              <tr>
                {['Scholarly Identity', 'Submission Date', 'Status', 'Confidence', 'Action'].map((h) => (
                  <th
                    key={h}
                    className="px-6 py-3 text-left text-[10px] font-semibold uppercase tracking-[0.15em]"
                    style={{ color: 'var(--text-muted)', borderBottom: '1px solid var(--border)' }}
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {[
                {
                  initials: 'PJ',
                  name: 'Professor John Doe',
                  date: 'Oct 24, 2025 - 14:32',
                  verified: true,
                  confidence: 98,
                },
                {
                  initials: 'SM',
                  name: 'Dr. Sarah Miller',
                  date: 'Oct 24, 2025 - 12:15',
                  verified: false,
                  confidence: 32,
                },
              ].map((row) => (
                <tr
                  key={row.initials}
                  className="transition-colors"
                  style={{ borderBottom: '1px solid var(--border)' }}
                  onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(37, 99, 235, 0.04)'; }}
                  onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
                >
                  <td className="px-6 py-4">
                    <div className="flex items-center gap-3">
                      <div
                        className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-semibold"
                        style={{
                          background: row.verified ? 'rgba(37, 99, 235, 0.12)' : 'rgba(220, 38, 38, 0.12)',
                          color: row.verified ? 'var(--accent-primary)' : 'var(--danger)',
                        }}
                      >
                        {row.initials}
                      </div>
                      <span className="text-sm font-medium" style={{ color: 'var(--text-primary)' }}>{row.name}</span>
                    </div>
                  </td>
                  <td className="px-6 py-4 text-sm" style={{ color: 'var(--text-muted)' }}>{row.date}</td>
                  <td className="px-6 py-4">
                    {row.verified ? (
                      <span
                        className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium"
                        style={{ background: 'rgba(5, 150, 105, 0.12)', color: 'var(--success)' }}
                      >
                        <CheckCircle2 className="w-3 h-3" /> Verified
                      </span>
                    ) : (
                      <span
                        className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium"
                        style={{ background: 'rgba(220, 38, 38, 0.12)', color: 'var(--danger)' }}
                      >
                        <XCircle className="w-3 h-3" /> Flagged
                      </span>
                    )}
                  </td>
                  <td className="px-6 py-4">
                    <div className="flex items-center gap-2.5">
                      <div className="w-20 h-1.5 rounded-full overflow-hidden" style={{ background: 'var(--border)' }}>
                        <div
                          className="h-full rounded-full"
                          style={{
                            width: `${row.confidence}%`,
                            background: row.verified ? 'var(--success)' : 'var(--danger)',
                          }}
                        />
                      </div>
                      <span className="text-sm font-medium tabular-nums" style={{ color: 'var(--text-primary)' }}>{row.confidence}%</span>
                    </div>
                  </td>
                  <td className="px-6 py-4">
                    <a
                      href="#"
                      className="font-semibold text-xs uppercase tracking-wide"
                      style={{ color: 'var(--accent-primary)' }}
                    >
                      Details
                    </a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
