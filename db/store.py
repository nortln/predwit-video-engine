"""
SQLite persistence layer for Predwit Viral Content Engine.
Tracks jobs, deduplication keys, scripts, compliance decisions, rendered videos,
analytics metrics, learned performance weights, and runtime configuration.
"""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
import config


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class EngineStore:
    """Thread-safe SQLite store for job state, review queue, config, and analytics."""

    def __init__(self, db_path: Path | str | None = None):
        self.db_path = Path(db_path or config.DB_PATH)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS video_jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_key TEXT UNIQUE NOT NULL,
                    run_date TEXT NOT NULL,
                    format_type TEXT NOT NULL,
                    sport TEXT NOT NULL,
                    title TEXT NOT NULL,
                    score REAL NOT NULL DEFAULT 0.0,
                    status TEXT NOT NULL DEFAULT 'DISCOVERED',
                    review_status TEXT NOT NULL DEFAULT 'PENDING',
                    source_payload_json TEXT NOT NULL,
                    script_json TEXT,
                    fact_report_json TEXT,
                    compliance_json TEXT,
                    narration_path TEXT,
                    audio_mix_path TEXT,
                    video_tiktok_path TEXT,
                    video_shorts_path TEXT,
                    tiktok_publish_status TEXT NOT NULL DEFAULT 'UNPUBLISHED',
                    tiktok_publish_id TEXT,
                    duration_sec REAL,
                    metadata_json TEXT,
                    error_message TEXT,
                    retry_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_jobs_run_date ON video_jobs(run_date);
                CREATE INDEX IF NOT EXISTS idx_jobs_status ON video_jobs(status);
                CREATE INDEX IF NOT EXISTS idx_jobs_review ON video_jobs(review_status);

                CREATE TABLE IF NOT EXISTS job_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id INTEGER,
                    level TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    message TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS video_analytics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id INTEGER NOT NULL,
                    platform TEXT NOT NULL,
                    recorded_date TEXT NOT NULL,
                    views INTEGER NOT NULL DEFAULT 0,
                    avg_watch_duration REAL NOT NULL DEFAULT 0.0,
                    retention_pct REAL NOT NULL DEFAULT 0.0,
                    completion_rate REAL NOT NULL DEFAULT 0.0,
                    likes INTEGER NOT NULL DEFAULT 0,
                    comments INTEGER NOT NULL DEFAULT 0,
                    shares INTEGER NOT NULL DEFAULT 0,
                    saves INTEGER NOT NULL DEFAULT 0,
                    new_followers INTEGER NOT NULL DEFAULT 0,
                    engagement_rate REAL NOT NULL DEFAULT 0.0,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(job_id) REFERENCES video_jobs(id)
                );

                CREATE TABLE IF NOT EXISTS engine_settings (
                    key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )
            # Migrate existing DBs if tiktok_publish_* columns are absent
            cols = {r["name"] for r in conn.execute("PRAGMA table_info(video_jobs)").fetchall()}
            if "tiktok_publish_status" not in cols:
                conn.execute("ALTER TABLE video_jobs ADD COLUMN tiktok_publish_status TEXT NOT NULL DEFAULT 'UNPUBLISHED'")
            if "tiktok_publish_id" not in cols:
                conn.execute("ALTER TABLE video_jobs ADD COLUMN tiktok_publish_id TEXT")

            # Seed default settings if missing
            defaults = {
                "daily_limit": config.DAILY_GENERATION_LIMIT,
                "enabled_sports": config.ENABLED_SPORTS,
                "enabled_formats": config.ENABLED_FORMATS,
                "auto_publish_tiktok": False,
                "tiktok_publish_mode": config.TIKTOK_DEFAULT_PUBLISH_MODE,
                "tiktok_privacy_level": "PUBLIC_TO_EVERYONE",
                "active_templates": {
                    "sports_intelligence": True,
                    "statistical_discovery": True,
                    "sports_storytelling": True,
                    "product_demo": True,
                    "daily_briefing": True,
                },
            }
            now = _utc_now()
            for k, v in defaults.items():
                conn.execute(
                    "INSERT OR IGNORE INTO engine_settings (key, value_json, updated_at) VALUES (?, ?, ?)",
                    (k, json.dumps(v), now),
                )

    def log(self, stage: str, message: str, level: str = "INFO", job_id: Optional[int] = None) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO job_logs (job_id, level, stage, message, created_at) VALUES (?, ?, ?, ?, ?)",
                (job_id, level, stage, message, _utc_now()),
            )

    def get_setting(self, key: str, default: Any = None) -> Any:
        with self._conn() as conn:
            row = conn.execute("SELECT value_json FROM engine_settings WHERE key = ?", (key,)).fetchone()
            return json.loads(row["value_json"]) if row else default

    def set_setting(self, key: str, value: Any) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO engine_settings (key, value_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json, updated_at = excluded.updated_at
                """,
                (key, json.dumps(value), _utc_now()),
            )

    def get_all_settings(self) -> dict[str, Any]:
        with self._conn() as conn:
            rows = conn.execute("SELECT key, value_json FROM engine_settings").fetchall()
            return {r["key"]: json.loads(r["value_json"]) for r in rows}

    def job_exists(self, job_key: str) -> bool:
        with self._conn() as conn:
            row = conn.execute("SELECT 1 FROM video_jobs WHERE job_key = ?", (job_key,)).fetchone()
            return row is not None

    def create_job(
        self,
        job_key: str,
        run_date: str,
        format_type: str,
        sport: str,
        title: str,
        score: float,
        source_payload: dict[str, Any],
    ) -> int:
        now = _utc_now()
        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO video_jobs (
                    job_key, run_date, format_type, sport, title, score,
                    status, review_status, source_payload_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'DISCOVERED', 'PENDING', ?, ?, ?)
                """,
                (job_key, run_date, format_type, sport, title, score, json.dumps(source_payload), now, now),
            )
            return int(cur.lastrowid)

    def update_job(self, job_id: int, **fields: Any) -> None:
        if not fields:
            return
        json_cols = {"source_payload", "script", "fact_report", "compliance", "metadata"}
        updates = []
        values = []
        for k, v in fields.items():
            col = f"{k}_json" if k in json_cols else k
            val = json.dumps(v) if k in json_cols and v is not None else v
            updates.append(f"{col} = ?")
            values.append(val)
        updates.append("updated_at = ?")
        values.append(_utc_now())
        values.append(job_id)
        with self._conn() as conn:
            conn.execute(f"UPDATE video_jobs SET {', '.join(updates)} WHERE id = ?", values)

    def get_job(self, job_id: int) -> Optional[dict[str, Any]]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM video_jobs WHERE id = ?", (job_id,)).fetchone()
            return self._row_to_dict(row) if row else None

    def list_jobs(
        self,
        run_date: Optional[str] = None,
        status: Optional[str] = None,
        review_status: Optional[str] = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        clauses = []
        params: list[Any] = []
        if run_date:
            clauses.append("run_date = ?")
            params.append(run_date)
        if status:
            clauses.append("status = ?")
            params.append(status)
        if review_status:
            clauses.append("review_status = ?")
            params.append(review_status)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        with self._conn() as conn:
            rows = conn.execute(
                f"SELECT * FROM video_jobs {where} ORDER BY created_at DESC LIMIT ?",
                params,
            ).fetchall()
            return [self._row_to_dict(r) for r in rows]

    def get_resumable_jobs(self, max_retries: int = 3) -> list[dict[str, Any]]:
        """Jobs that started or failed mid-pipeline and can be resumed."""
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT * FROM video_jobs
                WHERE status IN ('DISCOVERED', 'SCRIPTED', 'VERIFIED', 'NARRATED', 'RENDERED', 'FAILED')
                  AND retry_count < ?
                ORDER BY created_at ASC
                """,
                (max_retries,),
            ).fetchall()
            return [self._row_to_dict(r) for r in rows]

    def count_jobs_for_date(self, run_date: str) -> int:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS c FROM video_jobs WHERE run_date = ? AND status != 'REJECTED_COMPLIANCE'",
                (run_date,),
            ).fetchone()
            return int(row["c"]) if row else 0

    def get_recent_formats(self, limit: int = 10) -> list[str]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT format_type FROM video_jobs ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [r["format_type"] for r in rows]

    def list_logs(self, limit: int = 150, level: Optional[str] = None) -> list[dict[str, Any]]:
        where = "WHERE level = ?" if level else ""
        params = [level, limit] if level else [limit]
        with self._conn() as conn:
            rows = conn.execute(
                f"SELECT * FROM job_logs {where} ORDER BY id DESC LIMIT ?",
                params,
            ).fetchall()
            return [dict(r) for r in rows]

    def record_analytics(self, job_id: int, platform: str, metrics: dict[str, Any]) -> int:
        views = int(metrics.get("views", 0))
        likes = int(metrics.get("likes", 0))
        comments = int(metrics.get("comments", 0))
        shares = int(metrics.get("shares", 0))
        saves = int(metrics.get("saves", 0))
        eng_rate = round(((likes + comments + shares + saves) / views * 100.0), 2) if views > 0 else 0.0
        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO video_analytics (
                    job_id, platform, recorded_date, views, avg_watch_duration,
                    retention_pct, completion_rate, likes, comments, shares,
                    saves, new_followers, engagement_rate, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job_id,
                    platform,
                    metrics.get("recorded_date", datetime.now(timezone.utc).strftime("%Y-%m-%d")),
                    views,
                    float(metrics.get("avg_watch_duration", 0.0)),
                    float(metrics.get("retention_pct", 0.0)),
                    float(metrics.get("completion_rate", 0.0)),
                    likes,
                    comments,
                    shares,
                    saves,
                    int(metrics.get("new_followers", 0)),
                    float(metrics.get("engagement_rate", eng_rate)),
                    _utc_now(),
                ),
            )
            return int(cur.lastrowid)

    def list_analytics(self, limit: int = 200) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT a.*, j.title, j.format_type, j.sport, j.duration_sec, j.script_json
                FROM video_analytics a
                JOIN video_jobs j ON a.job_id = j.id
                ORDER BY a.created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                if d.get("script_json"):
                    try:
                        d["script"] = json.loads(d.pop("script_json"))
                    except Exception:
                        d["script"] = None
                out.append(d)
            return out

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        for prefix in ("source_payload", "script", "fact_report", "compliance", "metadata"):
            raw = d.pop(f"{prefix}_json", None)
            if raw:
                try:
                    d[prefix] = json.loads(raw)
                except Exception:
                    d[prefix] = None
            else:
                d[prefix] = None
        return d
