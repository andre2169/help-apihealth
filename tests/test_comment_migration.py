from pathlib import Path
import importlib.util
from io import StringIO

from alembic import command
from alembic.config import Config
import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

from app.db import session


OLD_HEAD = "j0k1l2m3n4o5"
NEW_HEAD = "k1l2m3n4o5p6"


def test_comment_migration_compiles_for_postgresql_without_connecting():
    path = Path(__file__).resolve().parents[1] / "alembic/versions/k1l2m3n4o5p6_comment_mutations.py"
    spec = importlib.util.spec_from_file_location("comment_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    output = StringIO()
    context = MigrationContext.configure(
        dialect_name="postgresql", opts={"as_sql": True, "output_buffer": output},
    )
    with Operations.context(context):
        migration.upgrade()
    sql = output.getvalue()
    assert "ALTER TABLE comments ADD COLUMN version INTEGER" in sql
    assert "DEFAULT '1' NOT NULL" in sql
    assert sql.count("TIMESTAMP WITH TIME ZONE") == 2
    assert "FOREIGN KEY(deleted_by_id) REFERENCES users (id) ON DELETE SET NULL" in sql
    assert "CHECK (version >= 1)" in sql
    assert "DROP TABLE" not in sql and "CREATE TABLE" not in sql


def test_upgrade_from_old_head_preserves_comment_and_enforces_defaults(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    engine = sa.create_engine("sqlite:///" + (tmp_path / "comment-migration.db").as_posix())
    monkeypatch.setattr(session, "engine", engine)
    config = Config(str(root / "alembic.ini"))
    config.set_main_option("script_location", str(root / "alembic"))
    try:
        command.upgrade(config, OLD_HEAD)
        with engine.begin() as connection:
            connection.exec_driver_sql("INSERT INTO users (id, name, email, password_hash, role) VALUES (1, 'Autor', 'migration@example.com', 'not-a-secret', 'user')")
            connection.exec_driver_sql("INSERT INTO tickets (id, title, description, status, user_id) VALUES (1, 'Existente', 'Preservado', 'open', 1)")
            connection.exec_driver_sql("INSERT INTO comments (id, ticket_id, user_id, content, created_at) VALUES (1, 1, 1, 'Conteudo preservado', '2026-01-01 12:00:00')")
            assert connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one() == OLD_HEAD
        command.upgrade(config, NEW_HEAD)
        with engine.begin() as connection:
            assert connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one() == NEW_HEAD
            row = connection.exec_driver_sql("SELECT * FROM comments WHERE id=1").mappings().one()
            assert row["content"] == "Conteudo preservado" and row["user_id"] == 1 and row["ticket_id"] == 1
            assert row["created_at"] == "2026-01-01 12:00:00" and row["version"] == 1
            assert row["edited_at"] is None and row["deleted_at"] is None and row["deleted_by_id"] is None
            columns = {col["name"]: col for col in sa.inspect(connection).get_columns("comments")}
            assert not columns["version"]["nullable"] and columns["version"]["default"] is not None
            fk = next(fk for fk in sa.inspect(connection).get_foreign_keys("comments") if fk["constrained_columns"] == ["deleted_by_id"])
            assert fk["referred_table"] == "users" and fk["options"]["ondelete"] == "SET NULL"
            connection.exec_driver_sql("INSERT INTO comments (id, ticket_id, user_id, content) VALUES (2, 1, 1, 'Novo')")
            assert connection.exec_driver_sql("SELECT version FROM comments WHERE id=2").scalar_one() == 1
        command.downgrade(config, OLD_HEAD)
        with engine.connect() as connection:
            assert "version" not in {col["name"] for col in sa.inspect(connection).get_columns("comments")}
            assert connection.exec_driver_sql("SELECT content FROM comments WHERE id=1").scalar_one() == "Conteudo preservado"
        command.upgrade(config, NEW_HEAD)
        with engine.connect() as connection:
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            with pytest.raises(sa.exc.IntegrityError):
                connection.exec_driver_sql("UPDATE comments SET version=0 WHERE id=1")
            connection.rollback()
            with pytest.raises(sa.exc.IntegrityError):
                connection.exec_driver_sql("UPDATE comments SET deleted_by_id=999 WHERE id=1")
    finally:
        engine.dispose()
