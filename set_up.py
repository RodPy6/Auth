import config
from auth_db import get_data_base


def create_tables():
    with get_data_base() as cursor:
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users(

        id                      INT AUTO_INCREMENT PRIMARY KEY,
        email_hash              VARCHAR(100) UNIQUE NOT NULL,
        email_encrypted         VARCHAR(255) NOT NULL,
        username                VARCHAR(50) UNIQUE NOT NULL,
        registration_date       DATE DEFAULT (CURRENT_DATE) NOT NULL,
        role                    VARCHAR(100) DEFAULT 'user'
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

        user_id                 INT NOT NULL,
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

        code                    VARCHAR(2000)

        )
        """)

        cursor.execute("""
        SELECT
            COUNT(*)
        FROM
            invitation
        """)
        result = cursor.fetchone()[0]
        if not result:
            cursor.execute("""
            INSERT INTO
                invitation
                    (code)
            VALUES
                (%s)
            """, (config.DEFAULT_INVITATION_PASSWORD, ))

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS incomplete_deletions(
        
        deleted_user_id             INTEGER UNIQUE NOT NULL,
        failure_stage               VARCHAR(50) NOT NULL
        )
        """)


    return True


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


if __name__ == "__main__":
    create_tables()
    clear_expired_tokens_events()
    clear_junk_data_rate_limiting_event()
