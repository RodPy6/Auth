import os
import pytest
import secrets
from cryptography.fernet import Fernet

TEST_ENV = {
    "DB_HOST": "localhost",
    "DB_USER": "test_auth_user",
    "DB_PASSWORD": "test6",
    "DB_NAME": "test_auth_db",
    "CENTRAL_DB_HOST": "localhost",
    "CENTRAL_DB_NAME": "test_auth_db",
    "URL_DB_USER": "test_auth_user",
    "URL_DB_NAME": "test_auth_db",
    "CHATBOT_DB_PATH": "/tmp/test_chatbot.db",

    "NIKIFOROS_EMAIL": "test@example.com",
    "NIKIFOROS_EMAIL_PASSWORD": "real-password",
    "PERSONAL_EMAIL": "test-personal@example.com",

    "GITHUB": "https://github.com/example",
    "SESSION_COOKIE_DOMAIN": "localhost",

    "NIKIFOROS_FERNET_KEY": Fernet.generate_key().decode(),
    "NIKIFOROS_EMAIL_HMAC_KEY": secrets.token_hex(32),
    "NIKIFOROS_TOKEN_HMAC_KEY": secrets.token_hex(32),
    "FLASK_SECRET_KEY": secrets.token_hex(32),

    "CHATBOT_URL": "http://localhost:5001",
    "URL_SHORTENER_URL": "http://localhost:5002",

    "TURNSTILE_SECRET_KEY": "1x0000000000000000000000000000000AA",
    "TURNSTILE_PUBLIC_KEY": "1x00000000000000000000AA",
}
os.environ.update(TEST_ENV)

import set_up


@pytest.fixture(scope="session", autouse=True)
def create_test_db():
    with set_up.get_data_base() as cursor:
        cursor.execute('SELECT DATABASE()')
        assert "test" in cursor.fetchone()[0], "Caution! Connected database is not for testing."
    set_up.create_tables()
    yield


@pytest.fixture(autouse=True)
def cleanup_test_db():
    yield
    with set_up.get_data_base() as cursor:
        cursor.execute('DELETE FROM users')
        cursor.execute('DELETE FROM tokens')
        cursor.execute('DELETE FROM rate_limiting')
        cursor.execute('DELETE FROM credentials')
        cursor.execute('DELETE FROM incomplete_deletions')
