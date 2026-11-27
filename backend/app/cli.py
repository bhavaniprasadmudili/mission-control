"""python -m app.cli create-user you@example.com   |   python -m app.cli set-password you@example.com"""
import getpass
import sys

from sqlalchemy import select

from .db import Base, SessionLocal, engine
from .models import User
from .security import hash_password


def _pw() -> str:
    a, b = getpass.getpass("Password (min 10 chars): "), getpass.getpass("Repeat: ")
    if a != b or len(a) < 10:
        sys.exit("Passwords differ or shorter than 10 chars.")
    return a


def main() -> None:
    if len(sys.argv) != 3 or sys.argv[1] not in ("create-user", "set-password"):
        sys.exit(__doc__)
    cmd, email = sys.argv[1], sys.argv[2].strip().lower()
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        if cmd == "create-user":
            if db.scalar(select(User.id).limit(1)):
                sys.exit("A user already exists. This app is single-user. Use set-password.")
            db.add(User(email=email, password_hash=hash_password(_pw())))
        else:
            if not user:
                sys.exit("No such user.")
            user.password_hash = hash_password(_pw())
        db.commit()
    print("Done.")


if __name__ == "__main__":
    main()
