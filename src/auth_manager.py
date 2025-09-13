import hashlib

USERS_DB = {
    "admin": {
        "password_hash": hashlib.sha256("adminpass".encode()).hexdigest(),
        "role": "admin"
    },
    "operator": {
        "password_hash": hashlib.sha256("operatorpass".encode()).hexdigest(),
        "role": "operator"
    },
    "viewer": {
        "password_hash": hashlib.sha256("viewerpass".encode()).hexdigest(),
        "role": "viewer"
    }
}

def verify_password(username: str, password: str) -> bool:
    user = USERS_DB.get(username)
    if not user:
        return False
    hashed = hashlib.sha256(password.encode()).hexdigest()
    return hashed == user["password_hash"]

def get_user_role(username: str):
    user = USERS_DB.get(username)
    if user:
        return user.get("role")
    return None
