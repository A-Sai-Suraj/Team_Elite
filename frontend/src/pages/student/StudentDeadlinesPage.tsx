import React from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Bell, BellOff, CalendarClock, EyeOff, FileText } from 'lucide-react';
import { api, openProtectedPdf } from '@/services/api';
import { DeadlineItem } from '@/types';

export const StudentDeadlinesPage: React.FC = () => {
  const qc = useQueryClient();

  const { data: deadlines = [], isLoading } = useQuery<DeadlineItem[]>({
    queryKey: ['deadlines'],
    queryFn: async () => (await api.get('/deadlines')).data,
  });

  const toggleReminder = async (dl: DeadlineItem) => {
    await api.post(`/deadlines/${dl.id}/reminder?enabled=${!dl.reminder_enabled}`);
    qc.invalidateQueries({ queryKey: ['deadlines'] });
    qc.invalidateQueries({ queryKey: ['notifications'] });
  };

  const dismiss = async (dl: DeadlineItem) => {
    await api.post(`/deadlines/${dl.id}/dismiss?dismissed=true`);
    qc.invalidateQueries({ queryKey: ['deadlines'] });
  };

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Proactive Deadline Recommendations</h1>
        <p className="mt-0.5 text-xs text-slate-500">
          Automatically extracted from active campus PDFs. Reminders are strictly opt-in.
        </p>
      </div>

      {isLoading ? (
        <p className="py-12 text-center text-sm text-slate-500">Loading deadlines...</p>
      ) : deadlines.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-12 text-center text-sm text-slate-500">
          No active upcoming deadlines available.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {deadlines.map((dl) => (
            <div
              key={dl.id}
              className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-[11px] font-semibold text-brand-700">
                    {dl.category}
                  </span>
                  <span
                    className={`text-xs font-semibold ${
                      dl.days_remaining < 0
                        ? 'text-slate-400'
                        : dl.days_remaining <= 14
                        ? 'text-amber-700'
                        : 'text-emerald-700'
                    }`}
                  >
                    {dl.days_remaining < 0 ? 'Passed' : `${dl.days_remaining} days left`}
                  </span>
                </div>
                <h2 className="text-sm font-semibold text-slate-900">{dl.title}</h2>
                {dl.description && <p className="text-xs text-slate-600">{dl.description}</p>}
                <p className="flex items-center gap-1.5 text-xs font-medium text-navy-900">
                  <CalendarClock className="h-3.5 w-3.5 text-brand-600" />
                  Due: {dl.due_date}
                </p>
                {dl.document_id && (
                  <button
                    onClick={() => openProtectedPdf(dl.document_id!)}
                    className="inline-flex items-center gap-1.5 text-xs text-brand-600 hover:underline"
                  >
                    <FileText className="h-3.5 w-3.5" />
                    {dl.document_title} {dl.source_page ? `(p. ${dl.source_page})` : ''}
                  </button>
                )}
              </div>

              <div className="mt-4 flex items-center gap-2 border-t border-slate-100 pt-3">
                <button
                  onClick={() => toggleReminder(dl)}
                  className={`inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg px-3 py-2 text-xs font-semibold transition ${
                    dl.reminder_enabled
                      ? 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200 hover:bg-emerald-100'
                      : 'bg-navy-900 text-white hover:bg-navy-800'
                  }`}
                >
                  {dl.reminder_enabled ? (
                    <>
                      <BellOff className="h-3.5 w-3.5" />
                      Reminder On
                    </>
                  ) : (
                    <>
                      <Bell className="h-3.5 w-3.5" />
                      Enable Reminder
                    </>
                  )}
                </button>
                <button
                  onClick={() => dismiss(dl)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-slate-600 hover:bg-slate-50"
                  title="Dismiss"
                >
                  <EyeOff className="h-3.5 w-3.5" />
                  Dismiss
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
