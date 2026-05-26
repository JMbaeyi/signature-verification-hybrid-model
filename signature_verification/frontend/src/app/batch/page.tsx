'use client';

import { useState, useRef } from 'react';
import {
  Upload,
  Loader2,
  ShieldCheck,
  Download,
  FileText,
  CheckCircle2,
  XCircle,
  AlertCircle,
  Layers,
  Clock,
  BarChart3,
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from 'recharts';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface BatchResult {
  id: number;
  refName: string;
  testName: string;
  result: 'Genuine' | 'Forged';
  confidence: number;
  time: number;
}

export default function BatchPage() {
  const [refFiles, setRefFiles] = useState<File[]>([]);
  const [testFiles, setTestFiles] = useState<File[]>([]);
  const [modelType, setModelType] = useState('Hybrid RNN');
  const [threshold, setThreshold] = useState(0.75);
  const [running, setRunning] = useState(false);
  const [results, setResults] = useState<BatchResult[]>([]);
  const [progress, setProgress] = useState({ current: 0, total: 0 });
  const [error, setError] = useState('');
  const [completed, setCompleted] = useState(false);
  const [startTime, setStartTime] = useState(0);
  const [totalTime, setTotalTime] = useState(0);

  const models = ['Hybrid RNN', 'Baseline CNN'];

  const handleRefUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setRefFiles(Array.from(e.target.files));
      setError('');
      setCompleted(false);
      setResults([]);
    }
  };

  const handleTestUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setTestFiles(Array.from(e.target.files));
      setError('');
      setCompleted(false);
      setResults([]);
    }
  };

  const runBatch = async () => {
    if (refFiles.length === 0 || testFiles.length === 0) {
      setError('Please upload both reference and test signature files');
      return;
    }

    let pairCount = Math.max(refFiles.length, testFiles.length);
    if (refFiles.length > 1 && testFiles.length > 1 && refFiles.length !== testFiles.length) {
      pairCount = Math.min(refFiles.length, testFiles.length);
    }
    setRunning(true);
    setResults([]);
    setProgress({ current: 0, total: pairCount });
    setError('');
    setCompleted(false);
    setStartTime(Date.now());

    const batchResults: BatchResult[] = [];

    for (let i = 0; i < pairCount; i++) {
      try {
        const refFile = refFiles.length === 1 ? refFiles[0] : refFiles[i];
        const testFile = testFiles.length === 1 ? testFiles[0] : testFiles[i];
        
        const formData = new FormData();
        formData.append('reference', refFile);
        formData.append('test', testFile);
        formData.append('model_type', modelType);
        formData.append('threshold', threshold.toString());

        const pairStart = Date.now();
        const response = await fetch(`${API_BASE}/api/verify-pair`, {
          method: 'POST',
          body: formData,
        });

        if (!response.ok) throw new Error(`Pair ${i + 1} failed`);
        const data = await response.json();
        const pairTime = Date.now() - pairStart;

        const res: BatchResult = {
          id: i + 1,
          refName: refFile.name,
          testName: testFile.name,
          result: data.result,
          confidence: data.confidence,
          time: pairTime,
        };

        batchResults.push(res);
        setResults([...batchResults]);
        setProgress({ current: i + 1, total: pairCount });
      } catch (err) {
        batchResults.push({
          id: i + 1,
          refName: (refFiles.length === 1 ? refFiles[0] : refFiles[i]).name,
          testName: (testFiles.length === 1 ? testFiles[0] : testFiles[i]).name,
          result: 'Forged',
          confidence: 0,
          time: 0,
        });
        setResults([...batchResults]);
        setProgress({ current: i + 1, total: pairCount });
      }
    }

    setTotalTime(Date.now() - startTime);
    setRunning(false);
    setCompleted(true);
  };

  const downloadCSV = () => {
    const header = 'Pair ID,Reference,Test,Result,Confidence,Time (ms)\n';
    const rows = results.map((r) => `${r.id},${r.refName},${r.testName},${r.result},${(r.confidence * 100).toFixed(2)}%,${r.time}`).join('\n');
    const blob = new Blob([header + rows], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `sigverify_batch_${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const downloadPDF = () => {
    const genuine = results.filter((r) => r.result === 'Genuine').length;
    const forged = results.filter((r) => r.result === 'Forged').length;
    const avgConf = results.reduce((a, r) => a + r.confidence, 0) / results.length;

    // Generate a simple text report (real PDF would need a library)
    const report = `SIGVERIFY BATCH VERIFICATION REPORT\n${'='.repeat(40)}\nDate: ${new Date().toLocaleString()}\nModel: ${modelType}\nThreshold: ${(threshold * 100).toFixed(0)}%\n\nSUMMARY\n${'-'.repeat(20)}\nTotal Pairs: ${results.length}\nGenuine: ${genuine}\nForged: ${forged}\nAverage Confidence: ${(avgConf * 100).toFixed(2)}%\nTotal Time: ${(totalTime / 1000).toFixed(1)}s\n\nDETAILED RESULTS\n${'-'.repeat(20)}\n${results.map((r) => `#${r.id} | ${r.refName} vs ${r.testName} | ${r.result} | ${(r.confidence * 100).toFixed(1)}% | ${r.time}ms`).join('\n')}`;

    const blob = new Blob([report], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `sigverify_batch_report_${new Date().toISOString().split('T')[0]}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const genuineCount = results.filter((r) => r.result === 'Genuine').length;
  const forgedCount = results.filter((r) => r.result === 'Forged').length;
  const avgConfidence = results.length > 0 ? results.reduce((a, r) => a + r.confidence, 0) / results.length : 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold" style={{ color: 'var(--text-primary)', letterSpacing: '-0.03em' }}>Batch Verification</h1>
        <p className="text-sm mt-1" style={{ color: 'var(--text-muted)' }}>Process multiple signature pairs simultaneously with automated reporting</p>
      </div>

      {error && (
        <div className="p-3 rounded-xl flex items-center gap-3" style={{ background: 'rgba(220, 38, 38,0.08)', border: '1px solid rgba(220, 38, 38,0.25)' }}>
          <AlertCircle className="w-4 h-4 flex-shrink-0" style={{ color: 'var(--danger)' }} />
          <p className="text-sm font-medium" style={{ color: 'var(--danger)' }}>{error}</p>
        </div>
      )}

      {/* Upload + Config */}
      {!running && !completed && (
        <div className="space-y-5">
          {/* Upload Zones */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 rounded-full" style={{ background: 'var(--accent-primary)' }} />
                <span className="text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>Reference Signatures</span>
                {refFiles.length > 0 && <span className="text-xs px-2 py-0.5 rounded-full" style={{ background: 'rgba(5, 150, 105,0.12)', color: 'var(--success)' }}>{refFiles.length} files</span>}
              </div>
              <div className="h-40 rounded-xl flex flex-col items-center justify-center cursor-pointer transition-all"
                style={{ border: refFiles.length > 0 ? '2px solid rgba(5, 150, 105,0.5)' : '2px dashed var(--border)', background: refFiles.length > 0 ? 'rgba(5, 150, 105,0.03)' : 'var(--bg-card)' }}
                onClick={() => document.getElementById('refBatch')?.click()}
              >
                <Upload className="w-7 h-7 mb-2" style={{ color: refFiles.length > 0 ? 'var(--success)' : 'var(--accent-primary)' }} strokeWidth={1.3} />
                <p className="text-xs font-medium" style={{ color: 'var(--text-muted)' }}>{refFiles.length > 0 ? `${refFiles.length} reference images selected` : 'Click to select reference images'}</p>
                <p className="text-[10px] mt-1" style={{ color: 'var(--text-secondary)' }}>Select multiple PNG, JPG files</p>
                <input id="refBatch" type="file" accept="image/*" multiple onChange={handleRefUpload} className="hidden" />
              </div>
            </div>

            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 rounded-full" style={{ background: 'var(--accent-secondary)' }} />
                <span className="text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>Test Signatures</span>
                {testFiles.length > 0 && <span className="text-xs px-2 py-0.5 rounded-full" style={{ background: 'rgba(5, 150, 105,0.12)', color: 'var(--success)' }}>{testFiles.length} files</span>}
              </div>
              <div className="h-40 rounded-xl flex flex-col items-center justify-center cursor-pointer transition-all"
                style={{ border: testFiles.length > 0 ? '2px solid rgba(5, 150, 105,0.5)' : '2px dashed var(--border)', background: testFiles.length > 0 ? 'rgba(5, 150, 105,0.03)' : 'var(--bg-card)' }}
                onClick={() => document.getElementById('testBatch')?.click()}
              >
                <Upload className="w-7 h-7 mb-2" style={{ color: testFiles.length > 0 ? 'var(--success)' : 'var(--accent-secondary)' }} strokeWidth={1.3} />
                <p className="text-xs font-medium" style={{ color: 'var(--text-muted)' }}>{testFiles.length > 0 ? `${testFiles.length} test images selected` : 'Click to select test images'}</p>
                <p className="text-[10px] mt-1" style={{ color: 'var(--text-secondary)' }}>Match order with reference files</p>
                <input id="testBatch" type="file" accept="image/*" multiple onChange={handleTestUpload} className="hidden" />
              </div>
            </div>
          </div>

          {/* Config Row */}
          <div className="rounded-xl p-5 grid grid-cols-1 md:grid-cols-2 gap-6" style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}>
            <div>
              <label className="text-[10px] font-semibold uppercase tracking-[0.15em] mb-2 block" style={{ color: 'var(--text-muted)' }}>Model</label>
              <select value={modelType} onChange={(e) => setModelType(e.target.value)}
                className="w-full px-4 py-2.5 rounded-lg outline-none appearance-none text-sm"
                style={{ background: 'var(--bg-input)', border: '1px solid var(--border)', color: 'var(--text-primary)' }}>
                {models.map((m) => <option key={m} value={m}>{m}</option>)}
              </select>
            </div>
            <div>
              <div className="flex justify-between mb-2">
                <label className="text-[10px] font-semibold uppercase tracking-[0.15em]" style={{ color: 'var(--text-muted)' }}>Threshold</label>
                <span className="text-xs font-semibold px-2 py-0.5 rounded-full font-mono" style={{ background: 'rgba(37, 99, 235,0.12)', color: 'var(--accent-primary)' }}>{(threshold * 100).toFixed(0)}%</span>
              </div>
              <input type="range" min="0" max="100" value={threshold * 100} onChange={(e) => setThreshold(parseFloat(e.target.value) / 100)} className="w-full" />
            </div>
          </div>

          {/* Run Button */}
          <button onClick={runBatch} disabled={refFiles.length === 0 || testFiles.length === 0}
            className="w-full py-3.5 rounded-xl font-bold text-sm uppercase tracking-widest transition-all disabled:cursor-not-allowed flex items-center justify-center gap-2"
            style={{
              background: (refFiles.length === 0 || testFiles.length === 0) ? 'var(--bg-input)' : 'var(--accent-primary)',
              color: (refFiles.length === 0 || testFiles.length === 0) ? 'var(--text-muted)' : '#FFFFFF',
              border: (refFiles.length === 0 || testFiles.length === 0) ? '1px solid var(--border)' : '1px solid var(--accent-primary)',
              boxShadow: (refFiles.length === 0 || testFiles.length === 0) ? 'none' : '0 4px 12px rgba(37, 99, 235, 0.30)',
            }}
            onMouseEnter={(e) => { if (!e.currentTarget.disabled) { e.currentTarget.style.background = '#1D4ED8'; e.currentTarget.style.boxShadow = '0 6px 20px rgba(37, 99, 235, 0.40)'; } }}
            onMouseLeave={(e) => { if (!e.currentTarget.disabled) { e.currentTarget.style.background = 'var(--accent-primary)'; e.currentTarget.style.boxShadow = '0 4px 12px rgba(37, 99, 235, 0.30)'; } }}
          >
            <Layers className="w-4 h-4" /> Run Batch ({Math.min(refFiles.length, testFiles.length)} pairs)
          </button>
        </div>
      )}

      {/* Progress */}
      {(running || results.length > 0) && (
        <div className="space-y-5">
          {/* Progress Bar */}
          <div className="rounded-xl p-5" style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}>
            <div className="flex justify-between items-center mb-3">
              <p className="text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>
                {running ? 'Processing...' : 'Complete'}
              </p>
              <p className="text-xs font-medium tabular-nums font-mono" style={{ color: 'var(--accent-primary)' }}>
                {progress.current} of {progress.total} pairs
              </p>
            </div>
            <div className="w-full h-2 rounded-full overflow-hidden" style={{ background: 'var(--border)' }}>
              <motion.div className="h-full rounded-full" style={{ background: 'var(--accent-primary)' }}
                animate={{ width: `${progress.total > 0 ? (progress.current / progress.total) * 100 : 0}%` }}
                transition={{ duration: 0.3 }}
              />
            </div>
            {running && (
              <div className="flex items-center gap-2 mt-2">
                <Loader2 className="w-3 h-3 animate-spin" style={{ color: 'var(--accent-primary)' }} />
                <p className="text-xs" style={{ color: 'var(--text-muted)' }}>Executing CNN-RNN inference...</p>
              </div>
            )}
          </div>

          {/* Results Table */}
          {results.length > 0 && (
            <div className="rounded-xl overflow-hidden" style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead style={{ background: 'var(--bg-input)' }}>
                    <tr>
                      {['Pair', 'Reference', 'Test', 'Result', 'Confidence', 'Time'].map((h) => (
                        <th key={h} className="px-4 py-2.5 text-left text-[10px] font-semibold uppercase tracking-[0.12em]"
                          style={{ color: 'var(--text-muted)', borderBottom: '1px solid var(--border)' }}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    <AnimatePresence>
                      {results.map((r) => (
                        <motion.tr key={r.id}
                          initial={{ opacity: 0, x: -10 }}
                          animate={{ opacity: 1, x: 0 }}
                          transition={{ duration: 0.3 }}
                          style={{ borderBottom: '1px solid var(--border)', borderLeft: `3px solid ${r.result === 'Genuine' ? 'var(--success)' : 'var(--danger)'}` }}
                        >
                          <td className="px-4 py-2.5 text-xs font-semibold tabular-nums font-mono" style={{ color: 'var(--text-primary)' }}>#{r.id}</td>
                          <td className="px-4 py-2.5 text-xs truncate max-w-[140px]" style={{ color: 'var(--text-muted)' }}>{r.refName}</td>
                          <td className="px-4 py-2.5 text-xs truncate max-w-[140px]" style={{ color: 'var(--text-muted)' }}>{r.testName}</td>
                          <td className="px-4 py-2.5">
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold"
                              style={{ background: `${r.result === 'Genuine' ? 'rgba(5, 150, 105,0.12)' : 'rgba(220, 38, 38,0.12)'}`, color: r.result === 'Genuine' ? 'var(--success)' : 'var(--danger)' }}>
                              {r.result === 'Genuine' ? <CheckCircle2 className="w-2.5 h-2.5" /> : <XCircle className="w-2.5 h-2.5" />}
                              {r.result}
                            </span>
                          </td>
                          <td className="px-4 py-2.5">
                            <div className="flex items-center gap-2">
                              <div className="w-14 h-1 rounded-full overflow-hidden" style={{ background: 'var(--border)' }}>
                                <div className="h-full rounded-full" style={{ width: `${r.confidence * 100}%`, background: r.result === 'Genuine' ? 'var(--success)' : 'var(--danger)' }} />
                              </div>
                              <span className="text-xs font-medium tabular-nums font-mono" style={{ color: 'var(--text-primary)' }}>{(r.confidence * 100).toFixed(1)}%</span>
                            </div>
                          </td>
                          <td className="px-4 py-2.5 text-xs tabular-nums font-mono" style={{ color: 'var(--text-muted)' }}>{r.time}ms</td>
                        </motion.tr>
                      ))}
                    </AnimatePresence>
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Summary Card */}
          {completed && results.length > 0 && (
            <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4 }}
              className="rounded-xl p-6" style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}>
              <h3 className="text-base font-bold mb-4" style={{ color: 'var(--text-primary)' }}>Batch Summary</h3>
              <div className="grid grid-cols-2 md:grid-cols-5 gap-3 mb-5">
                <div className="rounded-lg p-3 text-center" style={{ background: 'var(--bg-input)' }}>
                  <p className="text-[9px] font-semibold uppercase tracking-[0.1em]" style={{ color: 'var(--text-muted)' }}>Total</p>
                  <p className="text-xl font-bold mt-0.5 font-mono" style={{ color: 'var(--text-primary)' }}>{results.length}</p>
                </div>
                <div className="rounded-lg p-3 text-center" style={{ background: 'var(--bg-input)' }}>
                  <p className="text-[9px] font-semibold uppercase tracking-[0.1em]" style={{ color: 'var(--text-muted)' }}>Genuine</p>
                  <p className="text-xl font-bold mt-0.5 font-mono" style={{ color: 'var(--success)' }}>{genuineCount}</p>
                </div>
                <div className="rounded-lg p-3 text-center" style={{ background: 'var(--bg-input)' }}>
                  <p className="text-[9px] font-semibold uppercase tracking-[0.1em]" style={{ color: 'var(--text-muted)' }}>Forged</p>
                  <p className="text-xl font-bold mt-0.5 font-mono" style={{ color: 'var(--danger)' }}>{forgedCount}</p>
                </div>
                <div className="rounded-lg p-3 text-center" style={{ background: 'var(--bg-input)' }}>
                  <p className="text-[9px] font-semibold uppercase tracking-[0.1em]" style={{ color: 'var(--text-muted)' }}>Avg Conf.</p>
                  <p className="text-xl font-bold mt-0.5 font-mono" style={{ color: 'var(--accent-primary)' }}>{(avgConfidence * 100).toFixed(1)}%</p>
                </div>
                <div className="rounded-lg p-3 text-center" style={{ background: 'var(--bg-input)' }}>
                  <p className="text-[9px] font-semibold uppercase tracking-[0.1em]" style={{ color: 'var(--text-muted)' }}>Time</p>
                  <p className="text-xl font-bold mt-0.5 font-mono" style={{ color: 'var(--text-primary)' }}>{(totalTime / 1000).toFixed(1)}s</p>
                </div>
              </div>
              
              {/* Chart & Explanation */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
                <div className="lg:col-span-2 rounded-xl p-5" style={{ background: 'var(--bg-input)', border: '1px solid var(--border)' }}>
                  <h4 className="text-sm font-bold mb-4" style={{ color: 'var(--text-primary)' }}>Confidence Distribution</h4>
                  <div className="h-[200px] w-full">
                    <ResponsiveContainer width="100%" height="100%" minHeight={200}>
                      <LineChart data={results.map(r => ({ name: `Pair ${r.id}`, testName: r.testName, confidence: Math.round(r.confidence * 100) }))} margin={{ top: 5, right: 10, left: -20, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="var(--border)" opacity={0.5} />
                        <XAxis dataKey="name" tick={{ fill: 'var(--text-muted)', fontSize: 10 }} axisLine={{ stroke: 'var(--border)' }} tickLine={false} />
                        <YAxis domain={[0, 100]} tick={{ fill: 'var(--text-muted)', fontSize: 10 }} axisLine={false} tickLine={false} />
                        <Tooltip 
                          contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '12px' }}
                          labelStyle={{ color: 'var(--text-muted)', marginBottom: '4px' }}
                          formatter={(value: any) => [`${value}%`, 'Confidence']}
                        />
                        <ReferenceLine y={threshold * 100} stroke="var(--danger)" strokeDasharray="3 3" label={{ position: 'top', value: 'Threshold', fill: 'var(--danger)', fontSize: 10 }} />
                        <Line type="monotone" dataKey="confidence" stroke="var(--accent-primary)" strokeWidth={3} dot={{ fill: 'var(--bg-card)', stroke: 'var(--accent-primary)', strokeWidth: 2, r: 4 }} activeDot={{ r: 6, fill: 'var(--accent-primary)' }} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>
                
                <div className="rounded-xl p-5 flex flex-col justify-center" style={{ background: 'var(--bg-input)', border: '1px solid var(--border)' }}>
                  <div className="w-10 h-10 rounded-lg flex items-center justify-center mb-3" style={{ background: 'rgba(37, 99, 235, 0.1)' }}>
                    <BarChart3 className="w-5 h-5" style={{ color: 'var(--accent-primary)' }} />
                  </div>
                  <h4 className="text-sm font-bold mb-2" style={{ color: 'var(--text-primary)' }}>Analysis Insights</h4>
                  <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                    This graph visualizes the verification confidence of each test signature compared to the reference.
                    Signatures plotting above the <span style={{ color: 'var(--danger)' }}>red threshold line</span> ({(threshold * 100).toFixed(0)}%) are considered <strong>Genuine</strong>, while those falling below are flagged as <strong>Forged</strong>.
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap gap-3">
                <button onClick={downloadCSV}
                  className="px-4 py-2.5 rounded-lg text-xs font-semibold flex items-center gap-2 transition-all"
                  style={{ background: 'var(--accent-primary)', color: '#FFFFFF', boxShadow: '0 4px 12px rgba(37, 99, 235, 0.30)' }}
                  onMouseEnter={(e) => { e.currentTarget.style.background = '#1D4ED8'; e.currentTarget.style.boxShadow = '0 6px 20px rgba(37, 99, 235, 0.40)'; }}
                  onMouseLeave={(e) => { e.currentTarget.style.background = 'var(--accent-primary)'; e.currentTarget.style.boxShadow = '0 4px 12px rgba(37, 99, 235, 0.30)'; }}
                >
                  <Download className="w-3.5 h-3.5" /> Download Report (CSV)
                </button>
                <button onClick={downloadPDF}
                  className="px-4 py-2.5 rounded-lg text-xs font-semibold flex items-center gap-2 transition-all"
                  style={{ background: 'var(--accent-primary)', color: '#FFFFFF', boxShadow: '0 4px 12px rgba(37, 99, 235, 0.30)' }}
                  onMouseEnter={(e) => { e.currentTarget.style.background = '#1D4ED8'; e.currentTarget.style.boxShadow = '0 6px 20px rgba(37, 99, 235, 0.40)'; }}
                  onMouseLeave={(e) => { e.currentTarget.style.background = 'var(--accent-primary)'; e.currentTarget.style.boxShadow = '0 4px 12px rgba(37, 99, 235, 0.30)'; }}
                >
                  <FileText className="w-3.5 h-3.5" /> Download Report (TXT)
                </button>
                <button onClick={() => { setCompleted(false); setResults([]); setRefFiles([]); setTestFiles([]); }}
                  className="px-4 py-2.5 rounded-lg text-xs font-semibold flex items-center gap-2 transition-all"
                  style={{ background: 'var(--accent-primary)', color: '#FFFFFF', boxShadow: '0 4px 12px rgba(124,58,237,0.30)' }}
                  onMouseEnter={(e) => { e.currentTarget.style.background = '#1D4ED8'; e.currentTarget.style.boxShadow = '0 6px 20px rgba(37, 99, 235, 0.40)'; }}
                  onMouseLeave={(e) => { e.currentTarget.style.background = 'var(--accent-primary)'; e.currentTarget.style.boxShadow = '0 4px 12px rgba(124,58,237,0.30)'; }}
                >
                  <Layers className="w-3.5 h-3.5" /> New Batch
                </button>
              </div>
            </motion.div>
          )}
        </div>
      )}
    </div>
  );
}
