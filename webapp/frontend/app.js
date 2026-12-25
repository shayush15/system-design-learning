import React, { useCallback, useEffect, useMemo, useRef, useState } from "https://esm.sh/react@18.3.1";
import { createRoot } from "https://esm.sh/react-dom@18.3.1/client";
import htm from "https://esm.sh/htm@3.1.1";

const html = htm.bind(React.createElement);

const IS_STATIC = Boolean(window.__STATIC_MODE__);
const LOCAL_STATE_KEY = "sd-hub-user-state-v1";
const SUPABASE_CFG_KEY = "sd-hub-supabase-cfg";

let _supabaseClient = null;
let _supabaseCacheKey = "";

function getSupabaseConfig() {
  const fromFile = window.__SUPABASE_CONFIG__ || {};
  if (fromFile.url && fromFile.anonKey) {
    return { url: fromFile.url.trim(), anonKey: fromFile.anonKey.trim() };
  }
  try {
    const saved = JSON.parse(localStorage.getItem(SUPABASE_CFG_KEY) || "{}");
    if (saved.url && saved.anonKey) {
      return { url: saved.url.trim(), anonKey: saved.anonKey.trim() };
    }
  } catch {
    // ignore invalid localStorage
  }
  return { url: "", anonKey: "" };
}

async function getSupabaseClient() {
  const cfg = getSupabaseConfig();
  if (!cfg.url || !cfg.anonKey) return null;
  const key = `${cfg.url}|${cfg.anonKey}`;
  if (_supabaseClient && _supabaseCacheKey === key) return _supabaseClient;
  const { createClient } = await import("https://esm.sh/@supabase/supabase-js@2");
  _supabaseClient = createClient(cfg.url, cfg.anonKey);
  _supabaseCacheKey = key;
  return _supabaseClient;
}

function loadLocalUserState() {
  try {
    return JSON.parse(localStorage.getItem(LOCAL_STATE_KEY) || "{}");
  } catch {
    return {};
  }
}

function saveLocalTopicState(slug, patch) {
  const all = loadLocalUserState();
  all[slug] = { ...(all[slug] || {}), ...patch, updated_at: new Date().toISOString() };
  localStorage.setItem(LOCAL_STATE_KEY, JSON.stringify(all));
  return all[slug];
}

function applyStateMapToCurriculum(data, stateMap) {
  let totalDone = 0;
  const sections = data.sections.map((sec) => {
    let secDone = 0;
    const topics = sec.topics.map((t) => {
      const st = stateMap[t.slug];
      const completed = st?.completed !== undefined ? Boolean(st.completed) : t.completed;
      const confidence = st?.confidence || t.confidence;
      const has_notes = st?.notes !== undefined ? Boolean(st.notes.trim()) : t.has_notes;
      if (completed) secDone += 1;
      return { ...t, completed, confidence, has_notes };
    });
    totalDone += secDone;
    return { ...sec, completed: secDone, topics };
  });
  return { ...data, completed: totalDone, sections };
}

function escapeHtml(str = "") {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// Configure marked renderer for syntax highlighting + Mermaid blocks
if (window.marked) {
  const renderer = new window.marked.Renderer();
  renderer.code = function (tokenOrCode, infostring) {
    // marked v14 passes a token object; older versions pass (code, lang)
    const code = typeof tokenOrCode === "object" ? tokenOrCode.text : tokenOrCode;
    const lang = (typeof tokenOrCode === "object" ? tokenOrCode.lang : infostring || "").trim().toLowerCase();

    if (lang === "mermaid") {
      return `<div class="mermaid-card"><div class="mermaid">${escapeHtml(code)}</div></div>`;
    }
    let highlighted = escapeHtml(code);
    if (window.hljs) {
      try {
        highlighted = lang && window.hljs.getLanguage(lang)
          ? window.hljs.highlight(code, { language: lang }).value
          : window.hljs.highlightAuto(code).value;
      } catch {
        highlighted = escapeHtml(code);
      }
    }
    const label = lang || "code";
    const encoded = encodeURIComponent(code);
    return `
      <div class="code-block-wrap">
        <div class="code-block-header">
          <span>${escapeHtml(label)}</span>
          <button class="copy-btn" data-copy="${encoded}">Copy</button>
        </div>
        <pre><code class="hljs language-${escapeHtml(label)}">${highlighted}</code></pre>
      </div>
    `;
  };
  window.marked.setOptions({ renderer, gfm: true, breaks: false });
}

function renderMarkdownToHtml(md) {
  if (!md) return "";
  if (window.marked) return window.marked.parse(md);
  return `<pre>${escapeHtml(md)}</pre>`;
}

function badgeLabel(badge) {
  if (badge === "full") return { text: "Full", cls: "badge-full" };
  if (badge === "handbook") return { text: "Docs", cls: "badge-handbook" };
  if (badge === "starter") return { text: "Guide", cls: "badge-starter" };
  return { text: "Plan", cls: "badge-outline" };
}

const HANDBOOK_LINK_MAP = {
  "handbook/README.md": "course-introduction",
  "handbook/chapter-01-oop.md": "15-must-know-oop-concepts",
  "handbook/chapter-02-patterns.md": "15-must-know-design-patterns",
  "handbook/chapter-03-principles.md": "srp",
  "handbook/chapter-04-hld-fundamentals.md": "hld-fundamentals",
  "chapter-01-oop.md": "15-must-know-oop-concepts",
  "chapter-02-patterns.md": "15-must-know-design-patterns",
  "chapter-03-principles.md": "srp",
  "chapter-04-hld-fundamentals.md": "hld-fundamentals",
};

function MarkdownView({ content, theme, onNavigateLink }) {
  const containerRef = useRef(null);
  const renderedHtml = useMemo(() => renderMarkdownToHtml(content), [content]);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    // Copy buttons + internal Markdown link interception
    const handleClick = (e) => {
      const btn = e.target.closest(".copy-btn");
      if (btn) {
        const text = decodeURIComponent(btn.dataset.copy || "");
        navigator.clipboard.writeText(text).then(() => {
          btn.textContent = "Copied!";
          setTimeout(() => { btn.textContent = "Copy"; }, 1400);
        });
        return;
      }

      const link = e.target.closest("a[href]");
      if (!link) return;
      const href = (link.getAttribute("href") || "").trim();
      if (!href) return;

      if (/^(https?:|mailto:)/i.test(href)) {
        e.preventDefault();
        window.open(href, "_blank", "noopener,noreferrer");
        return;
      }
      if (href.startsWith("#")) {
        e.preventDefault();
        const targetId = href.slice(1).toLowerCase();
        const targetEl = el.querySelector(`[id="${CSS.escape(targetId)}"]`);
        if (targetEl) targetEl.scrollIntoView({ behavior: "smooth" });
        return;
      }
      if (onNavigateLink) {
        e.preventDefault();
        onNavigateLink(href);
      }
    };
    el.addEventListener("click", handleClick);

    // Mermaid diagrams
    if (window.mermaid) {
      const diagrams = el.querySelectorAll(".mermaid");
      if (diagrams.length > 0) {
        try {
          window.mermaid.initialize({
            startOnLoad: false,
            theme: theme === "light" ? "default" : "dark",
            securityLevel: "loose",
          });
          diagrams.forEach((d, idx) => {
            d.removeAttribute("data-processed");
            d.id = `mermaid-${Date.now()}-${idx}-${Math.random().toString(36).slice(2, 6)}`;
          });
          window.mermaid.run({ nodes: diagrams }).catch(() => {});
        } catch {
          // leave raw source visible if Mermaid fails on a diagram
        }
      }
    }

    return () => el.removeEventListener("click", handleClick);
  }, [renderedHtml, theme, onNavigateLink]);

  return html`<div
    ref=${containerRef}
    className="markdown-body"
    dangerouslySetInnerHTML=${{ __html: renderedHtml }}
  />`;
}

function CodeBrowser({ files, requestedFile }) {
  const [selectedName, setSelectedName] = useState(requestedFile || files[0]?.name || "");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (requestedFile && files.some((f) => f.name === requestedFile)) {
      setSelectedName(requestedFile);
    } else if (!files.some((f) => f.name === selectedName)) {
      setSelectedName(files[0]?.name || "");
    }
  }, [files, selectedName, requestedFile]);

  const activeFile = files.find((f) => f.name === selectedName) || files[0];
  const highlighted = useMemo(() => {
    if (!activeFile) return "";
    if (window.hljs) {
      try {
        return window.hljs.highlight(activeFile.content, { language: "python" }).value;
      } catch {
        return escapeHtml(activeFile.content);
      }
    }
    return escapeHtml(activeFile.content);
  }, [activeFile]);

  const handleCopy = () => {
    if (!activeFile) return;
    navigator.clipboard.writeText(activeFile.content).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1400);
    });
  };

  if (!activeFile) return html`<div className="empty-state">No source files found.</div>`;

  return html`
    <div className="code-browser">
      <div className="code-file-list">
        ${files.map(
          (f) => html`
            <button
              key=${f.name}
              className=${`code-file-btn ${f.name === activeFile.name ? "active" : ""}`}
              onClick=${() => setSelectedName(f.name)}
            >
              <span>${f.name}</span>
              <span className="code-file-lines">${f.lines}L</span>
            </button>
          `
        )}
      </div>
      <div className="code-viewer-pane">
        <div className="code-viewer-header">
          <span>${activeFile.path}</span>
          <button className="copy-btn" onClick=${handleCopy}>
            ${copied ? "Copied!" : "Copy file"}
          </button>
        </div>
        <pre><code className="hljs language-python" dangerouslySetInnerHTML=${{ __html: highlighted }} /></pre>
      </div>
    </div>
  `;
}

function NotesEditor({ initialNotes, slug, theme, isCloud, onSaveNotes }) {
  const [text, setText] = useState(initialNotes || "");
  const [status, setStatus] = useState("saved"); // saved | dirty | saving | error

  useEffect(() => {
    setText(initialNotes || "");
    setStatus("saved");
  }, [initialNotes, slug]);

  const save = useCallback(async () => {
    setStatus("saving");
    try {
      await onSaveNotes(text);
      setStatus("saved");
    } catch {
      setStatus("error");
    }
  }, [text, onSaveNotes]);

  const handleKeyDown = (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "s") {
      e.preventDefault();
      save();
    }
  };

  return html`
    <div className="notes-editor-shell">
      <div className="notes-toolbar">
        <span>
          Personal Markdown notes (${isCloud ? "synced to Supabase Postgres" : IS_STATIC ? "saved in browser localStorage" : "persisted in SQLite"}) · Press <code>Ctrl+S</code> to save
        </span>
        <div style=${{ display: "flex", alignItems: "center", gap: "10px" }}>
          <span className=${status === "saved" ? "save-status-saved" : "save-status-dirty"}>
            ${status === "saved"
              ? "All changes saved"
              : status === "saving"
              ? "Saving..."
              : status === "error"
              ? "Error saving"
              : "Unsaved changes"}
          </span>
          <button className="action-btn" onClick=${save}>Save Notes</button>
        </div>
      </div>
      <div className="notes-split">
        <textarea
          className="notes-textarea"
          value=${text}
          onInput=${(e) => { setText(e.target.value); setStatus("dirty"); }}
          onKeyDown=${handleKeyDown}
          placeholder="Write your own summary, interview takeaways, tradeoffs, or code snippets in Markdown..."
        />
        <div className="notes-preview">
          ${text.trim()
            ? html`<${MarkdownView} content=${text} theme=${theme} />`
            : html`<div className="empty-state">Live Markdown preview appears here.</div>`}
        </div>
      </div>
    </div>
  `;
}

const FEATURED_PROBLEMS = [
  {
    slug: "design-parking-lot",
    title: "Parking Lot System",
    desc: "FOR UPDATE SKIP LOCKED, Transactional Outbox, atomic spot fallback & rollback-safe checkout.",
    tags: ["Concurrency", "Strategy", "Outbox"],
  },
  {
    slug: "design-task-management-system",
    title: "Task Management System",
    desc: "State Pattern workflow, deep subtask cycle detection, OCC ETag/versioning & React Kanban.",
    tags: ["State", "OCC", "Cycles"],
  },
  {
    slug: "design-rate-limiter",
    title: "Distributed Rate Limiter",
    desc: "All 5 algorithms, atomic Redis Lua scripts, hot-key sharding & Fail-Open vs Fail-Closed.",
    tags: ["Redis Lua", "5 Algos", "HTTP 429"],
  },
  {
    slug: "design-lru-cache",
    title: "LRU Cache",
    desc: "O(1) HashMap + Doubly Linked List, sharded locks, TTL & singleflight stampede guard.",
    tags: ["O(1)", "Singleflight", "Sharding"],
  },
  {
    slug: "design-movie-booking-system",
    title: "Movie Booking System",
    desc: "Two-phase seat lock with TTL hold expiry, deadlock-free ordering & SSE seat map.",
    tags: ["Seat Hold", "TTL", "SSE"],
  },
  {
    slug: "design-payment-gateway",
    title: "Payment Gateway",
    desc: "Idempotency keys, balanced double-entry Decimal ledger, PSP adapters & reconciliation.",
    tags: ["Ledger", "Idempotency", "Decimal"],
  },
];

function LandingPage({ curriculum, onSelectTopic }) {
  const totalTopics = curriculum?.total || 133;
  const completedTopics = curriculum?.completed || 0;
  const pct = totalTopics > 0 ? Math.round((completedTopics / totalTopics) * 100) : 0;

  const topicMap = useMemo(() => {
    const map = new Map();
    for (const sec of curriculum?.sections || []) {
      for (const t of sec.topics) map.set(t.slug, t);
    }
    return map;
  }, [curriculum]);

  const interviewSections = useMemo(
    () => (curriculum?.sections || []).filter((s) => s.phase === "interview-questions"),
    [curriculum]
  );

  const nextTodoSlug = useMemo(() => {
    for (const sec of curriculum?.sections || []) {
      for (const t of sec.topics) {
        if (!t.completed && (t.badge === "full" || t.badge === "handbook")) return t.slug;
      }
    }
    return "hld-fundamentals";
  }, [curriculum]);

  return html`
    <div className="content-container landing-page">
      <section className="hero-card">
        <div className="hero-eyebrow">Senior Full-Stack Prep · Python + React</div>
        <h1 className="hero-title">System Design & LLD Study Hub</h1>
        <p className="hero-sub">
          43 production-grade HLD + LLD + runnable Python modules, senior design-pattern tradeoffs,
          and interactive progress & Markdown notes — organized from fundamentals to distributed systems.
        </p>
        <div className="hero-actions">
          <button className="primary-btn" onClick=${() => onSelectTopic(nextTodoSlug)}>
            ${completedTopics > 0 ? "Continue Studying →" : "Start with HLD Fundamentals →"}
          </button>
          <button className="action-btn" onClick=${() => onSelectTopic("15-must-know-design-patterns")}>
            17 Design Patterns
          </button>
          <button className="action-btn" onClick=${() => onSelectTopic("design-parking-lot")}>
            Flagship Problem: Parking Lot
          </button>
        </div>
        <div className="hero-stats">
          <div className="stat-tile">
            <div className="stat-value">${completedTopics}/${totalTopics}</div>
            <div className="stat-label">Topics Completed (${pct}%)</div>
          </div>
          <div className="stat-tile">
            <div className="stat-value">43</div>
            <div className="stat-label">Full HLD + LLD + Python Modules</div>
          </div>
          <div className="stat-tile">
            <div className="stat-value">4</div>
            <div className="stat-label">Senior Revision Chapters</div>
          </div>
          <div className="stat-tile">
            <div className="stat-value">19</div>
            <div className="stat-label">Structured Sections (00–18)</div>
          </div>
        </div>
      </section>

      <section>
        <div className="section-heading-row">
          <h2 className="section-heading">45-Minute Interview Pacing</h2>
          <span className="section-caption">What interviewers grade at senior level</span>
        </div>
        <div className="pacing-strip">
          <div className="pacing-step">
            <div className="pacing-time">00–05 MIN</div>
            <div className="pacing-title">Clarify & Estimate</div>
            <div className="pacing-desc">Scope FR/NFR, CP vs AP, peak QPS, storage & RAM math.</div>
          </div>
          <div className="pacing-step">
            <div className="pacing-time">05–15 MIN</div>
            <div className="pacing-title">Entities, APIs & Schema</div>
            <div className="pacing-desc">UML relationships, Idempotency-Key, partial & composite indexes.</div>
          </div>
          <div className="pacing-step">
            <div className="pacing-time">15–35 MIN</div>
            <div className="pacing-title">Clean Modular Code</div>
            <div className="pacing-desc">Strategy/State/Observer, DI over globals, Decimal & UTC.</div>
          </div>
          <div className="pacing-step">
            <div className="pacing-time">35–45 MIN</div>
            <div className="pacing-title">Break & Scale It</div>
            <div className="pacing-desc">Races, Outbox dual-writes, hot keys, React optimistic UX.</div>
          </div>
        </div>
      </section>

      <section>
        <div className="section-heading-row">
          <h2 className="section-heading">Core Handbook Chapters</h2>
          <span className="section-caption">Rapid revision before interviews</span>
        </div>
        <div className="cards-grid-2">
          <button className="dash-card" onClick=${() => onSelectTopic("15-must-know-oop-concepts")}>
            <div className="dash-card-top">
              <span className="dash-card-title">Ch 1: OOP & Python Nuances</span>
              <span className="topic-mini-badge badge-handbook">Docs</span>
            </div>
            <div className="dash-card-desc">@dataclass(frozen, slots), Protocol vs ABC, name mangling, MRO, and Decimal money math.</div>
          </button>
          <button className="dash-card" onClick=${() => onSelectTopic("15-must-know-design-patterns")}>
            <div className="dash-card-top">
              <span className="dash-card-title">Ch 2: 17 Design Patterns in Practice</span>
              <span className="topic-mini-badge badge-handbook">Docs</span>
            </div>
            <div className="dash-card-desc">Self-contained Python examples, when NOT to use each pattern, and real Python/React mappings.</div>
          </button>
          <button className="dash-card" onClick=${() => onSelectTopic("srp")}>
            <div className="dash-card-top">
              <span className="dash-card-title">Ch 3: SOLID & Clean Architecture</span>
              <span className="topic-mini-badge badge-handbook">Docs</span>
            </div>
            <div className="dash-card-desc">LSP & ISP code examples, Law of Demeter, balancing OCP with YAGNI, FastAPI/React layers.</div>
          </button>
          <button className="dash-card" onClick=${() => onSelectTopic("hld-fundamentals")}>
            <div className="dash-card-top">
              <span className="dash-card-title">Ch 4: HLD Fundamentals & React UX</span>
              <span className="topic-mini-badge badge-handbook">Docs</span>
            </div>
            <div className="dash-card-desc">CAP/PACELC, caching failures, SKIP LOCKED, Transactional Outbox, SSE/WS & optimistic UI.</div>
          </button>
        </div>
      </section>

      <section>
        <div className="section-heading-row">
          <h2 className="section-heading">Featured Interview Deep Dives</h2>
          <span className="section-caption">High-signal problems with full HLD, LLD & unit tests</span>
        </div>
        <div className="cards-grid-3">
          ${FEATURED_PROBLEMS.map((p) => {
            const meta = topicMap.get(p.slug);
            return html`
              <button key=${p.slug} className="dash-card" onClick=${() => onSelectTopic(p.slug)}>
                <div className="dash-card-top">
                  <span className="dash-card-title">${p.title}</span>
                  <span className=${`topic-mini-badge ${meta?.completed ? "badge-full" : "badge-handbook"}`}>
                    ${meta?.completed ? "Done" : "Full"}
                  </span>
                </div>
                <div className="dash-card-desc">${p.desc}</div>
                <div className="dash-card-tags">
                  ${p.tags.map((tag) => html`<span key=${tag} className="tag-chip">${tag}</span>`)}
                </div>
              </button>
            `;
          })}
        </div>
      </section>

      <section>
        <div className="section-heading-row">
          <h2 className="section-heading">All 9 Interview Question Categories (43 Problems)</h2>
          <span className="section-caption">Jump directly into any track</span>
        </div>
        <div className="cards-grid-3">
          ${interviewSections.map((sec) => {
            const firstSlug = sec.topics[0]?.slug;
            const secPct = sec.total > 0 ? Math.round((sec.completed / sec.total) * 100) : 0;
            return html`
              <button
                key=${sec.id}
                className="dash-card"
                onClick=${() => firstSlug && onSelectTopic(firstSlug)}
              >
                <div className="dash-card-top">
                  <span className="dash-card-title">${sec.title}</span>
                  <span className="section-count">${sec.completed}/${sec.total}</span>
                </div>
                <div className="progress-bar">
                  <div className="progress-fill" style=${{ width: `${secPct}%` }} />
                </div>
                <div className="dash-card-desc">
                  ${sec.topics.slice(0, 3).map((t) => t.title.replace(/^Design /, "")).join(" · ")}
                  ${sec.topics.length > 3 ? ` +${sec.topics.length - 3} more` : ""}
                </div>
              </button>
            `;
          })}
        </div>
      </section>
    </div>
  `;
}

function AuthSetupModal({ onClose, onSaved }) {
  const current = getSupabaseConfig();
  const [url, setUrl] = useState(current.url);
  const [anonKey, setAnonKey] = useState(current.anonKey);
  const [err, setErr] = useState("");

  const handleSave = (e) => {
    e.preventDefault();
    if (!url.trim().startsWith("https://") || !anonKey.trim()) {
      setErr("Enter a valid https:// Supabase Project URL and Anon Key.");
      return;
    }
    localStorage.setItem(SUPABASE_CFG_KEY, JSON.stringify({ url: url.trim(), anonKey: anonKey.trim() }));
    onSaved();
  };

  return html`
    <div className="modal-backdrop" onClick=${onClose}>
      <div className="modal-card" onClick=${(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3>Connect Google SSO + Free Cloud DB (Supabase)</h3>
          <button className="icon-btn" onClick=${onClose}>✕</button>
        </div>
        <p className="modal-sub">
          Create a free project on <strong>supabase.com</strong>, enable <strong>Google</strong> under
          Authentication → Providers, and run <code>webapp/supabase-setup.sql</code> in the SQL Editor.
          Then paste your Project URL and Anon Key below (or commit them in <code>auth-config.js</code>).
        </p>
        <form onSubmit=${handleSave} className="modal-form">
          <label>
            <span>Supabase Project URL</span>
            <input
              className="search-input"
              placeholder="https://xyzcompany.supabase.co"
              value=${url}
              onInput=${(e) => setUrl(e.target.value)}
            />
          </label>
          <label>
            <span>Supabase Anon Public Key</span>
            <input
              className="search-input"
              placeholder="eyJhbGciOi..."
              value=${anonKey}
              onInput=${(e) => setAnonKey(e.target.value)}
            />
          </label>
          ${err ? html`<div className="modal-error">${err}</div>` : null}
          <div className="modal-actions">
            <button type="button" className="action-btn" onClick=${onClose}>Cancel</button>
            <button type="submit" className="primary-btn">Save &amp; Connect Google SSO</button>
          </div>
        </form>
      </div>
    </div>
  `;
}

function parseTopicSlugFromHash(rawHash = window.location.hash) {
  const cleaned = rawHash.replace(/^#\/?/, "");
  if (!cleaned || /^(access_token|refresh_token|error|type)=/i.test(cleaned)) {
    return "";
  }
  return cleaned;
}

function App() {
  const [curriculum, setCurriculum] = useState(null);
  const [selectedSlug, setSelectedSlug] = useState(() => parseTopicSlugFromHash());
  const [topic, setTopic] = useState(null);
  const [activeTab, setActiveTab] = useState("");
  const [requestedCodeFile, setRequestedCodeFile] = useState("");
  const pendingTabRef = useRef("");
  const [openSections, setOpenSections] = useState(() => new Set(["00", "02", "13", "18"]));
  const [filterMode, setFilterMode] = useState("all"); // all | todo | done
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState([]);
  const [theme, setTheme] = useState(() => localStorage.getItem("sd-theme") || "dark");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [loadingTopic, setLoadingTopic] = useState(false);
  const [authUser, setAuthUser] = useState(null);
  const [cloudStateMap, setCloudStateMap] = useState({});
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [authReady, setAuthReady] = useState(false);

  const searchInputRef = useRef(null);
  const scrollRef = useRef(null);

  // Sync theme
  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("sd-theme", theme);
    const hljsLink = document.getElementById("hljs-theme");
    if (hljsLink) {
      hljsLink.href =
        theme === "light"
          ? "https://cdn.jsdelivr.net/npm/highlight.js@11.10.0/styles/github.min.css"
          : "https://cdn.jsdelivr.net/npm/highlight.js@11.10.0/styles/github-dark.min.css";
    }
  }, [theme]);

  // Keyboard shortcut Ctrl+K / '/' for search
  useEffect(() => {
    const onKey = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        searchInputRef.current?.focus();
      } else if (e.key === "Escape") {
        setSearchQuery("");
        setSearchResults([]);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const syncCloudForUser = useCallback(async (user) => {
    if (!user) {
      setCloudStateMap({});
      return {};
    }
    const sb = await getSupabaseClient();
    if (!sb) return {};
    const { data: rows, error } = await sb
      .from("topic_progress")
      .select("slug, completed, confidence, notes, updated_at")
      .eq("user_id", user.id);
    if (error) return {};

    const map = {};
    for (const r of rows || []) {
      map[r.slug] = {
        completed: Boolean(r.completed),
        confidence: r.confidence || "review",
        notes: r.notes || "",
        updated_at: r.updated_at,
      };
    }

    // One-time merge: if user had localStorage progress before signing in, push missing slugs to cloud
    const local = loadLocalUserState();
    const toUpload = [];
    for (const [slug, st] of Object.entries(local)) {
      if (!map[slug] && (st.completed || (st.notes && st.notes.trim()))) {
        const row = {
          user_id: user.id,
          slug,
          completed: Boolean(st.completed),
          confidence: st.confidence || "review",
          notes: st.notes || "",
          updated_at: st.updated_at || new Date().toISOString(),
        };
        toUpload.push(row);
        map[slug] = { completed: row.completed, confidence: row.confidence, notes: row.notes, updated_at: row.updated_at };
      }
    }
    if (toUpload.length > 0) {
      await sb.from("topic_progress").upsert(toUpload, { onConflict: "user_id,slug" });
    }
    setCloudStateMap(map);
    return map;
  }, []);

  const initAuth = useCallback(async () => {
    const sb = await getSupabaseClient();
    if (!sb) {
      setAuthReady(true);
      return null;
    }
    const { data } = await sb.auth.getSession();
    const user = data?.session?.user || null;
    setAuthUser(user);
    if (user) await syncCloudForUser(user);
    setAuthReady(true);
    return sb;
  }, [syncCloudForUser]);

  useEffect(() => {
    let subscription = null;
    initAuth().then((sb) => {
      if (!sb) return;
      const res = sb.auth.onAuthStateChange(async (_event, session) => {
        const user = session?.user || null;
        setAuthUser(user);
        await syncCloudForUser(user);
      });
      subscription = res?.data?.subscription || null;
    });
    return () => subscription?.unsubscribe();
  }, [initAuth, syncCloudForUser]);

  const signInWithGoogle = async () => {
    const sb = await getSupabaseClient();
    if (!sb) {
      setShowAuthModal(true);
      return;
    }
    await sb.auth.signInWithOAuth({
      provider: "google",
      options: { redirectTo: window.location.origin + window.location.pathname },
    });
  };

  const signOut = async () => {
    const sb = await getSupabaseClient();
    if (sb) await sb.auth.signOut();
    setAuthUser(null);
    setCloudStateMap({});
  };

  const loadCurriculum = useCallback(async () => {
    const url = IS_STATIC ? "./api/curriculum.json" : "/api/curriculum";
    const res = await fetch(url);
    if (res.ok) {
      const data = await res.json();
      if (authUser) {
        setCurriculum(applyStateMapToCurriculum(data, cloudStateMap));
      } else if (IS_STATIC) {
        setCurriculum(applyStateMapToCurriculum(data, loadLocalUserState()));
      } else {
        setCurriculum(data);
      }
    }
  }, [authUser, cloudStateMap]);

  useEffect(() => { loadCurriculum(); }, [loadCurriculum]);

  // Sync browser back/forward hash navigation
  useEffect(() => {
    const onHashChange = () => {
      setSelectedSlug(parseTopicSlugFromHash());
    };
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  // Load selected topic (or show Landing Page when selectedSlug is empty)
  useEffect(() => {
    if (!selectedSlug) {
      setTopic(null);
      setLoadingTopic(false);
      // Do not wipe Supabase OAuth #access_token=... before getSession() parses it
      if (window.location.hash && !/^#?(access_token|refresh_token|error)=/i.test(window.location.hash)) {
        window.location.hash = "";
      }
      if (scrollRef.current) scrollRef.current.scrollTop = 0;
      setSidebarOpen(false);
      return;
    }

    let cancelled = false;
    setLoadingTopic(true);
    window.location.hash = `#/${selectedSlug}`;

    const topicUrl = IS_STATIC ? `./api/topics/${selectedSlug}.json` : `/api/topics/${selectedSlug}`;
    fetch(topicUrl)
      .then((res) => (res.ok ? res.json() : Promise.reject(res.status)))
      .then((data) => {
        if (cancelled) return;
        if (authUser && cloudStateMap[selectedSlug]) {
          const st = cloudStateMap[selectedSlug];
          data = {
            ...data,
            completed: st.completed,
            confidence: st.confidence,
            notes: st.notes,
          };
        } else if (IS_STATIC) {
          const st = loadLocalUserState()[selectedSlug];
          if (st) {
            data = {
              ...data,
              completed: st.completed !== undefined ? Boolean(st.completed) : data.completed,
              confidence: st.confidence || data.confidence,
              notes: st.notes !== undefined ? st.notes : data.notes,
            };
          }
        }
        setTopic(data);
        setActiveTab((prev) => {
          const pending = pendingTabRef.current;
          pendingTabRef.current = "";
          if (pending && data.tabs.some((t) => t.id === pending)) return pending;
          if (data.tabs.some((t) => t.id === prev && prev !== "my_notes")) return prev;
          return data.tabs[0]?.id || "my_notes";
        });
        setOpenSections((prev) => {
          if (prev.has(data.section_id)) return prev;
          const next = new Set(prev);
          next.add(data.section_id);
          return next;
        });
        if (scrollRef.current) scrollRef.current.scrollTop = 0;
        setSidebarOpen(false);
      })
      .catch(() => {
        if (!cancelled) setTopic(null);
      })
      .finally(() => {
        if (!cancelled) setLoadingTopic(false);
      });

    return () => { cancelled = true; };
  }, [selectedSlug]);

  const searchIndexRef = useRef(null);

  // Debounced search
  useEffect(() => {
    const q = searchQuery.trim();
    if (!q) {
      setSearchResults([]);
      return;
    }
    const timer = setTimeout(async () => {
      if (IS_STATIC) {
        if (!searchIndexRef.current) {
          const res = await fetch("./api/search-index.json");
          if (res.ok) searchIndexRef.current = await res.json();
        }
        const index = searchIndexRef.current || [];
        const ql = q.toLowerCase();
        const local = loadLocalUserState();
        const matches = index
          .map((item) => {
            const notes = (local[item.slug]?.notes || "").toLowerCase();
            let score = 0;
            if (item.title.toLowerCase().includes(ql)) score = 3;
            else if ((item.tags_text || "").includes(ql) || (item.subgroup || "").toLowerCase().includes(ql)) score = 2;
            else if ((item.body_text || "").includes(ql) || notes.includes(ql)) score = 1;
            return score > 0 ? { ...item, completed: Boolean(local[item.slug]?.completed), _score: score } : null;
          })
          .filter(Boolean)
          .sort((a, b) => b._score - a._score || a.title.localeCompare(b.title))
          .slice(0, 30);
        setSearchResults(matches);
        return;
      }
      const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`);
      if (res.ok) {
        const data = await res.json();
        setSearchResults(data.results || []);
      }
    }, 180);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  const toggleSection = (id) => {
    setOpenSections((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const selectTopic = (slug, tabId = "", codeFile = "") => {
    pendingTabRef.current = tabId;
    setRequestedCodeFile(codeFile);
    setSelectedSlug(slug);
    setSearchQuery("");
    setSearchResults([]);
  };

  const problemDirToSlug = useMemo(() => {
    const map = new Map();
    for (const sec of curriculum?.sections || []) {
      for (const t of sec.topics) {
        if (t.problem_dir) map.set(t.problem_dir, t.slug);
      }
    }
    return map;
  }, [curriculum]);

  const handleMarkdownLink = useCallback(
    (rawHref) => {
      const clean = rawHref.split("#")[0].replace(/^\.\//, "").replace(/\/+$/, "");
      if (!clean) return;

      if (HANDBOOK_LINK_MAP[clean]) {
        selectTopic(HANDBOOK_LINK_MAP[clean]);
        return;
      }

      // Relative links inside the currently open problem (hld.md, lld.md, README.md, src/enums.py)
      if (topic?.problem_dir) {
        if (clean === "README.md") {
          setActiveTab("overview");
          return;
        }
        if (clean === "hld.md") {
          setActiveTab("hld");
          return;
        }
        if (clean === "lld.md") {
          setActiveTab("lld");
          return;
        }
        if (clean.startsWith("src/")) {
          const fname = clean.slice(4);
          if (fname) setRequestedCodeFile(fname);
          setActiveTab("code");
          return;
        }
      }

      // Repo-relative problem links (e.g. 11.vending-machine/README.md or 11.vending-machine/hld.md)
      const parts = clean.split("/");
      const dirSlug = problemDirToSlug.get(parts[0]);
      if (dirSlug) {
        const sub = parts.slice(1).join("/");
        let tab = "overview";
        let codeFile = "";
        if (sub === "hld.md") tab = "hld";
        else if (sub === "lld.md") tab = "lld";
        else if (sub.startsWith("src/")) {
          tab = "code";
          codeFile = sub.slice(4);
        }
        if (dirSlug === selectedSlug) {
          if (codeFile) setRequestedCodeFile(codeFile);
          setActiveTab(tab);
        } else {
          selectTopic(dirSlug, tab, codeFile);
        }
        return;
      }

      if (clean === "README.md") {
        selectTopic("course-introduction");
      }
    },
    [topic, problemDirToSlug, selectedSlug]
  );

  const saveTopicState = async (slug, patch) => {
    if (authUser) {
      const sb = await getSupabaseClient();
      if (sb) {
        const existing = cloudStateMap[slug] || { completed: false, confidence: "review", notes: "" };
        const merged = {
          user_id: authUser.id,
          slug,
          completed: patch.completed !== undefined ? Boolean(patch.completed) : Boolean(existing.completed),
          confidence: patch.confidence || existing.confidence || "review",
          notes: patch.notes !== undefined ? patch.notes : (existing.notes || ""),
          updated_at: new Date().toISOString(),
        };
        const { error } = await sb.from("topic_progress").upsert(merged, { onConflict: "user_id,slug" });
        if (error) throw error;
        setCloudStateMap((prev) => ({
          ...prev,
          [slug]: { completed: merged.completed, confidence: merged.confidence, notes: merged.notes, updated_at: merged.updated_at },
        }));
        saveLocalTopicState(slug, { completed: merged.completed, confidence: merged.confidence, notes: merged.notes });
        return;
      }
    }
    if (IS_STATIC) {
      saveLocalTopicState(slug, patch);
      return;
    }
    if (patch.completed !== undefined || patch.confidence !== undefined) {
      const res = await fetch(`/api/topics/${slug}/progress`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          completed: patch.completed !== undefined ? patch.completed : Boolean(topic?.completed),
          confidence: patch.confidence || topic?.confidence || "review",
        }),
      });
      if (!res.ok) throw new Error("Failed to save progress");
    }
    if (patch.notes !== undefined) {
      const res = await fetch(`/api/topics/${slug}/notes`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ notes: patch.notes }),
      });
      if (!res.ok) throw new Error("Failed to save notes");
    }
  };

  const updateProgress = async (completed, confidence) => {
    if (!topic) return;
    await saveTopicState(topic.slug, { completed, confidence });
    setTopic((prev) => ({ ...prev, completed, confidence }));
    loadCurriculum();
  };

  const pct = curriculum && curriculum.total > 0
    ? Math.round((curriculum.completed / curriculum.total) * 100)
    : 0;

  const visibleSections = useMemo(() => {
    if (!curriculum) return [];
    return curriculum.sections
      .map((sec) => {
        const filtered = sec.topics.filter((t) => {
          if (filterMode === "done") return t.completed;
          if (filterMode === "todo") return !t.completed;
          return true;
        });
        return { ...sec, visibleTopics: filtered };
      })
      .filter((sec) => filterMode === "all" || sec.visibleTopics.length > 0);
  }, [curriculum, filterMode]);

  const currentTabObj = topic?.tabs.find((t) => t.id === activeTab) || topic?.tabs[0];

  const renderSectionTopics = (topics) => {
    const elements = [];
    let lastSubgroup = null;
    for (const item of topics) {
      if (item.subgroup && item.subgroup !== lastSubgroup) {
        elements.push(html`<div key=${`sg-${item.subgroup}`} className="subgroup-label">${item.subgroup}</div>`);
        lastSubgroup = item.subgroup;
      }
      const badge = badgeLabel(item.badge);
      elements.push(html`
        <button
          key=${item.slug}
          className=${`topic-item ${item.slug === selectedSlug ? "active" : ""}`}
          onClick=${() => selectTopic(item.slug)}
          title=${item.title}
        >
          <span className=${`topic-dot ${item.completed ? "done" : item.badge === "full" ? "full" : item.badge === "handbook" ? "handbook" : ""}`} />
          <span className="topic-label">${item.title}</span>
          ${item.has_notes ? html`<span className="topic-mini-badge badge-starter">★</span>` : null}
          ${item.badge === "full" || item.badge === "handbook"
            ? html`<span className=${`topic-mini-badge ${badge.cls}`}>${badge.text}</span>`
            : item.is_new
            ? html`<span className="topic-mini-badge badge-new">New</span>`
            : null}
        </button>
      `);
    }
    return elements;
  };

  let interviewHeaderShown = false;

  return html`
    <div className="app-shell">
      <div
        className=${`sidebar-backdrop ${sidebarOpen ? "open" : ""}`}
        onClick=${() => setSidebarOpen(false)}
      />

      <aside className=${`sidebar ${sidebarOpen ? "open" : ""}`}>
        <div className="sidebar-header">
          <div className="brand-row">
            <button
              className="brand brand-btn"
              onClick=${() => selectTopic("")}
              title="Back to Home Dashboard"
            >
              <div className="brand-logo">SD</div>
              <span>LLD & HLD Prep Hub</span>
            </button>
            <button
              className="icon-btn"
              onClick=${() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
              title="Toggle theme"
            >
              ${theme === "dark" ? "☀" : "☾"}
            </button>
          </div>

          <div className="progress-card">
            <div className="progress-top">
              <span>Overall Progress</span>
              <strong>${curriculum ? `${curriculum.completed}/${curriculum.total}` : "..."} (${pct}%)</strong>
            </div>
            <div className="progress-bar">
              <div className="progress-fill" style=${{ width: `${pct}%` }} />
            </div>
          </div>

          <div className="search-box">
            <input
              ref=${searchInputRef}
              className="search-input"
              placeholder="Search topics, patterns, docs..."
              value=${searchQuery}
              onInput=${(e) => setSearchQuery(e.target.value)}
            />
            <span className="search-kbd">Ctrl+K</span>
            ${searchQuery.trim()
              ? html`
                  <div className="search-results-panel">
                    ${searchResults.length > 0
                      ? searchResults.map(
                          (r) => html`
                            <button
                              key=${r.slug}
                              className="search-result-item"
                              onClick=${() => selectTopic(r.slug)}
                            >
                              <span className="search-result-title">${r.completed ? "✓ " : ""}${r.title}</span>
                              <span className="search-result-meta">${r.section_title}${r.subgroup ? ` › ${r.subgroup}` : ""}</span>
                            </button>
                          `
                        )
                      : html`<div className="empty-state">No matches for "${searchQuery}"</div>`}
                  </div>
                `
              : null}
          </div>

          <div className="filter-pills">
            ${["all", "todo", "done"].map(
              (mode) => html`
                <button
                  key=${mode}
                  className=${`filter-pill ${filterMode === mode ? "active" : ""}`}
                  onClick=${() => setFilterMode(mode)}
                >
                  ${mode === "all" ? "All" : mode === "todo" ? "Todo" : "Done"}
                </button>
              `
            )}
          </div>
        </div>

        <nav className="sidebar-nav">
          ${visibleSections.map((sec) => {
            const showDivider = sec.phase === "interview-questions" && !interviewHeaderShown;
            if (showDivider) interviewHeaderShown = true;
            const isOpen = filterMode !== "all" || openSections.has(sec.id);
            const allDone = sec.total > 0 && sec.completed === sec.total;

            return html`
              <div key=${sec.id}>
                ${showDivider ? html`<div className="phase-divider">Interview Questions</div>` : null}
                <div className="section-group">
                  <button className="section-btn" onClick=${() => toggleSection(sec.id)}>
                    <span className="section-left">
                      <span className=${`chevron ${isOpen ? "open" : ""}`}>▶</span>
                      <span className="section-title-text">${sec.title}</span>
                    </span>
                    <span className=${`section-count ${allDone ? "complete" : ""}`}>
                      ${sec.completed}/${sec.total}
                    </span>
                  </button>
                  ${isOpen
                    ? html`<div className="section-items">${renderSectionTopics(sec.visibleTopics)}</div>`
                    : null}
                </div>
              </div>
            `;
          })}
        </nav>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="icon-btn mobile-menu-btn"
              onClick=${() => setSidebarOpen(true)}
            >
              ☰
            </button>
            ${topic
              ? html`
                  <div className="breadcrumbs">
                    <button className="icon-btn" onClick=${() => selectTopic("")} title="Home Dashboard">⌂</button>
                    <span>›</span>
                    <span>${topic.section_title}</span>
                    ${topic.subgroup ? html`<span>›</span><span>${topic.subgroup}</span>` : null}
                    <span>›</span>
                    <strong>${topic.title}</strong>
                  </div>
                `
              : html`<div className="breadcrumbs"><strong>Home Dashboard</strong><span>·</span><span>43 Full HLD + LLD + Python Modules</span></div>`}
          </div>

          <div className="topbar-actions">
            ${topic
              ? html`
                  <select
                    className="confidence-select"
                    value=${topic.confidence}
                    onChange=${(e) => updateProgress(topic.completed, e.target.value)}
                    title="Confidence level"
                  >
                    <option value="review">Needs Review</option>
                    <option value="solid">Solid</option>
                    <option value="mastered">Mastered</option>
                  </select>
                  <button
                    className=${`action-btn ${topic.completed ? "completed" : ""}`}
                    onClick=${() => updateProgress(!topic.completed, topic.confidence)}
                  >
                    ${topic.completed ? "✓ Completed" : "Mark Complete"}
                  </button>
                  ${topic.reference_url
                    ? html`
                        <a
                          className="action-btn"
                          href=${topic.reference_url}
                          target="_blank"
                          rel="noreferrer"
                          title="Open AlgoMaster reference in new tab"
                        >
                          Ref ↗
                        </a>
                      `
                    : null}
                `
              : null}
            ${authReady
              ? authUser
                ? html`
                    <div className="user-pill" title=${authUser.email || "Signed in"}>
                      ${authUser.user_metadata?.avatar_url
                        ? html`<img className="user-avatar" src=${authUser.user_metadata.avatar_url} alt="" />`
                        : html`<span className="user-avatar-fallback">${(authUser.email || "U")[0].toUpperCase()}</span>`}
                      <span className="user-email">${authUser.user_metadata?.full_name || authUser.email}</span>
                      <button className="icon-btn" onClick=${signOut} title="Sign out">Sign out</button>
                    </div>
                  `
                : html`
                    <button className="action-btn google-btn" onClick=${signInWithGoogle}>
                      Sign in with Google
                    </button>
                  `
              : null}
          </div>
        </header>

        <div className="content-scroll" ref=${scrollRef}>
          ${loadingTopic && !topic
            ? html`<div className="loading-state">Loading topic...</div>`
            : topic
            ? html`
                <div className="content-container">
                  <div className="topic-header">
                    <div className="topic-meta-row">
                      <span className=${`topic-mini-badge ${badgeLabel(topic.badge).cls}`}>
                        ${topic.badge === "full"
                          ? "Full HLD + LLD + Code"
                          : topic.badge === "handbook"
                          ? "Handbook Notes"
                          : topic.badge === "starter"
                          ? "Starter Guide"
                          : "Study Blueprint"}
                      </span>
                      ${topic.tags.map((tag) => html`<span key=${tag} className="tag-chip">${tag}</span>`)}
                    </div>
                    <h1 className="topic-title">${topic.title}</h1>
                    ${topic.summary ? html`<p className="topic-summary">${topic.summary}</p>` : null}
                  </div>

                  <div className="tabs-bar">
                    ${topic.tabs.map(
                      (tab) => html`
                        <button
                          key=${tab.id}
                          className=${`tab-btn ${currentTabObj?.id === tab.id ? "active" : ""}`}
                          onClick=${() => setActiveTab(tab.id)}
                        >
                          ${tab.label}${tab.id === "my_notes" && topic.notes?.trim() ? " •" : ""}
                        </button>
                      `
                    )}
                  </div>

                  ${currentTabObj?.type === "markdown"
                    ? html`<${MarkdownView} content=${currentTabObj.content} theme=${theme} onNavigateLink=${handleMarkdownLink} />`
                    : currentTabObj?.type === "code"
                    ? html`<${CodeBrowser} files=${topic.code_files} requestedFile=${requestedCodeFile} />`
                    : currentTabObj?.type === "editor"
                    ? html`
                        <${NotesEditor}
                          initialNotes=${topic.notes}
                          slug=${topic.slug}
                          theme=${theme}
                          isCloud=${Boolean(authUser)}
                          onSaveNotes=${async (newNotes) => {
                            await saveTopicState(topic.slug, { notes: newNotes });
                            setTopic((prev) => ({ ...prev, notes: newNotes }));
                            loadCurriculum();
                          }}
                        />
                      `
                    : null}

                  <div className="nav-footer">
                    ${topic.prev_topic
                      ? html`
                          <button className="nav-card" onClick=${() => selectTopic(topic.prev_topic.slug)}>
                            <span className="nav-dir">← Previous</span>
                            <span className="nav-name">${topic.prev_topic.title}</span>
                          </button>
                        `
                      : html`<div />`}
                    ${topic.next_topic
                      ? html`
                          <button className="nav-card next" onClick=${() => selectTopic(topic.next_topic.slug)}>
                            <span className="nav-dir">Next →</span>
                            <span className="nav-name">${topic.next_topic.title}</span>
                          </button>
                        `
                      : html`<div />`}
                  </div>
                </div>
              `
            : html`<${LandingPage} curriculum=${curriculum} onSelectTopic=${selectTopic} />`}
        </div>
      </main>
      ${showAuthModal
        ? html`
            <${AuthSetupModal}
              onClose=${() => setShowAuthModal(false)}
              onSaved=${async () => {
                setShowAuthModal(false);
                const sb = await initAuth();
                if (sb) signInWithGoogle();
              }}
            />
          `
        : null}
    </div>
  `;
}

createRoot(document.getElementById("root")).render(html`<${App} />`);
