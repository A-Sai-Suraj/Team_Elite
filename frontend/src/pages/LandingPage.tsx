import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  BookOpen,
  Building2,
  CheckCircle2,
  ChevronDown,
  FileCheck2,
  GitBranch,
  LayoutDashboard,
  Lock,
  MessageSquare,
  ShieldCheck,
  Sparkles,
  TicketCheck,
  Clock,
  FileText,
  Users,
  BarChart3,
  Layers,
  Mail,
} from 'lucide-react';

const FEATURES = [
  {
    icon: <MessageSquare className="h-5 w-5" />,
    title: 'AI-Powered Campus Assistant',
    desc: 'Conversational helpdesk powered by Google Gemini with retrieval-augmented grounding for fast, clear student answers.',
    accent: 'bg-blue-50 text-blue-600',
  },
  {
    icon: <FileCheck2 className="h-5 w-5" />,
    title: 'Verified Document-Based Answers',
    desc: 'Every response cites the official university PDF, version, and exact page number. Low-confidence queries abstain instead of guessing.',
    accent: 'bg-emerald-50 text-emerald-600',
  },
  {
    icon: <GitBranch className="h-5 w-5" />,
    title: 'Smart Department Routing',
    desc: 'Unresolved queries are automatically classified across 9 university categories and routed to the right department queue.',
    accent: 'bg-indigo-50 text-indigo-600',
  },
  {
    icon: <BookOpen className="h-5 w-5" />,
    title: 'University Knowledge Hub',
    desc: 'Centralized PDF repository with effective dates, expiry filtering, automatic version superseding, and instant cache invalidation.',
    accent: 'bg-amber-50 text-amber-600',
  },
  {
    icon: <Building2 className="h-5 w-5" />,
    title: 'Multi-Campus Support',
    desc: 'Strict backend campus-level isolation for documents, users, departments, tickets, analytics, and audit logs.',
    accent: 'bg-slate-100 text-navy-900',
  },
  {
    icon: <LayoutDashboard className="h-5 w-5" />,
    title: 'Student Support Dashboard',
    desc: 'Unified workspace for recent conversations, ticket tracking, upcoming document-extracted deadlines, and opt-in reminders.',
    accent: 'bg-sky-50 text-sky-600',
  },
];

const STEPS = [
  {
    num: '01',
    title: 'Ask your question',
    desc: 'Type any campus question about fees, hostels, scholarships, attendance, exams, or course registration.',
    icon: <MessageSquare className="h-5 w-5 text-blue-600" />,
  },
  {
    num: '02',
    title: 'Receive a source-backed answer',
    desc: 'CampusAssist retrieves active campus documents, ranks evidence, and answers with clickable page citations.',
    icon: <FileText className="h-5 w-5 text-emerald-600" />,
  },
  {
    num: '03',
    title: 'Escalate unresolved questions',
    desc: 'When evidence is missing or conflicting, escalate in one click to a tracked ticket routed to the right department.',
    icon: <TicketCheck className="h-5 w-5 text-indigo-600" />,
  },
];

const FAQS = [
  {
    q: 'How does CampusAssist prevent AI hallucinations?',
    a: 'Every student query is answered strictly from active, non-expired campus PDFs. If retrieval relevance falls below the confidence threshold or two active documents conflict, the assistant abstains and offers department escalation.',
  },
  {
    q: 'Can CampusAssist approve scholarships, leave, or exemptions?',
    a: 'No. CampusAssist AI never makes independent academic, disciplinary, eligibility, or financial-aid decisions. It only provides document-grounded information and routes exceptions to authorized human staff.',
  },
  {
    q: 'How does multi-campus data isolation work?',
    a: 'Documents, embeddings, users, departments, tickets, analytics, and audit logs are scoped by campus ID at the backend database and API layers. Students and admins from one campus cannot access another campus’s restricted data.',
  },
  {
    q: 'What happens when a university circular is updated?',
    a: 'When an administrator uploads a newer version of a document, the previous version is automatically marked as superseded, extracted deadlines are updated, and cached answers are invalidated.',
  },
];

export const LandingPage: React.FC = () => {
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  return (
    <div id="home" className="min-h-screen bg-white text-slate-900">
      {/* Sticky Minimal Navbar */}
      <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/95 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <a href="#home" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-navy-900 text-white shadow-sm">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div className="leading-tight">
              <span className="text-base font-bold tracking-tight text-navy-900">CampusAssist</span>
              <span className="ml-1 rounded bg-blue-50 px-1.5 py-0.5 text-[10px] font-bold uppercase text-brand-600">
                AI
              </span>
            </div>
          </a>

          <nav className="hidden items-center gap-7 text-sm font-medium text-slate-600 md:flex">
            <a href="#home" className="transition hover:text-navy-900">Home</a>
            <a href="#features" className="transition hover:text-navy-900">Features</a>
            <a href="#how-it-works" className="transition hover:text-navy-900">How It Works</a>
            <a href="#security" className="transition hover:text-navy-900">About</a>
            <a href="#contact" className="transition hover:text-navy-900">Contact</a>
          </nav>

          <div className="flex items-center gap-2.5">
            <Link
              to="/login"
              className="rounded-lg px-3.5 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-100"
            >
              Sign In
            </Link>
            <Link
              to="/register"
              className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-navy-800"
            >
              Get Started
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden bg-slate-50/70 pb-20 pt-14 lg:pb-28 lg:pt-20">
        <div className="mx-auto grid max-w-7xl grid-cols-1 items-center gap-12 px-4 sm:px-6 lg:grid-cols-12 lg:px-8">
          <div className="space-y-6 lg:col-span-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-blue-200 bg-blue-50 px-3.5 py-1 text-xs font-semibold text-brand-700">
              <Sparkles className="h-3.5 w-3.5" />
              Smart Campus Helpdesk &amp; Knowledge Platform
            </div>
            <h1 className="text-4xl font-bold leading-[1.12] tracking-tight text-navy-900 sm:text-5xl">
              Your Campus. One Intelligent Assistant.
            </h1>
            <p className="max-w-xl text-base leading-relaxed text-slate-600 sm:text-lg">
              Find university information, get reliable answers and connect with the right
              department — all from one intelligent campus helpdesk.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Link
                to="/register"
                className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-6 py-3.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-700"
              >
                Get Started
                <ArrowRight className="h-4 w-4" />
              </Link>
              <a
                href="#how-it-works"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-6 py-3.5 text-sm font-semibold text-slate-800 transition hover:border-slate-400 hover:bg-slate-50"
              >
                Explore CampusAssist
              </a>
            </div>
            <div className="flex flex-wrap items-center gap-x-6 gap-y-2 pt-3 text-xs font-medium text-slate-500">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                Source-cited PDF answers
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                Human-in-the-loop routing
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                Multi-campus isolation
              </span>
            </div>
          </div>

          {/* Product UI Mockup */}
          <div className="lg:col-span-6">
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xl sm:p-5">
              <div className="mb-4 flex items-center justify-between border-b border-slate-100 pb-3">
                <div className="flex items-center gap-2">
                  <div className="h-2.5 w-2.5 rounded-full bg-rose-400" />
                  <div className="h-2.5 w-2.5 rounded-full bg-amber-400" />
                  <div className="h-2.5 w-2.5 rounded-full bg-emerald-400" />
                  <span className="ml-2 text-xs font-semibold text-slate-600">
                    CampusAssist AI · Student Assistant
                  </span>
                </div>
                <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
                  Verified Sources
                </span>
              </div>

              <div className="space-y-3.5 text-xs">
                <div className="ml-auto max-w-[82%] rounded-2xl rounded-tr-sm bg-navy-900 px-4 py-2.5 text-white">
                  What is the regular Spring 2027 fee payment deadline?
                </div>
                <div className="max-w-[92%] space-y-2.5 rounded-2xl rounded-tl-sm border border-slate-200 bg-slate-50 px-4 py-3 text-slate-800">
                  <p className="leading-relaxed">
                    According to the active Spring 2027 Fee Circular, the regular semester fee
                    payment deadline without penalty is <strong>15 January 2027</strong>. A late
                    fee window runs through 25 January 2027.
                  </p>
                  <div className="flex items-center justify-between rounded-lg border border-blue-200 bg-white px-3 py-2">
                    <span className="flex items-center gap-1.5 font-semibold text-navy-900">
                      <FileText className="h-3.5 w-3.5 text-brand-600" />
                      Fee Circular — Spring 2027 · p. 1
                    </span>
                    <span className="text-[10px] font-semibold text-emerald-700">v1 · Active</span>
                  </div>
                </div>
                <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-white px-3.5 py-2.5">
                  <div className="flex items-center gap-2 text-slate-600">
                    <Clock className="h-4 w-4 text-amber-600" />
                    <span>Need a fee extension or receipt check?</span>
                  </div>
                  <span className="rounded-md bg-blue-50 px-2.5 py-1 text-[10px] font-semibold text-brand-700">
                    Route → Accounts
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Capability Strip (no fake metrics) */}
      <section className="border-y border-slate-200 bg-white py-8">
        <div className="mx-auto grid max-w-7xl grid-cols-2 gap-6 px-4 text-center sm:px-6 md:grid-cols-4 lg:px-8">
          <div>
            <p className="text-sm font-bold text-navy-900">Retrieval-Grounded AI</p>
            <p className="mt-0.5 text-xs text-slate-500">Answers backed by active PDFs</p>
          </div>
          <div>
            <p className="text-sm font-bold text-navy-900">9 Routing Categories</p>
            <p className="mt-0.5 text-xs text-slate-500">Accounts to Examinations</p>
          </div>
          <div>
            <p className="text-sm font-bold text-navy-900">3 Role Workspaces</p>
            <p className="mt-0.5 text-xs text-slate-500">Student, Staff &amp; Campus Admin</p>
          </div>
          <div>
            <p className="text-sm font-bold text-navy-900">Campus Isolation</p>
            <p className="mt-0.5 text-xs text-slate-500">Tenant-scoped database queries</p>
          </div>
        </div>
      </section>

      {/* Features Grid */}
      <section id="features" className="py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-xs font-bold uppercase tracking-wider text-brand-600">
              Platform Capabilities
            </p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-navy-900">
              Everything a modern campus helpdesk needs
            </h2>
            <p className="mt-3 text-sm text-slate-600">
              Designed to replace fragmented circulars and overloaded email inboxes with one
              structured, verifiable workflow.
            </p>
          </div>

          <div className="mt-12 grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f) => (
              <div
                key={f.title}
                className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:-translate-y-0.5 hover:border-blue-200 hover:shadow-md"
              >
                <div className={`inline-flex rounded-xl p-3 ${f.accent}`}>{f.icon}</div>
                <h3 className="mt-4 text-base font-bold text-navy-900">{f.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="bg-slate-50 py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-xs font-bold uppercase tracking-wider text-brand-600">
              Simple Three-Step Workflow
            </p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-navy-900">
              How CampusAssist Works
            </h2>
          </div>

          <div className="mt-12 grid grid-cols-1 gap-8 md:grid-cols-3">
            {STEPS.map((s) => (
              <div
                key={s.num}
                className="relative rounded-2xl border border-slate-200 bg-white p-7 shadow-sm"
              >
                <div className="flex items-center justify-between">
                  <span className="text-2xl font-bold text-slate-200">{s.num}</span>
                  <div className="rounded-xl bg-slate-50 p-2.5">{s.icon}</div>
                </div>
                <h3 className="mt-4 text-lg font-bold text-navy-900">{s.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Product Showcase */}
      <section className="py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-xs font-bold uppercase tracking-wider text-brand-600">
              Inside the Platform
            </p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-navy-900">
              Purpose-built workspaces for every role
            </h2>
          </div>

          <div className="mt-12 grid grid-cols-1 gap-6 md:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex items-center gap-2.5 text-sm font-bold text-navy-900">
                <MessageSquare className="h-4 w-4 text-brand-600" />
                Student Assistant &amp; Knowledge Hub
              </div>
              <p className="mt-2 text-xs text-slate-600">
                Ask questions in plain language, inspect page-level citations, save conversation
                history, opt in to extracted deadline reminders, and track support tickets.
              </p>
              <div className="mt-4 grid grid-cols-2 gap-2.5 text-[11px]">
                <div className="rounded-lg bg-slate-50 p-3 font-medium text-slate-700">
                  Markdown Answers + Citations
                </div>
                <div className="rounded-lg bg-slate-50 p-3 font-medium text-slate-700">
                  One-Click Ticket Escalation
                </div>
                <div className="rounded-lg bg-slate-50 p-3 font-medium text-slate-700">
                  Opt-In Deadline Reminders
                </div>
                <div className="rounded-lg bg-slate-50 p-3 font-medium text-slate-700">
                  Feedback &amp; Copy Controls
                </div>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex items-center gap-2.5 text-sm font-bold text-navy-900">
                <Layers className="h-4 w-4 text-emerald-600" />
                Document &amp; Version Management
              </div>
              <p className="mt-2 text-xs text-slate-600">
                Upload university PDFs, preserve page numbers, manage effective and expiry dates,
                supersede outdated circulars, and invalidate stale caches automatically.
              </p>
              <div className="mt-4 grid grid-cols-2 gap-2.5 text-[11px]">
                <div className="rounded-lg bg-slate-50 p-3 font-medium text-slate-700">
                  PyMuPDF Text Extraction
                </div>
                <div className="rounded-lg bg-slate-50 p-3 font-medium text-slate-700">
                  Auto Version Superseding
                </div>
                <div className="rounded-lg bg-slate-50 p-3 font-medium text-slate-700">
                  Expired Doc Exclusion
                </div>
                <div className="rounded-lg bg-slate-50 p-3 font-medium text-slate-700">
                  Cache Invalidation
                </div>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex items-center gap-2.5 text-sm font-bold text-navy-900">
                <Users className="h-4 w-4 text-indigo-600" />
                Department Ticket Queue
              </div>
              <p className="mt-2 text-xs text-slate-600">
                Dedicated queues for Academic, Accounts, Hostel, Scholarship, Exam, and Transport
                staff with priority filters, private internal notes, and status tracking.
              </p>
              <div className="mt-4 grid grid-cols-2 gap-2.5 text-[11px]">
                <div className="rounded-lg bg-slate-50 p-3 font-medium text-slate-700">
                  Configurable Routing Rules
                </div>
                <div className="rounded-lg bg-slate-50 p-3 font-medium text-slate-700">
                  Private Internal Staff Notes
                </div>
                <div className="rounded-lg bg-slate-50 p-3 font-medium text-slate-700">
                  SLA Configuration per Dept
                </div>
                <div className="rounded-lg bg-slate-50 p-3 font-medium text-slate-700">
                  Student &amp; Staff Alerts
                </div>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex items-center gap-2.5 text-sm font-bold text-navy-900">
                <BarChart3 className="h-4 w-4 text-amber-600" />
                Live Analytics &amp; Audit Logs
              </div>
              <p className="mt-2 text-xs text-slate-600">
                Campus administrators monitor real query volumes, AI answer rate, unresolved
                escalations, response latency, and an immutable audit trail.
              </p>
              <div className="mt-4 grid grid-cols-2 gap-2.5 text-[11px]">
                <div className="rounded-lg bg-slate-50 p-3 font-medium text-slate-700">
                  Department Distributions
                </div>
                <div className="rounded-lg bg-slate-50 p-3 font-medium text-slate-700">
                  Ticket Status Breakdown
                </div>
                <div className="rounded-lg bg-slate-50 p-3 font-medium text-slate-700">
                  Real Database Metrics
                </div>
                <div className="rounded-lg bg-slate-50 p-3 font-medium text-slate-700">
                  Action Audit History
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Security & Reliability */}
      <section id="security" className="bg-navy-900 py-20 text-white">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 items-center gap-12 lg:grid-cols-2">
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-blue-300">
                Security &amp; Governance
              </p>
              <h2 className="mt-2 text-3xl font-bold tracking-tight">
                Controlled AI built for university accountability
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-slate-300">
                CampusAssist AI never makes independent eligibility, academic, financial-aid, or
                disciplinary decisions. It retrieves approved information, flags missing or
                conflicting policies, and routes sensitive cases to authorized staff.
              </p>
            </div>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              {[
                { title: 'Role-Based Access', desc: 'Enforced at API level for Student, Staff, and Admin roles.' },
                { title: 'Campus Isolation', desc: 'Every query and document download is strictly scoped by campus.' },
                { title: 'Verified Sources Only', desc: 'Expired, archived, and superseded PDFs are excluded from retrieval.' },
                { title: 'Audit Logging', desc: 'Uploads, version changes, ticket updates, and logins are recorded.' },
              ].map((item) => (
                <div key={item.title} className="rounded-xl border border-white/10 bg-white/5 p-4">
                  <div className="flex items-center gap-2 text-sm font-semibold text-white">
                    <Lock className="h-4 w-4 text-blue-300" />
                    {item.title}
                  </div>
                  <p className="mt-1.5 text-xs text-slate-300">{item.desc}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* FAQ Section */}
      <section className="bg-white py-20">
        <div className="mx-auto max-w-3xl px-4 sm:px-6 lg:px-8">
          <div className="text-center">
            <p className="text-xs font-bold uppercase tracking-wider text-brand-600">FAQ</p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-navy-900">
              Frequently asked questions
            </h2>
          </div>
          <div className="mt-10 divide-y divide-slate-200 rounded-2xl border border-slate-200 bg-white">
            {FAQS.map((item, idx) => (
              <div key={item.q}>
                <button
                  type="button"
                  onClick={() => setOpenFaq(openFaq === idx ? null : idx)}
                  className="flex w-full items-center justify-between gap-4 px-6 py-4 text-left text-sm font-semibold text-navy-900 transition hover:bg-slate-50"
                >
                  <span>{item.q}</span>
                  <ChevronDown
                    className={`h-4 w-4 shrink-0 text-slate-400 transition-transform ${
                      openFaq === idx ? 'rotate-180 text-brand-600' : ''
                    }`}
                  />
                </button>
                {openFaq === idx && (
                  <p className="px-6 pb-5 text-sm leading-relaxed text-slate-600">{item.a}</p>
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Final CTA */}
      <section className="bg-slate-50 py-20">
        <div className="mx-auto max-w-4xl px-4 text-center sm:px-6">
          <h2 className="text-3xl font-bold tracking-tight text-navy-900">
            Ready to experience CampusAssist AI?
          </h2>
          <p className="mx-auto mt-3 max-w-xl text-sm text-slate-600">
            Sign in with a demo Student, Department Staff, or Administrator account — or register a
            new student account to explore the full end-to-end workflow.
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            <Link
              to="/login"
              className="inline-flex items-center gap-2 rounded-xl bg-navy-900 px-6 py-3.5 text-sm font-semibold text-white shadow-sm transition hover:bg-navy-800"
            >
              Sign In to Demo
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/register"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-6 py-3.5 text-sm font-semibold text-slate-800 transition hover:bg-slate-100"
            >
              Create Student Account
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer id="contact" className="border-t border-slate-200 bg-white py-10">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 text-xs text-slate-500 sm:flex-row sm:px-6 lg:px-8">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-navy-900" />
            <span className="font-semibold text-navy-900">CampusAssist AI</span>
            <span>· Built for The Unforeseen | Chubb AI Case Competition, IIT Hyderabad</span>
          </div>
          <div className="flex items-center gap-5">
            <a href="#features" className="hover:text-navy-900">Features</a>
            <a href="#how-it-works" className="hover:text-navy-900">How It Works</a>
            <Link to="/login" className="hover:text-navy-900">Sign In</Link>
            <span className="inline-flex items-center gap-1">
              <Mail className="h-3.5 w-3.5" />
              helpdesk@demo.edu
            </span>
          </div>
        </div>
      </footer>
    </div>
  );
};
