import config
import sqlite3
import security
import validators
import email_messages
import mysql.connector as mysql
from contextlib import contextmanager
from mysql.connector import IntegrityError
from exceptions import OopsMyFaultError, DatabaseError, RegistrationError, SecurityError, EmailNotAvailable, \
    EmailFailureError, InputError, NotFound, TokenEncryptionError, FailedTokenRegistrationError


@contextmanager
def get_data_base():
    connection = mysql.connect(
        host=config.DB_HOST,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME
    )

    cursor = connection.cursor()
    try:
        yield cursor
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


### TABLES ###
def create_tables():
    with get_data_base() as cursor:
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users(

        id                      INT AUTO_INCREMENT PRIMARY KEY,
        email_hash              VARCHAR(100) UNIQUE NOT NULL,
        email_encrypted         VARCHAR(255) NOT NULL,
        username                VARCHAR(50) UNIQUE NOT NULL,
        registration_date       DATE DEFAULT (CURRENT_DATE) NOT NULL
        )
        """)


        cursor.execute("""
        CREATE TABLE IF NOT EXISTS tokens(

        id                      INT PRIMARY KEY AUTO_INCREMENT,
        user_id                 INT NOT NULL,
        creation                DATETIME NOT NULL,
        expiration              DATETIME NOT NULL,
        token_hash              VARCHAR(255) NOT NULL,
        purpose                 VARCHAR(20) NOT NULL,

        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS rate_limiting(

        user_id             INT NOT NULL,
        action                  VARCHAR(100) NOT NULL,
        failed_attempts         INT NOT NULL,
        blocked_until           DATETIME,
        last_attempt            DATETIME,

        PRIMARY KEY (user_id, action),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS credentials(

        id                      INT PRIMARY KEY,
        password_hash           VARCHAR(100) NOT NULL,

        FOREIGN KEY (id) REFERENCES users(id) ON DELETE CASCADE
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS invitation(
        
        code                    VARCHAR(2000) DEFAULT 'Hello friend!'
        
        )
        """)

    return True


### EVENTS ###
def clear_expired_tokens_events():
    with get_data_base() as cursor:
        cursor.execute("""
        CREATE EVENT IF NOT EXISTS
            clear_expired_registration_tokens_event
        ON SCHEDULE
            EVERY %s MINUTE
        DO
            DELETE c FROM
                users AS c
            INNER JOIN
                tokens AS t ON c.id = t.user_id
            WHERE
                purpose = 'REGISTRATION' AND expiration < NOW()
        """, (config.CLEAR_TOKENS_TABLE_MINS,))

        cursor.execute("""
        CREATE EVENT IF NOT EXISTS
            clear_expired_recovery_tokens_event
        ON SCHEDULE 
            EVERY %s MINUTE
        DO
            DELETE FROM 
                tokens 
            WHERE
                purpose = 'RECOVERY' AND expiration < NOW()
        """, (config.CLEAR_TOKENS_TABLE_MINS,))


def clear_junk_data_rate_limiting_event():
    with get_data_base() as cursor:
        cursor.execute("""
        CREATE EVENT IF NOT EXISTS
            clear_junk_data_rate_limiting
        ON SCHEDULE
            EVERY %s MINUTE
        DO
            DELETE
            FROM
                rate_limiting
            WHERE
                last_attempt < CURRENT_TIMESTAMP - INTERVAL %s HOUR
        """, (config.RATE_LIMITING_EVENT_FREQUENCY_MINUTES, config.CLEAN_UNUSED_RATE_LIMITING_ROWS_HOURS))


### USERS ###
def register_user_info(email: str, username : str):
    try:
        username = validators.text_check(username, 50)

        email = validators.email_format_check(email)

        # Hashes email and checks uniqueness returning a hash ready to store in database
        hashed_email = check_email_uniqueness(email)
        encrypted_email = security.encrypt_info(email)

        with get_data_base() as cursor:
            cursor.execute("""
            INSERT INTO users
                (email_hash, email_encrypted, username)
            VALUES
                (%s, %s, %s)
            """, (hashed_email, encrypted_email, username))

            cursor.execute("""
            SELECT
                id
            FROM
                users
            WHERE
                email_hash = %s
            """, (hashed_email,))

            result = cursor.fetchone()
            if result is None:
                raise RegistrationError
            user_id = result[0]

        email_messages.send_verification_token(user_id, email, "REGISTRATION")
        return user_id

    except InputError:
        raise
    except OopsMyFaultError:
        raise
    except TokenEncryptionError:
        delete_user(user_id, False)
        raise
    except SecurityError:
        raise
    except FailedTokenRegistrationError:
        delete_user(user_id, False)
        raise
    except DatabaseError:
        raise
    except EmailFailureError:
        delete_user(user_id, False)
        raise
    except IntegrityError:
        raise InputError("Username not available")
    except Exception as e:
        raise DatabaseError(str(e))


def delete_user(user_id: int, chatbot_deletion_needed: bool = True):
    try:
        user_id = validators.id_check(user_id, "user")

        chatbot_data_deletion(user_id, chatbot_deletion_needed)

        with get_data_base() as cursor:
            cursor.execute("""
            DELETE FROM
                users
            WHERE
                id =%s
            """, (user_id, ))


        return True

    except OopsMyFaultError:
        raise
    except InputError:
        raise
    except Exception as e:
        raise DatabaseError(str(e))


# Connected but distinct application
def chatbot_data_deletion(user_id: int, needed: bool):
    if not needed:
        return True
    try:
        with sqlite3.connect(config.CHATBOT_DB_PATH) as connection:
            cursor = connection.cursor()

            cursor.execute("""
            DELETE
            FROM
                preferences_table
            WHERE
                user_id = ?
            """, (user_id, ))

            cursor.execute("""
            DELETE
            FROM
                sessions_history_table
            WHERE
                user_id = ?
            """, (user_id, ))

            cursor.execute("""
            DELETE
            FROM
                chat_display_table
            WHERE
                user_id = ?
            """, (user_id, ))
        return True

    except Exception as e:
        raise DatabaseError(f"Chatbot data deletion failed. User deletion was aborted. Cause: {e}")




def fetch_username_by_id(user_id: int):
    try:
        user_id = validators.id_check(user_id, "user")

        with get_data_base() as cursor:
            cursor.execute("""
            SELECT
                username
            FROM
                users
            WHERE
                id = %s
            """, (user_id, ))
            row = cursor.fetchone()

        if row is None:
            raise NotFound("Not found")

        return row[0]

    except NotFound:
        raise
    except OopsMyFaultError:
        raise
    except Exception as e:
        raise DatabaseError(str(e))


def fetch_user_email_by_id(user_id: int):
    try:
        user_id = validators.id_check(user_id, "user")

        with get_data_base() as cursor:
            cursor.execute("""
            SELECT
                email_encrypted
            FROM
                users
            WHERE
                id =%s
            """, (user_id, ))

            result = cursor.fetchone()
            if result is None:
                raise NotFound("Not found")
            return security.decrypt_info(result[0])

    except NotFound:
        raise
    except OopsMyFaultError:
        raise
    except SecurityError:
        raise
    except Exception as e:
        raise DatabaseError(str(e))


def fetch_user_id_with_email(email: str):
    try:
        email = validators.email_format_check(email)
        email_hash = security.hash_email_or_token(email)

        with get_data_base() as cursor:
            cursor.execute("""
            SELECT
                id
            FROM
                users
            WHERE
                email_hash = %s
            """, (email_hash, ))

            result = cursor.fetchone()
            if result is None:
                raise NotFound("Not found")
            return result[0]

    except NotFound:
        raise
    except InputError:
        raise
    except OopsMyFaultError:
        raise
    except SecurityError:
        raise
    except Exception as e:
        raise DatabaseError(str(e))


def check_email_uniqueness(email: str):
    try:
        hashed_email = security.hash_email_or_token(email)

        with get_data_base() as cursor:
            cursor.execute("""
            SELECT
                email_hash
            FROM
                users
            WHERE
                email_hash = %s
            """, (hashed_email, ))

            if cursor.fetchone():
                raise InputError("If this email exist verification token has been sent")

            return hashed_email

    except InputError:
        raise
    except SecurityError:
        raise
    except Exception as e:
        raise DatabaseError(str(e))


        ### UPDATE USER INFO ###
def update_username(user_id: int, username: str):
    try:
        username = validators.text_check(username, 50)

        user_id = validators.id_check(user_id, "user")

        with get_data_base() as cursor:
            cursor.execute("""
            UPDATE
                users
            SET
                username = %s
            WHERE
                id = %s
            """, (username, user_id))

    except InputError:
        raise
    except OopsMyFaultError:
        raise
    except IntegrityError:
        raise InputError("Username not available")
    except Exception as e:
        raise DatabaseError(str(e))

    return True


def update_user_email(user_id: int, new_email: str):
    try:
        user_id = validators.id_check(user_id, "user")

        new_email = validators.email_format_check(new_email)
        hashed_email = check_email_uniqueness(new_email)
        encrypted_email = security.encrypt_info(new_email)

        with get_data_base() as cursor:
            cursor.execute("""
            UPDATE
                users
            SET
                email_hash = %s,
                email_encrypted = %s
            WHERE
                id = %s
            """, (hashed_email, encrypted_email, user_id))
        return True

    except InputError:
        raise
    except OopsMyFaultError:
        raise
    except SecurityError:
        raise
    except IntegrityError:
        raise EmailNotAvailable("Email not available")
    except Exception as e:
        raise DatabaseError(str(e))


def user_rate_limiting(user_id: int, action: str):
    try:
        if action not in config.RATE_LIMITED_ACTIONS:
            raise OopsMyFaultError

        if not isinstance(action, str) or action.strip() == "":
            raise OopsMyFaultError("Action missing")

        user_id = validators.id_check(user_id, "user")

        with get_data_base() as cursor:
            cursor.execute("""
            SELECT
                failed_attempts, blocked_until, last_attempt
            FROM
                rate_limiting
            WHERE
                user_id = %s AND action = %s
            """, (user_id, action))

            row = cursor.fetchone()
            if row is not None:
                failed_attempts, blocked_until, last_attempt = row

            if not row:
                cursor.execute("""
                INSERT INTO
                    rate_limiting
                        (user_id, action, failed_attempts, last_attempt)
                VALUES
                    (%s, %s, 1, CURRENT_TIMESTAMP)
                """, (user_id, action))

            elif row and failed_attempts < config.LOGIN_ATTEMPT_LIMIT - 1 and blocked_until is None:
                cursor.execute("""
                UPDATE
                    rate_limiting
                SET
                    failed_attempts = failed_attempts + 1,
                    last_attempt = CURRENT_TIMESTAMP
                WHERE
                    user_id = %s AND action = %s
                """, (user_id, action))

            elif row and failed_attempts == config.LOGIN_ATTEMPT_LIMIT - 1 and blocked_until is None:
                cursor.execute("""
                UPDATE
                    rate_limiting
                SET
                    failed_attempts = 0,
                    blocked_until = CURRENT_TIMESTAMP + INTERVAL %s MINUTE,
                    last_attempt = CURRENT_TIMESTAMP
                WHERE
                    user_id = %s AND action = %s
                """, (config.BLOCK_LOGIN_FOR_MINS, user_id, action))

            elif row and blocked_until:
                cursor.execute("""
                UPDATE
                    rate_limiting
                SET
                    failed_attempts = failed_attempts + 1,
                    blocked_until = NULL,
                    last_attempt = CURRENT_TIMESTAMP
                WHERE
                    user_id = %s AND action = %s AND blocked_until < CURRENT_TIMESTAMP
                """, (user_id, action))

            return True

    except OopsMyFaultError:
        raise
    except Exception as e:
        raise DatabaseError(str(e))


def clear_rate_limiting_on_success(user_id: int, action: str):
    try:
        with get_data_base() as cursor:
            cursor.execute("""
            DELETE
            FROM
                rate_limiting
            WHERE
                user_id = %s AND action = %s
            """, (user_id, action))
        return True

    except OopsMyFaultError:
        raise
    except Exception as e:
        raise DatabaseError(str(e))


### CREDENTIALS ###
def register_password(user_id: int, password: str):
    try:
        user_id = validators.id_check(user_id, "user")

        validators.check_password_format(password)
        hashed_password = security.hash_password(password)

        with get_data_base() as cursor:
            cursor.execute("""
            INSERT INTO
                credentials
                    (id, password_hash)
            VALUES
                (%s, %s)
            """, (user_id, hashed_password))

    except InputError:
        raise
    except OopsMyFaultError:
        raise
    except SecurityError:
        raise
    except IntegrityError:
        raise DatabaseError("Password already exists")
    except Exception as e:
        raise DatabaseError(str(e))

    return True


def update_password(user_id: int, new_password: str):
    user_id = validators.id_check(user_id, "user")

    validators.check_password_format(new_password)
    hashed_password = security.hash_password(new_password)

    try:
        with get_data_base() as cursor:
            cursor.execute("""
            UPDATE
                credentials
            SET
                password_hash = %s
            WHERE
                id = %s
            """, (hashed_password, user_id))
        return True

    except InputError:
        raise
    except OopsMyFaultError:
        raise
    except SecurityError:
        raise
    except Exception as e:
        raise DatabaseError(str(e))


def authenticate(email: str, password: str):
    try:
        action = "LOGIN"

        if email is None or email == "":
            raise InputError("Email is required")

        if password is None or password == "":
            raise InputError("Password is required")

        email = validators.email_format_check(email)
        hashed_email = security.hash_email_or_token(email)

        password = str(password)

        with get_data_base() as cursor:
            cursor.execute("""
            SELECT
                rl.blocked_until
            FROM
                rate_limiting AS rl
            INNER JOIN
                users AS u ON rl.user_id = u.id
            WHERE
                email_hash = %s AND action = %s
            """, (hashed_email, action))
            blocked = cursor.fetchone()

            if blocked is None or blocked[0] is None:
                cursor.execute("""
                SELECT
                    u.id, cr.password_hash
                FROM
                    users AS u
                INNER JOIN
                    credentials AS cr ON u.id = cr.id
                WHERE
                    u.email_hash = %s
                """, (hashed_email, ))
                result = cursor.fetchone()

            else:
                cursor.execute("""
                SELECT
                    u.id, cr.password_hash
                FROM
                    users AS u
                INNER JOIN
                    credentials AS cr ON u.id = cr.id
                LEFT JOIN
                    rate_limiting AS rl ON cr.id = rl.user_id
                WHERE
                    u.email_hash = %s AND rl.action = %s AND (rl.blocked_until IS NULL OR rl.blocked_until < CURRENT_TIMESTAMP)
                """, (hashed_email, action))
                result = cursor.fetchone()

        if result is None:
            return security.dummy_password_check()
        user_id, stored_hash = result

        try:
            security.real_password_check(password, stored_hash)
        except InputError:
            user_rate_limiting(user_id, action)
            raise

        clear_rate_limiting_on_success(user_id, action)
        return user_id

    except InputError:
        raise
    except OopsMyFaultError:
        raise
    except SecurityError:
        raise
    except Exception as e:
        raise DatabaseError(str(e))


### TOKENS ###
def insert_token(user_id: int, token: str, purpose: str):
    try:
        user_id = validators.id_check(user_id, "user")

        token = validators.validate_token(token, "SYSTEM")

        token_hash = security.hash_email_or_token(token)

        if purpose not in ["REGISTRATION", "RECOVERY"]:
            raise OopsMyFaultError("Token purpose must be either \"REGISTRATION\" or \"RECOVERY\"")

        with get_data_base() as cursor:

            cursor.execute("""
            DELETE FROM
                tokens
            WHERE
                user_id = %s
                AND purpose = %s
            """, (user_id, purpose))

            cursor.execute("""
            INSERT INTO tokens
                (user_id, creation, expiration, token_hash, purpose)
            VALUES (%s, NOW(), NOW() + INTERVAL %s MINUTE, %s, %s)
            """, (user_id, config.TOKEN_TIME_WINDOW_MINS, token_hash, purpose))

    except InputError:
        raise
    except OopsMyFaultError:
        raise
    except SecurityError:
        raise
    except Exception as e:
        raise DatabaseError(str(e))

    return True


def check_token(user_id, token: str, action: str):
    try:
        user_id = validators.id_check(user_id, "user")

        token = validators.validate_token(token, "USER")
        input_token_hash = security.hash_email_or_token(token)

        if action not in ["REGISTRATION", "RECOVERY"]:
            raise OopsMyFaultError("Token purpose must be either \"REGISTRATION\" or \"RECOVERY\"")

        with get_data_base() as cursor:
            cursor.execute("""
                SELECT
                    blocked_until
                FROM
                    rate_limiting
                WHERE
                    user_id = %s AND action = %s
                """, (user_id, action))
            blocked = cursor.fetchone()

            if blocked is None or blocked[0] is None:
                cursor.execute("""
                SELECT
                    token_hash
                FROM
                    tokens
                WHERE
                    user_id = %s
                    AND purpose = %s
                    AND expiration > CURRENT_TIMESTAMP
                """, (user_id, action))

                result = cursor.fetchone()

                if result is None:
                    raise InputError("Invalid or expired token")
                stored_hash = result[0]

            else:
                cursor.execute("""
                SELECT
                    t.token_hash
                FROM
                    tokens AS t
                LEFT JOIN
                    rate_limiting AS r on t.user_id = r.user_id
                WHERE
                    t.user_id = %s
                    AND t.purpose = %s
                    AND (r.blocked_until IS NULL OR r.blocked_until < CURRENT_TIMESTAMP)
                    AND t.expiration > CURRENT_TIMESTAMP
                    AND r.action = %s
                """, (user_id, action, action))
                result = cursor.fetchone()

                if result is None:
                    raise InputError("Invalid or expired token")
                stored_hash = result[0]

        try:
            security.hmac_token_check(input_token_hash, stored_hash)
        except InputError:
            user_rate_limiting(user_id, action)
            raise

        clear_used_token(user_id, action)
        clear_rate_limiting_on_success(user_id, action)
        return True

    except InputError:
        raise
    except OopsMyFaultError:
        raise
    except SecurityError:
        raise
    except Exception as e:
        raise DatabaseError(str(e))


def clear_used_token(user_id: int, purpose: str):
    try:
        user_id = validators.id_check(user_id, "user")

        if purpose not in ["REGISTRATION", "RECOVERY"]:
            raise OopsMyFaultError("Token purpose must be either \"REGISTRATION\" or \"RECOVERY\"")

        with get_data_base() as cursor:
            cursor.execute("""
            DELETE FROM
                tokens
            WHERE
                user_id = %s
                AND purpose = %s
            """, (user_id, purpose))
        return True

    except OopsMyFaultError:
        raise
    except Exception as e:
        raise DatabaseError(str(e))


def fetch_invitation_code():
    try:
        with get_data_base() as cursor:
            cursor.execute("""
            SELECT
                code
            FROM
                invitation
            """)
            return cursor.fetchone()

    except Exception:
        raise DatabaseError("Invitation code not found.")



if __name__ == "__main__":
    create_tables()
    clear_expired_tokens_events()
    clear_junk_data_rate_limiting_event()
    print("Success")

