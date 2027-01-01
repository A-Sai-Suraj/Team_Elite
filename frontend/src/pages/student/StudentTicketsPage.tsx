import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Plus, Send, Sparkles, X, Loader2, RotateCcw } from 'lucide-react';
import { api, getErrorMessage } from '@/services/api';
import { Ticket } from '@/types';
import { PriorityBadge, StatusBadge } from '@/components/ui/Badges';

export const StudentTicketsPage: React.FC = () => {
  const qc = useQueryClient();
  const [selected, setSelected] = useState<Ticket | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [subject, setSubject] = useState('');
  const [description, setDescription] = useState('');
  const [priority, setPriority] = useState<'low' | 'medium' | 'high' | 'urgent'>('medium');
  const [classification, setClassification] = useState<{
    category: string;
    department_name: string;
    confidence: number;
  } | null>(null);
  const [reply, setReply] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const { data: tickets = [], isLoading } = useQuery<Ticket[]>({
    queryKey: ['tickets'],
    queryFn: async () => (await api.get('/tickets')).data,
  });

  const handlePreviewRoute = async () => {
    const text = `${subject} ${description}`.trim();
    if (text.length < 4) return;
    const { data } = await api.post('/tickets/classify', { query: text });
    setClassification(data);
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      const { data } = await api.post<Ticket>('/tickets', { subject, description, priority });
      qc.invalidateQueries({ queryKey: ['tickets'] });
      qc.invalidateQueries({ queryKey: ['notifications'] });
      setShowCreate(false);
      setSubject('');
      setDescription('');
      setClassification(null);
      setSelected(data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected || !reply.trim()) return;
    const { data } = await api.post<Ticket>(`/tickets/${selected.id}/comments`, {
      body: reply,
      is_internal: false,
    });
    setSelected(data);
    setReply('');
    qc.invalidateQueries({ queryKey: ['tickets'] });
  };

  const handleReopen = async (t: Ticket) => {
    const { data } = await api.patch<Ticket>(`/tickets/${t.id}`, { status: 'reopened' });
    setSelected(data);
    qc.invalidateQueries({ queryKey: ['tickets'] });
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-xl font-bold text-slate-900">My Support Tickets</h1>
          <p className="text-xs text-slate-500">
            Queries are automatically classified and routed to the appropriate campus department.
          </p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="inline-flex items-center gap-2 rounded-lg bg-navy-900 px-4 py-2.5 text-xs font-semibold text-white hover:bg-navy-800"
        >
          <Plus className="h-4 w-4" />
          New Ticket
        </button>
      </div>

      {/* Create Ticket Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <form
            onSubmit={handleCreate}
            className="w-full max-w-lg space-y-4 rounded-2xl bg-white p-6 shadow-xl"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-slate-900">Raise a Support Ticket</h2>
              <button type="button" onClick={() => setShowCreate(false)} className="text-slate-400 hover:text-slate-600">
                <X className="h-5 w-5" />
              </button>
            </div>
            {error && (
              <div className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">{error}</div>
            )}
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Subject</label>
              <input
                required
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                onBlur={handlePreviewRoute}
                placeholder="e.g., Attendance missing for CS202 lab"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Description</label>
              <textarea
                required
                rows={4}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                onBlur={handlePreviewRoute}
                placeholder="Provide course code, dates, receipt numbers, or details..."
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
              />
            </div>
            <div className="flex items-center justify-between gap-3">
              <div className="w-40">
                <label className="mb-1 block text-xs font-medium text-slate-700">Priority</label>
                <select
                  value={priority}
                  onChange={(e) => setPriority(e.target.value as any)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                  <option value="urgent">Urgent</option>
                </select>
              </div>
              <button
                type="button"
                onClick={handlePreviewRoute}
                className="mt-5 inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100"
              >
                <Sparkles className="h-3.5 w-3.5 text-brand-600" />
                Preview Auto-Route
              </button>
            </div>
            {classification && (
              <div className="rounded-lg border border-blue-200 bg-blue-50 px-3 py-2 text-xs text-blue-800">
                Auto-routing prediction: <strong>{classification.department_name}</strong> ({classification.category},{' '}
                {(classification.confidence * 100).toFixed(0)}% confidence)
              </div>
            )}
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowCreate(false)} className="rounded-lg px-4 py-2 text-xs font-medium text-slate-600 hover:bg-slate-100">
                Cancel
              </button>
              <button type="submit" disabled={submitting} className="inline-flex items-center gap-2 rounded-lg bg-navy-900 px-4 py-2 text-xs font-semibold text-white hover:bg-navy-800 disabled:opacity-60">
                {submitting && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                Submit & Route
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Ticket List */}
        <div className="space-y-2.5 lg:col-span-1">
          {isLoading ? (
            <p className="py-8 text-center text-xs text-slate-500">Loading tickets...</p>
          ) : tickets.length === 0 ? (
            <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-xs text-slate-500">
              No tickets yet. Click “New Ticket” or escalate a question from the AI Assistant.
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
                <p className="mt-1.5 line-clamp-1 text-sm font-semibold text-slate-900">{t.subject}</p>
                <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
                  <span>{t.department_name || t.category}</span>
                  <PriorityBadge priority={t.priority} />
                </div>
              </button>
            ))
          )}
        </div>

        {/* Ticket Detail */}
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2">
          {!selected ? (
            <p className="py-16 text-center text-sm text-slate-400">
              Select a ticket to view conversation history and updates.
            </p>
          ) : (
            <div className="space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
                <div>
                  <span className="text-xs font-semibold text-brand-600">{selected.ticket_number}</span>
                  <h2 className="mt-0.5 text-lg font-bold text-slate-900">{selected.subject}</h2>
                  <p className="mt-1 text-xs text-slate-500">
                    Routed to <strong>{selected.department_name || selected.category}</strong> · Category: {selected.category}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <PriorityBadge priority={selected.priority} />
                  <StatusBadge status={selected.status} />
                  {selected.status === 'resolved' && (
                    <button
                      onClick={() => handleReopen(selected)}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                    >
                      <RotateCcw className="h-3 w-3" />
                      Reopen
                    </button>
                  )}
                </div>
              </div>

              <div className="rounded-lg bg-slate-50 p-4 text-sm text-slate-700">
                {selected.description}
              </div>

              <div className="space-y-3">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Updates & Replies ({selected.comments.length})
                </h3>
                {selected.comments.length === 0 ? (
                  <p className="text-xs text-slate-400">No responses from the department yet.</p>
                ) : (
                  selected.comments.map((c) => (
                    <div key={c.id} className="rounded-lg border border-slate-200 p-3 text-sm">
                      <div className="mb-1 flex items-center justify-between text-xs">
                        <span className="font-semibold text-slate-900">
                          {c.author_name}{' '}
                          <span className="font-normal text-slate-400">({c.author_role})</span>
                        </span>
                        <span className="text-[11px] text-slate-400">
                          {new Date(c.created_at).toLocaleString()}
                        </span>
                      </div>
                      <p className="text-slate-700">{c.body}</p>
                    </div>
                  ))
                )}
              </div>

              <form onSubmit={handleComment} className="flex gap-2 pt-2">
                <input
                  value={reply}
                  onChange={(e) => setReply(e.target.value)}
                  placeholder="Add a follow-up message..."
                  className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
                />
                <button
                  type="submit"
                  className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 px-4 py-2 text-xs font-semibold text-white hover:bg-navy-800"
                >
                  <Send className="h-3.5 w-3.5" />
                  Send
                </button>
              </form>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
