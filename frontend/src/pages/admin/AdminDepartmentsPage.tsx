import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Building2, Edit3, Plus, Save, X } from 'lucide-react';
import { api, getErrorMessage } from '@/services/api';
import { Department } from '@/types';

export const AdminDepartmentsPage: React.FC = () => {
  const qc = useQueryClient();
  const [editing, setEditing] = useState<Department | null>(null);
  const [showCreate, setShowCreate] = useState(false);

  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [email, setEmail] = useState('');
  const [routingKeywords, setRoutingKeywords] = useState('');
  const [slaHours, setSlaHours] = useState(24);
  const [isActive, setIsActive] = useState(true);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const { data: departments = [], isLoading } = useQuery<Department[]>({
    queryKey: ['admin-departments'],
    queryFn: async () => (await api.get('/admin/departments')).data,
  });

  const openEdit = (d: Department) => {
    setError('');
    setEditing(d);
    setCode(d.code);
    setName(d.name);
    setDescription(d.description || '');
    setEmail(d.email || '');
    setRoutingKeywords(d.routing_keywords || '');
    setSlaHours(d.sla_hours);
    setIsActive(d.is_active);
    setShowCreate(false);
  };

  const openCreate = () => {
    setError('');
    setEditing(null);
    setCode('');
    setName('');
    setDescription('');
    setEmail('');
    setRoutingKeywords('');
    setSlaHours(24);
    setIsActive(true);
    setShowCreate(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    try {
      if (editing) {
        await api.patch(`/admin/departments/${editing.id}`, {
          name,
          description,
          email,
          routing_keywords: routingKeywords,
          sla_hours: Number(slaHours),
          is_active: isActive,
        });
      } else {
        await api.post('/admin/departments', {
          code: code.trim().toUpperCase(),
          name: name.trim(),
          description,
          email,
          routing_keywords: routingKeywords,
          sla_hours: Number(slaHours),
          is_active: isActive,
        });
      }
      qc.invalidateQueries({ queryKey: ['admin-departments'] });
      setEditing(null);
      setShowCreate(false);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to save department.'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Department Mapping Editor</h1>
          <p className="text-xs text-slate-500">
            Configure campus departments, smart-routing keywords, SLA response targets, and status.
          </p>
        </div>
        <button
          onClick={openCreate}
          className="inline-flex shrink-0 items-center gap-2 rounded-lg bg-navy-900 px-4 py-2.5 text-xs font-semibold text-white hover:bg-navy-800"
        >
          <Plus className="h-4 w-4" />
          Add Department
        </button>
      </div>

      {isLoading ? (
        <p className="py-12 text-center text-sm text-slate-500">Loading departments...</p>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {departments.map((d) => (
            <div
              key={d.id}
              className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div className="space-y-2.5">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-2.5">
                    <div className="rounded-lg bg-blue-50 p-2 text-brand-600">
                      <Building2 className="h-4 w-4" />
                    </div>
                    <div>
                      <h2 className="text-sm font-bold text-slate-900">{d.name}</h2>
                      <p className="text-[11px] font-mono text-slate-500">{d.code} · SLA {d.sla_hours}h</p>
                    </div>
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${
                      d.is_active ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-600'
                    }`}
                  >
                    {d.is_active ? 'Active' : 'Inactive'}
                  </span>
                </div>
                {d.description && <p className="text-xs text-slate-600">{d.description}</p>}
                {d.email && <p className="text-xs text-slate-500">Contact: {d.email}</p>}
                <div>
                  <p className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                    Routing Keywords
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {(d.routing_keywords || '')
                      .split(',')
                      .map((k) => k.trim())
                      .filter(Boolean)
                      .map((kw) => (
                        <span
                          key={kw}
                          className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700"
                        >
                          {kw}
                        </span>
                      ))}
                  </div>
                </div>
              </div>
              <div className="mt-4 flex justify-end border-t border-slate-100 pt-3">
                <button
                  onClick={() => openEdit(d)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  <Edit3 className="h-3.5 w-3.5" />
                  Edit Mapping
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {(editing || showCreate) && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <form onSubmit={handleSave} className="w-full max-w-lg space-y-4 rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-slate-900">
                {editing ? `Edit ${editing.name}` : 'Create Department'}
              </h2>
              <button
                type="button"
                onClick={() => {
                  setEditing(null);
                  setShowCreate(false);
                }}
              >
                <X className="h-5 w-5 text-slate-400" />
              </button>
            </div>
            {error && <div className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">{error}</div>}
            <div className="grid grid-cols-3 gap-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">Code</label>
                <input
                  required
                  disabled={!!editing}
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  placeholder="LIBRARY"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs font-mono uppercase disabled:bg-slate-100"
                />
              </div>
              <div className="col-span-2">
                <label className="mb-1 block text-xs font-medium text-slate-700">Department Name</label>
                <input
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Library Services"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Description</label>
              <input
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">Contact Email</label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">SLA Hours</label>
                <input
                  type="number"
                  min={1}
                  max={720}
                  value={slaHours}
                  onChange={(e) => setSlaHours(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">
                Routing Keywords (comma-separated)
              </label>
              <textarea
                rows={3}
                value={routingKeywords}
                onChange={(e) => setRoutingKeywords(e.target.value)}
                placeholder="fee,tuition,payment,refund,challan"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs font-mono"
              />
            </div>
            <label className="flex items-center gap-2 text-xs text-slate-700">
              <input
                type="checkbox"
                checked={isActive}
                onChange={(e) => setIsActive(e.target.checked)}
              />
              Active for ticket routing
            </label>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => {
                  setEditing(null);
                  setShowCreate(false);
                }}
                className="rounded-lg px-4 py-2 text-xs font-medium text-slate-600 hover:bg-slate-100"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={saving}
                className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 px-4 py-2 text-xs font-semibold text-white hover:bg-navy-800 disabled:opacity-60"
              >
                <Save className="h-3.5 w-3.5" />
                {saving ? 'Saving...' : 'Save Department'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
