-- AirSense AI database schema (SQLite)

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS uploaded_datasets (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    filename    TEXT NOT NULL,
    filepath    TEXT NOT NULL,
    num_rows    INTEGER,
    num_cols    INTEGER,
    columns     TEXT,
    uploaded_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS pollution_records (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_id  INTEGER REFERENCES uploaded_datasets(id) ON DELETE CASCADE,
    city        TEXT,
    timestamp   TEXT,
    pm25        REAL,
    pm10        REAL,
    no2         REAL,
    so2         REAL,
    co          REAL,
    o3          REAL,
    temperature REAL,
    humidity    REAL,
    aqi         REAL
);

CREATE TABLE IF NOT EXISTS prediction_history (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    city         TEXT,
    input_json   TEXT NOT NULL,
    predicted_aqi REAL NOT NULL,
    category     TEXT NOT NULL,
    horizon      TEXT NOT NULL DEFAULT 'next_day',
    model_name   TEXT,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS reports (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    report_type TEXT NOT NULL,
    period      TEXT,
    filepath    TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Indexes for the per-user lookups used on every authenticated page.
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_datasets_user ON uploaded_datasets(user_id);
CREATE INDEX IF NOT EXISTS idx_pollution_dataset ON pollution_records(dataset_id);
CREATE INDEX IF NOT EXISTS idx_history_user ON prediction_history(user_id);
CREATE INDEX IF NOT EXISTS idx_reports_user ON reports(user_id);
