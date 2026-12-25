import os
import sqlite3
from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime, timezone
from app.config import settings

# Normalize Render/Heroku postgres:// URLs for SQLAlchemy 2.0
db_url = settings.DATABASE_URL
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)

# Connection arguments: SQLite concurrency vs PostgreSQL pooling
is_sqlite = db_url.startswith("sqlite")
connect_args = {"check_same_thread": False, "timeout": 30} if is_sqlite else {"connect_timeout": 5}
engine_kwargs = {"connect_args": connect_args, "echo": False}
if not is_sqlite:
    engine_kwargs.update({"pool_pre_ping": True, "pool_size": 10, "max_overflow": 20})

engine = create_engine(db_url, **engine_kwargs)

if is_sqlite:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA synchronous=NORMAL;")
        cursor.execute("PRAGMA busy_timeout=5000;")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def _sqlite_db_path() -> Path | None:
    if not is_sqlite or ":memory:" in settings.DATABASE_URL:
        return None
    raw = settings.DATABASE_URL.replace("sqlite:///", "", 1)
    return Path(raw).resolve()


def backup_sqlite_db(reason: str = "manual", max_backups: int = 5) -> str | None:
    """Create a consistent SQLite online backup (safe in WAL mode) and prune old backups."""
    db_path = _sqlite_db_path()
    if not db_path or not db_path.exists():
        return None
    backup_dir = db_path.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"{db_path.stem}_{reason}_{ts}.db"

    src = sqlite3.connect(str(db_path))
    dst = sqlite3.connect(str(backup_path))
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()

    backups = sorted(backup_dir.glob(f"{db_path.stem}_*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in backups[max_backups:]:
        try:
            old.unlink()
        except OSError:
            pass
    return str(backup_path)


def list_sqlite_backups() -> list[dict]:
    db_path = _sqlite_db_path()
    if not db_path:
        return []
    backup_dir = db_path.parent / "backups"
    if not backup_dir.exists():
        return []
    backups = sorted(backup_dir.glob(f"{db_path.stem}_*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    return [
        {
            "filename": p.name,
            "size_kb": round(p.stat().st_size / 1024, 1),
            "created_at": datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc).isoformat(),
        }
        for p in backups
    ]


def restore_sqlite_backup(filename: str) -> bool:
    """Restore a named SQLite backup safely using SQLite's online backup API."""
    db_path = _sqlite_db_path()
    if not db_path:
        return False
    backup_dir = db_path.parent / "backups"
    target = (backup_dir / filename).resolve()
    if target.parent != backup_dir.resolve() or not target.exists():
        return False

    engine.dispose()
    src = sqlite3.connect(str(target))
    dst = sqlite3.connect(str(db_path))
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    return True


def init_db():
    from app import models # noqa: F401
    if is_sqlite:
        backup_sqlite_db(reason="pre_init")
    Base.metadata.create_all(bind=engine)

    # Safe evolution and NULL-timestamp backfill for SQLite columns
    if settings.DATABASE_URL.startswith("sqlite"):
        try:
            with engine.connect() as conn:
                res = conn.exec_driver_sql("PRAGMA table_info(organizations)")
                existing_cols = [row[1] for row in res.fetchall()]
                new_cols = {
                    "annual_slots": "TEXT DEFAULT '10-15'",
                    "competition_level": "TEXT DEFAULT 'Medium'",
                    "target_contributions_required": "INTEGER DEFAULT 3",
                    "contribution_breakdown": "TEXT DEFAULT '1 starter bug fix + 1 subsystem PR + 1 proposal draft'",
                    "portfolio_role": "TEXT DEFAULT 'Primary Target'",
                    "acceptance_probability_rating": "TEXT DEFAULT 'Very High'"
                }
                for col, col_type in new_cols.items():
                    if col not in existing_cols:
                        conn.exec_driver_sql(f"ALTER TABLE organizations ADD COLUMN {col} {col_type}")

                res_c = conn.exec_driver_sql("PRAGMA table_info(contributions)")
                existing_c_cols = [row[1] for row in res_c.fetchall()]
                if "learning_breakdown" not in existing_c_cols:
                    conn.exec_driver_sql("ALTER TABLE contributions ADD COLUMN learning_breakdown TEXT")

                res_u = conn.exec_driver_sql("PRAGMA table_info(users)")
                existing_u_cols = [row[1] for row in res_u.fetchall()]
                new_u_cols = {
                    "password_hash": "VARCHAR(255)",
                    "is_admin": "BOOLEAN NOT NULL DEFAULT 0",
                    "github_token": "VARCHAR(255)",
                    "gemini_api_key": "VARCHAR(255)",
                    "last_login_at": "DATETIME",
                    "last_github_sync_at": "DATETIME",
                    "onboarding_completed": "BOOLEAN NOT NULL DEFAULT 0",
                    "preferred_languages": "TEXT DEFAULT '[]'",
                    "target_domains": "TEXT DEFAULT '[]'",
                    "gsoc_goal": "VARCHAR(255) DEFAULT 'GSoC 2027 Contributor'",
                    "weekly_hours": "INTEGER DEFAULT 10",
                    "experience_level": "VARCHAR(100) DEFAULT 'Intermediate'",
                }
                for col, col_type in new_u_cols.items():
                    if col not in existing_u_cols:
                        conn.exec_driver_sql(f"ALTER TABLE users ADD COLUMN {col} {col_type}")

                # Ensure only the configured admin email has is_admin=1
                admin_email = settings.ADMIN_EMAIL.strip().lower()
                conn.exec_driver_sql("UPDATE users SET is_admin = 0")
                conn.exec_driver_sql("UPDATE users SET is_admin = 1 WHERE lower(email) = :admin_email", {"admin_email": admin_email})

                now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                for tbl in ("organizations", "contributions"):
                    conn.exec_driver_sql(f"UPDATE {tbl} SET created_at = :now WHERE created_at IS NULL", {"now": now_str})
                    conn.exec_driver_sql(f"UPDATE {tbl} SET updated_at = :now WHERE updated_at IS NULL", {"now": now_str})
                conn.exec_driver_sql("UPDATE contributions SET recurring_weaknesses_identified = '[]' WHERE recurring_weaknesses_identified IS NULL")

                conn.commit()
        except Exception as e:
            print(f"[DB Evolution Notice] {e}")
    else:
        # Safe idempotent column evolution for PostgreSQL deployments
        try:
            with engine.connect() as conn:
                pg_org_cols = {
                    "annual_slots": "TEXT DEFAULT '10-15'",
                    "competition_level": "TEXT DEFAULT 'Medium'",
                    "target_contributions_required": "INTEGER DEFAULT 3",
                    "contribution_breakdown": "TEXT DEFAULT '1 starter bug fix + 1 subsystem PR + 1 proposal draft'",
                    "portfolio_role": "TEXT DEFAULT 'Primary Target'",
                    "acceptance_probability_rating": "TEXT DEFAULT 'Very High'",
                }
                for col, col_type in pg_org_cols.items():
                    conn.exec_driver_sql(f"ALTER TABLE organizations ADD COLUMN IF NOT EXISTS {col} {col_type}")

                conn.exec_driver_sql("ALTER TABLE contributions ADD COLUMN IF NOT EXISTS learning_breakdown TEXT")

                pg_user_cols = {
                    "password_hash": "VARCHAR(255)",
                    "is_admin": "BOOLEAN NOT NULL DEFAULT FALSE",
                    "github_token": "VARCHAR(255)",
                    "gemini_api_key": "VARCHAR(255)",
                    "last_login_at": "TIMESTAMP",
                    "last_github_sync_at": "TIMESTAMP",
                    "onboarding_completed": "BOOLEAN NOT NULL DEFAULT FALSE",
                    "preferred_languages": "TEXT DEFAULT '[]'",
                    "target_domains": "TEXT DEFAULT '[]'",
                    "gsoc_goal": "VARCHAR(255) DEFAULT 'GSoC 2027 Contributor'",
                    "weekly_hours": "INTEGER DEFAULT 10",
                    "experience_level": "VARCHAR(100) DEFAULT 'Intermediate'",
                }
                for col, col_type in pg_user_cols.items():
                    conn.exec_driver_sql(f"ALTER TABLE users ADD COLUMN IF NOT EXISTS {col} {col_type}")
                admin_email = settings.ADMIN_EMAIL.strip().lower()
                conn.exec_driver_sql("UPDATE users SET is_admin = FALSE")
                conn.exec_driver_sql("UPDATE users SET is_admin = TRUE WHERE lower(email) = :admin_email", {"admin_email": admin_email})
                conn.commit()
        except Exception as e:
            print(f"[PG DB Evolution Notice] {e}")
