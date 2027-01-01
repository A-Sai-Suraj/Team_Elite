import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ShieldCheck, ArrowRight, Loader2, Sparkles, BookOpen, TicketCheck, Eye, EyeOff } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { getErrorMessage } from '@/services/api';

const DEMO_ACCOUNTS = [
  { label: 'Student (Main)', email: 'student@campusassist.edu', pass: 'Student@123' },
  { label: 'Admin (Main)', email: 'admin@campusassist.edu', pass: 'Admin@123' },
  { label: 'Staff — Academic', email: 'academics@campusassist.edu', pass: 'Staff@123' },
  { label: 'Staff — Accounts', email: 'accounts@campusassist.edu', pass: 'Staff@123' },
  { label: 'Student (North)', email: 'student.north@campusassist.edu', pass: 'Student@123' },
];

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('student@campusassist.edu');
  const [password, setPassword] = useState('Student@123');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const user = await login(email, password);
      if (user.role === 'admin') navigate('/admin');
      else if (user.role === 'staff') navigate('/staff');
      else navigate('/student');
    } catch (err) {
      setError(getErrorMessage(err, 'Invalid credentials.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Left branding panel */}
      <div className="hidden w-1/2 flex-col justify-between bg-navy-900 p-12 text-white lg:flex">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600">
            <ShieldCheck className="h-6 w-6 text-white" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight">CampusAssist AI</h1>
            <p className="text-xs text-slate-400">Smart Campus Helpdesk & Knowledge Platform</p>
          </div>
        </div>

        <div className="space-y-6">
          <h2 className="text-3xl font-bold leading-tight tracking-tight">
            Instant, citation-grounded answers from verified university documents.
          </h2>
          <p className="text-sm leading-relaxed text-slate-300">
            Built for The Unforeseen | Chubb AI Case Competition at IIT Hyderabad. Retrieval-Augmented Generation with strict hallucination prevention, smart department routing, multi-campus isolation, and proactive deadline tracking.
          </p>
          <div className="grid grid-cols-1 gap-3 pt-2">
            <div className="flex items-center gap-3 rounded-xl border border-white/10 bg-white/5 p-3.5 text-sm">
              <BookOpen className="h-5 w-5 text-blue-400" />
              <span>Option A — Document-Grounded RAG with PDF page citations</span>
            </div>
            <div className="flex items-center gap-3 rounded-xl border border-white/10 bg-white/5 p-3.5 text-sm">
              <TicketCheck className="h-5 w-5 text-emerald-400" />
              <span>Option B — Smart Query Classification & Ticket Routing</span>
            </div>
            <div className="flex items-center gap-3 rounded-xl border border-white/10 bg-white/5 p-3.5 text-sm">
              <Sparkles className="h-5 w-5 text-amber-400" />
              <span>Option C — Opt-In Proactive Deadline Recommendations</span>
            </div>
          </div>
        </div>

        <p className="text-xs text-slate-500">
          All pre-loaded university circulars are clearly labelled synthetic demonstration data.
        </p>
      </div>

      {/* Right login form */}
      <div className="flex flex-1 items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-md space-y-6">
          <div>
            <h2 className="text-2xl font-bold tracking-tight text-slate-900">Sign in to your account</h2>
            <p className="mt-1 text-sm text-slate-500">
              Access your campus assistant, support tickets, or administrative portal.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            {error && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700">
                {error}
              </div>
            )}

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-700">Email Address</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                placeholder="you@campusassist.edu"
              />
            </div>

            <div>
              <div className="mb-1.5 flex items-center justify-between">
                <label className="block text-xs font-medium text-slate-700">Password</label>
                <Link to="/forgot-password" className="text-[11px] font-medium text-brand-600 hover:underline">
                  Forgot password?
                </Link>
              </div>
              <div className="relative">
                <input
                  type={showPassword ? 'text' : 'password'}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 pr-10 text-sm outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                  placeholder="Enter your password"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-600"
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-navy-900 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-navy-800 disabled:opacity-60"
            >
              {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
              <span>Sign in</span>
              {!submitting && <ArrowRight className="h-4 w-4" />}
            </button>

            <p className="text-center text-xs text-slate-500">
              New student?{' '}
              <Link to="/register" className="font-semibold text-brand-600 hover:underline">
                Create an account
              </Link>
            </p>
          </form>

          {/* Quick demo role switcher */}
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <p className="mb-2.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Demo Accounts (Click to Autofill)
            </p>
            <div className="flex flex-wrap gap-2">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.email}
                  type="button"
                  onClick={() => {
                    setEmail(acc.email);
                    setPassword(acc.pass);
                    setError('');
                  }}
                  className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 transition hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700"
                >
                  {acc.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
