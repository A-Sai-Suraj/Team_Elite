import React, { useEffect, useRef, useState } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  AlertTriangle,
  Bot,
  Check,
  Copy,
  FileText,
  Loader2,
  Plus,
  Send,
  ThumbsDown,
  ThumbsUp,
  Ticket,
  Trash2,
  ExternalLink,
  ShieldAlert,
  Sparkles,
} from 'lucide-react';
import { api, getErrorMessage, openProtectedPdf } from '@/services/api';
import { ChatMessage, Conversation } from '@/types';
import { cn } from '@/components/ui/Badges';

const STARTER_PROMPTS = [
  'What is the fee payment deadline?',
  'How do I apply for a hostel?',
  'What documents are required for scholarships?',
  'How do I correct attendance?',
  'When does semester registration begin?',
];

export const StudentChatPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [error, setError] = useState('');
  const [escalatingId, setEscalatingId] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const initialSentRef = useRef(false);

  const { data: conversations = [] } = useQuery<Conversation[]>({
    queryKey: ['conversations'],
    queryFn: async () => (await api.get('/chat/conversations')).data,
  });

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, sending]);

  const loadConversation = async (convId: string) => {
    setActiveConvId(convId);
    setError('');
    try {
      const { data } = await api.get<ChatMessage[]>(`/chat/conversations/${convId}/messages`);
      setMessages(data);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const sendQuery = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || sending) return;
    setSending(true);
    setError('');
    setInput('');

    // Optimistic user bubble
    const tempId = `temp-${Date.now()}`;
    setMessages((prev) => [
      ...prev,
      {
        id: tempId,
        conversation_id: activeConvId || 'new',
        role: 'user',
        content: trimmed,
        citations: [],
        abstained: false,
        conflict_detected: false,
        degraded_mode: false,
        created_at: new Date().toISOString(),
      },
    ]);

    try {
      const { data } = await api.post('/chat/query', {
        query: trimmed,
        conversation_id: activeConvId || undefined,
        use_cache: true,
      });
      setActiveConvId(data.conversation_id);
      setMessages((prev) => [
        ...prev.filter((m) => m.id !== tempId),
        data.user_message,
        data.assistant_message,
      ]);
      qc.invalidateQueries({ queryKey: ['conversations'] });
    } catch (err) {
      setMessages((prev) => prev.filter((m) => m.id !== tempId));
      setError(getErrorMessage(err, 'Failed to get response.'));
    } finally {
      setSending(false);
    }
  };

  useEffect(() => {
    const q = searchParams.get('q');
    if (q && !initialSentRef.current) {
      initialSentRef.current = true;
      setSearchParams({}, { replace: true });
      sendQuery(q);
    }
  }, [searchParams]);

  const handleFeedback = async (msgId: string, feedback: 'up' | 'down') => {
    try {
      await api.post(`/chat/messages/${msgId}/feedback`, { feedback });
      setMessages((prev) => prev.map((m) => (m.id === msgId ? { ...m, feedback } : m)));
    } catch {
      // ignore non-critical error
    }
  };

  const handleCopy = (msgId: string, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(msgId);
    setTimeout(() => setCopiedId(null), 1500);
  };

  const handleEscalate = async (assistantMsg: ChatMessage, prevUserMsg?: ChatMessage) => {
    setEscalatingId(assistantMsg.id);
    try {
      const desc = prevUserMsg?.content || 'Student query requiring department verification.';
      await api.post('/tickets', {
        subject: desc.slice(0, 80),
        description: desc,
        conversation_id: activeConvId || undefined,
        message_id: assistantMsg.id,
        category: assistantMsg.suggested_department ? undefined : 'General Administration',
        document_refs: assistantMsg.citations.map((c) => ({
          document_id: c.document_id,
          document_title: c.document_title,
          page_number: c.page_number,
        })),
      });
      qc.invalidateQueries({ queryKey: ['tickets'] });
      qc.invalidateQueries({ queryKey: ['notifications'] });
      navigate('/student/tickets');
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to create ticket.'));
    } finally {
      setEscalatingId(null);
    }
  };

  const handleDeleteConv = async (convId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    await api.delete(`/chat/conversations/${convId}`);
    if (activeConvId === convId) {
      setActiveConvId(null);
      setMessages([]);
    }
    qc.invalidateQueries({ queryKey: ['conversations'] });
  };

  return (
    <div className="mx-auto flex h-[calc(100vh-8rem)] max-w-6xl overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      {/* Conversation History Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-slate-200 bg-slate-50/70 md:flex">
        <div className="border-b border-slate-200 p-3">
          <button
            onClick={() => {
              setActiveConvId(null);
              setMessages([]);
              setError('');
            }}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-navy-900 px-3 py-2 text-xs font-semibold text-white transition hover:bg-navy-800"
          >
            <Plus className="h-3.5 w-3.5" />
            New Conversation
          </button>
        </div>
        <div className="flex-1 space-y-1 overflow-y-auto p-2">
          {conversations.length === 0 ? (
            <p className="p-3 text-center text-xs text-slate-400">No history yet</p>
          ) : (
            conversations.map((c) => (
              <div
                key={c.id}
                onClick={() => loadConversation(c.id)}
                className={cn(
                  'group flex cursor-pointer items-center justify-between rounded-lg px-3 py-2 text-xs transition',
                  activeConvId === c.id
                    ? 'bg-white font-semibold text-navy-900 shadow-sm ring-1 ring-slate-200'
                    : 'text-slate-600 hover:bg-white/70'
                )}
              >
                <span className="truncate pr-2">{c.title}</span>
                <button
                  onClick={(e) => handleDeleteConv(c.id, e)}
                  className="hidden text-slate-400 hover:text-rose-500 group-hover:block"
                  title="Delete conversation"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))
          )}
        </div>
      </aside>

      {/* Main Chat Pane */}
      <div className="flex flex-1 flex-col overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
              <Bot className="h-4 w-4" />
            </div>
            <div>
              <h1 className="text-sm font-semibold text-slate-900">CampusAssist AI Assistant</h1>
              <p className="text-[11px] text-slate-500">
                Answers strictly grounded in active, verified university PDFs
              </p>
            </div>
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 space-y-5 overflow-y-auto px-5 py-6">
          {messages.length === 0 && !sending && (
            <div className="mx-auto flex max-w-xl flex-col items-center justify-center py-8 text-center">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
                <Sparkles className="h-6 w-6" />
              </div>
              <h2 className="mt-4 text-lg font-semibold text-slate-900">
                How can I help you today?
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Every answer cites the official document title and page number. If information is missing or conflicting, I will escalate to the right department.
              </p>
              <div className="mt-6 flex flex-wrap justify-center gap-2">
                {STARTER_PROMPTS.map((p) => (
                  <button
                    key={p}
                    onClick={() => sendQuery(p)}
                    className="rounded-full border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs font-medium text-slate-700 transition hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700"
                  >
                    {p}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg, idx) => {
            const isUser = msg.role === 'user';
            const prevUserMsg = idx > 0 && messages[idx - 1].role === 'user' ? messages[idx - 1] : undefined;
            return (
              <div key={msg.id} className={cn('flex gap-3', isUser ? 'justify-end' : 'justify-start')}>
                {!isUser && (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-navy-900 text-white">
                    <Bot className="h-4 w-4" />
                  </div>
                )}

                <div className={cn('max-w-[82%] space-y-2', isUser && 'items-end')}>
                  <div
                    className={cn(
                      'rounded-2xl px-4 py-3 text-sm shadow-sm',
                      isUser
                        ? 'bg-navy-900 text-white'
                        : msg.conflict_detected
                        ? 'border border-amber-200 bg-amber-50 text-slate-900'
                        : msg.abstained
                        ? 'border border-slate-200 bg-slate-50 text-slate-800'
                        : 'border border-slate-200/80 bg-white text-slate-800'
                    )}
                  >
                    {!isUser && (msg.abstained || msg.conflict_detected) && (
                      <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-amber-700">
                        {msg.conflict_detected ? (
                          <ShieldAlert className="h-4 w-4" />
                        ) : (
                          <AlertTriangle className="h-4 w-4" />
                        )}
                        {msg.conflict_detected
                          ? 'Conflicting Documents Detected — Abstaining'
                          : 'Insufficient Verified Information'}
                      </div>
                    )}
                    {isUser ? (
                      <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                    ) : (
                      <div className="prose-chat text-sm">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                      </div>
                    )}
                  </div>

                  {/* Source Citations */}
                  {!isUser && msg.citations && msg.citations.length > 0 && (
                    <div className="space-y-1.5 rounded-xl border border-slate-200 bg-slate-50/70 p-3">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                        Verified Source Citations ({msg.citations.length})
                      </p>
                      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                        {msg.citations.map((cit, cIdx) => (
                          <button
                            key={`${cit.document_id}-${cit.page_number}-${cIdx}`}
                            onClick={() => openProtectedPdf(cit.document_id)}
                            className="group flex flex-col items-start rounded-lg border border-slate-200 bg-white p-2.5 text-left transition hover:border-brand-300 hover:shadow-sm"
                          >
                            <div className="flex w-full items-center justify-between gap-2">
                              <span className="flex items-center gap-1.5 truncate text-xs font-semibold text-navy-900">
                                <FileText className="h-3.5 w-3.5 shrink-0 text-brand-600" />
                                <span className="truncate">{cit.document_title}</span>
                              </span>
                              <ExternalLink className="h-3 w-3 shrink-0 text-slate-400 group-hover:text-brand-600" />
                            </div>
                            <p className="mt-1 text-[11px] text-slate-500">
                              Page {cit.page_number} · v{cit.version} ·{' '}
                              <span className="text-emerald-700">Active</span>
                              {' · '}Match {(cit.score * 100).toFixed(0)}%
                            </p>
                            <p className="mt-1 line-clamp-2 text-[11px] leading-snug text-slate-600">
                              “{cit.excerpt}”
                            </p>
                          </button>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Actions bar for assistant messages */}
                  {!isUser && (
                    <div className="flex flex-wrap items-center gap-2 px-1 text-[11px] text-slate-500">
                      <button
                        onClick={() => handleCopy(msg.id, msg.content)}
                        className="inline-flex items-center gap-1 rounded px-1.5 py-0.5 hover:bg-slate-100 hover:text-slate-700"
                      >
                        {copiedId === msg.id ? (
                          <Check className="h-3 w-3 text-emerald-600" />
                        ) : (
                          <Copy className="h-3 w-3" />
                        )}
                        {copiedId === msg.id ? 'Copied' : 'Copy'}
                      </button>
                      <button
                        onClick={() => handleFeedback(msg.id, 'up')}
                        className={cn(
                          'rounded p-1 hover:bg-slate-100',
                          msg.feedback === 'up' && 'bg-emerald-50 text-emerald-600'
                        )}
                        title="Helpful"
                      >
                        <ThumbsUp className="h-3 w-3" />
                      </button>
                      <button
                        onClick={() => handleFeedback(msg.id, 'down')}
                        className={cn(
                          'rounded p-1 hover:bg-slate-100',
                          msg.feedback === 'down' && 'bg-rose-50 text-rose-600'
                        )}
                        title="Not helpful"
                      >
                        <ThumbsDown className="h-3 w-3" />
                      </button>

                      {(msg.abstained || msg.conflict_detected || msg.feedback === 'down') && (
                        <button
                          onClick={() => handleEscalate(msg, prevUserMsg)}
                          disabled={escalatingId === msg.id}
                          className="ml-auto inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-brand-700 disabled:opacity-60"
                        >
                          <Ticket className="h-3.5 w-3.5" />
                          {escalatingId === msg.id
                            ? 'Routing...'
                            : `Forward to ${msg.suggested_department || 'Department'}`}
                        </button>
                      )}
                      {!msg.abstained && !msg.conflict_detected && msg.latency_ms !== undefined && (
                        <span className="ml-auto text-[10px] text-slate-400">
                          {msg.retrieval_score ? `Confidence ${(msg.retrieval_score * 100).toFixed(0)}% · ` : ''}
                          {msg.latency_ms}ms
                        </span>
                      )}
                    </div>
                  )}
                </div>
              </div>
            );
          })}

          {sending && (
            <div className="flex items-center gap-3">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-navy-900 text-white">
                <Bot className="h-4 w-4" />
              </div>
              <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-500 shadow-sm">
                <Loader2 className="h-3.5 w-3.5 animate-spin text-brand-600" />
                Searching verified university documents...
              </div>
            </div>
          )}

          {error && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-700">
              {error}
            </div>
          )}
          <div ref={endRef} />
        </div>

        {/* Input Composer */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendQuery(input);
          }}
          className="border-t border-slate-200 bg-white p-4"
        >
          <div className="flex items-center gap-2 rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 focus-within:border-brand-500 focus-within:bg-white focus-within:ring-2 focus-within:ring-brand-100">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about fee deadlines, hostel allotment, scholarships, attendance..."
              className="flex-1 bg-transparent text-sm outline-none placeholder:text-slate-400"
              disabled={sending}
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-navy-900 text-white transition hover:bg-navy-800 disabled:opacity-40"
            >
              <Send className="h-4 w-4" />
            </button>
          </div>
          <p className="mt-1.5 text-center text-[10px] text-slate-400">
            CampusAssist AI never makes independent eligibility, academic, financial-aid, or disciplinary decisions.
          </p>
        </form>
      </div>
    </div>
  );
};
