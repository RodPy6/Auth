import set_up
import auth_db

EXPECTED_TABLES = {
    "users",
    "tokens",
    "rate_limiting",
    "credentials",
    "incomplete_deletions",
}


def test_create_tables():
    assert set_up.create_tables() is True
    with auth_db.get_data_base() as cursor:
        cursor.execute("SHOW TABLES")
        result = cursor.fetchall()
        existing_tables = {table[0] for table in result}
        assert EXPECTED_TABLES <= existing_tables


