import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  ArrowRight,
  CalendarClock,
  MessageSquare,
  Sparkles,
  Ticket,
  FileText,
  Clock,
} from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { api } from '@/services/api';
import { Conversation, DeadlineItem, Ticket as TicketType } from '@/types';
import { StatCard, StatusBadge } from '@/components/ui/Badges';

const SUGGESTED_QUESTIONS = [
  'What is the fee payment deadline?',
  'How do I apply for a hostel?',
  'What documents are required for scholarships?',
  'How do I correct attendance?',
  'When does semester registration begin?',
];

export const StudentDashboard: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  const { data: conversations = [] } = useQuery<Conversation[]>({
    queryKey: ['conversations'],
    queryFn: async () => (await api.get('/chat/conversations')).data,
  });

  const { data: tickets = [] } = useQuery<TicketType[]>({
    queryKey: ['tickets'],
    queryFn: async () => (await api.get('/tickets')).data,
  });

  const { data: deadlines = [] } = useQuery<DeadlineItem[]>({
    queryKey: ['deadlines'],
    queryFn: async () => (await api.get('/deadlines')).data,
  });

  const openTickets = tickets.filter((t) => !['resolved', 'rejected'].includes(t.status)).length;
  const upcomingDeadlines = deadlines.filter((d) => d.days_remaining >= 0).slice(0, 4);

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      {/* Greeting Banner */}
      <div className="flex flex-col justify-between gap-4 rounded-2xl bg-navy-900 p-6 text-white sm:flex-row sm:items-center">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-blue-300">
            {user?.campus_name}
          </p>
          <h1 className="mt-1 text-2xl font-bold tracking-tight">
            Welcome back, {user?.name?.split(' ')[0]}
          </h1>
          <p className="mt-1 text-sm text-slate-300">
            Ask verified questions, track department tickets, and stay ahead of campus deadlines.
          </p>
        </div>
        <Link
          to="/student/chat"
          className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-brand-600 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-500"
        >
          <MessageSquare className="h-4 w-4" />
          Ask AI Assistant
        </Link>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          label="Recent Conversations"
          value={conversations.length}
          subtext="Grounded in active PDFs"
          icon={<MessageSquare className="h-5 w-5" />}
          accent="blue"
        />
        <StatCard
          label="Open Support Tickets"
          value={openTickets}
          subtext={`${tickets.length} total submitted`}
          icon={<Ticket className="h-5 w-5" />}
          accent="amber"
        />
        <StatCard
          label="Upcoming Deadlines"
          value={upcomingDeadlines.length}
          subtext="Extracted from active notices"
          icon={<CalendarClock className="h-5 w-5" />}
          accent="emerald"
        />
      </div>

      {/* Suggested Questions */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-3 flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-brand-600" />
          <h2 className="text-sm font-semibold text-slate-900">Quick Questions</h2>
        </div>
        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
          {SUGGESTED_QUESTIONS.map((q) => (
            <button
              key={q}
              onClick={() => navigate(`/student/chat?q=${encodeURIComponent(q)}`)}
              className="group flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50/70 px-3.5 py-3 text-left text-xs font-medium text-slate-700 transition hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700"
            >
              <span className="pr-2">{q}</span>
              <ArrowRight className="h-3.5 w-3.5 shrink-0 text-slate-400 transition group-hover:translate-x-0.5 group-hover:text-brand-600" />
            </button>
          ))}
        </div>
      </section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Upcoming Deadlines */}
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Upcoming Deadlines</h2>
            <Link to="/student/deadlines" className="text-xs font-medium text-brand-600 hover:underline">
              Manage reminders
            </Link>
          </div>
          {upcomingDeadlines.length === 0 ? (
            <p className="py-6 text-center text-xs text-slate-500">No upcoming deadlines found.</p>
          ) : (
            <div className="space-y-3">
              {upcomingDeadlines.map((dl) => (
                <div
                  key={dl.id}
                  className="flex items-start justify-between gap-3 rounded-lg border border-slate-100 bg-slate-50/60 p-3"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-slate-900">{dl.title}</p>
                    <p className="mt-0.5 flex items-center gap-1.5 text-xs text-slate-500">
                      <FileText className="h-3 w-3" />
                      {dl.document_title || dl.category}
                    </p>
                  </div>
                  <div className="shrink-0 text-right">
                    <span className="block text-xs font-semibold text-navy-900">{dl.due_date}</span>
                    <span className="mt-0.5 inline-flex items-center gap-1 text-[11px] text-amber-700">
                      <Clock className="h-3 w-3" />
                      {dl.days_remaining}d left
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* My Tickets */}
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">My Recent Tickets</h2>
            <Link to="/student/tickets" className="text-xs font-medium text-brand-600 hover:underline">
              View all
            </Link>
          </div>
          {tickets.length === 0 ? (
            <p className="py-6 text-center text-xs text-slate-500">
              You have not raised any support tickets yet.
            </p>
          ) : (
            <div className="space-y-3">
              {tickets.slice(0, 4).map((t) => (
                <Link
                  key={t.id}
                  to="/student/tickets"
                  className="flex items-center justify-between gap-3 rounded-lg border border-slate-100 bg-slate-50/60 p-3 transition hover:border-slate-300"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-slate-900">{t.subject}</p>
                    <p className="mt-0.5 text-xs text-slate-500">
                      {t.ticket_number} · {t.department_name || t.category}
                    </p>
                  </div>
                  <StatusBadge status={t.status} />
                </Link>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
};
