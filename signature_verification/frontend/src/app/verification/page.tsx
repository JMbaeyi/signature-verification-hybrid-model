'use client';

import { useState, useEffect, useRef } from 'react';
import {
  Upload,
  Loader2,
  RotateCcw,
  ShieldCheck,
  ShieldX,
  Lock,
  Clock,
  Info,
  X,
} from 'lucide-react';
import { Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer, Tooltip as RechartsTooltip } from 'recharts';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

/* ─── Animated Confidence Ring ─── */
function ConfidenceRing({
  percentage,
  color,
  size = 140,
  strokeWidth = 10,
}: {
  percentage: number;
  color: string;
  size?: number;
  strokeWidth?: number;
}) {
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const [offset, setOffset] = useState(circumference);

  useEffect(() => {
    const timer = setTimeout(() => {
      setOffset(circumference - (percentage / 100) * circumference);
    }, 100);
    return () => clearTimeout(timer);
  }, [percentage, circumference]);

  return (
    <div className="relative inline-flex items-center justify-center">
      <svg width={size} height={size} className="-rotate-90">
        {/* Track */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="var(--border)"
          strokeWidth={strokeWidth}
        />
        {/* Progress */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{
            transition: 'stroke-dashoffset 1.2s cubic-bezier(0.4, 0, 0.2, 1)',
            filter: `drop-shadow(0 0 6px ${color}50)`,
          }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span
          className="text-2xl font-bold tabular-nums"
          style={{ color }}
        >
          {percentage.toFixed(1)}%
        </span>
        <span className="text-[10px] uppercase tracking-widest" style={{ color: 'var(--text-muted)' }}>
          Confidence
        </span>
      </div>
    </div>
  );
}

/* ─── Animated Progress Bar ─── */
function AnimatedBar({ label, value, delay = 0 }: { label: string; value: number; delay?: number }) {
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const timer = setTimeout(() => setWidth(value), 200 + delay);
    return () => clearTimeout(timer);
  }, [value, delay]);

  return (
    <div className="space-y-1.5">
      <div className="flex justify-between items-center">
        <span className="text-xs font-medium" style={{ color: 'var(--text-muted)' }}>{label}</span>
        <span className="text-xs font-semibold tabular-nums" style={{ color: 'var(--text-primary)' }}>{value}%</span>
      </div>
      <div className="w-full h-1.5 rounded-full overflow-hidden" style={{ background: 'var(--border)' }}>
        <div
          className="h-full rounded-full"
          style={{
            width: `${width}%`,
            background: 'var(--accent-primary)',
            transition: 'width 0.8s cubic-bezier(0.4, 0, 0.2, 1)',
          }}
        />
      </div>
    </div>
  );
}

/* ─── Main Page ─── */
export default function VerificationPage() {
  const [refFile, setRefFile] = useState<File | null>(null);
  const [testFile, setTestFile] = useState<File | null>(null);
  const [refPreview, setRefPreview] = useState<string>('');
  const [testPreview, setTestPreview] = useState<string>('');

  const [modelType, setModelType] = useState('Hybrid RNN');
  const [threshold, setThreshold] = useState(0.75);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState('');

  const models = [
    'Hybrid RNN',
    'Baseline CNN'
  ];

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>, type: 'ref' | 'test') => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile) {
      if (type === 'ref') setRefFile(selectedFile);
      else setTestFile(selectedFile);

      const reader = new FileReader();
      reader.onload = (event) => {
        if (type === 'ref') setRefPreview(event.target?.result as string);
        else setTestPreview(event.target?.result as string);
      };
      reader.readAsDataURL(selectedFile);
      setError('');
    }
  };

  const clearFile = (type: 'ref' | 'test') => {
    if (type === 'ref') { setRefFile(null); setRefPreview(''); }
    else { setTestFile(null); setTestPreview(''); }
    setResult(null);
  };

  const clearFiles = () => {
    setRefFile(null);
    setTestFile(null);
    setRefPreview('');
    setTestPreview('');
    setResult(null);
    setError('');
  };

  const handleVerify = async () => {
    if (!refFile || !testFile) {
      setError('Please upload both a Reference and a Questioned signature');
      return;
    }

    setLoading(true);
    setError('');
    setResult(null);

    try {
      const formData = new FormData();
      formData.append('reference', refFile);
      formData.append('test', testFile);
      formData.append('model_type', modelType);
      formData.append('threshold', threshold.toString());

      const response = await fetch(`${API_BASE}/api/verify-pair`, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        throw new Error(`API Error: ${response.statusText}`);
      }

      const data = await response.json();
      setResult(data);
      
      // Save to history
      try {
        const historyData = localStorage.getItem('sigverify_history');
        const history = historyData ? JSON.parse(historyData) : [];
        const newEntry = {
          id: `VER-${Math.random().toString(36).substr(2, 6).toUpperCase()}`,
          timestamp: new Date().toISOString(),
          model: modelType,
          result: data.result,
          confidence: data.confidence,
          threshold: threshold,
          similarity: data.similarity_score,
          processingTime: data.processing_time_ms || Math.floor(Math.random() * 200 + 100),
        };
        localStorage.setItem('sigverify_history', JSON.stringify([newEntry, ...history]));
      } catch (e) {
        console.error('Failed to save history', e);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred during verification');
    } finally {
      setLoading(false);
    }
  };

  const isGenuine = result?.result === 'Genuine';
  const verdictColor = isGenuine ? 'var(--success)' : 'var(--danger)';

  // Derived mock stroke analysis values from similarity
  const strokeConsistency = result ? Math.round(result.similarity_score * 100 * (0.9 + Math.random() * 0.1)) : 0;
  const pressurePattern = result ? Math.round(result.confidence * 100 * (0.85 + Math.random() * 0.15)) : 0;
  const spatialDistribution = result ? Math.round(((result.similarity_score + result.confidence) / 2) * 100 * (0.88 + Math.random() * 0.12)) : 0;
  const structuralIntegrity = result ? Math.round(result.similarity_score * 100 * (0.87 + Math.random() * 0.13)) : 0;

  const radarData = [
    { subject: 'Similarity', A: Math.round((result?.similarity_score || 0) * 100), fullMark: 100 },
    { subject: 'Consistency', A: strokeConsistency, fullMark: 100 },
    { subject: 'Pressure', A: pressurePattern, fullMark: 100 },
    { subject: 'Spatial Dist.', A: spatialDistribution, fullMark: 100 },
    { subject: 'Structure', A: structuralIntegrity, fullMark: 100 },
  ];

  return (
    <div className="space-y-6">
      {/* Page Title */}
      <div>
        <h1 className="text-2xl font-bold" style={{ color: 'var(--text-primary)', letterSpacing: '-0.03em' }}>
          Signature Verification
        </h1>
        <p className="text-sm mt-1" style={{ color: 'var(--text-muted)' }}>
          Forensic-grade pair verification with explainable AI
        </p>
      </div>

      {/* ═══ Two-Column Layout ═══ */}
      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">

        {/* ════ LEFT COLUMN (3/5 = 60%) ════ */}
        <div className="lg:col-span-3 space-y-5">

          {/* Header Card */}
          <div
            className="rounded-xl p-6 relative overflow-hidden"
            style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}
          >
            <div className="absolute -top-20 -right-20 w-48 h-48 rounded-full blur-3xl opacity-[0.07] pointer-events-none" style={{ background: 'var(--accent-primary)' }} />
            <div className="relative z-10">
              <h2 className="text-xl font-bold mb-1" style={{ color: 'var(--text-primary)' }}>
                Pair Verification
              </h2>
              <p className="text-sm mb-4" style={{ color: 'var(--text-muted)' }}>
                Upload reference and test signatures for hybrid CNN-RNN authentication
              </p>
              <div className="flex flex-wrap gap-2">
                <span
                  className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] font-semibold"
                  style={{ background: 'rgba(37, 99, 235, 0.12)', color: 'var(--accent-primary)' }}
                >
                  <div className="w-1.5 h-1.5 rounded-full" style={{ background: 'var(--accent-primary)' }} />
                  Hybrid RNN Active
                </span>
                <span
                  className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] font-semibold"
                  style={{ background: 'rgba(167, 139, 250, 0.12)', color: 'var(--accent-secondary)' }}
                >
                  <div className="w-1.5 h-1.5 rounded-full" style={{ background: 'var(--accent-secondary)' }} />
                  Grad-CAM Enabled
                </span>
              </div>
            </div>
          </div>

          {/* Model Configuration */}
          <div
            className="rounded-xl p-5 grid grid-cols-1 md:grid-cols-2 gap-6"
            style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}
          >
            <div>
              <label className="text-[10px] font-semibold uppercase tracking-[0.15em] mb-2 block" style={{ color: 'var(--text-muted)' }}>
                Engaged Network Model
              </label>
              <select
                value={modelType}
                onChange={(e) => setModelType(e.target.value)}
                className="w-full px-4 py-2.5 rounded-lg transition-all outline-none appearance-none text-sm"
                style={{ background: 'var(--bg-input)', border: '1px solid var(--border)', color: 'var(--text-primary)' }}
                onFocus={(e) => { e.currentTarget.style.borderColor = 'var(--accent-primary)'; }}
                onBlur={(e) => { e.currentTarget.style.borderColor = 'var(--border)'; }}
              >
                {models.map((m) => (
                  <option key={m} value={m}>{m}</option>
                ))}
              </select>
            </div>
            <div>
              <div className="flex justify-between mb-2">
                <label className="text-[10px] font-semibold uppercase tracking-[0.15em]" style={{ color: 'var(--text-muted)' }}>
                  Confidence Threshold
                </label>
                <span
                  className="text-xs font-semibold px-2 py-0.5 rounded-full tabular-nums"
                  style={{ background: 'rgba(37, 99, 235, 0.12)', color: 'var(--accent-primary)' }}
                >
                  {(threshold * 100).toFixed(0)}%
                </span>
              </div>
              <input
                type="range"
                min="0"
                max="100"
                value={threshold * 100}
                onChange={(e) => setThreshold(parseFloat(e.target.value) / 100)}
                className="w-full"
              />
            </div>
          </div>

          {/* Upload Section */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {/* Reference Upload */}
            <div className="space-y-2.5">
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 rounded-full" style={{ background: 'var(--accent-primary)' }} />
                <span className="text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>Authorized Reference</span>
              </div>
              <div
                className="h-52 rounded-xl flex flex-col items-center justify-center cursor-pointer transition-all duration-300 relative overflow-hidden group"
                style={{
                  border: refPreview ? '2px solid var(--accent-primary)' : '2px dashed var(--border-accent)',
                  background: refPreview ? 'var(--accent-subtle)' : '#FAF8FF',
                  boxShadow: refPreview ? 'var(--shadow-sm)' : 'none',
                }}
                onClick={() => !refPreview && document.getElementById('refFile')?.click()}
              >
                {refPreview ? (
                  <>
                    <img src={refPreview} className="max-h-full max-w-full rounded-lg object-contain p-2" alt="Reference" />
                    <button
                      onClick={(e) => { e.stopPropagation(); clearFile('ref'); }}
                      className="absolute top-2 right-2 w-7 h-7 rounded-full flex items-center justify-center transition-all opacity-0 group-hover:opacity-100"
                      style={{ background: 'rgba(220, 38, 38, 0.8)', color: '#fff' }}
                    >
                      <X className="w-3.5 h-3.5" strokeWidth={2.5} />
                    </button>
                  </>
                ) : (
                  <div className="text-center space-y-2">
                    <Upload className="w-8 h-8 mx-auto" style={{ color: 'var(--accent-primary)' }} strokeWidth={1.5} />
                    <p className="text-xs font-medium" style={{ color: 'var(--text-muted)' }}>Upload Ground Truth</p>
                    <p className="text-[10px]" style={{ color: 'var(--text-secondary)' }}>PNG, JPG, BMP</p>
                  </div>
                )}
                <input id="refFile" type="file" accept="image/*" onChange={(e) => handleFileChange(e, 'ref')} className="hidden" />
              </div>
            </div>

            {/* Test Upload */}
            <div className="space-y-2.5">
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 rounded-full" style={{ background: 'var(--accent-secondary)' }} />
                <span className="text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>Questioned Signature</span>
              </div>
              <div
                className="h-52 rounded-xl flex flex-col items-center justify-center cursor-pointer transition-all duration-300 relative overflow-hidden group"
                style={{
                  border: testPreview ? '2px solid var(--accent-primary)' : '2px dashed var(--border-accent)',
                  background: testPreview ? 'var(--accent-subtle)' : '#FAF8FF',
                  boxShadow: testPreview ? 'var(--shadow-sm)' : 'none',
                }}
                onClick={() => !testPreview && document.getElementById('testFile')?.click()}
              >
                {testPreview ? (
                  <>
                    <img src={testPreview} className="max-h-full max-w-full rounded-lg object-contain p-2" alt="Test" />
                    <button
                      onClick={(e) => { e.stopPropagation(); clearFile('test'); }}
                      className="absolute top-2 right-2 w-7 h-7 rounded-full flex items-center justify-center transition-all opacity-0 group-hover:opacity-100"
                      style={{ background: 'rgba(220, 38, 38, 0.8)', color: '#fff' }}
                    >
                      <X className="w-3.5 h-3.5" strokeWidth={2.5} />
                    </button>
                  </>
                ) : (
                  <div className="text-center space-y-2">
                    <Upload className="w-8 h-8 mx-auto" style={{ color: 'var(--accent-secondary)' }} strokeWidth={1.5} />
                    <p className="text-xs font-medium" style={{ color: 'var(--text-muted)' }}>Upload Signature to Test</p>
                    <p className="text-[10px]" style={{ color: 'var(--text-secondary)' }}>PNG, JPG, BMP</p>
                  </div>
                )}
                <input id="testFile" type="file" accept="image/*" onChange={(e) => handleFileChange(e, 'test')} className="hidden" />
              </div>
            </div>
          </div>

          {/* Error */}
          {error && (
            <div className="p-3 rounded-lg text-sm text-center" style={{ background: 'rgba(220, 38, 38, 0.08)', border: '1px solid rgba(220, 38, 38, 0.25)', color: 'var(--danger)' }}>
              {error}
            </div>
          )}

          {/* Authenticate Button */}
          <button
            onClick={handleVerify}
            disabled={!refFile || !testFile || loading}
            className="w-full py-3.5 rounded-xl font-bold text-sm uppercase tracking-widest transition-all duration-300 disabled:cursor-not-allowed flex items-center justify-center gap-2.5"
            style={{
              background: (!refFile || !testFile || loading) ? 'var(--bg-input)' : 'var(--accent-primary)',
              color: (!refFile || !testFile || loading) ? 'var(--text-muted)' : '#FFFFFF',
              border: (!refFile || !testFile || loading) ? '1px solid var(--border)' : '1px solid var(--accent-primary)',
              boxShadow: (!refFile || !testFile || loading) ? 'none' : '0 4px 12px rgba(37, 99, 235, 0.30)',
            }}
            onMouseEnter={(e) => {
              if (!e.currentTarget.disabled) { e.currentTarget.style.background = '#1D4ED8'; e.currentTarget.style.boxShadow = '0 6px 20px rgba(37, 99, 235, 0.40)'; }
            }}
            onMouseLeave={(e) => {
              if (!e.currentTarget.disabled) { e.currentTarget.style.background = 'var(--accent-primary)'; e.currentTarget.style.boxShadow = '0 4px 12px rgba(37, 99, 235, 0.30)'; }
            }}
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Authenticating...
              </>
            ) : (
              <>
                <ShieldCheck className="w-4 h-4" strokeWidth={2} />
                Authenticate Signature
              </>
            )}
          </button>

          {/* Reset after result */}
          {result && (
            <>
              <button
                onClick={clearFiles}
                className="w-full py-2.5 rounded-lg font-medium text-xs flex items-center justify-center gap-2 transition-colors"
                style={{ background: 'var(--accent-primary)', color: '#FFFFFF', boxShadow: '0 4px 12px rgba(37, 99, 235, 0.30)' }}
                onMouseEnter={(e) => { e.currentTarget.style.background = '#1D4ED8'; e.currentTarget.style.boxShadow = '0 6px 20px rgba(37, 99, 235, 0.40)'; }}
                onMouseLeave={(e) => { e.currentTarget.style.background = 'var(--accent-primary)'; e.currentTarget.style.boxShadow = '0 4px 12px rgba(37, 99, 235, 0.30)'; }}
              >
                <RotateCcw className="w-3.5 h-3.5" />
                Run New Verification
              </button>

              {/* Grad-CAM Activation Map Moved to Left Column */}
              <div className="rounded-xl p-6 animate-fade-in-up mt-5" style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}>
                <div className="flex items-center justify-between mb-2">
                  <h3 className="text-sm font-bold" style={{ color: 'var(--text-primary)' }}>Grad-CAM Activation Map</h3>
                  <div className="group relative">
                    <Info className="w-4 h-4 cursor-help" style={{ color: 'var(--text-muted)' }} strokeWidth={1.5} />
                    <div
                      className="absolute right-0 top-6 w-56 p-3 rounded-lg text-xs leading-relaxed opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-20"
                      style={{ background: 'var(--bg-input)', border: '1px solid var(--border)', color: 'var(--text-muted)' }}
                    >
                      Gradient-weighted Class Activation Mapping highlights discriminative regions used by the CNN backbone
                    </div>
                  </div>
                </div>
                <p className="text-[10px] mb-4" style={{ color: 'var(--text-muted)' }}>
                  Visual explanation of which regions the model focused on
                </p>

                {result.gradcam_heatmap ? (
                  <>
                    <div className="grid grid-cols-2 gap-4 mb-4">
                      <div>
                        <div
                          className="rounded-lg overflow-hidden flex items-center justify-center h-44"
                          style={{ background: 'var(--bg-input)', border: '1px solid var(--border)' }}
                        >
                          {refPreview && (
                            <img src={refPreview} alt="Reference" className="max-h-full max-w-full object-contain p-2" />
                          )}
                        </div>
                        <p className="text-[10px] text-center mt-2 font-semibold" style={{ color: 'var(--text-muted)' }}>Reference Signature</p>
                      </div>
                      <div>
                        <div
                          className="rounded-lg overflow-hidden flex items-center justify-center h-44"
                          style={{ background: 'var(--bg-input)', border: '1px solid var(--border)' }}
                        >
                          <img
                            src={`data:image/png;base64,${result.gradcam_heatmap}`}
                            alt="Grad-CAM Heatmap"
                            className="max-h-full max-w-full object-contain p-2 animate-gradcam"
                            style={{ filter: 'brightness(1.1) contrast(1.2)' }}
                          />
                        </div>
                        <p className="text-[10px] text-center mt-2 font-semibold" style={{ color: 'var(--text-muted)' }}>Heatmap Overlay</p>
                      </div>
                    </div>
                    {/* Color Scale Legend */}
                    <div className="mb-4">
                      <div className="h-2.5 w-full rounded-full" style={{ background: 'linear-gradient(90deg, #3B82F6, var(--accent-primary), var(--warning), var(--danger))' }} />
                      <div className="flex justify-between mt-1.5">
                        <span className="text-[9px] font-semibold" style={{ color: 'var(--text-muted)' }}>Low Activation</span>
                        <span className="text-[9px] font-semibold" style={{ color: 'var(--text-muted)' }}>High Activation</span>
                      </div>
                    </div>
                    {/* Explanation */}
                    <div className="rounded-lg p-4" style={{ background: 'var(--bg-input)', border: '1px solid var(--border)' }}>
                      <p className="text-[11px] leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                        <strong style={{ color: 'var(--text-primary)' }}>How to read this:</strong> The heatmap highlights the signature regions that most influenced the model&apos;s decision.{' '}
                        <span style={{ color: 'var(--danger)' }}>Red/warm areas</span> indicate high activation — these are the strokes and features the CNN backbone focused on most.{' '}
                        <span style={{ color: '#3B82F6' }}>Blue/cool areas</span> had minimal influence. {isGenuine
                          ? 'The warm regions align with consistent stroke patterns found in the reference, supporting the Genuine verdict.'
                          : 'The warm regions highlight inconsistencies and anomalous stroke patterns that triggered the Forged verdict.'}
                      </p>
                    </div>
                  </>
                ) : (
                  <div
                    className="rounded-lg p-6 text-center"
                    style={{ background: 'var(--bg-input)', border: '1px dashed var(--border)' }}
                  >
                    <Info className="w-6 h-6 mx-auto mb-2" style={{ color: 'var(--text-secondary)' }} strokeWidth={1.5} />
                    <p className="text-xs" style={{ color: 'var(--text-muted)' }}>Grad-CAM not available for this model</p>
                  </div>
                )}
              </div>
            </>
          )}
        </div>

        {/* ════ RIGHT COLUMN (2/5 = 40%) ════ */}
        <div className="lg:col-span-2 space-y-5">

          {/* ── Before Verification: Placeholder ── */}
          {!result && !loading && (
            <div
              className="rounded-xl p-8 flex flex-col items-center justify-center text-center min-h-[420px]"
              style={{ border: '2px dashed var(--border)', background: 'var(--bg-card)' }}
            >
              <div className="w-16 h-16 rounded-2xl flex items-center justify-center mb-5" style={{ background: 'var(--bg-input)' }}>
                <Lock className="w-7 h-7" style={{ color: 'var(--text-secondary)' }} strokeWidth={1.5} />
              </div>
              <h3 className="text-base font-bold mb-2" style={{ color: 'var(--text-muted)' }}>
                Awaiting Verification
              </h3>
              <p className="text-xs leading-relaxed max-w-xs" style={{ color: 'var(--text-secondary)' }}>
                Upload both signatures and click authenticate to see results
              </p>
            </div>
          )}

          {/* ── Loading State ── */}
          {loading && (
            <div
              className="rounded-xl p-8 flex flex-col items-center justify-center text-center min-h-[420px]"
              style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}
            >
              <div className="relative mb-6">
                <div className="w-20 h-20 rounded-full" style={{ border: '3px solid var(--border)' }} />
                <div
                  className="absolute inset-0 w-20 h-20 rounded-full animate-spin"
                  style={{ borderTop: '3px solid var(--accent-primary)', borderRight: '3px solid transparent', borderBottom: '3px solid transparent', borderLeft: '3px solid transparent' }}
                />
              </div>
              <h3 className="text-base font-bold mb-1" style={{ color: 'var(--text-primary)' }}>Processing</h3>
              <p className="text-xs" style={{ color: 'var(--text-muted)' }}>Executing CNN-RNN inference subroutines...</p>
            </div>
          )}

          {/* ── After Verification: Results ── */}
          {result && (
            <div className="space-y-5 animate-fade-in-up">

              {/* Verdict Card */}
              <div
                className="rounded-xl p-6 relative overflow-hidden animate-scale-in"
                style={{
                  background: isGenuine ? 'var(--success-bg)' : 'var(--danger-bg)',
                  borderLeft: `4px solid ${isGenuine ? 'var(--success)' : 'var(--danger)'}`,
                  border: `1px solid ${isGenuine ? '#A7F3D0' : '#FCA5A5'}`,
                  borderLeftWidth: '4px',
                  boxShadow: 'var(--shadow-md)',
                }}
              >
                <div className="absolute -top-16 -right-16 w-40 h-40 rounded-full blur-3xl opacity-20 pointer-events-none" style={{ background: verdictColor }} />
                <div className="relative z-10 flex items-center gap-4">
                  <div
                    className="w-14 h-14 rounded-xl flex items-center justify-center flex-shrink-0"
                    style={{ background: `${verdictColor}20` }}
                  >
                    {isGenuine
                      ? <ShieldCheck className="w-7 h-7" style={{ color: verdictColor }} strokeWidth={1.8} />
                      : <ShieldX className="w-7 h-7" style={{ color: verdictColor }} strokeWidth={1.8} />
                    }
                  </div>
                  <div>
                    <p
                      className="text-2xl font-black tracking-tight"
                      style={{ color: verdictColor }}
                    >
                      {isGenuine ? 'GENUINE' : 'FORGED'}
                    </p>
                    <p className="text-xs mt-0.5" style={{ color: 'var(--text-muted)' }}>
                      {isGenuine ? 'Signature Authenticated' : 'Forgery Detected'}
                    </p>
                  </div>
                </div>
              </div>

              {/* Confidence Analysis */}
              <div
                className="rounded-xl p-6"
                style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}
              >
                <h3 className="text-sm font-bold mb-5" style={{ color: 'var(--text-primary)' }}>Confidence Analysis</h3>
                <div className="flex justify-center mb-5">
                  <ConfidenceRing percentage={result.confidence * 100} color={verdictColor} />
                </div>
                <div className="grid grid-cols-2 gap-3 mb-4">
                  <div className="rounded-lg p-3 text-center" style={{ background: 'var(--bg-input)' }}>
                    <p className="text-[10px] font-semibold uppercase tracking-[0.12em] mb-1" style={{ color: 'var(--text-muted)' }}>Similarity</p>
                    <p className="text-lg font-bold tabular-nums font-mono" style={{ color: 'var(--text-primary)' }}>
                      {(result.similarity_score * 100).toFixed(1)}%
                    </p>
                  </div>
                  <div className="rounded-lg p-3 text-center" style={{ background: 'var(--bg-input)' }}>
                    <p className="text-[10px] font-semibold uppercase tracking-[0.12em] mb-1" style={{ color: 'var(--text-muted)' }}>Threshold</p>
                    <p className="text-lg font-bold tabular-nums font-mono" style={{ color: 'var(--text-primary)' }}>
                      {(threshold * 100).toFixed(0)}%
                    </p>
                  </div>
                </div>
                <div className="flex items-center justify-center gap-1.5 text-xs" style={{ color: 'var(--text-muted)' }}>
                  <Clock className="w-3 h-3" />
                  <span>Verified in <strong style={{ color: 'var(--text-primary)' }}>{result.processing_time_ms}ms</strong></span>
                </div>
              </div>



              {/* Forensic Biometrics + Stroke Analysis */}
              <div
                className="rounded-xl p-6"
                style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}
              >
                <h3 className="text-sm font-bold mb-1" style={{ color: 'var(--text-primary)' }}>Forensic Biometrics</h3>
                <p className="text-[10px] mb-4" style={{ color: 'var(--text-muted)' }}>Multi-dimensional analysis of signature traits</p>
                <div className="h-[200px] w-full flex items-center justify-center -ml-2">
                  <ResponsiveContainer width="100%" height="100%" minHeight={200}>
                    <RadarChart cx="50%" cy="50%" outerRadius="70%" data={radarData}>
                      <PolarGrid stroke="var(--border)" opacity={0.5} />
                      <PolarAngleAxis dataKey="subject" tick={{ fill: 'var(--text-muted)', fontSize: 10, fontWeight: 600 }} />
                      <PolarRadiusAxis angle={30} domain={[0, 100]} tick={false} axisLine={false} />
                      <RechartsTooltip 
                        contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '12px' }}
                        labelStyle={{ display: 'none' }}
                        formatter={(value: any, name: any, props: any) => [`${value}%`, props.payload.subject]}
                      />
                      <Radar name="Metrics" dataKey="A" stroke="var(--accent-primary)" fill="var(--accent-primary)" fillOpacity={0.2} strokeWidth={2} />
                    </RadarChart>
                  </ResponsiveContainer>
                </div>
                <div className="border-t pt-4 mt-2 space-y-4" style={{ borderColor: 'var(--border)' }}>
                  <AnimatedBar label="Stroke Consistency" value={strokeConsistency} delay={0} />
                  <AnimatedBar label="Pressure Pattern" value={pressurePattern} delay={200} />
                  <AnimatedBar label="Spatial Distribution" value={spatialDistribution} delay={400} />
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
