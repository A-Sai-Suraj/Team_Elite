import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Download, Eye, FileText, Search } from 'lucide-react';
import { api, downloadProtectedPdf, openProtectedPdf } from '@/services/api';
import { DocumentItem } from '@/types';
import { StatusBadge } from '@/components/ui/Badges';

export const StudentDocumentsPage: React.FC = () => {
  const [search, setSearch] = useState('');

  const { data: docs = [], isLoading } = useQuery<DocumentItem[]>({
    queryKey: ['documents', search],
    queryFn: async () =>
      (await api.get('/documents', { params: search ? { search } : {} })).data,
  });

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Campus Documents & Circulars</h1>
          <p className="text-xs text-slate-500">
            Active official PDFs powering the CampusAssist AI knowledge base for your campus.
          </p>
        </div>
        <div className="relative w-full sm:w-72">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search circulars..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-xs outline-none focus:border-brand-500"
          />
        </div>
      </div>

      {isLoading ? (
        <p className="py-10 text-center text-sm text-slate-500">Loading documents...</p>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {docs.map((doc) => (
            <div
              key={doc.id}
              className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:shadow-md"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-50 text-brand-600">
                    <FileText className="h-5 w-5" />
                  </div>
                  <StatusBadge status={doc.status} />
                </div>
                <h2 className="mt-3 text-sm font-semibold text-slate-900">{doc.title}</h2>
                <p className="mt-1 line-clamp-2 text-xs text-slate-500">
                  {doc.summary || doc.filename}
                </p>
                <div className="mt-3 flex flex-wrap gap-2 text-[11px] text-slate-500">
                  <span>{doc.department_name || 'General'}</span>
                  <span>· v{doc.version}</span>
                  <span>· {doc.page_count} pg</span>
                  {doc.is_synthetic && (
                    <span className="rounded bg-amber-50 px-1.5 py-0.5 text-[10px] font-medium text-amber-700">
                      Synthetic Demo
                    </span>
                  )}
                </div>
              </div>
              <div className="mt-4 flex gap-2 border-t border-slate-100 pt-3">
                <button
                  onClick={() => openProtectedPdf(doc.id)}
                  className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  <Eye className="h-3.5 w-3.5" />
                  Preview
                </button>
                <button
                  onClick={() => downloadProtectedPdf(doc.id, doc.filename)}
                  className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-navy-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-navy-800"
                >
                  <Download className="h-3.5 w-3.5" />
                  Download
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
