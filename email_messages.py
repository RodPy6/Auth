import config
import secrets
import smtplib
import auth_db
from email.message import EmailMessage
from exceptions import OopsMyFaultError, SecurityError, DatabaseError, EmailFailureError, InputError, \
    TokenEncryptionError, FailedTokenRegistrationError


def send_verification_token(user_id, users_email_address, purpose):

    try:
        verification_token = secrets.randbelow(89999999) + 10000000
        business_email_address = config.NIKIFOROS_EMAIL
        business_email_address_password = config.NIKIFOROS_EMAIL_PASSWORD

        auth_db.insert_token(user_id, verification_token, purpose)

        attempt = "create an"
        subject = f"Verification token for nikiforos.vip"
        if purpose == "RECOVERY":
            attempt = "recover your"
            subject = f"Recovery token for nikiforos.vip"
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = business_email_address
        msg["To"] = users_email_address
        msg.set_content(
            f"Your verification token for nikiforos.vip is: {verification_token}\n\n"
            f"The token expires in {config.TOKEN_TIME_WINDOW_MINS} minutes.\n\n"
            f"If you did not try to {attempt} account, please ignore this email."
        )

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(business_email_address, business_email_address_password)
            smtp.send_message(msg)

        return verification_token

    except InputError:
        raise
    except OopsMyFaultError:
        raise
    except SecurityError:
        raise TokenEncryptionError
    except DatabaseError:
        raise FailedTokenRegistrationError
    except Exception:
        raise EmailFailureError("Email was not sent")

