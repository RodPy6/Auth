import bcrypt
import sqlite3
import security
from datetime import datetime
from contextlib import contextmanager

import sys
sys.path.append(f"/home/ego/PersonalAI")
import chatbot_db as chatbot_db


@contextmanager
def get_database():
    connection = sqlite3.connect(f"/home/ego/Auth/AuthDataBase", check_same_thread=False)
    cursor = connection.cursor()

    cursor.execute("""PRAGMA foreign_keys=ON;""")

    try:
        yield cursor
    finally:
        connection.commit()
        connection.close()


def create_database():

    with get_database() as cursor:
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS email_verification_table(
        email_address_to_verify     TEXT,
        verification_token          TEXT,
        token_creation              TEXT
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS auth_data_table(
        user_id                 INTEGER PRIMARY KEY AUTOINCREMENT,
        users_email             TEXT UNIQUE,
        username                TEXT UNIQUE,
        password_hash           TEXT,
        registration_date           TEXT
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS failed_log_in_attempts_table(
        username_or_email_address       TEXT,
        count                           INTEGER,
        blocked_until                   TEXT 
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS account_recovery_table(
        token_id                    INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id                     INTEGER,
        hashed_recovery_key         TEXT,
        expires_at                  TEXT,
        status                      INTEGER DEFAULT 0,
        FOREIGN KEY(user_id) REFERENCES auth_data_table(user_id) ON DELETE CASCADE
        )
        """)


def fetch_all_email_addresses():
    with get_database() as cursor:

        cursor.execute("""
        SELECT users_email FROM auth_data_table
        """)

        results = cursor.fetchall()
    if not results:
        return None
    return [result[0] for result in results]


def fetch_all_usernames():
    with get_database() as cursor:

        cursor.execute("""
        SELECT username FROM auth_data_table
        """)

        results = cursor.fetchall()
    if not results:
        return None
    return [result[0] for result in results]


def save_verification_token(email_address_to_verify, verification_token, token_creation):
    email_hash = security.hash_email(verified_email_address)
    clear_used_token(email_hash)
    if not isinstance(verification_token, str):
        verification_token = str(verification_token)
    if not isinstance(token_creation, str):
        token_creation = token_creation.strftime("%d-%m-%Y %H:%M:%S")
    with get_database() as cursor:

        cursor.execute("""
        INSERT INTO email_verification_table (email_address_to_verify, verification_token, token_creation)
        VALUES(?, ?, ?)
        """, (email_address_to_verify, verification_token, token_creation))

    return True


def fetch_email_verification_token_and_creation_time(email_address_to_verify):
    with get_database() as cursor:

        cursor.execute("""
        SELECT verification_token, token_creation FROM email_verification_table WHERE email_address_to_verify = ?
        """, (email_address_to_verify, ))

        results = cursor.fetchone()
    if not results:
        return None
    return security.decrypt_info(results)


def clear_used_token(email_hash):
    with get_database() as cursor:

        cursor.execute("""
        DELETE FROM email_verification_table WHERE email_address_to_verify = ?
        """, (email_hash, ))

    return True


def save_user_data(email_hash, username, password):
    registration_date = datetime.now().strftime("%d-%m-%Y %H:%M")
    with get_database() as cursor:
        cursor.execute("""
        INSERT INTO auth_data_table (users_email, username, password_hash, registration_date)
        VALUES(?, ?, ?, ?)
        """, (email_hash, username, password, registration_date))
    return True


def save_log_in_attempts_status(username_or_email_address, count, blocked_until):
    with get_database() as cursor:
        if not fetch_log_in_attempts_status(username_or_email_address):
            cursor.execute("""
            INSERT INTO failed_log_in_attempts_table (username_or_email_address, count, blocked_until)
            VALUES(?, ?, ?)
            """, (username_or_email_address, count, blocked_until))
        else:
            cursor.execute("""
            UPDATE failed_log_in_attempts_table SET count = ?, blocked_until = ? WHERE username_or_email_address = ?
            """, (count, blocked_until, username_or_email_address))
    return True


def fetch_log_in_attempts_status(username_or_email_address):
    with get_database() as cursor:

        cursor.execute("""
        SELECT count, blocked_until FROM failed_log_in_attempts_table WHERE username_or_email_address = ?
        """, (username_or_email_address, ))

        results = cursor.fetchone()
    if not results:
        return None
    return results


def erase_log_in_attempt_status(username_or_email_address):
    if not fetch_log_in_attempts_status(username_or_email_address):
        return True

    with get_database() as cursor:

        cursor.execute("""
        DELETE FROM failed_log_in_attempts_table WHERE username_or_email_address = ?
        """, (username_or_email_address, ))

    return True


def update_users_credentials(users_email_address, new_password):
    with get_database() as cursor:

        cursor.execute("""
        UPDATE auth_data_table SET password_hash = ? WHERE users_email = ?
        """, (new_password, users_email_address))

    return True


def grant_access(password, provided_username_or_email_address):
    with get_database() as cursor:

        cursor.execute("""
        SELECT user_id FROM auth_data_table WHERE username = ?
        """, (provided_username_or_email_address, ))

        result = cursor.fetchone()

    if result:
        with get_database() as cursor:
            cursor.execute("""
            SELECT user_id, password_hash FROM auth_data_table WHERE username = ?
            """, (provided_username_or_email_address, ))

            result = cursor.fetchone()

    else:
        with get_database() as cursor:

            cursor.execute("""
            SELECT user_id FROM auth_data_table WHERE users_email = ?
            """, (provided_username_or_email_address, ))

            result = cursor.fetchone()

        if result:
            with get_database() as cursor:
                cursor.execute("""
                SELECT user_id, password_hash FROM auth_data_table WHERE users_email = ?
                """, (provided_username_or_email_address, ))

                result = cursor.fetchone()

    if not result:
        hashed_password = bcrypt.hashpw("Μην κλέψεις κλέφτη 69!".encode(), bcrypt.gensalt())
        bcrypt.checkpw(password.encode(), hashed_password)
        return None
    if not bcrypt.checkpw(password.encode(), result[1]):
        return None
    return result[0]


def fetch_email_addresses(user_id):
    with get_database() as cursor:
        cursor.execute("""
        SELECT users_email FROM auth_data_table WHERE user_id = ?
        """, (user_id, ))
    return cursor.fetchone[0]


def delete_user(user_id):
    chatbot_db.erase_user_data(user_id)
    with get_database() as cursor:

        cursor.execute("""
        DELETE FROM auth_data_table WHERE user_id = ?
        """, (user_id, ))

    return True
