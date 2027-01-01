import React, { useState } from 'react';
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  Bell,
  BookOpen,
  CalendarClock,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquare,
  ShieldCheck,
  Ticket,
  Users,
  X,
  Building2,
  ClipboardList,
} from 'lucide-react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useAuth } from '@/contexts/AuthContext';
import { api } from '@/services/api';
import { NotificationItem } from '@/types';
import { cn } from '@/components/ui/Badges';

interface NavItem {
  label: string;
  to: string;
  icon: React.ReactNode;
}

export const AppLayout: React.FC = () => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);

  const { data: notifications = [] } = useQuery<NotificationItem[]>({
    queryKey: ['notifications'],
    queryFn: async () => (await api.get('/notifications')).data,
    refetchInterval: 20000,
    enabled: !!user,
  });

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const markAllRead = async () => {
    await api.post('/notifications/read-all');
    qc.invalidateQueries({ queryKey: ['notifications'] });
  };

  const navItems: NavItem[] =
    user?.role === 'admin'
      ? [
          { label: 'Overview', to: '/admin', icon: <LayoutDashboard className="h-4 w-4" /> },
          { label: 'Documents', to: '/admin/documents', icon: <FileText className="h-4 w-4" /> },
          { label: 'Tickets', to: '/admin/tickets', icon: <Ticket className="h-4 w-4" /> },
          { label: 'Departments', to: '/admin/departments', icon: <Building2 className="h-4 w-4" /> },
          { label: 'Users', to: '/admin/users', icon: <Users className="h-4 w-4" /> },
          { label: 'Audit Logs', to: '/admin/audit-logs', icon: <ClipboardList className="h-4 w-4" /> },
          { label: 'Test Assistant', to: '/student/chat', icon: <MessageSquare className="h-4 w-4" /> },
        ]
      : user?.role === 'staff'
      ? [
          { label: 'Department Queue', to: '/staff', icon: <Ticket className="h-4 w-4" /> },
          { label: 'Campus Documents', to: '/student/documents', icon: <BookOpen className="h-4 w-4" /> },
          { label: 'AI Assistant', to: '/student/chat', icon: <MessageSquare className="h-4 w-4" /> },
        ]
      : [
          { label: 'Dashboard', to: '/student', icon: <LayoutDashboard className="h-4 w-4" /> },
          { label: 'AI Assistant', to: '/student/chat', icon: <MessageSquare className="h-4 w-4" /> },
          { label: 'My Tickets', to: '/student/tickets', icon: <Ticket className="h-4 w-4" /> },
          { label: 'Deadlines', to: '/student/deadlines', icon: <CalendarClock className="h-4 w-4" /> },
          { label: 'Documents', to: '/student/documents', icon: <BookOpen className="h-4 w-4" /> },
        ];

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const roleBadge =
    user?.role === 'admin'
      ? 'Administrator'
      : user?.role === 'staff'
      ? user.department_name || 'Department Staff'
      : user?.roll_number || 'Student';

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50">
      {/* Mobile backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Deep Navy Sidebar */}
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-navy-900 text-slate-200 transition-transform lg:static lg:translate-x-0',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-white/10 px-5">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-white shadow-sm">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div className="leading-tight">
              <span className="text-sm font-bold tracking-tight text-white">CampusAssist AI</span>
              <span className="block text-[10px] font-medium uppercase tracking-wider text-slate-400">
                Smart Helpdesk
              </span>
            </div>
          </Link>
          <button
            className="text-slate-400 hover:text-white lg:hidden"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Campus pill */}
        <div className="mx-3 mt-4 rounded-lg bg-white/5 px-3 py-2 text-xs">
          <div className="flex items-center gap-1.5 font-medium text-slate-300">
            <Building2 className="h-3.5 w-3.5 text-brand-400" />
            <span className="truncate">{user?.campus_name || 'Main Campus'}</span>
          </div>
        </div>

        <nav className="mt-5 flex-1 space-y-1 px-3">
          {navItems.map((item) => {
            const active =
              item.to === '/student' || item.to === '/admin' || item.to === '/staff'
                ? location.pathname === item.to
                : location.pathname.startsWith(item.to);
            return (
              <Link
                key={item.to}
                to={item.to}
                onClick={() => setSidebarOpen(false)}
                className={cn(
                  'flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
                  active
                    ? 'bg-brand-600 text-white shadow-sm'
                    : 'text-slate-300 hover:bg-white/10 hover:text-white'
                )}
              >
                {item.icon}
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-white/10 p-4">
          <div className="mb-3 flex items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-brand-600/30 text-sm font-semibold text-white">
              {user?.name?.charAt(0).toUpperCase() || 'U'}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-white">{user?.name}</p>
              <p className="truncate text-[11px] text-slate-400">{roleBadge}</p>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-xs font-medium text-slate-200 transition hover:bg-white/10"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex flex-1 flex-col overflow-hidden">
        <header className="flex h-16 shrink-0 items-center justify-between border-b border-slate-200 bg-white px-4 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              className="rounded-md p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden items-center gap-2 text-xs text-slate-500 sm:flex">
              <span className="inline-flex h-2 w-2 rounded-full bg-emerald-500" />
              Verified Knowledge Base Active · Synthetic Demo Environment
            </div>
          </div>

          <div className="relative flex items-center gap-3">
            <button
              onClick={() => setNotifOpen((v) => !v)}
              className="relative rounded-lg p-2 text-slate-600 transition hover:bg-slate-100"
              aria-label="Notifications"
            >
              <Bell className="h-5 w-5" />
              {unreadCount > 0 && (
                <span className="absolute right-1 top-1 flex h-4 w-4 items-center justify-center rounded-full bg-rose-500 text-[10px] font-bold text-white">
                  {unreadCount > 9 ? '9+' : unreadCount}
                </span>
              )}
            </button>

            {notifOpen && (
              <div className="absolute right-0 top-12 z-50 w-80 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xl">
                <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
                  <span className="text-sm font-semibold text-slate-900">Notifications</span>
                  {unreadCount > 0 && (
                    <button
                      onClick={markAllRead}
                      className="text-xs font-medium text-brand-600 hover:underline"
                    >
                      Mark all read
                    </button>
                  )}
                </div>
                <div className="max-h-72 divide-y divide-slate-100 overflow-y-auto">
                  {notifications.length === 0 ? (
                    <p className="p-4 text-center text-xs text-slate-500">No notifications yet.</p>
                  ) : (
                    notifications.slice(0, 10).map((n) => (
                      <div
                        key={n.id}
                        className={cn('px-4 py-3 text-xs', !n.is_read && 'bg-blue-50/50')}
                      >
                        <p className="font-semibold text-slate-800">{n.title}</p>
                        <p className="mt-0.5 text-slate-600">{n.message}</p>
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-4 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
