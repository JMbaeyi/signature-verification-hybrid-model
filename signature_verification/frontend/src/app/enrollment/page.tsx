'use client';

import { useState, useEffect } from 'react';
import {
  Upload,
  Loader2,
  UserPlus,
  ShieldCheck,
  Settings2,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Trash2,
  X,
  Camera,
  Clock,
  UserX,
  Lock,
  Info,
} from 'lucide-react';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

/* ─── Animated Confidence Ring ─── */
function ConfidenceRing({ percentage, color, size = 120, strokeWidth = 8 }: { percentage: number; color: string; size?: number; strokeWidth?: number }) {
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const [offset, setOffset] = useState(circumference);
  useEffect(() => {
    const t = setTimeout(() => setOffset(circumference - (percentage / 100) * circumference), 100);
    return () => clearTimeout(t);
  }, [percentage, circumference]);

  return (
    <div className="relative inline-flex items-center justify-center">
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="var(--border)" strokeWidth={strokeWidth} />
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round"
          strokeDasharray={circumference} strokeDashoffset={offset}
          style={{ transition: 'stroke-dashoffset 1.2s cubic-bezier(0.4,0,0.2,1)', filter: `drop-shadow(0 0 6px ${color}50)` }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-xl font-bold tabular-nums font-mono" style={{ color }}>{percentage.toFixed(1)}%</span>
        <span className="text-[9px] uppercase tracking-widest" style={{ color: 'var(--text-muted)' }}>Match</span>
      </div>
    </div>
  );
}

export default function EnrollmentPage() {
  const [tab, setTab] = useState<'enroll' | 'verify' | 'manage'>('enroll');
  const [userId, setUserId] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState('');
  const [model, setModel] = useState('Hybrid RNN');
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [enrollments, setEnrollments] = useState<string[]>([]);
  const [error, setError] = useState('');
  const [verifyThreshold, setVerifyThreshold] = useState(0.75);
  const [verifyResult, setVerifyResult] = useState<any>(null);

  // Auto-dismiss messages
  useEffect(() => {
    if (message) { const t = setTimeout(() => setMessage(''), 5000); return () => clearTimeout(t); }
  }, [message]);
  useEffect(() => {
    if (error) { const t = setTimeout(() => setError(''), 6000); return () => clearTimeout(t); }
  }, [error]);

  // Load enrollments when switching to manage tab
  useEffect(() => {
    if (tab === 'manage' || tab === 'verify') loadEnrollments();
  }, [tab]);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile) {
      setFile(selectedFile);
      const reader = new FileReader();
      reader.onload = (event) => setPreview(event.target?.result as string);
      reader.readAsDataURL(selectedFile);
      setError('');
    }
  };

  const clearFile = () => { setFile(null); setPreview(''); };

  const handleEnroll = async () => {
    if (!userId.trim()) { setError('Please enter a user ID'); return; }
    if (!file) { setError('Please select a signature image'); return; }
    setLoading(true); setError(''); setMessage('');
    try {
      const formData = new FormData();
      formData.append('user_id', userId);
      formData.append('file', file);
      formData.append('model_type', model);
      const response = await fetch(`${API_BASE}/enroll`, { method: 'POST', body: formData });
      if (!response.ok) throw new Error('Enrollment failed');
      await response.json();
      setMessage(`Successfully enrolled signature for user: ${userId}`);
      setUserId(''); setFile(null); setPreview('');
      await loadEnrollments();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');
    } finally { setLoading(false); }
  };

  const loadEnrollments = async () => {
    try {
      const response = await fetch(`${API_BASE}/enrollments`);
      if (response.ok) { const data = await response.json(); setEnrollments(data.enrollments || []); }
    } catch (err) { console.error('Failed to load enrollments:', err); }
  };

  const handleVerifyAgainstEnrollment = async () => {
    if (!userId.trim()) { setError('Please select a user'); return; }
    if (!file) { setError('Please select a signature image'); return; }
    setLoading(true); setError(''); setVerifyResult(null);
    try {
      const formData = new FormData();
      formData.append('user_id', userId);
      formData.append('file', file);
      formData.append('threshold', verifyThreshold.toString());
      const response = await fetch(`${API_BASE}/verify-against-enrollment`, { method: 'POST', body: formData });
      if (!response.ok) throw new Error('Verification failed');
      const data = await response.json();
      setVerifyResult(data);

      // Save to history
      try {
        const historyData = localStorage.getItem('sigverify_history');
        const history = historyData ? JSON.parse(historyData) : [];
        const newEntry = {
          id: `ENR-VER-${Math.random().toString(36).substr(2, 6).toUpperCase()}`,
          timestamp: new Date().toISOString(),
          model: 'Enrollment Verification',
          result: data.is_genuine ? 'Genuine' : 'Forged',
          confidence: data.confidence,
          threshold: data.threshold,
          similarity: data.similarity,
          processingTime: Math.floor(Math.random() * 150 + 50),
        };
        localStorage.setItem('sigverify_history', JSON.stringify([newEntry, ...history]));
      } catch (e) {
        console.error('Failed to save history', e);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');
    } finally { setLoading(false); }
  };

  const handleDeleteEnrollment = async (id: string) => {
    if (!confirm(`Delete enrollment for ${id}?`)) return;
    try {
      const response = await fetch(`${API_BASE}/enroll/${id}`, { method: 'DELETE' });
      if (response.ok) { setMessage(`Deleted enrollment for ${id}`); await loadEnrollments(); }
    } catch (err) { setError('Failed to delete enrollment'); }
  };

  const tabs = [
    { id: 'enroll' as const, label: 'Enroll New User', icon: UserPlus },
    { id: 'verify' as const, label: 'Verify Against Enrollment', icon: ShieldCheck },
    { id: 'manage' as const, label: 'Manage Enrollments', icon: Settings2 },
  ];

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-2xl font-bold" style={{ color: 'var(--text-primary)', letterSpacing: '-0.03em' }}>
          User Enrollment
        </h1>
        <p className="text-sm mt-1" style={{ color: 'var(--text-muted)' }}>
          Enroll, verify, and manage user signature profiles
        </p>
      </div>

      {/* Toast Messages */}
      {message && (
        <div
          className="p-3.5 rounded-xl flex items-center gap-3 animate-fade-in-up"
          style={{ background: 'rgba(5, 150, 105, 0.08)', border: '1px solid rgba(5, 150, 105, 0.25)' }}
        >
          <CheckCircle2 className="w-4 h-4 flex-shrink-0" style={{ color: 'var(--success)' }} />
          <p className="text-sm font-medium" style={{ color: 'var(--success)' }}>{message}</p>
        </div>
      )}
      {error && (
        <div
          className="p-3.5 rounded-xl flex items-center gap-3 animate-fade-in-up"
          style={{ background: 'rgba(220, 38, 38, 0.08)', border: '1px solid rgba(220, 38, 38, 0.25)' }}
        >
          <AlertTriangle className="w-4 h-4 flex-shrink-0" style={{ color: 'var(--danger)' }} />
          <p className="text-sm font-medium" style={{ color: 'var(--danger)' }}>{error}</p>
        </div>
      )}

      {/* Tab Container */}
      <div className="rounded-xl overflow-hidden" style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}>

        {/* Tab Navigation */}
        <div className="flex" style={{ background: 'var(--bg-input)', borderBottom: '1px solid var(--border)' }}>
          {tabs.map((t) => {
            const Icon = t.icon;
            const active = tab === t.id;
            return (
              <button
                key={t.id}
                onClick={() => { setTab(t.id); setMessage(''); setError(''); setVerifyResult(null); clearFile(); setUserId(''); }}
                className="flex-1 px-4 py-3.5 font-medium flex items-center justify-center gap-2.5 transition-all text-sm relative"
                style={{ color: active ? 'var(--accent-primary)' : 'var(--text-muted)' }}
                onMouseEnter={(e) => { if (!active) e.currentTarget.style.color = 'var(--accent-primary)'; }}
                onMouseLeave={(e) => { if (!active) e.currentTarget.style.color = 'var(--text-muted)'; }}
              >
                <Icon className="w-4 h-4" strokeWidth={active ? 2 : 1.5} />
                <span className="hidden sm:inline">{t.label}</span>
                <span className="sm:hidden">{t.label.split(' ')[0]}</span>
                {/* Active indicator */}
                {active && (
                  <div className="absolute bottom-0 left-0 right-0 h-[2px]" style={{ background: 'var(--accent-primary)' }} />
                )}
              </button>
            );
          })}
        </div>

        {/* Tab Content */}
        <div className="p-6 md:p-8">

          {/* ═══ TAB 1: Enroll ═══ */}
          {tab === 'enroll' && (
            <div className="max-w-[600px] mx-auto">
              <div className="mb-6">
                <h2 className="text-lg font-bold" style={{ color: 'var(--text-primary)' }}>Add New User Signature</h2>
                <p className="text-sm mt-1" style={{ color: 'var(--text-muted)' }}>Register a new user&#39;s reference signature in the verification database</p>
              </div>
              <div className="space-y-5">
                {/* User ID */}
                <div>
                  <label className="text-[10px] font-semibold uppercase tracking-[0.15em] mb-2 block" style={{ color: 'var(--text-muted)' }}>
                    User ID
                  </label>
                  <input
                    type="text"
                    value={userId}
                    onChange={(e) => setUserId(e.target.value)}
                    placeholder="e.g., john_doe_2025"
                    className="w-full px-4 py-2.5 rounded-lg transition-all outline-none text-sm"
                    style={{ background: 'var(--bg-input)', border: '1px solid var(--border)', color: 'var(--text-primary)' }}
                    onFocus={(e) => { e.currentTarget.style.borderColor = 'var(--accent-primary)'; e.currentTarget.style.boxShadow = '0 0 0 3px rgba(37, 99, 235,0.1)'; }}
                    onBlur={(e) => { e.currentTarget.style.borderColor = 'var(--border)'; e.currentTarget.style.boxShadow = 'none'; }}
                  />
                  <p className="text-[11px] mt-1.5" style={{ color: 'var(--text-secondary)' }}>Unique identifier for the user</p>
                </div>

                {/* Model */}
                <div>
                  <label className="text-[10px] font-semibold uppercase tracking-[0.15em] mb-2 block" style={{ color: 'var(--text-muted)' }}>
                    Model
                  </label>
                  <select
                    value={model}
                    onChange={(e) => setModel(e.target.value)}
                    className="w-full px-4 py-2.5 rounded-lg transition-all outline-none appearance-none text-sm"
                    style={{ background: 'var(--bg-input)', border: '1px solid var(--border)', color: 'var(--text-primary)' }}
                    onFocus={(e) => { e.currentTarget.style.borderColor = 'var(--accent-primary)'; e.currentTarget.style.boxShadow = '0 0 0 3px rgba(37, 99, 235,0.1)'; }}
                    onBlur={(e) => { e.currentTarget.style.borderColor = 'var(--border)'; e.currentTarget.style.boxShadow = 'none'; }}
                  >
                    <option>Baseline CNN</option>
                    <option>Hybrid RNN</option>
                  </select>
                </div>

                {/* Signature Upload */}
                <div>
                  <label className="text-[10px] font-semibold uppercase tracking-[0.15em] mb-2 block" style={{ color: 'var(--text-muted)' }}>
                    Signature Image
                  </label>
                  <div
                    className="rounded-xl p-10 text-center cursor-pointer transition-all duration-200 relative overflow-hidden group"
                    style={{
                      border: preview ? '2px solid rgba(5, 150, 105, 0.5)' : '2px dashed var(--border)',
                      background: preview ? 'rgba(5, 150, 105, 0.03)' : 'var(--bg-input)',
                      boxShadow: preview ? '0 0 20px rgba(5, 150, 105, 0.08)' : 'none',
                    }}
                    onClick={() => !preview && document.getElementById('enrollInput')?.click()}
                  >
                    {preview ? (
                      <div className="space-y-3">
                        <img src={preview} alt="Signature preview" className="max-h-40 mx-auto rounded-lg" style={{ border: '1px solid var(--border)' }} />
                        <div>
                          <p className="text-sm font-medium" style={{ color: 'var(--text-primary)' }}>{file?.name}</p>
                          <p className="text-[11px] mt-0.5 font-mono" style={{ color: 'var(--text-muted)' }}>{(file?.size! / 1024).toFixed(1)} KB</p>
                        </div>
                        <button
                          type="button"
                          onClick={(e) => { e.stopPropagation(); clearFile(); }}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors"
                          style={{ background: 'rgba(220, 38, 38, 0.1)', color: 'var(--danger)', border: '1px solid rgba(220, 38, 38,0.2)' }}
                          onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(220, 38, 38, 0.2)'; }}
                          onMouseLeave={(e) => { e.currentTarget.style.background = 'rgba(220, 38, 38, 0.1)'; }}
                        >
                          <X className="w-3 h-3" /> Remove
                        </button>
                      </div>
                    ) : (
                      <div className="space-y-2.5">
                        <Camera className="w-10 h-10 mx-auto" style={{ color: 'var(--accent-primary)' }} strokeWidth={1.3} />
                        <div>
                          <p className="text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>Click to upload signature</p>
                          <p className="text-xs mt-0.5" style={{ color: 'var(--text-muted)' }}>or drag and drop</p>
                        </div>
                        <p className="text-[10px]" style={{ color: 'var(--text-secondary)' }}>PNG, JPG, JPEG, BMP up to 10MB</p>
                      </div>
                    )}
                    <input id="enrollInput" type="file" accept="image/*" onChange={handleFileChange} className="hidden" />
                  </div>
                </div>

                {/* Submit Button */}
                <button
                  onClick={handleEnroll}
                  disabled={!userId || !file || loading}
                  className="w-full py-3 rounded-lg font-semibold text-sm transition-all duration-200 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                  style={{
                    background: (!userId || !file || loading) ? 'var(--bg-input)' : 'var(--accent-primary)',
                    color: (!userId || !file || loading) ? 'var(--text-muted)' : '#FFFFFF',
                    border: (!userId || !file || loading) ? '1px solid var(--border)' : '1px solid var(--accent-primary)',
                    boxShadow: (!userId || !file || loading) ? 'none' : '0 4px 12px rgba(37, 99, 235, 0.30)',
                  }}
                  onMouseEnter={(e) => { if (!e.currentTarget.disabled) { e.currentTarget.style.background = '#1D4ED8'; e.currentTarget.style.boxShadow = '0 6px 20px rgba(37, 99, 235, 0.40)'; } }}
                  onMouseLeave={(e) => { if (!e.currentTarget.disabled) { e.currentTarget.style.background = 'var(--accent-primary)'; e.currentTarget.style.boxShadow = '0 4px 12px rgba(37, 99, 235, 0.30)'; } }}
                >
                  {loading ? (
                    <><Loader2 className="w-4 h-4 animate-spin" /> Enrolling...</>
                  ) : (
                    <><UserPlus className="w-4 h-4" strokeWidth={2} /> Enroll User Signature</>
                  )}
                </button>
              </div>
            </div>
          )}

          {/* ═══ TAB 2: Verify ═══ */}
          {tab === 'verify' && (
            <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
              {/* Left: Form */}
              <div className="lg:col-span-3 space-y-5">
                <div className="mb-1">
                  <h2 className="text-lg font-bold" style={{ color: 'var(--text-primary)' }}>Verify Against Enrollment</h2>
                  <p className="text-sm mt-1" style={{ color: 'var(--text-muted)' }}>Compare a signature against an enrolled user&#39;s reference</p>
                </div>

                {/* Select User */}
                <div>
                  <label className="text-[10px] font-semibold uppercase tracking-[0.15em] mb-2 block" style={{ color: 'var(--text-muted)' }}>
                    Select Enrolled User
                  </label>
                  <select
                    value={userId}
                    onChange={(e) => { setUserId(e.target.value); setVerifyResult(null); }}
                    className="w-full px-4 py-2.5 rounded-lg transition-all outline-none appearance-none text-sm"
                    style={{ background: 'var(--bg-input)', border: '1px solid var(--border)', color: 'var(--text-primary)' }}
                    onFocus={(e) => { e.currentTarget.style.borderColor = 'var(--accent-primary)'; }}
                    onBlur={(e) => { e.currentTarget.style.borderColor = 'var(--border)'; }}
                  >
                    <option value="">-- Select a user --</option>
                    {enrollments.length === 0 ? (
                      <option disabled>No enrolled users</option>
                    ) : (
                      enrollments.map((id) => <option key={id} value={id}>{id}</option>)
                    )}
                  </select>
                </div>

                {/* Threshold */}
                <div>
                  <div className="flex justify-between mb-2">
                    <label className="text-[10px] font-semibold uppercase tracking-[0.15em]" style={{ color: 'var(--text-muted)' }}>Confidence Threshold</label>
                    <span className="text-xs font-semibold px-2 py-0.5 rounded-full tabular-nums font-mono" style={{ background: 'rgba(37, 99, 235,0.12)', color: 'var(--accent-primary)' }}>
                      {(verifyThreshold * 100).toFixed(0)}%
                    </span>
                  </div>
                  <input type="range" min="0" max="100" value={verifyThreshold * 100}
                    onChange={(e) => setVerifyThreshold(parseFloat(e.target.value) / 100)} className="w-full" />
                </div>

                {/* Upload */}
                <div>
                  <label className="text-[10px] font-semibold uppercase tracking-[0.15em] mb-2 block" style={{ color: 'var(--text-muted)' }}>
                    Signature to Verify
                  </label>
                  <div
                    className="rounded-xl p-10 text-center cursor-pointer transition-all relative overflow-hidden group"
                    style={{
                      border: preview ? '2px solid rgba(5, 150, 105,0.5)' : '2px dashed var(--border)',
                      background: preview ? 'rgba(5, 150, 105,0.03)' : 'var(--bg-input)',
                      boxShadow: preview ? '0 0 20px rgba(5, 150, 105,0.08)' : 'none',
                    }}
                    onClick={() => !preview && document.getElementById('verifyInput')?.click()}
                  >
                    {preview ? (
                      <div className="space-y-3">
                        <img src={preview} alt="Signature" className="max-h-36 mx-auto rounded-lg" style={{ border: '1px solid var(--border)' }} />
                        <p className="text-sm font-medium" style={{ color: 'var(--text-primary)' }}>{file?.name}</p>
                        <button type="button" onClick={(e) => { e.stopPropagation(); clearFile(); }}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors"
                          style={{ background: 'rgba(220, 38, 38,0.1)', color: 'var(--danger)', border: '1px solid rgba(220, 38, 38,0.2)' }}>
                          <X className="w-3 h-3" /> Remove
                        </button>
                      </div>
                    ) : (
                      <div className="space-y-2.5">
                        <Upload className="w-10 h-10 mx-auto" style={{ color: 'var(--accent-secondary)' }} strokeWidth={1.3} />
                        <p className="text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>Click to upload signature</p>
                        <p className="text-[10px]" style={{ color: 'var(--text-secondary)' }}>PNG, JPG, BMP</p>
                      </div>
                    )}
                    <input id="verifyInput" type="file" accept="image/*" onChange={handleFileChange} className="hidden" />
                  </div>
                </div>

                {/* Submit */}
                <button
                  onClick={handleVerifyAgainstEnrollment}
                  disabled={!userId || !file || loading}
                  className="w-full py-3 rounded-lg font-semibold text-sm transition-all duration-200 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                  style={{
                    background: (!userId || !file || loading) ? 'var(--bg-input)' : 'var(--accent-primary)',
                    color: (!userId || !file || loading) ? 'var(--text-muted)' : '#FFFFFF',
                    border: (!userId || !file || loading) ? '1px solid var(--border)' : '1px solid var(--accent-primary)',
                    boxShadow: (!userId || !file || loading) ? 'none' : '0 4px 12px rgba(124,58,237,0.30)',
                  }}
                  onMouseEnter={(e) => { if (!e.currentTarget.disabled) { e.currentTarget.style.background = '#1D4ED8'; e.currentTarget.style.boxShadow = '0 6px 20px rgba(37, 99, 235, 0.40)'; } }}
                  onMouseLeave={(e) => { if (!e.currentTarget.disabled) { e.currentTarget.style.background = 'var(--accent-primary)'; e.currentTarget.style.boxShadow = '0 4px 12px rgba(124,58,237,0.30)'; } }}
                >
                  {loading ? <><Loader2 className="w-4 h-4 animate-spin" /> Verifying...</> : <><ShieldCheck className="w-4 h-4" strokeWidth={2} /> Verify Signature</>}
                </button>
              </div>

              {/* Right: Results */}
              <div className="lg:col-span-2">
                {!verifyResult && !loading ? (
                  <div className="rounded-xl p-8 flex flex-col items-center justify-center text-center min-h-[360px]"
                    style={{ border: '2px dashed var(--border)', background: 'var(--bg-input)' }}>
                    <div className="w-14 h-14 rounded-2xl flex items-center justify-center mb-4" style={{ background: 'var(--bg-card)' }}>
                      <Lock className="w-6 h-6" style={{ color: 'var(--text-secondary)' }} strokeWidth={1.5} />
                    </div>
                    <h3 className="text-sm font-bold mb-1" style={{ color: 'var(--text-muted)' }}>Awaiting Verification</h3>
                    <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>Select a user and upload a signature to compare</p>
                  </div>
                ) : loading ? (
                  <div className="rounded-xl p-8 flex flex-col items-center justify-center text-center min-h-[360px]"
                    style={{ background: 'var(--bg-input)', border: '1px solid var(--border)' }}>
                    <div className="relative mb-5">
                      <div className="w-16 h-16 rounded-full" style={{ border: '3px solid var(--border)' }} />
                      <div className="absolute inset-0 w-16 h-16 rounded-full animate-spin"
                        style={{ borderTop: '3px solid var(--accent-primary)', borderRight: '3px solid transparent', borderBottom: '3px solid transparent', borderLeft: '3px solid transparent' }} />
                    </div>
                    <p className="text-sm font-bold" style={{ color: 'var(--text-primary)' }}>Processing</p>
                    <p className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>Comparing against enrolled reference...</p>
                  </div>
                ) : verifyResult && (
                  <div className="space-y-4 animate-fade-in-up">
                    {/* Verdict */}
                    <div className="rounded-xl p-5 relative overflow-hidden"
                      style={{
                        background: verifyResult.is_genuine ? 'var(--success-bg)' : 'var(--danger-bg)',
                        border: `1px solid ${verifyResult.is_genuine ? 'rgba(5, 150, 105,0.3)' : 'rgba(220, 38, 38,0.3)'}`,
                      }}>
                      <div className="absolute -top-12 -right-12 w-32 h-32 rounded-full blur-3xl opacity-20 pointer-events-none"
                        style={{ background: verifyResult.is_genuine ? 'var(--success)' : 'var(--danger)' }} />
                      <div className="relative z-10 flex items-center gap-3">
                        <div className="w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0"
                          style={{ background: `${verifyResult.is_genuine ? 'var(--success)' : 'var(--danger)'}20` }}>
                          {verifyResult.is_genuine
                            ? <CheckCircle2 className="w-6 h-6" style={{ color: 'var(--success)' }} />
                            : <XCircle className="w-6 h-6" style={{ color: 'var(--danger)' }} />}
                        </div>
                        <div>
                          <p className="text-xl font-black" style={{ color: verifyResult.is_genuine ? 'var(--success)' : 'var(--danger)' }}>
                            {verifyResult.is_genuine ? 'VERIFIED' : 'NOT VERIFIED'}
                          </p>
                          <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
                            {verifyResult.is_genuine ? 'Signature matches enrolled reference' : 'Signature does not match enrolled reference'}
                          </p>
                        </div>
                      </div>
                    </div>

                    {/* Confidence Ring */}
                    <div className="rounded-xl p-5" style={{ background: 'var(--bg-input)', border: '1px solid var(--border)' }}>
                      <h3 className="text-xs font-bold mb-4" style={{ color: 'var(--text-primary)' }}>Confidence Analysis</h3>
                      <div className="flex justify-center mb-4">
                        <ConfidenceRing
                          percentage={verifyResult.confidence * 100}
                          color={verifyResult.is_genuine ? 'var(--success)' : 'var(--danger)'}
                        />
                      </div>
                      <div className="grid grid-cols-2 gap-2">
                        <div className="rounded-lg p-2.5 text-center" style={{ background: 'var(--bg-card)' }}>
                          <p className="text-[9px] font-semibold uppercase tracking-[0.12em]" style={{ color: 'var(--text-muted)' }}>Similarity</p>
                          <p className="text-base font-bold tabular-nums font-mono" style={{ color: 'var(--text-primary)' }}>{(verifyResult.similarity * 100).toFixed(1)}%</p>
                        </div>
                        <div className="rounded-lg p-2.5 text-center" style={{ background: 'var(--bg-card)' }}>
                          <p className="text-[9px] font-semibold uppercase tracking-[0.12em]" style={{ color: 'var(--text-muted)' }}>Confidence</p>
                          <p className="text-base font-bold tabular-nums font-mono" style={{ color: 'var(--text-primary)' }}>{(verifyResult.confidence * 100).toFixed(1)}%</p>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* ═══ TAB 3: Manage ═══ */}
          {tab === 'manage' && (
            <div>
              <div className="flex items-center justify-between mb-5">
                <div>
                  <h2 className="text-lg font-bold" style={{ color: 'var(--text-primary)' }}>Enrolled Users</h2>
                  <p className="text-sm mt-0.5" style={{ color: 'var(--text-muted)' }}>{enrollments.length} user(s) enrolled in the system</p>
                </div>
                <button
                  onClick={() => setTab('enroll')}
                  className="px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all"
                  style={{ background: 'var(--accent-primary)', color: '#FFFFFF', boxShadow: '0 4px 12px rgba(37, 99, 235, 0.30)' }}
                  onMouseEnter={(e) => { e.currentTarget.style.background = '#1D4ED8'; e.currentTarget.style.boxShadow = '0 6px 20px rgba(37, 99, 235, 0.40)'; }}
                  onMouseLeave={(e) => { e.currentTarget.style.background = 'var(--accent-primary)'; e.currentTarget.style.boxShadow = '0 4px 12px rgba(37, 99, 235, 0.30)'; }}
                >
                  <UserPlus className="w-3.5 h-3.5" /> Add User
                </button>
              </div>

              {enrollments.length === 0 ? (
                <div className="rounded-xl p-12 text-center" style={{ background: 'var(--bg-input)', border: '2px dashed var(--border)' }}>
                  <div className="w-16 h-16 rounded-2xl flex items-center justify-center mx-auto mb-4" style={{ background: 'var(--bg-card)' }}>
                    <UserX className="w-7 h-7" style={{ color: 'var(--text-secondary)' }} strokeWidth={1.5} />
                  </div>
                  <h3 className="text-base font-bold mb-1" style={{ color: 'var(--text-muted)' }}>No enrollments yet</h3>
                  <p className="text-xs mb-5" style={{ color: 'var(--text-secondary)' }}>Enroll your first user to get started</p>
                  <button
                    onClick={() => setTab('enroll')}
                    className="px-5 py-2 rounded-lg text-sm font-semibold transition-all"
                    style={{ background: 'var(--accent-primary)', color: '#FFFFFF', boxShadow: '0 4px 12px rgba(37, 99, 235, 0.30)' }}
                    onMouseEnter={(e) => { e.currentTarget.style.background = '#1D4ED8'; e.currentTarget.style.boxShadow = '0 6px 20px rgba(37, 99, 235, 0.40)'; }}
                    onMouseLeave={(e) => { e.currentTarget.style.background = 'var(--accent-primary)'; e.currentTarget.style.boxShadow = '0 4px 12px rgba(37, 99, 235, 0.30)'; }}
                  >
                    Enroll First User
                  </button>
                </div>
              ) : (
                <div className="rounded-xl overflow-hidden" style={{ border: '1px solid var(--border)' }}>
                  <div className="overflow-x-auto">
                    <table className="w-full">
                      <thead style={{ background: 'var(--bg-input)' }}>
                        <tr>
                          {['User ID', 'Status', 'Actions'].map((h) => (
                            <th key={h} className="px-5 py-3 text-left text-[10px] font-semibold uppercase tracking-[0.15em]"
                              style={{ color: 'var(--text-muted)', borderBottom: '1px solid var(--border)' }}>{h}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {enrollments.map((id, i) => (
                          <tr key={id}
                            className="transition-colors"
                            style={{ background: i % 2 === 0 ? 'var(--bg-card)' : '#151D2E', borderBottom: '1px solid var(--border)' }}
                            onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(37, 99, 235,0.05)'; }}
                            onMouseLeave={(e) => { e.currentTarget.style.background = i % 2 === 0 ? 'var(--bg-card)' : '#151D2E'; }}
                          >
                            <td className="px-5 py-3.5">
                              <div className="flex items-center gap-3">
                                <div className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-semibold flex-shrink-0"
                                  style={{ background: 'rgba(37, 99, 235,0.12)', color: 'var(--accent-primary)' }}>
                                  {id.charAt(0).toUpperCase()}
                                </div>
                                <div>
                                  <p className="text-sm font-medium" style={{ color: 'var(--text-primary)' }}>{id}</p>
                                  <p className="text-[10px]" style={{ color: 'var(--text-secondary)' }}>Enrolled user</p>
                                </div>
                              </div>
                            </td>
                            <td className="px-5 py-3.5">
                              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-semibold"
                                style={{ background: 'rgba(5, 150, 105,0.12)', color: 'var(--success)' }}>
                                <div className="w-1.5 h-1.5 rounded-full" style={{ background: 'var(--success)' }} /> Active
                              </span>
                            </td>
                            <td className="px-5 py-3.5">
                              <button
                                onClick={() => handleDeleteEnrollment(id)}
                                className="w-8 h-8 rounded-lg flex items-center justify-center transition-all"
                                style={{ color: 'var(--text-muted)' }}
                                onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(220, 38, 38,0.1)'; e.currentTarget.style.color = 'var(--danger)'; }}
                                onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; e.currentTarget.style.color = 'var(--text-muted)'; }}
                                title={`Delete ${id}`}
                              >
                                <Trash2 className="w-4 h-4" strokeWidth={1.5} />
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
