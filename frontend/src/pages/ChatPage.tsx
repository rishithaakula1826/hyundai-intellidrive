import {
  FormEvent,
  KeyboardEvent,
  useCallback,
  useEffect,
  useRef,
  useState,
} from 'react';

import { useSearchParams } from 'react-router-dom';

import {
  ArrowUp,
  Bot,
  FileText,
  History,
  MessageSquarePlus,
  Plus,
  Sparkles,
  X,
} from 'lucide-react';

import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

import { api, errorMessage } from '../services/api';

import type {
  ChatMessage,
  Conversation,
  Source,
} from '../types';


const suggestions = [
  {
    title: 'Explore a vehicle',
    query: 'What are the key features of Hyundai Alcazar?',
    tag: 'FEATURES',
  },
  {
    title: 'Compare two models',
    query: 'Compare Hyundai Alcazar and Creta across engine, safety and comfort.',
    tag: 'COMPARISON',
  },
  {
    title: 'Understand variants',
    query: 'Compare the available Hyundai Alcazar variants and show feature availability.',
    tag: 'VARIANTS',
  },
  {
    title: 'Find my fit',
    query: 'I need a comfortable car for city driving with good fuel efficiency. Should I choose i20 or Aura?',
    tag: 'RECOMMENDATION',
  },
];


function SourceList({ sources }: { sources: Source[] }) {
  const [open, setOpen] = useState(false);

  if (!sources?.length) return null;

  return (
    <div className="sources-panel">
      <button
        type="button"
        onClick={() => setOpen(previous => !previous)}
        className="sources-toggle"
      >
        <FileText size={14} />
        {sources.length} brochure sources
        <span>{open ? 'Hide' : 'View sources'}</span>
      </button>

      {open && (
        <div className="source-list">
          {sources.map((source, index) => (
            <div
              className="source-item"
              key={`${source.document_id}-${source.page_number}-${index}`}
            >
              <div className="source-number">S{index + 1}</div>

              <div>
                <b>
                  {source.vehicle_name} · {source.document_name}
                </b>

                <span>
                  Page {source.page_number}
                  {source.section ? ` · ${source.section}` : ''}
                </span>

                <p>{source.excerpt}</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}


export default function ChatPage() {
  const [params, setParams] = useSearchParams();

  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [showHistory, setShowHistory] = useState(true);

  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const initialConversationId = useRef(
    Number(params.get('conversation'))
  );


  const loadConversations = useCallback(async () => {
    try {
      const response = await api.get<Conversation[]>(
        '/api/chat/conversations'
      );

      setConversations(response.data);
    } catch (err) {
      setError(errorMessage(err));
    }
  }, []);


  const openConversation = useCallback(async (id: number) => {
    try {
      setError('');

      const response = await api.get(
        `/api/chat/conversations/${id}`
      );

      setConversationId(id);

      setMessages(
        response.data.messages.map((message: any) => ({
          id: message.id,
          role: message.role,
          content: message.content,
          intent: message.intent,
          sources: message.sources || [],
        }))
      );

      setParams({ conversation: String(id) });
    } catch (err) {
      setError(errorMessage(err));
    }
  }, [setParams]);


  useEffect(() => {
    void loadConversations();

    const id = initialConversationId.current;

    if (id > 0) {
      void openConversation(id);
    }
  }, [loadConversations, openConversation]);


  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: 'smooth',
    });
  }, [messages, busy]);


  const newChat = () => {
    setConversationId(null);
    setMessages([]);
    setInput('');
    setError('');
    setParams({});

    textareaRef.current?.focus();
  };


  const send = async (text = input) => {
    const question = text.trim();

    if (!question || busy) return;

    setInput('');
    setError('');

    setMessages(previous => [
      ...previous,
      {
        role: 'user',
        content: question,
      },
    ]);

    setBusy(true);

    try {
      const response = await api.post('/api/chat', {
        message: question,
        conversation_id: conversationId,
      });

      const newConversationId = response.data.conversation_id;

      setConversationId(newConversationId);

      setParams({
        conversation: String(newConversationId),
      });

      setMessages(previous => [
        ...previous,
        {
          role: 'assistant',
          content: response.data.answer,
          intent: response.data.intent,
          sources: response.data.sources as Source[],
        },
      ]);

      await loadConversations();

    } catch (err) {
      setError(errorMessage(err));

      setMessages(previous => [
        ...previous,
        {
          role: 'assistant',
          content:
            'I could not complete that request. Please check your brochure processing status and try again.',
        },
      ]);

    } finally {
      setBusy(false);
    }
  };


  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void send();
  };


  const keyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      void send();
    }
  };


  return (
    <div className="chat-workspace">

      <aside
        className={`chat-history ${
          showHistory ? '' : 'history-hidden'
        }`}
      >
        <div className="chat-history-head">
          <span>CONVERSATIONS</span>

          <button
            type="button"
            className="icon-button subtle"
            onClick={() => setShowHistory(false)}
            aria-label="Close conversation history"
          >
            <X size={15} />
          </button>
        </div>

        <button
          type="button"
          className="new-chat-button"
          onClick={newChat}
        >
          <Plus size={16} />
          New conversation
        </button>

        <div className="history-list">
          {conversations.map(conversation => (
            <button
              type="button"
              key={conversation.id}
              className={`history-item ${
                conversationId === conversation.id ? 'selected' : ''
              }`}
              onClick={() => openConversation(conversation.id)}
            >
              <MessageSquarePlus size={15} />
              <span>{conversation.title}</span>
            </button>
          ))}
        </div>

        <div className="history-foot">
          <History size={15} />
          Your conversations are private
        </div>
      </aside>


      <section className="chat-main">

        <div className="chat-topline">
          <div>
            <div className="ai-avatar">
              <Bot size={18} />
            </div>

            <div>
              <b>Hyundai IntelliDrive</b>

              <span>
                <i className="live-dot" />
                Brochure-grounded assistant
              </span>
            </div>
          </div>

          <div className="chat-top-actions">
            <button
              type="button"
              className="icon-button subtle mobile-history-button"
              onClick={() => setShowHistory(!showHistory)}
              aria-label="Toggle conversation history"
            >
              <History size={17} />
            </button>

            <button
              type="button"
              className="button secondary small-button"
              onClick={newChat}
            >
              <Plus size={15} />
              New chat
            </button>
          </div>
        </div>


        <div
          className={`chat-scroll ${
            messages.length ? 'has-messages' : ''
          }`}
        >

          {!messages.length ? (
            <div className="chat-welcome">
              <div className="welcome-orb">
                <Sparkles size={25} />
              </div>

              <div className="eyebrow">
                YOUR HYUNDAI CONSULTANT
              </div>

              <h1>
                What would you like
                <br />
                to <em>know today?</em>
              </h1>

              <p>
                Ask a question about a vehicle, explore variant differences
                or tell me what you need in your next car. I'll use your
                uploaded brochures as the source of truth.
              </p>

              <div className="suggestion-grid">
                {suggestions.map(suggestion => (
                  <button
                    type="button"
                    key={suggestion.tag}
                    className="suggestion-card"
                    onClick={() => void send(suggestion.query)}
                  >
                    <span>{suggestion.tag}</span>
                    <b>{suggestion.title}</b>
                    <small>{suggestion.query}</small>
                  </button>
                ))}
              </div>
            </div>

          ) : (
            <div className="message-thread">

              {messages.map((message, index) => (
                <div
                  className={`message-row ${message.role}`}
                  key={message.id || index}
                >
                  <div className={`message-avatar ${message.role}`}>
                    {message.role === 'assistant'
                      ? <Bot size={17} />
                      : 'Y'}
                  </div>

                  <div className="message-body">
                    <div className="message-label">
                      {message.role === 'assistant'
                        ? 'INTELLIDRIVE'
                        : 'YOU'}

                      {message.intent &&
                        message.role === 'assistant' && (
                          <span className="intent-chip">
                            {message.intent.replace(/_/g, ' ')}
                          </span>
                        )}
                    </div>

                    <div className="markdown-content">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {message.content}
                      </ReactMarkdown>
                    </div>

                    {message.role === 'assistant' && message.sources && (
                      <SourceList sources={message.sources} />
                    )}
                  </div>
                </div>
              ))}


              {busy && (
                <div className="message-row assistant">
                  <div className="message-avatar assistant">
                    <Bot size={17} />
                  </div>

                  <div className="message-body">
                    <div className="message-label">
                      INTELLIDRIVE
                    </div>

                    <div className="typing-state">
                      <span />
                      <span />
                      <span />
                      Searching your brochures and preparing an answer
                    </div>
                  </div>
                </div>
              )}

              <div ref={bottomRef} />
            </div>
          )}
        </div>


        {error && (
          <div className="chat-error">
            {error}

            <button
              type="button"
              onClick={() => setError('')}
              aria-label="Dismiss error"
            >
              <X size={13} />
            </button>
          </div>
        )}


        <div className="composer-wrap">
          <form onSubmit={submit} className="composer">

            <textarea
              ref={textareaRef}
              value={input}
              onChange={event => setInput(event.target.value)}
              onKeyDown={keyDown}
              placeholder="Ask about Hyundai models, features or variants…"
              rows={1}
              disabled={busy}
            />

            <div className="composer-bottom">
              <span>
                Answers are limited to your uploaded brochures · Enter to send
              </span>

              <button
                type="submit"
                className="send-button"
                disabled={!input.trim() || busy}
                aria-label="Send message"
              >
                <ArrowUp size={18} />
              </button>
            </div>
          </form>

          <div className="composer-disclaimer">
            AI-generated guidance may be incomplete. Verify important
            purchase decisions with an authorized Hyundai source.
          </div>
        </div>

      </section>
    </div>
  );
}