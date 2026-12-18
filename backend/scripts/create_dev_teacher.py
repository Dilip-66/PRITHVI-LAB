"""Create the development teacher actor and print dev auth settings.

Usage (from backend/ with the venv active):

    python scripts/create_dev_teacher.py

Then add the printed values to backend/.env:

    DEV_AUTH_TOKEN=<printed token>
    DEV_AUTH_ACTOR_ID=<printed actor id>

The dev token path is only honoured when ENVIRONMENT != production.
"""

import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from uuid import uuid4

from app.core.config import get_settings
from app.core.database import Database
from app.core.unit_of_work import UnitOfWork
from app.models.identity import Actor, ActorStatus, ActorType

TEACHER_NAME = "Priya Nair"


def main() -> None:
    settings = get_settings()
    if not settings.DATABASE_URL.strip():
        raise SystemExit("DATABASE_URL is not configured.")

    database = Database(settings.DATABASE_URL)
    database.open()
    try:
        with UnitOfWork(database) as uow:
            existing = None
            cursor = uow.connection.execute(
                """
                SELECT actor_id
                FROM public.actors
                WHERE actor_type = 'teacher'
                  AND display_name = %s
                ORDER BY actor_id
                LIMIT 1
                """,
                (TEACHER_NAME,),
            )
            row = cursor.fetchone()
            if row is not None:
                existing = row[0]

            if existing is not None:
                actor_id = existing
                print(f"Teacher actor already exists: {actor_id}")
            else:
                actor_id = uuid4()
                actor = Actor(
                    actor_id=actor_id,
                    actor_type=ActorType.TEACHER,
                    display_name=TEACHER_NAME,
                    status=ActorStatus.ACTIVE,
                    user_id=None,
                )
                uow.actors.save(actor)
                print(f"Created teacher actor: {actor_id}")
    finally:
        database.close()

    print()
    print("Add these to backend/.env (development only):")
    print(f"DEV_AUTH_ACTOR_ID={actor_id}")
    print(f"DEV_AUTH_TOKEN={secrets.token_urlsafe(32)}")
    print()
    print("Join codes and group credentials use JOIN_CODE_PEPPER; keep it set.")


if __name__ == "__main__":
    main()
