import bcrypt


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not plain_password or len(plain_password) > 72:
        return False
    try:
        return bcrypt.checkpw(plain_password.encode(), hashed_password.encode())
    except Exception:
        return False


def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
