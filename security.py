import hmac
import config
import bcrypt
import hashlib
from exceptions import SecurityError, InputError
from cryptography.fernet import Fernet, InvalidToken


def hash_password(password: str):
    try:
        hashed_password = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        return hashed_password
    except Exception as e:
        raise SecurityError(str(e))

def hash_email_or_token(email_or_token: str):
    try:
        email_or_token = str(email_or_token).strip().lower()

        # Emails will pass from format check before the system passes them in this function as arguments
        if "@" in email_or_token:
            hmac_key = config.EMAIL_HMAC_KEY
        else:
            hmac_key = config.TOKEN_HMAC_KEY

        email_or_token_hash = hmac.new(hmac_key, str(email_or_token).encode(), hashlib.sha256).hexdigest()
        return email_or_token_hash
    except Exception as e:
        raise SecurityError(str(e))


def encrypt_info(info: str):

    try:
        fernet_key = Fernet(config.FERNET_ENCRYPTION_KEY)
        fernet = fernet_key.encrypt(info.encode()) # turn to bytes
        encrypted_info = fernet.decode() #turn bytes to str for the database
        return encrypted_info
    except Exception as e:
        raise SecurityError(str(e))


def decrypt_info(encrypted_info: str):
    try:
        fernet_key = Fernet(config.FERNET_ENCRYPTION_KEY)
        str_to_bytes = fernet_key.decrypt(encrypted_info.encode())
        restored_info = str_to_bytes.decode()
        return restored_info
    except InvalidToken:
        raise SecurityError("Invalid token (decryption failed)")


def dummy_password_check():
    try:
        bcrypt.checkpw("Hire me please!".encode(), config.DUMMY_BCRYPT_HASH_BYTES)
        raise InputError("Wrong email or password")
    except InputError:
        raise
    except Exception as e:
        raise SecurityError(str(e))

def real_password_check(input_password: str, stored_hash: str):
    try:
        if not bcrypt.checkpw(input_password.encode(), stored_hash.encode()):
            raise InputError("Wrong email or password")
        return True
    except InputError:
        raise
    except Exception as e:
        raise SecurityError(str(e))


def hmac_token_check(input_hash: str, stored_hash: str):
    try:
        if not hmac.compare_digest(input_hash, stored_hash):
            raise InputError("Invalid or expired token")
        return True
    except InputError:
        raise
    except Exception as e:
        raise SecurityError(str(e))


def invitation_password_check(input_password, stored_password):
    try:
        if hmac.compare_digest(input_password.encode(), stored_password.encode()):
            return True
        raise InputError("Wrong password")
    except InputError:
        raise
    except Exception as e:
        raise SecurityError(str(e))
