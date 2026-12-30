from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import graphene

from ..sql.tracking import NormalCursorWrapper
from ..types import DjangoDebug


@pytest.mark.parametrize(
    ("statement", "is_select"),
    [("  SELECT 1", True), ("UPDATE reporter SET name = 'Ada'", False)],
)
def test_records_composed_sql_query(statement, is_select):
    sql = pytest.importorskip("psycopg2.sql")
    query = sql.Composed([sql.SQL(statement)])
    cursor = Mock()
    db = Mock(connection=object())
    db.ops.last_executed_query.return_value = statement
    logger = SimpleNamespace(object=SimpleNamespace(sql=[]))
    wrapper = NormalCursorWrapper(cursor, db, logger)

    wrapper.execute(query)

    cursor.execute.assert_called_once_with(query, None)
    (recorded_query,) = logger.object.sql
    assert recorded_query.sql == statement
    assert recorded_query.raw_sql == statement
    assert recorded_query.is_select is is_select


@pytest.mark.parametrize(
    ("executed_sql", "expected_sql", "expected_raw_sql", "expected_is_select"),
    [
        (
            'SELECT "name" FROM "reporter"',
            'SELECT "name" FROM "reporter"',
            'SELECT "name" FROM "reporter"',
            True,
        ),
        (
            b'SELECT "name" FROM "reporter"',
            'SELECT "name" FROM "reporter"',
            'SELECT "name" FROM "reporter"',
            True,
        ),
        (None, None, "", False),
    ],
)
def test_resolves_composed_sql_through_debug_schema(
    executed_sql, expected_sql, expected_raw_sql, expected_is_select
):
    sql = pytest.importorskip("psycopg2.sql")
    query = sql.SQL("SELECT {} FROM {}").format(
        sql.Identifier("name"), sql.Identifier("reporter")
    )
    cursor = Mock()
    db = Mock(connection=object())
    db.ops.last_executed_query.return_value = executed_sql
    logger = SimpleNamespace(object=DjangoDebug(sql=[], exceptions=[]))
    wrapper = NormalCursorWrapper(cursor, db, logger)

    wrapper.execute(query)

    class Query(graphene.ObjectType):
        debug = graphene.Field(DjangoDebug, name="_debug")

        def resolve_debug(self, info):
            return logger.object

    schema = graphene.Schema(query=Query)
    result = schema.execute(
        """
        query {
          _debug {
            sql {
              sql
              rawSql
              isSelect
            }
          }
        }
        """
    )

    assert not result.errors
    assert result.data == {
        "_debug": {
            "sql": [
                {
                    "sql": expected_sql,
                    "rawSql": expected_raw_sql,
                    "isSelect": expected_is_select,
                }
            ]
        }
    }
