import React from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  Cell,
} from 'recharts';
import {
  CheckCircle2,
  Clock,
  FileText,
  MessageSquare,
  Ticket,
  Users,
  AlertCircle,
  Cpu,
} from 'lucide-react';
import { api } from '@/services/api';
import { AdminAnalytics } from '@/types';
import { StatCard } from '@/components/ui/Badges';

const PIE_COLORS = ['#2563eb', '#10b981', '#f59e0b', '#6366f1', '#ef4444', '#64748b'];

export const AdminOverviewPage: React.FC = () => {
  const { data: stats, isLoading } = useQuery<AdminAnalytics>({
    queryKey: ['admin-analytics'],
    queryFn: async () => (await api.get('/admin/analytics')).data,
  });

  if (isLoading || !stats) {
    return <p className="py-16 text-center text-sm text-slate-500">Loading analytics...</p>;
  }

  const statusData = Object.entries(stats.ticket_status_breakdown).map(([name, value]) => ({
    name: name.replace('_', ' ').replace(/\b\w/g, (c) => c.toUpperCase()),
    value,
  }));

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Campus Administration Overview</h1>
          <p className="text-xs text-slate-500">
            Live metrics computed directly from database records for your authorized campus.
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1 font-medium text-slate-600">
            <Cpu className="h-3.5 w-3.5 text-brand-600" />
            LLM: {stats.llm_mode}
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1 font-medium text-slate-600">
            Cache: {stats.cache_backend}
          </span>
        </div>
      </div>

      {/* Primary KPIs */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Total Students"
          value={stats.total_students}
          subtext="Registered in this campus"
          icon={<Users className="h-5 w-5" />}
          accent="navy"
        />
        <StatCard
          label="Total AI Queries"
          value={stats.total_queries}
          subtext={`${stats.ai_answered_queries} answered (${stats.answer_rate_pct}%)`}
          icon={<MessageSquare className="h-5 w-5" />}
          accent="blue"
        />
        <StatCard
          label="Unresolved / Escalated"
          value={stats.unresolved_queries}
          subtext="Abstained or flagged conflict"
          icon={<AlertCircle className="h-5 w-5" />}
          accent="amber"
        />
        <StatCard
          label="Avg Response Time"
          value={`${stats.avg_response_time_ms} ms`}
          subtext="End-to-end RAG latency"
          icon={<Clock className="h-5 w-5" />}
          accent="emerald"
        />
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          label="Total Tickets"
          value={stats.total_tickets}
          subtext={`${stats.pending_tickets} pending / open`}
          icon={<Ticket className="h-5 w-5" />}
          accent="blue"
        />
        <StatCard
          label="Resolved Tickets"
          value={stats.resolved_tickets}
          subtext="Closed by department staff"
          icon={<CheckCircle2 className="h-5 w-5" />}
          accent="emerald"
        />
        <StatCard
          label="Active Documents"
          value={`${stats.active_documents} / ${stats.total_documents}`}
          subtext="Indexed for semantic search"
          icon={<FileText className="h-5 w-5" />}
          accent="navy"
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-2">
          <h2 className="mb-4 text-sm font-semibold text-slate-900">
            Department-wise Query & Ticket Distribution
          </h2>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats.department_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  dataKey="department"
                  tick={{ fontSize: 10 }}
                  tickFormatter={(v: string) => v.replace(' Department', '').replace(' Administration', '')}
                />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="queries" name="AI Queries" fill="#2563eb" radius={[4, 4, 0, 0]} />
                <Bar dataKey="tickets" name="Tickets" fill="#0f2544" radius={[4, 4, 0, 0]} />
                <Bar dataKey="resolved" name="Resolved" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="mb-4 text-sm font-semibold text-slate-900">Ticket Status Breakdown</h2>
          {statusData.length === 0 ? (
            <p className="py-24 text-center text-xs text-slate-400">No ticket data yet.</p>
          ) : (
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={statusData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="45%"
                    innerRadius={52}
                    outerRadius={82}
                    paddingAngle={3}
                  >
                    {statusData.map((_, i) => (
                      <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
