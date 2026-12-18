
"""Managed PostgreSQL connection pool for PRITHVI LAB."""

from contextlib import contextmanager
from typing import Iterator

from psycopg import Connection
from psycopg_pool import ConnectionPool


class Database:
    """Owns the application's PostgreSQL connection pool."""

    def __init__(
        self,
        database_url: str,
        min_size: int = 1,
        max_size: int = 5,
        timeout: float = 10.0,
    ) -> None:
        if not isinstance(database_url, str) or not database_url.strip():
            raise ValueError("DATABASE_URL must be configured.")

        if min_size < 1:
            raise ValueError("min_size must be at least 1.")

        if max_size < min_size:
            raise ValueError("max_size must be >= min_size.")

        self._pool = ConnectionPool(
            conninfo=database_url,
            min_size=min_size,
            max_size=max_size,
            timeout=timeout,
            open=False,
        )

    def open(self) -> None:
        """Open the pool and wait until its minimum connections are ready."""
        self._pool.open(wait=True)

    def close(self) -> None:
        """Close the pool and its connections."""
        self._pool.close()

    @contextmanager
    def connection(self) -> Iterator[Connection]:
        """Borrow a connection with automatic transaction handling.

        Successful exits commit. Exceptions roll back through the pool's
        connection context manager.
        """
        with self._pool.connection() as connection:
            yield connection

    def check_health(self) -> bool:
        """Check database connectivity without modifying data."""
        with self.connection() as connection:
            result = connection.execute(
                "SELECT 1"
            ).fetchone()

        return result == (1,)
