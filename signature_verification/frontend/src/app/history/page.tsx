'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import {
  ShieldCheck,
  Search,
  Download,
  CheckCircle2,
  XCircle,
  AlertCircle,
  X,
  Eye,
  Clock,
  Filter,
  Calendar,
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
  Legend,
} from 'recharts';

interface HistoryEntry {
  id: string;
  timestamp: string;
  model: string;
  result: 'Genuine' | 'Forged';
  confidence: number;
  threshold: number;
  similarity: number;
  processingTime: number;
  gradcam?: string;
}

const STORAGE_KEY = 'sigverify_history';

function loadHistory(): HistoryEntry[] {
  if (typeof window === 'undefined') return [];
  try {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : [];
  } catch { return []; }
}

export default function HistoryPage() {
  const [history, setHistory] = useState<HistoryEntry[]>([]);
  const [filter, setFilter] = useState<'all' | 'Genuine' | 'Forged'>('all');
  const [search, setSearch] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [selectedEntry, setSelectedEntry] = useState<HistoryEntry | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Try backend first, then fallback to localStorage
    const fetchHistory = async () => {
      try {
        const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/history`);
        if (response.ok) {
          const data = await response.json();
          if (data.history?.length > 0) {
            setHistory(data.history);
            setLoading(false);
            return;
          }
        }
      } catch { }

      // Fallback to localStorage
      const localData = loadHistory();
      setHistory(localData);
      setLoading(false);
    };

    fetchHistory();
  }, []);

  const filtered = history.filter((entry) => {
    if (filter !== 'all' && entry.result !== filter) return false;
    if (search && !entry.model.toLowerCase().includes(search.toLowerCase()) && !entry.result.toLowerCase().includes(search.toLowerCase())) return false;
    if (dateFrom && new Date(entry.timestamp) < new Date(dateFrom)) return false;
    if (dateTo && new Date(entry.timestamp) > new Date(dateTo + 'T23:59:59')) return false;
    return true;
  });

  const exportCSV = () => {
    const header = 'Date,Model,Result,Confidence,Threshold,Similarity,Processing Time\n';
    const rows = filtered.map((e) => `${e.timestamp},${e.model},${e.result},${(e.confidence * 100).toFixed(1)}%,${(e.threshold * 100).toFixed(0)}%,${(e.similarity * 100).toFixed(1)}%,${e.processingTime}ms`).join('\n');
    const blob = new Blob([header + rows], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `sigverify_history_${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold" style={{ color: 'var(--text-primary)', letterSpacing: '-0.03em' }}>Verification History</h1>
          <p className="text-sm mt-1" style={{ color: 'var(--text-muted)' }}>All previous verification sessions and results</p>
        </div>
        {filtered.length > 0 && (
          <button onClick={exportCSV}
            className="px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all self-start"
            style={{ background: 'var(--accent-primary)', color: '#FFFFFF' }}
            onMouseEnter={(e) => { e.currentTarget.style.background = '#1D4ED8'; }}
            onMouseLeave={(e) => { e.currentTarget.style.background = 'var(--accent-primary)'; }}
          >
            <Download className="w-3.5 h-3.5" /> Export All
          </button>
        )}
      </div>

      {/* Filters */}
      <div className="rounded-xl p-4" style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {/* Search */}
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4" style={{ color: 'var(--text-secondary)' }} />
            <input type="text" value={search} onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by model or result..."
              className="w-full pl-9 pr-3 py-2 rounded-lg text-sm outline-none"
              style={{ background: 'var(--bg-input)', border: '1px solid var(--border)', color: 'var(--text-primary)' }}
              onFocus={(e) => { e.currentTarget.style.borderColor = 'var(--accent-primary)'; }}
              onBlur={(e) => { e.currentTarget.style.borderColor = 'var(--border)'; }}
            />
          </div>

          {/* Date From */}
          <div className="relative">
            <Calendar className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4" style={{ color: 'var(--text-secondary)' }} />
            <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)}
              className="w-full pl-9 pr-3 py-2 rounded-lg text-sm outline-none"
              style={{ background: 'var(--bg-input)', border: '1px solid var(--border)', color: 'var(--text-primary)', colorScheme: 'dark' }}
            />
          </div>

          {/* Date To */}
          <div className="relative">
            <Calendar className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4" style={{ color: 'var(--text-secondary)' }} />
            <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)}
              className="w-full pl-9 pr-3 py-2 rounded-lg text-sm outline-none"
              style={{ background: 'var(--bg-input)', border: '1px solid var(--border)', color: 'var(--text-primary)', colorScheme: 'dark' }}
            />
          </div>

          {/* Filter Buttons */}
          <div className="flex rounded-lg overflow-hidden" style={{ border: '1px solid var(--border)' }}>
            {(['all', 'Genuine', 'Forged'] as const).map((f) => (
              <button key={f} onClick={() => setFilter(f)}
                className="flex-1 py-2 text-xs font-semibold transition-all capitalize"
                style={{
                  background: filter === f ? (f === 'Genuine' ? 'rgba(5, 150, 105,0.15)' : f === 'Forged' ? 'rgba(220, 38, 38,0.15)' : 'rgba(37, 99, 235,0.15)') : 'var(--bg-input)',
                  color: filter === f ? (f === 'Genuine' ? 'var(--success)' : f === 'Forged' ? 'var(--danger)' : 'var(--accent-primary)') : 'var(--text-muted)',
                }}
              >
                {f}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Verification Trends Chart */}
      {!loading && filtered.length > 0 && (
        <div className="rounded-xl p-5 mb-6" style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}>
          <h3 className="text-sm font-bold mb-4" style={{ color: 'var(--text-primary)' }}>Confidence Trends Over Time</h3>
          <div className="h-[220px] w-full">
            <ResponsiveContainer width="100%" height="100%" minHeight={200}>
              <LineChart data={[...filtered].reverse().map((r, index) => ({ name: `V${index + 1}`, date: new Date(r.timestamp).toLocaleDateString(), confidence: Math.round(r.confidence * 100), threshold: Math.round(r.threshold * 100) }))} margin={{ top: 5, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="var(--border)" opacity={0.5} />
                <XAxis dataKey="name" tick={{ fill: 'var(--text-muted)', fontSize: 10 }} axisLine={{ stroke: 'var(--border)' }} tickLine={false} />
                <YAxis domain={[0, 100]} tick={{ fill: 'var(--text-muted)', fontSize: 10 }} axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '12px' }}
                  labelStyle={{ color: 'var(--text-muted)', marginBottom: '4px' }}
                  formatter={(value: any, name: any) => [`${value}%`, name ? name.charAt(0).toUpperCase() + name.slice(1) : '']}
                  labelFormatter={(label, payload) => payload?.[0]?.payload?.date || label}
                />
                <Legend iconType="circle" wrapperStyle={{ fontSize: '12px', marginTop: '10px' }} />
                <Line type="monotone" dataKey="confidence" name="Confidence" stroke="var(--accent-primary)" strokeWidth={3} dot={{ fill: 'var(--bg-card)', stroke: 'var(--accent-primary)', strokeWidth: 2, r: 4 }} activeDot={{ r: 6, fill: 'var(--accent-primary)' }} />
                <Line type="monotone" dataKey="threshold" name="Threshold" stroke="var(--danger)" strokeDasharray="5 5" strokeWidth={2} dot={false} activeDot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* History Table or Empty State */}
      {loading ? (
        <div className="flex items-center justify-center py-16">
          <div className="w-8 h-8 rounded-full animate-spin" style={{ borderTop: '2px solid var(--accent-primary)', borderRight: '2px solid transparent', borderBottom: '2px solid transparent', borderLeft: '2px solid transparent' }} />
        </div>
      ) : filtered.length === 0 && history.length === 0 ? (
        /* Empty State */
        <div className="rounded-xl p-12 text-center" style={{ background: 'var(--bg-card)', border: '2px dashed var(--border)' }}>
          <div className="w-16 h-16 rounded-2xl flex items-center justify-center mx-auto mb-4" style={{ background: 'var(--bg-input)' }}>
            <ShieldCheck className="w-7 h-7" style={{ color: 'var(--text-secondary)' }} strokeWidth={1.5} />
          </div>
          <h3 className="text-base font-bold mb-1" style={{ color: 'var(--text-muted)' }}>No verifications yet</h3>
          <p className="text-xs mb-5" style={{ color: 'var(--text-secondary)' }}>Complete your first verification to see history here</p>
          <Link href="/verification">
            <button className="px-5 py-2.5 rounded-lg text-sm font-semibold transition-all"
              style={{ background: 'var(--accent-primary)', color: '#FFFFFF' }}>
              Go to Verify Signature
            </button>
          </Link>
        </div>
      ) : filtered.length === 0 ? (
        /* No Results Matching Filter */
        <div className="rounded-xl p-8 text-center" style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}>
          <Filter className="w-8 h-8 mx-auto mb-3" style={{ color: 'var(--text-secondary)' }} strokeWidth={1.5} />
          <p className="text-sm" style={{ color: 'var(--text-muted)' }}>No results match your filters</p>
          <button onClick={() => { setFilter('all'); setSearch(''); setDateFrom(''); setDateTo(''); }}
            className="mt-3 text-xs font-semibold" style={{ color: 'var(--accent-primary)' }}>
            Clear Filters
          </button>
        </div>
      ) : (
        /* History Table */
        <div className="rounded-xl overflow-hidden" style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead style={{ background: 'var(--bg-input)' }}>
                <tr>
                  {['Date/Time', 'Model Used', 'Result', 'Confidence', 'Threshold', 'Action'].map((h) => (
                    <th key={h} className="px-5 py-3 text-left text-[10px] font-semibold uppercase tracking-[0.12em]"
                      style={{ color: 'var(--text-muted)', borderBottom: '1px solid var(--border)' }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {filtered.map((entry, i) => (
                  <tr key={entry.id} className="transition-colors"
                    style={{ borderBottom: '1px solid var(--border)', background: i % 2 === 0 ? 'var(--bg-card)' : '#151D2E' }}
                    onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(37, 99, 235,0.04)'; }}
                    onMouseLeave={(e) => { e.currentTarget.style.background = i % 2 === 0 ? 'var(--bg-card)' : '#151D2E'; }}
                  >
                    <td className="px-5 py-3 text-xs" style={{ color: 'var(--text-muted)' }}>
                      <div className="flex items-center gap-1.5">
                        <Clock className="w-3 h-3" />
                        {new Date(entry.timestamp).toLocaleString()}
                      </div>
                    </td>
                    <td className="px-5 py-3 text-xs font-medium" style={{ color: 'var(--text-primary)' }}>{entry.model}</td>
                    <td className="px-5 py-3">
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold"
                        style={{ background: entry.result === 'Genuine' ? 'rgba(5, 150, 105,0.12)' : 'rgba(220, 38, 38,0.12)', color: entry.result === 'Genuine' ? 'var(--success)' : 'var(--danger)' }}>
                        {entry.result === 'Genuine' ? <CheckCircle2 className="w-2.5 h-2.5" /> : <XCircle className="w-2.5 h-2.5" />}
                        {entry.result}
                      </span>
                    </td>
                    <td className="px-5 py-3">
                      <div className="flex items-center gap-2">
                        <div className="w-16 h-1 rounded-full overflow-hidden" style={{ background: 'var(--border)' }}>
                          <div className="h-full rounded-full" style={{ width: `${entry.confidence * 100}%`, background: entry.result === 'Genuine' ? 'var(--success)' : 'var(--danger)' }} />
                        </div>
                        <span className="text-xs font-medium tabular-nums font-mono" style={{ color: 'var(--text-primary)' }}>{(entry.confidence * 100).toFixed(1)}%</span>
                      </div>
                    </td>
                    <td className="px-5 py-3 text-xs tabular-nums font-mono" style={{ color: 'var(--text-muted)' }}>{(entry.threshold * 100).toFixed(0)}%</td>
                    <td className="px-5 py-3">
                      <button onClick={() => setSelectedEntry(entry)}
                        className="flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wide transition-colors"
                        style={{ color: 'var(--accent-primary)' }}
                        onMouseEnter={(e) => { e.currentTarget.style.color = '#1D4ED8'; }}
                        onMouseLeave={(e) => { e.currentTarget.style.color = 'var(--accent-primary)'; }}
                      >
                        <Eye className="w-3 h-3" /> View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="px-5 py-3 flex items-center justify-between text-xs" style={{ borderTop: '1px solid var(--border)', color: 'var(--text-muted)' }}>
            <span>{filtered.length} result(s)</span>
            <span>Most recent first</span>
          </div>
        </div>
      )}

      {/* Detail Modal */}
      <AnimatePresence>
        {selectedEntry && (
          <div className="fixed inset-0 z-[100] flex items-center justify-center p-4" onClick={() => setSelectedEntry(null)}>
            <div className="absolute inset-0" style={{ background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(4px)' }} />
            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 10 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 10 }}
              transition={{ duration: 0.2 }}
              className="relative w-full max-w-md rounded-2xl p-6 z-10 max-h-[85vh] overflow-y-auto"
              style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}
              onClick={(e) => e.stopPropagation()}
            >
              <button onClick={() => setSelectedEntry(null)} className="absolute top-4 right-4 w-7 h-7 rounded-lg flex items-center justify-center"
                style={{ color: 'var(--text-muted)' }}
                onMouseEnter={(e) => { e.currentTarget.style.color = 'var(--danger)'; }}
                onMouseLeave={(e) => { e.currentTarget.style.color = 'var(--text-muted)'; }}
              >
                <X className="w-4 h-4" />
              </button>

              <h3 className="text-base font-bold mb-4" style={{ color: 'var(--text-primary)' }}>Verification Details</h3>

              {/* Verdict */}
              <div className="rounded-lg p-4 mb-4"
                style={{ background: selectedEntry.result === 'Genuine' ? 'rgba(5, 150, 105,0.08)' : 'rgba(220, 38, 38,0.08)', border: `1px solid ${selectedEntry.result === 'Genuine' ? 'rgba(5, 150, 105,0.25)' : 'rgba(220, 38, 38,0.25)'}` }}>
                <div className="flex items-center gap-3">
                  {selectedEntry.result === 'Genuine' ? <CheckCircle2 className="w-8 h-8" style={{ color: 'var(--success)' }} /> : <XCircle className="w-8 h-8" style={{ color: 'var(--danger)' }} />}
                  <div>
                    <p className="text-lg font-bold" style={{ color: selectedEntry.result === 'Genuine' ? 'var(--success)' : 'var(--danger)' }}>{selectedEntry.result.toUpperCase()}</p>
                    <p className="text-xs" style={{ color: 'var(--text-muted)' }}>{new Date(selectedEntry.timestamp).toLocaleString()}</p>
                  </div>
                </div>
              </div>

              {/* Details */}
              <div className="space-y-3">
                {[
                  { label: 'Model', value: selectedEntry.model },
                  { label: 'Confidence', value: `${(selectedEntry.confidence * 100).toFixed(2)}%` },
                  { label: 'Similarity', value: `${(selectedEntry.similarity * 100).toFixed(2)}%` },
                  { label: 'Threshold', value: `${(selectedEntry.threshold * 100).toFixed(0)}%` },
                  { label: 'Processing Time', value: `${selectedEntry.processingTime}ms` },
                ].map((row) => (
                  <div key={row.label} className="flex justify-between text-sm rounded-lg p-2.5" style={{ background: 'var(--bg-input)' }}>
                    <span style={{ color: 'var(--text-muted)' }}>{row.label}</span>
                    <span className="font-medium" style={{ color: 'var(--text-primary)' }}>{row.value}</span>
                  </div>
                ))}
              </div>

              {/* Grad-CAM */}
              {selectedEntry.gradcam && (
                <div className="mt-4">
                  <p className="text-xs font-bold mb-2" style={{ color: 'var(--text-muted)' }}>Grad-CAM Heatmap</p>
                  <div className="rounded-lg overflow-hidden" style={{ border: '1px solid var(--border)' }}>
                    <img src={`data:image/png;base64,${selectedEntry.gradcam}`} alt="Grad-CAM" className="w-full" />
                  </div>
                </div>
              )}
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
}
