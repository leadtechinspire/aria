-- =============================================================================
-- Agent task state store — SQLite schema
-- =============================================================================
-- A single SQLite file (agent-tasks.db) mounted in the Docker stack gives all
-- agent containers atomic, queryable task state — replacing file-based signals
-- that can race when multiple agents run in parallel containers.
--
-- Mount in docker-compose.yml:
--   volumes:
--     - ./agent-tasks.db:/app/agent-tasks.db
--
-- Access from any container:
--   python3 -c "import sqlite3; c=sqlite3.connect('/app/agent-tasks.db'); ..."
-- =============================================================================

PRAGMA journal_mode=WAL;   -- Safe for concurrent reads from multiple containers
PRAGMA foreign_keys=ON;

-- ── Tasks ─────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS tasks (
    id              TEXT PRIMARY KEY,           -- e.g. TASK-1001
    title           TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'new' -- new|triaged|implementation|qa|release_ready|human_approval|done|blocked|failed
        CHECK(status IN ('new','triaged','product_specification','architecture_review',
                         'ready_for_build','implementation','integration','qa','security',
                         'documentation_and_seo','release_ready','human_approval',
                         'deployed','post_deployment_monitoring','done','blocked','failed')),
    risk            TEXT DEFAULT 'medium'
        CHECK(risk IN ('low','medium','high','critical')),
    requester       TEXT,
    created_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now')),
    packet_path     TEXT,                       -- path to task-packet.yaml
    parent_task_id  TEXT REFERENCES tasks(id),  -- for subtasks (decomposition)
    decomposed      INTEGER DEFAULT 0           -- 1 if this task has been split into subtasks
);

-- ── Agent assignments ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS agent_assignments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id         TEXT NOT NULL REFERENCES tasks(id),
    agent_slug      TEXT NOT NULL,              -- e.g. backend-lead
    agent_name      TEXT,                       -- e.g. Forge
    status          TEXT NOT NULL DEFAULT 'pending'
        CHECK(status IN ('pending','in_progress','completed','blocked','failed')),
    worktree        TEXT,                       -- git worktree path
    started_at      TEXT,
    completed_at    TEXT,
    completion_report_path TEXT,
    UNIQUE(task_id, agent_slug)
);

-- ── Ready signals (replaces .ready files) ────────────────────────────────────
CREATE TABLE IF NOT EXISTS ready_signals (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id         TEXT NOT NULL REFERENCES tasks(id),
    agent_slug      TEXT NOT NULL,
    signal_type     TEXT NOT NULL               -- ready|blocked|completed|escalated
        CHECK(signal_type IN ('ready','blocked','completed','escalated')),
    message         TEXT,
    created_at      TEXT DEFAULT (datetime('now')),
    UNIQUE(task_id, agent_slug, signal_type)
);

-- ── Escalations ───────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS escalations (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id         TEXT NOT NULL REFERENCES tasks(id),
    escalating_agent TEXT NOT NULL,
    escalation_type TEXT NOT NULL,
    description     TEXT,
    decision_required_from TEXT,
    status          TEXT DEFAULT 'open'
        CHECK(status IN ('open','acknowledged','resolved','auto_resolved')),
    resolution      TEXT,
    created_at      TEXT DEFAULT (datetime('now')),
    resolved_at     TEXT
);

-- ── Human approval requests ───────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS human_approvals (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id         TEXT NOT NULL REFERENCES tasks(id),
    question        TEXT NOT NULL,
    options         TEXT,                       -- JSON array of options
    recommendation  TEXT,
    status          TEXT DEFAULT 'pending'
        CHECK(status IN ('pending','approved','rejected','deferred','auto_approved')),
    decision        TEXT,
    decided_by      TEXT,
    created_at      TEXT DEFAULT (datetime('now')),
    decided_at      TEXT
);

-- ── Gate status ───────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS gate_status (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id         TEXT NOT NULL REFERENCES tasks(id),
    gate_name       TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'pending'
        CHECK(status IN ('pending','passed','failed','skipped','not_applicable')),
    owner_agent     TEXT,
    evidence_path   TEXT,
    updated_at      TEXT DEFAULT (datetime('now')),
    UNIQUE(task_id, gate_name)
);

-- ── Control signals (Aria control plane) ─────────────────────────────────────
CREATE TABLE IF NOT EXISTS control_signals (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id         TEXT NOT NULL REFERENCES tasks(id),
    target_agent    TEXT NOT NULL,              -- agent slug receiving the signal
    command         TEXT NOT NULL               -- none|message|redirect|pause|stop|resume
        CHECK(command IN ('none','message','redirect','pause','stop','resume')),
    payload         TEXT,                       -- JSON: message text, new scope, reason, etc.
    preserve_work   INTEGER DEFAULT 1,          -- for stop commands
    sent_by         TEXT DEFAULT 'aria',
    sent_at         TEXT DEFAULT (datetime('now')),
    acknowledged_at TEXT,
    acknowledged_by TEXT,
    action_taken    TEXT,
    signal_file     TEXT                        -- path to the .signal file on disk
);

-- ── Peer consultations ────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS peer_consultations (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id         TEXT NOT NULL REFERENCES tasks(id),
    from_agent      TEXT NOT NULL,
    to_agent        TEXT NOT NULL,
    question        TEXT NOT NULL,
    urgency         TEXT DEFAULT 'non-blocking'
        CHECK(urgency IN ('non-blocking','blocking')),
    answer          TEXT,
    consultation_file TEXT,                     -- path to the consultation .md file
    asked_at        TEXT DEFAULT (datetime('now')),
    answered_at     TEXT
);

-- ── Agent scope locks ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS scope_locks (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id         TEXT NOT NULL REFERENCES tasks(id),
    agent_slug      TEXT NOT NULL,
    locked_paths    TEXT NOT NULL,              -- JSON array of path patterns
    out_of_scope    TEXT,                       -- JSON array of excluded paths
    declared_at     TEXT DEFAULT (datetime('now')),
    released_at     TEXT,
    UNIQUE(task_id, agent_slug)
);

-- ── Auto-approval log ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS auto_approval_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id         TEXT NOT NULL REFERENCES tasks(id),
    category        TEXT NOT NULL,
    policy_rule     TEXT NOT NULL,
    description     TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

-- ── Performance scoring (for self-improvement) ────────────────────────────────
CREATE TABLE IF NOT EXISTS agent_performance (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id         TEXT NOT NULL REFERENCES tasks(id),
    agent_slug      TEXT NOT NULL,
    rework_required INTEGER DEFAULT 0,          -- 1 if another agent had to fix this output
    escalation_count INTEGER DEFAULT 0,
    completion_time_minutes INTEGER,
    quality_score   REAL,                       -- 0.0-1.0, set by Scout or Aria
    notes           TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

-- ── Triggers for updated_at ───────────────────────────────────────────────────
CREATE TRIGGER IF NOT EXISTS tasks_updated_at
    AFTER UPDATE ON tasks
BEGIN
    UPDATE tasks SET updated_at = datetime('now') WHERE id = NEW.id;
END;

-- ── Useful views ──────────────────────────────────────────────────────────────
CREATE VIEW IF NOT EXISTS pending_escalations AS
    SELECT e.*, t.title as task_title
    FROM escalations e
    JOIN tasks t ON e.task_id = t.id
    WHERE e.status = 'open'
    ORDER BY e.created_at DESC;

CREATE VIEW IF NOT EXISTS pipeline_status AS
    SELECT
        t.id, t.title, t.status, t.risk,
        COUNT(CASE WHEN aa.status = 'completed' THEN 1 END) as agents_done,
        COUNT(CASE WHEN aa.status = 'in_progress' THEN 1 END) as agents_running,
        COUNT(CASE WHEN aa.status = 'pending' THEN 1 END) as agents_waiting,
        COUNT(CASE WHEN aa.status = 'blocked' THEN 1 END) as agents_blocked,
        COUNT(CASE WHEN g.status = 'passed' THEN 1 END) as gates_passed,
        COUNT(CASE WHEN g.status = 'failed' THEN 1 END) as gates_failed
    FROM tasks t
    LEFT JOIN agent_assignments aa ON t.id = aa.task_id
    LEFT JOIN gate_status g ON t.id = g.task_id
    WHERE t.status NOT IN ('done', 'failed')
    GROUP BY t.id;
