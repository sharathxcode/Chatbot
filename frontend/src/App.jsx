import React, { useState, useEffect, useRef, useCallback } from 'react'
import {
  MessageSquare, Upload, FileText, Trash2, Search, Moon, Sun,
  Send, BookOpen, Sparkles, HelpCircle, Layers, ListChecks,
  GraduationCap, StickyNote, Target, Plus, X, ChevronRight,
  Loader2, AlertCircle, CheckCircle2, Menu, Settings
} from 'lucide-react'
import { api } from './services/api'
import clsx from 'clsx'

const STUDY_TOOLS = [
  { id: 'summarize', label: 'Summarize', icon: BookOpen },
  { id: 'explain', label: 'Explain Simply', icon: Sparkles },
  { id: 'mcq', label: 'MCQs', icon: HelpCircle },
  { id: '2mark', label: '2-Mark Qs', icon: ListChecks },
  { id: '5mark', label: '5-Mark Qs', icon: Layers },
  { id: '10mark', label: '10-Mark Qs', icon: GraduationCap },
  { id: 'flashcards', label: 'Flashcards', icon: StickyNote },
  { id: 'revision', label: 'Revision Notes', icon: Target },
  { id: 'important', label: 'Important Topics', icon: Target },
  { id: 'quiz', label: 'Quiz Me', icon: HelpCircle },
]

function App() {
  const [dark, setDark] = useState(() => localStorage.getItem('theme') === 'dark')
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [documents, setDocuments] = useState([])
  const [sessions, setSessions] = useState([])
  const [currentSessionId, setCurrentSessionId] = useState(null)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [status, setStatus] = useState(null)
  const [searchQuery, setSearchQuery] = useState('')
  const [showTools, setShowTools] = useState(false)
  const [subject, setSubject] = useState('General')
  const [error, setError] = useState(null)
  const messagesEndRef = useRef(null)
  const fileInputRef = useRef(null)

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
    localStorage.setItem('theme', dark ? 'dark' : 'light')
  }, [dark])

  const refreshDocs = useCallback(async () => {
    try {
      const docs = await api.listDocuments()
      setDocuments(docs)
    } catch (e) {
      console.error(e)
    }
  }, [])

  const refreshSessions = useCallback(async () => {
    try {
      const s = await api.listSessions()
      setSessions(s)
    } catch (e) {
      console.error(e)
    }
  }, [])

  const refreshStatus = useCallback(async () => {
    try {
      const s = await api.getStatus()
      setStatus(s)
    } catch (e) {
      console.error(e)
    }
  }, [])

  useEffect(() => {
    refreshDocs()
    refreshSessions()
    refreshStatus()
  }, [refreshDocs, refreshSessions, refreshStatus])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const loadSession = async (id) => {
    try {
      const data = await api.getSession(id)
      setCurrentSessionId(id)
      setMessages(
        data.messages.map((m) => ({
          role: m.role,
          content: m.content,
          citations: m.citations || [],
        }))
      )
    } catch (e) {
      setError(e.message)
    }
  }

  const newChat = () => {
    setCurrentSessionId(null)
    setMessages([])
    setError(null)
  }

  const handleSend = async (e) => {
    e?.preventDefault()
    const q = input.trim()
    if (!q || loading) return
    setInput('')
    setError(null)
    setMessages((prev) => [...prev, { role: 'user', content: q }])
    setLoading(true)
    try {
      const res = await api.chat(q, currentSessionId)
      setCurrentSessionId(res.session_id)
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: res.answer, citations: res.citations || [] },
      ])
      refreshSessions()
      refreshStatus()
    } catch (err) {
      setError(err.message)
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: `Error: ${err.message}`, citations: [] },
      ])
    } finally {
      setLoading(false)
    }
  }

  const handleStudyTool = async (toolId) => {
    setShowTools(false)
    setError(null)
    const label = STUDY_TOOLS.find((t) => t.id === toolId)?.label || toolId
    setMessages((prev) => [...prev, { role: 'user', content: `[${label}]` }])
    setLoading(true)
    try {
      const res = await api.study(toolId, null, currentSessionId)
      setCurrentSessionId(res.session_id)
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: res.answer, citations: res.citations || [] },
      ])
      refreshSessions()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleUpload = async (files) => {
    if (!files?.length) return
    setUploading(true)
    setError(null)
    try {
      for (const file of files) {
        await api.uploadDocument(file, subject)
      }
      await refreshDocs()
      await refreshStatus()
    } catch (err) {
      setError(err.message)
    } finally {
      setUploading(false)
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }

  const handleDeleteDoc = async (id) => {
    if (!confirm('Delete this document and its embeddings?')) return
    try {
      await api.deleteDocument(id)
      await refreshDocs()
      await refreshStatus()
    } catch (err) {
      setError(err.message)
    }
  }

  const handleDeleteSession = async (id) => {
    try {
      await api.deleteSession(id)
      if (currentSessionId === id) newChat()
      await refreshSessions()
    } catch (err) {
      setError(err.message)
    }
  }

  const filteredDocs = searchQuery
    ? documents.filter(
        (d) =>
          d.original_filename.toLowerCase().includes(searchQuery.toLowerCase()) ||
          d.subject.toLowerCase().includes(searchQuery.toLowerCase())
      )
    : documents

  const subjects = [...new Set(documents.map((d) => d.subject))]

  return (
    <div className="flex h-screen overflow-hidden bg-gray-50 dark:bg-gray-950">
      {/* Sidebar */}
      <aside
        className={clsx(
          'flex flex-col border-r border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 transition-all duration-200',
          sidebarOpen ? 'w-72' : 'w-0 overflow-hidden'
        )}
      >
        <div className="p-4 border-b border-gray-200 dark:border-gray-800">
          <button
            onClick={newChat}
            className="w-full flex items-center gap-2 px-3 py-2.5 rounded-lg bg-brand-600 hover:bg-brand-700 text-white font-medium transition"
          >
            <Plus size={18} /> New Chat
          </button>
        </div>

        {/* Documents */}
        <div className="px-3 pt-3 pb-1">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider text-gray-500 dark:text-gray-400">
              Documents
            </span>
            <span className="text-xs text-gray-400">{documents.length}</span>
          </div>
          <div className="relative mb-2">
            <Search size={14} className="absolute left-2.5 top-2.5 text-gray-400" />
            <input
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search docs..."
              className="w-full pl-8 pr-3 py-1.5 text-sm rounded-md border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-800 focus:outline-none focus:ring-1 focus:ring-brand-500"
            />
          </div>
        </div>

        <div className="flex-1 overflow-y-auto px-2 space-y-1">
          {filteredDocs.map((doc) => (
            <div
              key={doc.id}
              className="group flex items-start gap-2 px-2 py-2 rounded-md hover:bg-gray-100 dark:hover:bg-gray-800"
            >
              <FileText size={16} className="mt-0.5 text-brand-500 shrink-0" />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate">{doc.original_filename}</p>
                <p className="text-xs text-gray-500">
                  {doc.subject} · {doc.page_count}p · {doc.status}
                  {doc.chunk_count > 0 && ` · ${doc.chunk_count} chunks`}
                </p>
              </div>
              <button
                onClick={() => handleDeleteDoc(doc.id)}
                className="opacity-0 group-hover:opacity-100 p-1 text-red-500 hover:bg-red-50 dark:hover:bg-red-900/30 rounded"
              >
                <Trash2 size={14} />
              </button>
            </div>
          ))}
          {filteredDocs.length === 0 && (
            <p className="text-xs text-gray-400 px-2 py-4 text-center">No documents yet</p>
          )}
        </div>

        {/* Chat History */}
        <div className="border-t border-gray-200 dark:border-gray-800 px-3 pt-3 pb-2">
          <span className="text-xs font-semibold uppercase tracking-wider text-gray-500 dark:text-gray-400">
            Chat History
          </span>
        </div>
        <div className="overflow-y-auto max-h-40 px-2 space-y-0.5 pb-3">
          {sessions.map((s) => (
            <div
              key={s.id}
              className={clsx(
                'group flex items-center gap-2 px-2 py-1.5 rounded-md cursor-pointer text-sm',
                currentSessionId === s.id
                  ? 'bg-brand-50 dark:bg-brand-900/30 text-brand-700 dark:text-brand-300'
                  : 'hover:bg-gray-100 dark:hover:bg-gray-800'
              )}
              onClick={() => loadSession(s.id)}
            >
              <MessageSquare size={14} className="shrink-0" />
              <span className="flex-1 truncate">{s.title}</span>
              <button
                onClick={(e) => {
                  e.stopPropagation()
                  handleDeleteSession(s.id)
                }}
                className="opacity-0 group-hover:opacity-100 text-red-500"
              >
                <X size={12} />
              </button>
            </div>
          ))}
        </div>
      </aside>

      {/* Main */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Header */}
        <header className="flex items-center gap-3 px-4 py-3 border-b border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900">
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800"
          >
            <Menu size={20} />
          </button>
          <div className="flex-1">
            <h1 className="font-semibold text-lg">Personal AI Notes Assistant</h1>
            <p className="text-xs text-gray-500">
              Answers only from your uploaded PDFs ·{' '}
              {status
                ? `${status.documents} docs · ${status.vector_count} vectors · ${status.ai_provider}`
                : 'Loading...'}
            </p>
          </div>
          <button
            onClick={() => setDark(!dark)}
            className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800"
          >
            {dark ? <Sun size={18} /> : <Moon size={18} />}
          </button>
        </header>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto px-4 py-6">
          {messages.length === 0 ? (
            <WelcomeScreen
              onUpload={() => fileInputRef.current?.click()}
              uploading={uploading}
              status={status}
            />
          ) : (
            <div className="max-w-3xl mx-auto space-y-6">
              {messages.map((msg, i) => (
                <MessageBubble key={i} message={msg} />
              ))}
              {loading && (
                <div className="flex items-center gap-2 text-gray-500 animate-fade-in">
                  <Loader2 size={18} className="animate-spin" />
                  <span className="text-sm">Retrieving from your notes...</span>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* Error */}
        {error && (
          <div className="mx-4 mb-2 px-3 py-2 rounded-lg bg-red-50 dark:bg-red-900/30 text-red-700 dark:text-red-300 text-sm flex items-center gap-2">
            <AlertCircle size={16} />
            {error}
            <button onClick={() => setError(null)} className="ml-auto">
              <X size={14} />
            </button>
          </div>
        )}

        {/* Study tools bar */}
        {showTools && (
          <div className="px-4 pb-2">
            <div className="max-w-3xl mx-auto flex flex-wrap gap-2">
              {STUDY_TOOLS.map((t) => (
                <button
                  key={t.id}
                  onClick={() => handleStudyTool(t.id)}
                  disabled={loading || documents.length === 0}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-full border border-gray-200 dark:border-gray-700 hover:bg-brand-50 dark:hover:bg-brand-900/30 hover:border-brand-300 transition disabled:opacity-50"
                >
                  <t.icon size={14} />
                  {t.label}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Input area */}
        <div className="border-t border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 px-4 py-3">
          <div className="max-w-3xl mx-auto">
            {/* Upload row */}
            <div className="flex items-center gap-2 mb-2">
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf"
                multiple
                className="hidden"
                onChange={(e) => handleUpload(e.target.files)}
              />
              <button
                onClick={() => fileInputRef.current?.click()}
                disabled={uploading}
                className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg border border-dashed border-gray-300 dark:border-gray-600 hover:border-brand-400 hover:bg-brand-50 dark:hover:bg-brand-900/20 transition"
              >
                {uploading ? (
                  <Loader2 size={14} className="animate-spin" />
                ) : (
                  <Upload size={14} />
                )}
                Upload PDF
              </button>
              <select
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                className="text-sm rounded-lg border border-gray-200 dark:border-gray-700 bg-transparent px-2 py-1.5"
              >
                <option>General</option>
                <option>DBMS</option>
                <option>OS</option>
                <option>Networks</option>
                <option>DSA</option>
                <option>Maths</option>
                <option>Physics</option>
                <option>Chemistry</option>
                {subjects.filter((s) => !['General', 'DBMS', 'OS', 'Networks', 'DSA', 'Maths', 'Physics', 'Chemistry'].includes(s)).map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
              <button
                onClick={() => setShowTools(!showTools)}
                className={clsx(
                  'flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg border transition',
                  showTools
                    ? 'border-brand-400 bg-brand-50 dark:bg-brand-900/30 text-brand-700'
                    : 'border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-800'
                )}
              >
                <Sparkles size={14} /> Study Tools
              </button>
            </div>

            {/* Chat input */}
            <form onSubmit={handleSend} className="flex gap-2">
              <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={
                  documents.length === 0
                    ? 'Upload PDFs first, then ask questions...'
                    : 'Ask a question about your notes...'
                }
                disabled={loading}
                className="flex-1 px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-800 focus:outline-none focus:ring-2 focus:ring-brand-500 text-sm"
              />
              <button
                type="submit"
                disabled={loading || !input.trim()}
                className="px-4 py-3 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white transition"
              >
                <Send size={18} />
              </button>
            </form>
            <p className="text-center text-xs text-gray-400 mt-2">
              Answers are generated only from your uploaded documents. No external knowledge.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

function WelcomeScreen({ onUpload, uploading, status }) {
  return (
    <div className="max-w-2xl mx-auto text-center py-16 animate-fade-in">
      <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-brand-100 dark:bg-brand-900/40 text-brand-600 mb-6">
        <BookOpen size={32} />
      </div>
      <h2 className="text-2xl font-bold mb-2">Your Personal Study Assistant</h2>
      <p className="text-gray-500 dark:text-gray-400 mb-8">
        Upload your PDF notes, textbooks, and question papers. Ask questions and get
        answers with citations — exclusively from your documents.
      </p>
      <button
        onClick={onUpload}
        disabled={uploading}
        className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-medium shadow-lg shadow-brand-500/25 transition"
      >
        {uploading ? <Loader2 size={18} className="animate-spin" /> : <Upload size={18} />}
        {uploading ? 'Processing...' : 'Upload PDF Notes'}
      </button>
      <div className="mt-10 grid grid-cols-1 sm:grid-cols-3 gap-4 text-left">
        {[
          { title: 'RAG Pipeline', desc: 'Retrieve → Cite → Answer only from your PDFs' },
          { title: 'Study Tools', desc: 'Summaries, MCQs, flashcards, revision notes' },
          { title: 'Private', desc: 'Documents stay local. Delete anytime.' },
        ].map((c) => (
          <div
            key={c.title}
            className="p-4 rounded-xl border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900"
          >
            <h3 className="font-semibold text-sm mb-1">{c.title}</h3>
            <p className="text-xs text-gray-500">{c.desc}</p>
          </div>
        ))}
      </div>
      {status && (
        <p className="mt-6 text-xs text-gray-400">
          Provider: {status.ai_provider} · Embedding: {status.embedding_model}
        </p>
      )}
    </div>
  )
}

function MessageBubble({ message }) {
  const isUser = message.role === 'user'
  return (
    <div className={clsx('animate-fade-in flex', isUser ? 'justify-end' : 'justify-start')}>
      <div
        className={clsx(
          'max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed',
          isUser
            ? 'bg-brand-600 text-white rounded-br-md'
            : 'bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-bl-md shadow-sm'
        )}
      >
        <div className="whitespace-pre-wrap">{message.content}</div>
        {!isUser && message.citations?.length > 0 && (
          <div className="mt-3 pt-3 border-t border-gray-100 dark:border-gray-800 space-y-2">
            <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide">Sources</p>
            {message.citations.map((c, i) => (
              <div
                key={i}
                className="text-xs bg-gray-50 dark:bg-gray-800 rounded-lg px-3 py-2"
              >
                <div className="font-medium text-brand-600 dark:text-brand-400">
                  {c.filename} — Page {c.page_number}
                  {c.score != null && (
                    <span className="ml-2 text-gray-400 font-normal">
                      ({(c.score * 100).toFixed(0)}% match)
                    </span>
                  )}
                </div>
                {c.excerpt && (
                  <p className="mt-1 text-gray-500 dark:text-gray-400 line-clamp-2">{c.excerpt}</p>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

export default App
