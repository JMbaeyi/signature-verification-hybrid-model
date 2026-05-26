'use client';

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, useEffect } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  LayoutDashboard,
  ShieldCheck,
  UserPlus,
  BarChart3,
  Layers,
  History,
  Bell,
  UserCircle,
  PanelLeftClose,
  PanelLeft,
  Plus,
  Info,
  X,
  Menu,
} from "lucide-react";

/* ─── About Modal ─── */
function AboutModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4" onClick={onClose}>
      <div className="absolute inset-0" style={{ background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(4px)' }} />
      <motion.div
        initial={{ opacity: 0, scale: 0.95, y: 10 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.95, y: 10 }}
        transition={{ duration: 0.2 }}
        className="relative w-full max-w-lg rounded-2xl p-6 z-10 max-h-[85vh] overflow-y-auto"
        style={{ background: 'var(--bg-card)', border: '1px solid var(--border)' }}
        onClick={(e) => e.stopPropagation()}
      >
        <button onClick={onClose} className="absolute top-4 right-4 w-8 h-8 rounded-lg flex items-center justify-center transition-colors"
          style={{ color: 'var(--text-muted)' }}
          onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(220, 38, 38,0.1)'; e.currentTarget.style.color = 'var(--danger)'; }}
          onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; e.currentTarget.style.color = 'var(--text-muted)'; }}
        >
          <X className="w-4 h-4" />
        </button>

        <div className="flex items-center gap-3 mb-5">
          <div className="w-10 h-10 rounded-lg flex items-center justify-center" style={{ background: 'var(--accent-primary)' }}>
            <ShieldCheck className="w-5 h-5 text-white" strokeWidth={2.5} />
          </div>
          <div>
            <h2 className="text-lg font-bold" style={{ color: 'var(--text-primary)' }}>About SigVerify</h2>
            <p className="text-xs" style={{ color: 'var(--accent-primary)' }}>Precision Signature Authentication</p>
          </div>
        </div>

        <p className="text-sm leading-relaxed mb-5" style={{ color: 'var(--text-muted)' }}>
          SigVerify is a forensic-grade offline signature verification platform built using hybrid CNN-RNN deep learning architectures. It supports multiple verification models including Baseline CNN and Hybrid RNN with Grad-CAM explainability for transparent AI decision-making.
        </p>

        <div className="mb-5">
          <h3 className="text-xs font-bold uppercase tracking-widest mb-3" style={{ color: 'var(--text-muted)' }}>System Architecture</h3>
          <div className="rounded-lg p-4 space-y-2" style={{ background: 'var(--bg-input)', border: '1px solid var(--border)' }}>
            {[
              { label: 'Frontend', value: 'Next.js 16 + React 19' },
              { label: 'Backend', value: 'FastAPI + Python 3.12' },
              { label: 'ML Engine', value: 'PyTorch + ResNet18' },
              { label: 'Explainability', value: 'Grad-CAM Autograd' },
            ].map((row) => (
              <div key={row.label} className="flex justify-between text-xs">
                <span style={{ color: 'var(--text-muted)' }}>{row.label}</span>
                <span className="font-medium" style={{ color: 'var(--text-primary)' }}>{row.value}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="mb-5">
          <h3 className="text-xs font-bold uppercase tracking-widest mb-3" style={{ color: 'var(--text-muted)' }}>Available Models</h3>
          <div className="overflow-x-auto rounded-lg" style={{ border: '1px solid var(--border)' }}>
            <table className="w-full text-xs">
              <thead style={{ background: 'var(--bg-input)' }}>
                <tr>
                  {['Model', 'Accuracy', 'Speed'].map((h) => (
                    <th key={h} className="px-3 py-2 text-left font-semibold" style={{ color: 'var(--text-muted)', borderBottom: '1px solid var(--border)' }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {[
                  { name: 'Baseline CNN', acc: '91.2%', speed: 'Fast' },
                  { name: 'Hybrid RNN', acc: '96.8%', speed: 'Medium' },
                ].map((m, i) => (
                  <tr key={m.name} style={{ borderBottom: '1px solid var(--border)', background: i % 2 === 0 ? 'var(--bg-card)' : '#151D2E' }}>
                    <td className="px-3 py-2 font-medium" style={{ color: 'var(--text-primary)' }}>{m.name}</td>
                    <td className="px-3 py-2" style={{ color: 'var(--success)' }}>{m.acc}</td>
                    <td className="px-3 py-2" style={{ color: 'var(--text-muted)' }}>{m.speed}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <p className="text-xs italic mb-4" style={{ color: 'var(--text-secondary)' }}>
          Developed for offline signature verification research using hybrid CNN-RNN deep learning approaches.
        </p>

        <div className="flex flex-wrap gap-1.5">
          {['Python', 'FastAPI', 'PyTorch', 'React', 'Next.js', 'TailwindCSS'].map((tech) => (
            <span key={tech} className="px-2.5 py-1 rounded-full text-[10px] font-semibold"
              style={{ background: 'rgba(37, 99, 235,0.1)', color: 'var(--accent-primary)' }}>
              {tech}
            </span>
          ))}
        </div>
      </motion.div>
    </div>
  );
}

/* ─── Layout ─── */
function LayoutContent({ children }: { children: React.ReactNode }) {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [isHydrated, setIsHydrated] = useState(false);
  const [isMobile, setIsMobile] = useState(false);
  const [showAbout, setShowAbout] = useState(false);
  const [pageLoading, setPageLoading] = useState(false);
  const pathname = usePathname();

  useEffect(() => {
    setIsHydrated(true);
    const checkMobile = () => {
      const mobile = window.innerWidth < 768;
      setIsMobile(mobile);
      if (mobile) setSidebarOpen(false);
    };
    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  // Page transition loading bar
  useEffect(() => {
    setPageLoading(true);
    setMobileMenuOpen(false);
    const t = setTimeout(() => setPageLoading(false), 400);
    return () => clearTimeout(t);
  }, [pathname]);

  const navigation = [
    { name: "Home", href: "/", icon: LayoutDashboard },
    { name: "Verify Signature", href: "/verification", icon: ShieldCheck },
    { name: "User Enrollment", href: "/enrollment", icon: UserPlus },
    { name: "Model Analytics", href: "/models", icon: BarChart3 },
    { name: "Batch Verification", href: "/batch", icon: Layers },
    { name: "Verification History", href: "/history", icon: History },
  ];

  const isActive = (href: string) => {
    if (href === "/" && pathname === "/") return true;
    if (href !== "/" && pathname.startsWith(href)) return true;
    return false;
  };

  const sidebarW = sidebarOpen ? 'w-64' : 'w-20';

  return (
    <div className="flex h-screen" style={{ background: 'var(--bg-input)' }} suppressHydrationWarning>

      {/* Brand Accent Line */}
      <div className="brand-accent-line" />

      {/* Loading Bar */}
      {pageLoading && (
        <div className="fixed top-0 left-0 right-0 z-[200] h-[2px]">
          <motion.div
            initial={{ width: '0%' }}
            animate={{ width: '100%' }}
            transition={{ duration: 0.4, ease: 'easeOut' }}
            className="h-full"
            style={{ background: 'var(--accent-primary)' }}
          />
        </div>
      )}

      {/* Mobile overlay */}
      {mobileMenuOpen && isMobile && (
        <div className="fixed inset-0 z-40 bg-black/50" onClick={() => setMobileMenuOpen(false)} />
      )}

      {/* Sidebar */}
      <aside
        suppressHydrationWarning
        className={`${isMobile ? 'fixed z-50' : 'relative'} ${isMobile && !mobileMenuOpen ? '-translate-x-full' : 'translate-x-0'} ${sidebarW} transition-all duration-300 ease-in-out flex flex-col left-0 top-0 bottom-0 overflow-y-auto`}
        style={{ background: 'var(--bg-sidebar)', borderRight: '1px solid var(--border)', boxShadow: '2px 0 12px rgba(124,58,237,0.06)' }}
      >
        {/* Logo */}
        <div className="px-5 py-5 flex items-center gap-3" style={{ borderBottom: '1px solid var(--border)' }}>
          <div className="flex items-center justify-center w-9 h-9 rounded-lg flex-shrink-0" style={{ background: 'var(--accent-primary)' }}>
            <ShieldCheck className="w-4.5 h-4.5 text-white" strokeWidth={2.5} />
          </div>
          {sidebarOpen && (
            <div>
              <h1 className="text-base font-bold" style={{ color: 'var(--text-primary)' }}>SigVerify</h1>
              <p className="text-[10px] font-medium" style={{ color: 'var(--accent-primary)' }}>Precision Auth</p>
            </div>
          )}
        </div>

        {/* Nav */}
        <nav suppressHydrationWarning className="flex-1 px-3 py-5 space-y-0.5">
          {navigation.map((item) => {
            const Icon = item.icon;
            const active = isActive(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className="flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all duration-200 relative"
                style={{ color: active ? 'var(--accent-primary)' : 'var(--text-secondary)', background: active ? 'var(--accent-light)' : 'transparent' }}
                title={!sidebarOpen ? item.name : ""}
                onClick={() => isMobile && setMobileMenuOpen(false)}
                onMouseEnter={(e) => { if (!active) { e.currentTarget.style.background = 'var(--accent-subtle)'; e.currentTarget.style.color = 'var(--accent-primary)'; } }}
                onMouseLeave={(e) => { if (!active) { e.currentTarget.style.background = 'transparent'; e.currentTarget.style.color = 'var(--text-secondary)'; } }}
              >
                {active && <div className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-5 rounded-r-full" style={{ background: 'var(--accent-primary)' }} />}
                <Icon className="w-[18px] h-[18px] flex-shrink-0" strokeWidth={active ? 2.2 : 1.6} />
                {sidebarOpen && <span className="text-sm font-medium truncate">{item.name}</span>}
              </Link>
            );
          })}
        </nav>

        {/* Bottom */}
        <div className="px-3 py-3 space-y-2" style={{ borderTop: '1px solid var(--border)' }}>
          {sidebarOpen && (
            <div className="px-3 py-2">
              <p className="text-[10px] font-semibold uppercase tracking-[0.15em] mb-2" style={{ color: 'var(--text-muted)' }}>Quick Actions</p>
              <Link href="/verification">
                <button className="w-full px-3 py-2 text-white text-xs font-semibold rounded-full transition-all duration-200 flex items-center justify-center gap-1.5"
                  style={{ background: 'var(--accent-primary)', boxShadow: '0 4px 12px rgba(37, 99, 235, 0.30)' }}
                  onMouseEnter={(e) => { e.currentTarget.style.background = '#1D4ED8'; e.currentTarget.style.boxShadow = '0 6px 16px rgba(37, 99, 235, 0.40)'; }}
                  onMouseLeave={(e) => { e.currentTarget.style.background = 'var(--accent-primary)'; e.currentTarget.style.boxShadow = '0 4px 12px rgba(37, 99, 235, 0.30)'; }}
                >
                  <Plus className="w-3 h-3" strokeWidth={2.5} /> New Verification
                </button>
              </Link>
            </div>
          )}
          {!isMobile && (
            <button onClick={() => setSidebarOpen(!sidebarOpen)}
              className="w-full flex items-center justify-center p-2 rounded-lg transition-colors duration-200"
              style={{ color: 'var(--text-muted)' }}
              onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(37, 99, 235,0.1)'; e.currentTarget.style.color = 'var(--accent-primary)'; }}
              onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; e.currentTarget.style.color = 'var(--text-muted)'; }}
            >
              {sidebarOpen ? <PanelLeftClose className="w-[18px] h-[18px]" strokeWidth={1.6} /> : <PanelLeft className="w-[18px] h-[18px]" strokeWidth={1.6} />}
            </button>
          )}
        </div>
      </aside>

      {/* Main */}
      <div suppressHydrationWarning className="flex-1 flex flex-col overflow-hidden">
        {/* Header */}
        <header suppressHydrationWarning className="relative z-10 px-5 md:px-8 py-3.5 flex items-center justify-between"
          style={{ background: 'var(--bg-card)', borderBottom: '1px solid var(--border)', boxShadow: '0 1px 8px rgba(124,58,237,0.06)' }}>
          <div className="flex items-center gap-3">
            <button onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="md:hidden p-2 rounded-lg" style={{ color: 'var(--text-muted)' }}>
              <Menu className="w-5 h-5" />
            </button>
            <div className="hidden md:block">
              <p className="text-[11px] font-medium" style={{ color: 'var(--text-muted)' }}>Welcome to</p>
              <h2 className="text-sm font-bold" style={{ color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>SigVerify Platform</h2>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button onClick={() => setShowAbout(true)}
              className="flex items-center justify-center w-9 h-9 rounded-lg transition-colors duration-200"
              style={{ color: 'var(--text-secondary)', border: '1px solid var(--border)' }}
              onMouseEnter={(e) => { e.currentTarget.style.background = 'var(--accent-subtle)'; e.currentTarget.style.color = 'var(--accent-primary)'; }}
              onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; e.currentTarget.style.color = 'var(--text-secondary)'; }}
              title="About SigVerify"
            >
              <Info className="w-4 h-4" strokeWidth={1.8} />
            </button>
            <button className="hidden md:flex items-center justify-center w-9 h-9 rounded-lg transition-colors duration-200"
              style={{ color: 'var(--text-secondary)', border: '1px solid var(--border)' }}
              onMouseEnter={(e) => { e.currentTarget.style.background = 'var(--accent-subtle)'; e.currentTarget.style.color = 'var(--accent-primary)'; }}
              onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; e.currentTarget.style.color = 'var(--text-secondary)'; }}
            >
              <Bell className="w-4 h-4" strokeWidth={1.8} />
            </button>
            <button className="flex items-center justify-center w-9 h-9 rounded-lg transition-colors duration-200"
              style={{ color: 'var(--text-secondary)', border: '1px solid var(--border)' }}
              onMouseEnter={(e) => { e.currentTarget.style.background = 'var(--accent-subtle)'; e.currentTarget.style.color = 'var(--accent-primary)'; }}
              onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; e.currentTarget.style.color = 'var(--text-secondary)'; }}
            >
              <UserCircle className="w-4 h-4" strokeWidth={1.8} />
            </button>
          </div>
        </header>

        {/* Page Content with transition */}
        <main suppressHydrationWarning className="flex-1 overflow-auto" style={{ background: 'var(--bg-primary)' }}>
          <div className="pt-8 pb-16 px-6 max-w-[1200px] mx-auto">
            <AnimatePresence mode="wait">
              <motion.div
                key={pathname}
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.25, ease: 'easeOut' }}
              >
                {children}
              </motion.div>
            </AnimatePresence>
          </div>
        </main>
      </div>

      {/* About Modal */}
      <AnimatePresence>
        {showAbout && <AboutModal open={showAbout} onClose={() => setShowAbout(false)} />}
      </AnimatePresence>
    </div>
  );
}

export default LayoutContent;
