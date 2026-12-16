import os


# Base Directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Conventions
INVALID_INPUT = b"invalid_input"

# mysql credentials
DB_HOST = os.environ["DB_HOST"]
DB_USER = os.environ["DB_USER"]
DB_PASSWORD = os.environ["DB_PASSWORD"]
DB_NAME = os.environ["DB_NAME"]

CENTRAL_DB_HOST = os.environ["CENTRAL_DB_HOST"]
CENTRAL_DB_NAME = os.environ["CENTRAL_DB_NAME"]

URL_DB_USER = os.environ["URL_DB_USER"]
URL_DB_NAME= os.environ["URL_DB_NAME"]

CHATBOT_DB_PATH=os.environ.get("CHATBOT_DB_PATH", os.path.join(BASE_DIR, "chatbot.db"))

# email credentials
NIKIFOROS_EMAIL = os.environ["NIKIFOROS_EMAIL"]
NIKIFOROS_EMAIL_PASSWORD = os.environ["NIKIFOROS_EMAIL_PASSWORD"]
PERSONAL_EMAIL = os.environ["PERSONAL_EMAIL"]

# github
GITHUB = os.environ["GITHUB"]

# fernet
FERNET_ENCRYPTION_KEY = os.environ["NIKIFOROS_FERNET_KEY"]

# hmac
EMAIL_HMAC_KEY = os.environ["NIKIFOROS_EMAIL_HMAC_KEY"].encode()
TOKEN_HMAC_KEY = os.environ["NIKIFOROS_TOKEN_HMAC_KEY"].encode()

# flask
FLASK_SECRET_KEY = os.environ["FLASK_SECRET_KEY"]
SESSION_COOKIE_DOMAIN = os.environ["SESSION_COOKIE_DOMAIN"]
FLASK_HOST = os.environ.get("FLASK_HOST", "0.0.0.0")

# bcrypt
DUMMY_BCRYPT_HASH_BYTES = b'$2b$12$9cu8yxTjbz50njYF68LBMeSs/PnSFYYd92ovgRA0rEZO3s8ugLW/C'

# database scanning for junk data frequency
CLEAR_TOKENS_TABLE_MINS = 30
TOKEN_TIME_WINDOW_MINS = 5

# URLS
CHATBOT_URL = os.environ["CHATBOT_URL"]
URL_SHORTENER_URL = os.environ["URL_SHORTENER_URL"]

# RATE LIMITING
LOGIN_ATTEMPT_LIMIT = 5
BLOCK_LOGIN_FOR_MINS = 5
CLEAN_UNUSED_RATE_LIMITING_ROWS_HOURS = 6      # Since these will be called inside an event for new changes to apply
RATE_LIMITING_EVENT_FREQUENCY_MINUTES = 30     # the event must be dropped and restarted
RATE_LIMITED_ACTIONS = ["LOGIN", "RECOVERY", "REGISTRATION"]

# ACTIVE TESTING MODULES
TEST_SECURITY = None
TEST_EMAIL_MESSAGES = None

# CLOUDFLARE BOT CONTROL
TURNSTILE_SECRET_KEY = os.environ["TURNSTILE_SECRET_KEY"]
TURNSTILE_PUBLIC_KEY = os.environ["TURNSTILE_PUBLIC_KEY"]

# LANDING PAGE
DEFAULT_LANDING_PAGE_CONTENT = ("Name: Nikiforos Rodopoulos\n"
        "Age: 24\n"
        "Country: Greece\n"
        "About me: Hellenic Military Academy graduate, served 6 years in the army with the rank of Staff Sergeant. "
        "After changing multiple units, commanding a remote outpost on the borders of Greece and training more than 1000 "
        "recruits, I decided to transition into coding, starting with Python in March 2026. On my way to building something "
        "that I or someone else can use, I learnt SQL basics. I adopted some good habits by asking AI to teach me any new "
        "principle I found on my way to building real-life applications for real-life problems. That's how I started "
        "RodMed, an AI tool for medical students. I found out that I could not find a good way to protect it from copying, "
        "so I decided to make a website and went into a rabbit hole of endless learning, and I realised that I would "
        "never know everything. But I am ok with that, as long as I learn as much as possible. To make the website I "
        "needed a server, of course. And the server needs Linux, so I started learning some basics on the way. A few "
        "principles of networking stood in front of me, and as I searched more about them I realised how important "
        "security is and tried to apply maximum security to all my projects. RodMed went down because of financial "
        "difficulties. At that point I had some months of not working on my skills, but then I realised I had to "
        "start over and try even harder. This time I did not want to rely on a paid service, and I decided to create "
        "a server on my laptop. With the guidance of AI it was not hard to understand what each principle meant, and it was "
        "not long until it was live on the internet, available for anyone who wants to try my projects. Adding some "
        "personal touches helped me not lose motivation, and a laugh or tease from my friends was enough to realise that "
        "step by step the whole project was evolving, even if it was not commercial or life-changing. Every day I am "
        "working on it and trying to apply some real tools that can be used not only as learning projects but as portfolio "
        "material too, hoping that an interviewer will look them up some day. If you have read this far, or even visited my "
        "website, thank you for your time.")
