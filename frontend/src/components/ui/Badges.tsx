import React from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: (string | undefined | null | false)[]) {
  return twMerge(clsx(inputs));
}

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const styles: Record<string, string> = {
    active: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
    resolved: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
    in_progress: 'bg-blue-50 text-blue-700 ring-blue-200',
    assigned: 'bg-indigo-50 text-indigo-700 ring-indigo-200',
    pending: 'bg-amber-50 text-amber-700 ring-amber-200',
    reopened: 'bg-orange-50 text-orange-700 ring-orange-200',
    rejected: 'bg-rose-50 text-rose-700 ring-rose-200',
    expired: 'bg-rose-50 text-rose-700 ring-rose-200',
    superseded: 'bg-slate-100 text-slate-600 ring-slate-200',
    archived: 'bg-slate-100 text-slate-600 ring-slate-200',
  };
  const label = status.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset',
        styles[status] || 'bg-slate-100 text-slate-700 ring-slate-200'
      )}
    >
      {label}
    </span>
  );
};

export const PriorityBadge: React.FC<{ priority: string }> = ({ priority }) => {
  const styles: Record<string, string> = {
    urgent: 'bg-rose-100 text-rose-800',
    high: 'bg-orange-100 text-orange-800',
    medium: 'bg-blue-50 text-blue-700',
    low: 'bg-slate-100 text-slate-600',
  };
  return (
    <span
      className={cn(
        'inline-flex items-center rounded px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide',
        styles[priority] || styles.medium
      )}
    >
      {priority}
    </span>
  );
};

export const StatCard: React.FC<{
  label: string;
  value: string | number;
  subtext?: string;
  icon: React.ReactNode;
  accent?: 'navy' | 'blue' | 'emerald' | 'amber' | 'rose';
}> = ({ label, value, subtext, icon, accent = 'blue' }) => {
  const accents: Record<string, string> = {
    navy: 'bg-navy-900/5 text-navy-900',
    blue: 'bg-blue-50 text-blue-600',
    emerald: 'bg-emerald-50 text-emerald-600',
    amber: 'bg-amber-50 text-amber-600',
    rose: 'bg-rose-50 text-rose-600',
  };
  return (
    <div className="rounded-xl border border-slate-200/80 bg-white p-5 shadow-sm transition-shadow hover:shadow-md">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-500">{label}</p>
          <p className="mt-2 text-2xl font-bold tracking-tight text-slate-900">{value}</p>
          {subtext && <p className="mt-1 text-xs text-slate-500">{subtext}</p>}
        </div>
        <div className={cn('rounded-lg p-2.5', accents[accent])}>{icon}</div>
      </div>
    </div>
  );
};
