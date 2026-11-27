from sqlalchemy.orm import Session

from app.core.security import generate_api_key
from app.db.models import ApiKey, User


def create_user_with_key(db: Session, *, name: str, key_name: str = "default") -> tuple[User, str]:
    """Create a user and their first API key. Returns the plain key, which is never stored."""
    user = User(name=name)
    new_key = generate_api_key()
    user.api_keys.append(
        ApiKey(name=key_name, key_prefix=new_key.display_prefix, key_hash=new_key.hash)
    )
    db.add(user)
    db.commit()
    return user, new_key.plain
