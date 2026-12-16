import pytest
import config
import auth_db
import mysql.connector as mysql


@pytest.mark.parametrize("email, username", list(zip()))
def test_register_user_info():
    auth_db.register_user_info(email, username)

