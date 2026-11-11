import re
import string
from exceptions import OopsMyFaultError, InputError


def id_check(id_: int, id_type: str):

    if isinstance(id_type, bool):
        raise OopsMyFaultError("No id type provided")

    if isinstance(id_, bool):
        raise InputError("Id must be an integer")

    if not isinstance(id_, int) and not isinstance(id_, str):
        raise InputError("Id must be an integer")

    if not id_ or str(id_).strip() == "":
        raise InputError(f"Enter a {id_type} id")

    try:
        id_ = int(id_)
    except ValueError:
        raise InputError("Id must be an integer")

    if id_ <= 0:
        raise InputError(f"Enter a positive {id_type} id")

    return id_


def name_normalization(first_name: str, last_name: str):

    if type(first_name) is int or type(first_name) is float:
        raise InputError(f"First name must not be an integer")
    if type(last_name) is int or type(last_name) is float:
        raise InputError(f"Last name must not be an integer")

    if type(first_name) is bool:
        raise InputError("First name cannot be a boolean")
    if type(last_name) is bool:
        raise InputError("Last name cannot be a boolean")

    if not first_name or first_name.strip() == "":
        raise InputError("Enter a first name")
    if not last_name or last_name.strip() == "":
        raise InputError("Enter a last name")

    first_name = str(first_name).strip().capitalize()
    last_name = str(last_name).strip().capitalize()

    if any(not c.isalpha() for c in first_name):
        raise InputError("First name must not contain punctuation")
    if any(not c.isalpha() for c in last_name):
        raise InputError("Last name must not contain punctuation")

    # Trying to reject fake names but of course that's impossible 🥲
    if len(first_name) < 2 or len(last_name) < 2:
        raise InputError("Names must be at least 2 characters")

    return first_name, last_name


def email_format_check(email: str):
    if not email:
        raise InputError("Enter an email address")

    if not isinstance(email, str):
        raise InputError("Email address must be a string")

    if len(email.strip().encode()) > 100:
        raise InputError("Email address is too long")

    email = email.strip().lower()

    if not re.fullmatch(
            r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*"
                    r"@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}",
            email,
            ):
        raise InputError("Email address is not valid")

    return email




def check_password_format(password: str):
    if not isinstance(password, str):
        raise InputError("Password must be a text")
    if password == "":
        raise InputError("Password is required")
    if len(password.encode()) > 72:
        raise InputError("Password is too long")
    if len(password) < 8:
        raise InputError("Password must be at least 8 characters long")
    if not any(c.isdigit() for c in password):
        raise InputError("Password must contain at least one digit")
    if not any(c.isupper() for c in password):
        raise InputError("Password must contain at least one uppercase letter")
    if not any(c.islower() for c in password):
        raise InputError("Password must contain at least one lowercase letter")
    if not any(c in string.punctuation for c in password):
        raise InputError("Password must contain at least one special character")
    return True


def text_check(text: str, acceptable_length: int|None=None):

    if (not isinstance(acceptable_length, int) or isinstance(acceptable_length, bool)) and acceptable_length is not None :
        raise OopsMyFaultError("The acceptable_length must be an integer")
    if isinstance(acceptable_length, int) and acceptable_length <= 0:
        raise OopsMyFaultError("The acceptable_length must be positive integer")

    if isinstance(text, bool):
        raise InputError("Text is required")

    if not isinstance(text, (str, int, float)):
        raise InputError("Text must be text or number")

    text = str(text).strip()

    if text == "":
        raise InputError("Text is required")

    if acceptable_length is None:
        return text

    if len(text)  > acceptable_length:
        raise InputError(f"Text must be up to {acceptable_length} characters")
    return text


def validate_token(token: int | str, source: str):

    if source not in ["SYSTEM", "USER"]:
        raise OopsMyFaultError("The source must be \"SYSTEM\" or \"USER\"")

    if not re.fullmatch(r"[0-9]{8}", str(token).strip()):
        if source == "SYSTEM":
            raise OopsMyFaultError("Token format is invalid")
        raise InputError("Token must be 8 digits")

    if not isinstance(token, (str, int)):
        if source == "SYSTEM":
            raise OopsMyFaultError("Token format is invalid")
        raise InputError("Token must be 8 digits")

    token = str(token).strip()
    return token
