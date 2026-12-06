"""Additive migrations; legacy results remain available for review."""
ADDITIONS = {
 'prospect_sources': {'requested_url': "TEXT NOT NULL DEFAULT ''", 'access_status': 'INTEGER'},
 'pipeline_runs': {'context_hash': "TEXT NOT NULL DEFAULT ''", 'source_hash': "TEXT NOT NULL DEFAULT ''", 'icp_id': 'INTEGER'},
 'task_queue': {'next_attempt_at': 'TEXT'},
 'products': {'company_info': "TEXT NOT NULL DEFAULT ''"},
 'prospects': {
     'review_status': "TEXT NOT NULL DEFAULT 'new' CHECK (review_status IN ('new', 'reviewing', 'shortlisted', 'passed'))",
     'review_notes': "TEXT NOT NULL DEFAULT ''",
     'review_updated_at': 'TEXT',
 },
 'business_profiles': {'context_hash': "TEXT NOT NULL DEFAULT ''"},
 'icps': {'context_hash': "TEXT NOT NULL DEFAULT ''", 'profile_id': 'INTEGER'},
 'signals': {'relevance': "TEXT NOT NULL DEFAULT ''", 'source_hash': "TEXT NOT NULL DEFAULT ''", 'source_ref': "TEXT NOT NULL DEFAULT ''", 'observed_at': 'TEXT', 'icp_id': 'INTEGER', 'active': 'INTEGER NOT NULL DEFAULT 1'},
 'prospect_research': {'source_hash': "TEXT NOT NULL DEFAULT ''", 'icp_id': 'INTEGER'},
 'problem_statements': {'source_hash': "TEXT NOT NULL DEFAULT ''", 'icp_id': 'INTEGER', 'evidence_status': "TEXT NOT NULL DEFAULT 'unknown'"},
 'emails': {'source_hash': "TEXT NOT NULL DEFAULT ''", 'icp_id': 'INTEGER', 'rationale': "TEXT NOT NULL DEFAULT ''", 'evidence_json': "TEXT NOT NULL DEFAULT '[]'", 'original_id': 'INTEGER', 'evidence_status': "TEXT NOT NULL DEFAULT 'unknown'"},
 'replies': {'reasoning': "TEXT NOT NULL DEFAULT ''", 'evidence_excerpt': "TEXT NOT NULL DEFAULT ''"},
 'scores': {'icp_id': 'INTEGER', 'source_hash': "TEXT NOT NULL DEFAULT ''"},
}

def apply(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS prospect_sources (
        id INTEGER PRIMARY KEY, prospect_id INTEGER NOT NULL REFERENCES prospects(id) ON DELETE CASCADE,
        source_ref TEXT NOT NULL DEFAULT '', content_hash TEXT NOT NULL, content TEXT NOT NULL,
        method TEXT NOT NULL, created_at TEXT NOT NULL)""")
    for table, columns in ADDITIONS.items():
        existing = {row[1] for row in conn.execute(f'PRAGMA table_info({table})')}
        for name, definition in columns.items():
            if name not in existing:
                conn.execute(f'ALTER TABLE {table} ADD COLUMN {name} {definition}')
    conn.execute('''CREATE TABLE IF NOT EXISTS prospect_sources (
        id INTEGER PRIMARY KEY, prospect_id INTEGER NOT NULL REFERENCES prospects(id) ON DELETE CASCADE,
        source_ref TEXT NOT NULL DEFAULT '', content_hash TEXT NOT NULL, content TEXT NOT NULL,
        method TEXT NOT NULL, created_at TEXT NOT NULL)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS contact_suppressions (
        email TEXT PRIMARY KEY COLLATE NOCASE, created_at TEXT NOT NULL, reason TEXT NOT NULL)''')
    conn.commit()
