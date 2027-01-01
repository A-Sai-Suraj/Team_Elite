import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Lock, Send, Search } from 'lucide-react';
import { api } from '@/services/api';
import { useAuth } from '@/contexts/AuthContext';
import { Department, Ticket } from '@/types';
import { PriorityBadge, StatusBadge } from '@/components/ui/Badges';

export const TicketQueuePage: React.FC = () => {
  const { user } = useAuth();
  const qc = useQueryClient();
  const isAdmin = user?.role === 'admin';
  const [statusFilter, setStatusFilter] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState<Ticket | null>(null);
  const [comment, setComment] = useState('');
  const [isInternal, setIsInternal] = useState(false);

  const { data: tickets = [], isLoading } = useQuery<Ticket[]>({
    queryKey: ['queue-tickets', statusFilter, priorityFilter, search],
    queryFn: async () =>
      (
        await api.get('/tickets', {
          params: {
            ...(statusFilter ? { status: statusFilter } : {}),
            ...(priorityFilter ? { priority: priorityFilter } : {}),
            ...(search ? { search } : {}),
          },
        })
      ).data,
  });

  const { data: departments = [] } = useQuery<Department[]>({
    queryKey: ['admin-departments'],
    queryFn: async () => (await api.get('/admin/departments')).data,
    enabled: isAdmin,
  });

  const updateTicket = async (ticketId: string, patch: Record<string, any>) => {
    const { data } = await api.patch<Ticket>(`/tickets/${ticketId}`, patch);
    setSelected(data);
    qc.invalidateQueries({ queryKey: ['queue-tickets'] });
    qc.invalidateQueries({ queryKey: ['admin-analytics'] });
  };

  const addComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected || !comment.trim()) return;
    const { data } = await api.post<Ticket>(`/tickets/${selected.id}/comments`, {
      body: comment,
      is_internal: isInternal,
    });
    setSelected(data);
    setComment('');
    qc.invalidateQueries({ queryKey: ['queue-tickets'] });
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">
          {isAdmin ? 'All Campus Support Tickets' : `${user?.department_name || 'Department'} Ticket Queue`}
        </h1>
        <p className="text-xs text-slate-500">
          Review escalated student queries, update status, add internal notes, and resolve tickets.
        </p>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by ticket #, subject, or description..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-xs outline-none focus:border-brand-500"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
        >
          <option value="">All Statuses</option>
          <option value="pending">Pending</option>
          <option value="assigned">Assigned</option>
          <option value="in_progress">In Progress</option>
          <option value="resolved">Resolved</option>
          <option value="reopened">Reopened</option>
          <option value="rejected">Rejected</option>
        </select>
        <select
          value={priorityFilter}
          onChange={(e) => setPriorityFilter(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
        >
          <option value="">All Priorities</option>
          <option value="urgent">Urgent</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-2.5 lg:col-span-1">
          {isLoading ? (
            <p className="py-10 text-center text-xs text-slate-400">Loading queue...</p>
          ) : tickets.length === 0 ? (
            <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-xs text-slate-400">
              No matching tickets found.
            </div>
          ) : (
            tickets.map((t) => (
              <button
                key={t.id}
                onClick={() => setSelected(t)}
                className={`w-full rounded-xl border p-4 text-left transition ${
                  selected?.id === t.id
                    ? 'border-brand-500 bg-white shadow-md ring-1 ring-brand-200'
                    : 'border-slate-200 bg-white hover:border-slate-300'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[11px] font-semibold text-slate-500">{t.ticket_number}</span>
                  <StatusBadge status={t.status} />
                </div>
                <p className="mt-1 line-clamp-1 text-sm font-semibold text-slate-900">{t.subject}</p>
                <p className="mt-1 text-[11px] text-slate-500">
                  {t.student_name} · {t.department_name || t.category}
                </p>
                <div className="mt-2 flex items-center justify-between">
                  <PriorityBadge priority={t.priority} />
                  {t.routing_confidence && (
                    <span className="text-[10px] text-slate-400">
                      Route {(t.routing_confidence * 100).toFixed(0)}%
                    </span>
                  )}
                </div>
              </button>
            ))
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2">
          {!selected ? (
            <p className="py-16 text-center text-sm text-slate-400">
              Select a ticket from the queue to inspect details and respond.
            </p>
          ) : (
            <div className="space-y-5">
              <div className="border-b border-slate-100 pb-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-brand-600">{selected.ticket_number}</span>
                  <div className="flex flex-wrap items-center gap-2">
                    <select
                      value={selected.status}
                      onChange={(e) => updateTicket(selected.id, { status: e.target.value })}
                      className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-medium"
                    >
                      <option value="pending">Pending</option>
                      <option value="assigned">Assigned</option>
                      <option value="in_progress">In Progress</option>
                      <option value="resolved">Resolved</option>
                      <option value="rejected">Rejected</option>
                      <option value="reopened">Reopened</option>
                    </select>
                    <select
                      value={selected.priority}
                      onChange={(e) => updateTicket(selected.id, { priority: e.target.value })}
                      className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-medium"
                    >
                      <option value="low">Low</option>
                      <option value="medium">Medium</option>
                      <option value="high">High</option>
                      <option value="urgent">Urgent</option>
                    </select>
                    {isAdmin && (
                      <select
                        value={selected.department_id || ''}
                        onChange={(e) => updateTicket(selected.id, { department_id: e.target.value })}
                        className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-medium"
                      >
                        {departments.map((d) => (
                          <option key={d.id} value={d.id}>
                            {d.name}
                          </option>
                        ))}
                      </select>
                    )}
                  </div>
                </div>
                <h2 className="mt-2 text-lg font-bold text-slate-900">{selected.subject}</h2>
                <p className="mt-1 text-xs text-slate-500">
                  From <strong>{selected.student_name}</strong> ({selected.student_email}) · Category:{' '}
                  {selected.category}
                </p>
              </div>

              <div className="rounded-lg bg-slate-50 p-4 text-sm text-slate-700">
                {selected.description}
              </div>

              <div className="space-y-3">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Activity & Notes ({selected.comments.length})
                </h3>
                {selected.comments.map((c) => (
                  <div
                    key={c.id}
                    className={`rounded-lg border p-3 text-xs ${
                      c.is_internal
                        ? 'border-amber-200 bg-amber-50/70'
                        : 'border-slate-200 bg-white'
                    }`}
                  >
                    <div className="mb-1 flex items-center justify-between">
                      <span className="flex items-center gap-1.5 font-semibold text-slate-900">
                        {c.is_internal && <Lock className="h-3 w-3 text-amber-600" />}
                        {c.author_name} ({c.author_role})
                        {c.is_internal && (
                          <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] text-amber-800">
                            Internal Note
                          </span>
                        )}
                      </span>
                      <span className="text-[10px] text-slate-400">
                        {new Date(c.created_at).toLocaleString()}
                      </span>
                    </div>
                    <p className="text-sm text-slate-700">{c.body}</p>
                  </div>
                ))}
              </div>

              <form onSubmit={addComment} className="space-y-2 border-t border-slate-100 pt-4">
                <textarea
                  rows={3}
                  value={comment}
                  onChange={(e) => setComment(e.target.value)}
                  placeholder={isInternal ? 'Write an internal note visible only to staff/admin...' : 'Write a response to the student...'}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
                />
                <div className="flex items-center justify-between">
                  <label className="flex items-center gap-2 text-xs text-slate-600">
                    <input
                      type="checkbox"
                      checked={isInternal}
                      onChange={(e) => setIsInternal(e.target.checked)}
                    />
                    Internal note (hidden from student)
                  </label>
                  <button
                    type="submit"
                    className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 px-4 py-2 text-xs font-semibold text-white hover:bg-navy-800"
                  >
                    <Send className="h-3.5 w-3.5" />
                    Post Update
                  </button>
                </div>
              </form>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
