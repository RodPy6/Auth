import os


# Conventions
INVALID_INPUT = b"invalid_input"

# mysql credentials
DB_HOST = os.environ["DB_HOST"]
DB_USER = os.environ["DB_USER"]
DB_PASSWORD = os.environ["DB_PASSWORD"]
DB_NAME = os.environ["DB_NAME"]

URL_DB_USER = os.environ["URL_DB_USER"]
URL_DB_NAME= os.environ["URL_DB_NAME"]

CHATBOT_DB_PATH=os.environ["CHATBOT_DB_PATH"]

# email credentials
NIKIFOROS_EMAIL = os.environ["NIKIFOROS_EMAIL"]
NIKIFOROS_EMAIL_PASSWORD = os.environ["NIKIFOROS_EMAIL_PASSWORD"]
PERSONAL_EMAIL = os.environ["PERSONAL_EMAIL"]

# fernet
FERNET_ENCRYPTION_KEY = os.environ["NIKIFOROS_FERNET_KEY"]

# hmac
EMAIL_HMAC_KEY = os.environ["NIKIFOROS_EMAIL_HMAC_KEY"].encode()
TOKEN_HMAC_KEY = os.environ["NIKIFOROS_TOKEN_HMAC_KEY"].encode()

# flask
FLASK_SECRET_KEY = os.environ["NIKIFOROS_FLASK_SECRET_KEY"]

# bcrypt
DUMMY_BCRYPT_HASH_BYTES = b'$2b$12$9cu8yxTjbz50njYF68LBMeSs/PnSFYYd92ovgRA0rEZO3s8ugLW/C'

# database scanning for junk data frequency
CLEAR_TOKENS_TABLE_MINS = 30
TOKEN_TIME_WINDOW_MINS = 5

# RATE LIMITING
LOGIN_ATTEMPT_LIMIT = 5
BLOCK_LOGIN_FOR_MINS = 5
CLEAN_UNUSED_RATE_LIMITING_ROWS_HOURS = 6      # Since these will be called inside an event for new changes to apply
RATE_LIMITING_EVENT_FREQUENCY_MINUTES = 30      # the event must be dropped and restarted
RATE_LIMITED_ACTIONS = ["LOGIN", "RECOVERY", "REGISTRATION"]

# ACTIVE TESTING MODULES
TEST_SECURITY = None
TEST_EMAIL_MESSAGES = None
