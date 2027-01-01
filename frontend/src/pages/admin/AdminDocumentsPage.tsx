import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Archive,
  Download,
  Eye,
  GitBranch,
  Loader2,
  Search,
  UploadCloud,
  X,
} from 'lucide-react';
import { api, downloadProtectedPdf, getErrorMessage, openProtectedPdf } from '@/services/api';
import { Department, DocumentItem } from '@/types';
import { StatusBadge } from '@/components/ui/Badges';

export const AdminDocumentsPage: React.FC = () => {
  const qc = useQueryClient();
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [showUpload, setShowUpload] = useState(false);
  const [versionGroup, setVersionGroup] = useState<DocumentItem | null>(null);

  const [title, setTitle] = useState('');
  const [departmentId, setDepartmentId] = useState('');
  const [effectiveDate, setEffectiveDate] = useState('');
  const [expiryDate, setExpiryDate] = useState('');
  const [summary, setSummary] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');

  const { data: docs = [], isLoading } = useQuery<DocumentItem[]>({
    queryKey: ['admin-documents', search, statusFilter],
    queryFn: async () =>
      (
        await api.get('/documents', {
          params: {
            ...(search ? { search } : {}),
            ...(statusFilter ? { status: statusFilter } : {}),
          },
        })
      ).data,
  });

  const { data: departments = [] } = useQuery<Department[]>({
    queryKey: ['admin-departments'],
    queryFn: async () => (await api.get('/admin/departments')).data,
  });

  const openUploadModal = (existing?: DocumentItem) => {
    setError('');
    setFile(null);
    if (existing) {
      setVersionGroup(existing);
      setTitle(existing.title);
      setDepartmentId(existing.department_id || '');
      setSummary(existing.summary || '');
    } else {
      setVersionGroup(null);
      setTitle('');
      setDepartmentId(departments[0]?.id || '');
      setSummary('');
    }
    setEffectiveDate(new Date().toISOString().slice(0, 10));
    setExpiryDate('');
    setShowUpload(true);
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError('Please select a PDF file.');
      return;
    }
    setUploading(true);
    setError('');
    try {
      const form = new FormData();
      form.append('file', file);
      form.append('title', title);
      if (departmentId) form.append('department_id', departmentId);
      if (effectiveDate) form.append('effective_date', effectiveDate);
      if (expiryDate) form.append('expiry_date', expiryDate);
      if (summary) form.append('summary', summary);
      if (versionGroup) form.append('version_group_id', versionGroup.version_group_id);

      await api.post('/documents/upload', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      qc.invalidateQueries({ queryKey: ['admin-documents'] });
      qc.invalidateQueries({ queryKey: ['admin-analytics'] });
      qc.invalidateQueries({ queryKey: ['documents'] });
      setShowUpload(false);
    } catch (err) {
      setError(getErrorMessage(err, 'Upload failed.'));
    } finally {
      setUploading(false);
    }
  };

  const handleArchive = async (doc: DocumentItem) => {
    await api.delete(`/documents/${doc.id}`);
    qc.invalidateQueries({ queryKey: ['admin-documents'] });
    qc.invalidateQueries({ queryKey: ['admin-analytics'] });
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Document & Version Management</h1>
          <p className="text-xs text-slate-500">
            Upload PDFs to automatically extract text, generate embeddings, index chunks, and extract deadlines. Uploading a new version automatically supersedes older versions and invalidates cache.
          </p>
        </div>
        <button
          onClick={() => openUploadModal()}
          className="inline-flex shrink-0 items-center gap-2 rounded-lg bg-navy-900 px-4 py-2.5 text-xs font-semibold text-white hover:bg-navy-800"
        >
          <UploadCloud className="h-4 w-4" />
          Upload PDF
        </button>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search documents by title or filename..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-xs outline-none focus:border-brand-500"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs outline-none focus:border-brand-500"
        >
          <option value="">All Statuses</option>
          <option value="active">Active</option>
          <option value="superseded">Superseded</option>
          <option value="expired">Expired</option>
          <option value="archived">Archived</option>
        </select>
      </div>

      {/* Documents Table */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-4 py-3">Document</th>
                <th className="px-4 py-3">Department</th>
                <th className="px-4 py-3">Version</th>
                <th className="px-4 py-3">Indexed</th>
                <th className="px-4 py-3">Validity</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-400">
                    Loading documents...
                  </td>
                </tr>
              ) : docs.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-400">
                    No documents found.
                  </td>
                </tr>
              ) : (
                docs.map((doc) => (
                  <tr key={doc.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3">
                      <p className="font-semibold text-slate-900">{doc.title}</p>
                      <p className="text-[11px] text-slate-500">{doc.filename}</p>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{doc.department_name || '—'}</td>
                    <td className="px-4 py-3 font-medium text-slate-700">v{doc.version}</td>
                    <td className="px-4 py-3 text-slate-600">
                      {doc.page_count} pg · {doc.chunk_count} chunks
                    </td>
                    <td className="px-4 py-3 text-slate-600">
                      <div>{doc.effective_date || '—'}</div>
                      {doc.expiry_date && (
                        <div className="text-[10px] text-slate-400">to {doc.expiry_date}</div>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={doc.status} />
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => openProtectedPdf(doc.id)}
                          className="rounded p-1.5 text-slate-500 hover:bg-slate-100 hover:text-navy-900"
                          title="Preview PDF"
                        >
                          <Eye className="h-3.5 w-3.5" />
                        </button>
                        <button
                          onClick={() => downloadProtectedPdf(doc.id, doc.filename)}
                          className="rounded p-1.5 text-slate-500 hover:bg-slate-100 hover:text-navy-900"
                          title="Download PDF"
                        >
                          <Download className="h-3.5 w-3.5" />
                        </button>
                        {doc.status === 'active' && (
                          <>
                            <button
                              onClick={() => openUploadModal(doc)}
                              className="inline-flex items-center gap-1 rounded border border-slate-200 px-2 py-1 text-[11px] font-medium text-brand-700 hover:bg-brand-50"
                              title="Upload newer version"
                            >
                              <GitBranch className="h-3 w-3" />
                              New Ver
                            </button>
                            <button
                              onClick={() => handleArchive(doc)}
                              className="rounded p-1.5 text-slate-500 hover:bg-rose-50 hover:text-rose-600"
                              title="Archive"
                            >
                              <Archive className="h-3.5 w-3.5" />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Upload / New Version Modal */}
      {showUpload && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <form
            onSubmit={handleUpload}
            className="w-full max-w-lg space-y-4 rounded-2xl bg-white p-6 shadow-xl"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-slate-900">
                {versionGroup
                  ? `Upload Version ${versionGroup.version + 1}`
                  : 'Upload University PDF'}
              </h2>
              <button type="button" onClick={() => setShowUpload(false)} className="text-slate-400 hover:text-slate-600">
                <X className="h-5 w-5" />
              </button>
            </div>
            {versionGroup && (
              <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
                Uploading a new version will automatically mark <strong>v{versionGroup.version}</strong> as superseded and invalidate cached answers.
              </div>
            )}
            {error && (
              <div className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">{error}</div>
            )}
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Document Title</label>
              <input
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Fee Circular — Spring 2027 (Revised)"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Department</label>
              <select
                value={departmentId}
                onChange={(e) => setDepartmentId(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">Effective Date</label>
                <input
                  type="date"
                  value={effectiveDate}
                  onChange={(e) => setEffectiveDate(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">Expiry Date (Optional)</label>
                <input
                  type="date"
                  value={expiryDate}
                  onChange={(e) => setExpiryDate(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Summary</label>
              <input
                value={summary}
                onChange={(e) => setSummary(e.target.value)}
                placeholder="Brief summary of this circular..."
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">PDF File</label>
              <input
                type="file"
                accept="application/pdf,.pdf"
                required
                onChange={(e) => setFile(e.target.files?.[0] || null)}
                className="w-full rounded-lg border border-dashed border-slate-300 bg-slate-50 px-3 py-3 text-xs"
              />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowUpload(false)}
                className="rounded-lg px-4 py-2 text-xs font-medium text-slate-600 hover:bg-slate-100"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={uploading}
                className="inline-flex items-center gap-2 rounded-lg bg-navy-900 px-4 py-2 text-xs font-semibold text-white hover:bg-navy-800 disabled:opacity-60"
              >
                {uploading && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                {uploading ? 'Indexing PDF...' : 'Upload & Index'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
