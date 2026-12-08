def start_verification(email):
    return "Email delivery is not configured."


def start_password_reset(email):
    return "Password reset email delivery is not configured."


def consume_password_reset(email, code):
    return None, "Password reset is unavailable until email delivery is configured."
