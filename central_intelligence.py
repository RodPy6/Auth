import config
import mysql.connector as mysql
from contextlib import contextmanager


@contextmanager
def get_central_data_base():
    connection = mysql.connect(host=config.CENTRAL_DB_HOST,
                               user=config.DB_USER,
                               password=config.DB_PASSWORD,
                               database=config.CENTRAL_DB_NAME)

    try:
        cursor = connection.cursor()
        yield cursor
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def fetch_theme():
    try:
        with get_central_data_base() as cursor:
            cursor.execute("""
            SELECT
                theme
            FROM
                themes
            WHERE
                is_active = TRUE
            """)
            result = cursor.fetchone()
            if not result:
                theme = "default"
            else:
                theme = result[0]
            return theme

    except Exception:
        return "default"


def fetch_landing_page_info():
    try:
        with get_central_data_base() as cursor:
            cursor.execute("""
            SELECT
                github, email, content
            FROM
                landing_page            
            """)
            result = cursor.fetchone()
            if not result:
                raise Exception
            return result

    except Exception:
        return config.GITHUB, config.NIKIFOROS_EMAIL, config.DEFAULT_LANDING_PAGE_CONTENT
