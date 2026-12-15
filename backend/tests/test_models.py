
import pytest
from sqlalchemy import inspect, UniqueConstraint, CheckConstraint

from app.database import Base, engine
import app.models


TABLE_NAMES = [
    "monitoring_sessions",
    "posture_summaries",
    "warning_summaries",
    "ai_recommendations",
]


@pytest.mark.parametrize("table_name", TABLE_NAMES)
def test_table_structure(table_name):
    inspector = inspect(engine)
    model = Base.metadata.tables[table_name]

    assert inspector.has_table(table_name, schema="public")

    db_columns = {
        column["name"]: column
        for column in inspector.get_columns(
            table_name, schema="public"
        )
    }

    assert set(model.columns.keys()) == set(db_columns)

    for column in model.columns:
        actual = db_columns[column.name]

        assert column.nullable == actual["nullable"]

        assert column.type.compile(
            dialect=engine.dialect
        ) == actual["type"].compile(
            dialect=engine.dialect
        )


@pytest.mark.parametrize("table_name", TABLE_NAMES)
def test_table_constraints(table_name):
    inspector = inspect(engine)
    model = Base.metadata.tables[table_name]

    db_pk = inspector.get_pk_constraint(
        table_name, schema="public"
    )

    assert set(model.primary_key.columns.keys()) == set(
        db_pk["constrained_columns"]
    )

    model_fk = {
        (fk.parent.name, fk.target_fullname)
        for fk in model.foreign_keys
    }

    db_fk = {
        (local, f"{fk['referred_table']}.{remote}")
        for fk in inspector.get_foreign_keys(
            table_name, schema="public"
        )
        for local, remote in zip(
            fk["constrained_columns"],
            fk["referred_columns"],
        )
    }

    assert model_fk == db_fk

    model_unique = {
        tuple(c.columns.keys())
        for c in model.constraints
        if isinstance(c, UniqueConstraint)
    }

    db_unique = {
        tuple(c["column_names"])
        for c in inspector.get_unique_constraints(
            table_name, schema="public"
        )
    }

    assert model_unique == db_unique

    model_checks = {
        c.name
        for c in model.constraints
        if isinstance(c, CheckConstraint)
    }

    db_checks = {
        c["name"]
        for c in inspector.get_check_constraints(
            table_name, schema="public"
        )
    }

    assert model_checks == db_checks


def test_total_models_and_columns():
    assert set(Base.metadata.tables) == set(TABLE_NAMES)

    total_columns = sum(
        len(table.columns)
        for table in Base.metadata.tables.values()
    )

    assert total_columns == 19


def test_session_index():
    inspector = inspect(engine)

    indexes = inspector.get_indexes(
        "monitoring_sessions", schema="public"
    )

    assert any(
        index["name"] == "idx_sessions_device_started"
        and index["column_names"] == [
            "device_id", "started_at"
        ]
        for index in indexes
    )
