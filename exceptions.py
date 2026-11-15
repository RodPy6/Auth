class InvalidPassword(Exception):
    pass

class NotFound(Exception):
    pass

class UserNotFound(NotFound):
    def __init__(self, message="Customer not found"):
        super().__init__(message)

class EmailFailureError(Exception):
    pass

class EmailNotAvailable(Exception):
    pass

class InputError(Exception):
    pass

class SecurityError(Exception):
    pass

class TokenEncryptionError(SecurityError):
    def __init__(self, message="Token encryption failed"):
        super().__init__(message)

class DatabaseError(Exception):
    pass

class FailedTokenRegistrationError(DatabaseError):
    def __init__(self, message="Database transaction failed"):
        super().__init__(message)

class RegistrationError(DatabaseError):
    def __init__(self, message="Registration failed"):
        super().__init__(message)

class APIError(Exception):
    pass

class OopsMyFaultError(Exception):
    """Raises when a function is called improperly by the code. It's the developer's wrong input and not the user's."""
