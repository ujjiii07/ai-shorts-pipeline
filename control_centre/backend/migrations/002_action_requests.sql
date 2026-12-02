-- 002_action_requests.sql: Interactive Qwen Advisor & Permission Requests
CREATE TABLE IF NOT EXISTS action_requests (
    id TEXT PRIMARY KEY,
    execution_id TEXT NOT NULL,
    automation_id TEXT NOT NULL,
    title TEXT NOT NULL,
    qwen_diagnosis TEXT NOT NULL,
    options_json TEXT NOT NULL DEFAULT '["Retry", "Resume from checkpoint", "Dismiss"]',
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'approved', 'rejected')),
    chosen_option TEXT,
    user_reply TEXT,
    created_at TEXT NOT NULL,
    resolved_at TEXT,
    FOREIGN KEY (execution_id) REFERENCES executions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_actions_status ON action_requests(status, created_at DESC);
