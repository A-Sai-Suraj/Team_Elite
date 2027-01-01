export type UserRole = 'student' | 'staff' | 'admin';

export interface Campus {
  id: string;
  code: string;
  name: string;
  city?: string | null;
  is_active: boolean;
}

export interface Department {
  id: string;
  campus_id: string;
  code: string;
  name: string;
  description?: string | null;
  email?: string | null;
  routing_keywords?: string | null;
  sla_hours: number;
  is_active: boolean;
}

export interface User {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  campus_id: string;
  department_id?: string | null;
  roll_number?: string | null;
  program?: string | null;
  is_active: boolean;
  campus_name?: string | null;
  department_name?: string | null;
  created_at: string;
}

export interface Citation {
  document_id: string;
  document_title: string;
  filename: string;
  page_number: number;
  excerpt: string;
  score: number;
  status: string;
  version: number;
  effective_date?: string | null;
  expiry_date?: string | null;
  download_url: string;
}

export interface ChatMessage {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant';
  content: string;
  citations: Citation[];
  retrieval_score?: number | null;
  abstained: boolean;
  conflict_detected: boolean;
  degraded_mode: boolean;
  suggested_department?: string | null;
  feedback?: 'up' | 'down' | null;
  feedback_comment?: string | null;
  latency_ms?: number | null;
  created_at: string;
}

export interface Conversation {
  id: string;
  title: string;
  campus_id: string;
  user_id: string;
  is_archived: boolean;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface DocumentItem {
  id: string;
  campus_id: string;
  department_id?: string | null;
  department_name?: string | null;
  title: string;
  filename: string;
  file_size: number;
  mime_type: string;
  page_count: number;
  version: number;
  version_group_id: string;
  status: 'active' | 'expired' | 'archived' | 'superseded';
  effective_date?: string | null;
  expiry_date?: string | null;
  summary?: string | null;
  is_synthetic: boolean;
  chunk_count: number;
  created_at: string;
  updated_at: string;
}

export interface TicketComment {
  id: string;
  ticket_id: string;
  author_id?: string | null;
  author_name?: string | null;
  author_role?: string | null;
  body: string;
  is_internal: boolean;
  created_at: string;
}

export interface Ticket {
  id: string;
  ticket_number: string;
  campus_id: string;
  department_id?: string | null;
  department_name?: string | null;
  student_id: string;
  student_name?: string | null;
  student_email?: string | null;
  assigned_to_id?: string | null;
  assigned_to_name?: string | null;
  conversation_id?: string | null;
  category: string;
  subject: string;
  description: string;
  priority: 'low' | 'medium' | 'high' | 'urgent';
  status: 'pending' | 'assigned' | 'in_progress' | 'resolved' | 'rejected' | 'reopened';
  routing_confidence?: number | null;
  document_refs: Record<string, any>[];
  comments: TicketComment[];
  resolved_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface DeadlineItem {
  id: string;
  campus_id: string;
  department_id?: string | null;
  department_name?: string | null;
  document_id?: string | null;
  document_title?: string | null;
  title: string;
  description?: string | null;
  due_date: string;
  days_remaining: number;
  category: string;
  required_documents: string[];
  source_page?: number | null;
  reminder_enabled: boolean;
  dismissed: boolean;
  is_active: boolean;
}

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  type: string;
  related_id?: string | null;
  is_read: boolean;
  created_at: string;
}

export interface AuditLogItem {
  id: string;
  campus_id: string;
  user_id?: string | null;
  user_name?: string | null;
  action: string;
  resource_type: string;
  resource_id?: string | null;
  details: Record<string, any>;
  ip_address?: string | null;
  created_at: string;
}

export interface AdminAnalytics {
  total_students: number;
  total_queries: number;
  ai_answered_queries: number;
  unresolved_queries: number;
  answer_rate_pct: number;
  total_tickets: number;
  resolved_tickets: number;
  pending_tickets: number;
  total_documents: number;
  active_documents: number;
  avg_response_time_ms: number;
  department_distribution: {
    department: string;
    queries: number;
    tickets: number;
    resolved: number;
  }[];
  ticket_status_breakdown: Record<string, number>;
  cache_backend: string;
  llm_mode: string;
}
