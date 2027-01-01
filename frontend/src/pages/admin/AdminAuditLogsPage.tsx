import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { api } from '@/services/api';
import { AuditLogItem } from '@/types';

export const AdminAuditLogsPage: React.FC = () => {
  const { data: logs = [], isLoading } = useQuery<AuditLogItem[]>({
    queryKey: ['audit-logs'],
    queryFn: async () => (await api.get('/admin/audit-logs')).data,
  });

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Campus Audit Logs</h1>
        <p className="text-xs text-slate-500">
          Immutable log of document uploads, version updates, ticket routing, and administrative actions.
        </p>
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Actor</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Resource</th>
                <th className="px-4 py-3">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {isLoading ? (
                <tr><td colSpan={5} className="px-4 py-8 text-center text-slate-400">Loading logs...</td></tr>
              ) : (
                logs.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50/70">
                    <td className="whitespace-nowrap px-4 py-3 text-slate-500">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-900">{log.user_name || 'System'}</td>
                    <td className="px-4 py-3">
                      <code className="rounded bg-slate-100 px-1.5 py-0.5 text-[11px] text-navy-900">
                        {log.action}
                      </code>
                    </td>
                    <td className="px-4 py-3 capitalize text-slate-600">{log.resource_type}</td>
                    <td className="max-w-xs truncate px-4 py-3 font-mono text-[10px] text-slate-500">
                      {JSON.stringify(log.details)}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
