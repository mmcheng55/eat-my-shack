"""Database service for markdown history using async connection pool."""

import json
import os
from typing import Optional
from contextlib import asynccontextmanager

from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


class DatabaseMarkdownService:
    """Service to fetch markdown from markdown_history table using async connection pool."""

    _pool: Optional[AsyncConnectionPool] = None

    @classmethod
    async def get_pool(cls) -> AsyncConnectionPool:
        """Get or create async connection pool."""
        if cls._pool is None:
            database_url = os.getenv("DATABASE_URL")
            if not database_url:
                raise ValueError("DATABASE_URL is required")

            # Clean up SQLAlchemy-style dialect prefix if present``
            # Convert postgresql+asyncpg:// to postgresql://
            if "+asyncpg://" in database_url:
                database_url = database_url.replace(
                    "postgresql+asyncpg://", "postgresql://"
                )
            elif "+psycopg://" in database_url:
                database_url = database_url.replace("+psycopg", "")

            cls._pool = AsyncConnectionPool(
                conninfo=database_url,
                min_size=1,
                max_size=10,
                open=False,
            )
            await cls._pool.open()
        return cls._pool

    @classmethod
    @asynccontextmanager
    async def get_connection(cls):
        """Async context manager for database connections."""
        pool = await cls.get_pool()
        async with pool.connection() as conn:
            yield conn

    async def get_markdown_by_history_id(self, history_id: str) -> Optional[dict]:
        """Fetch markdown by history_id."""
        async with self.get_connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    """
                    SELECT history_id, user_id, course_id, raw_markdown, created_at
                    FROM markdown_history
                    WHERE history_id = %s
                    """,
                    (history_id,),
                )
                result = await cur.fetchone()
                return dict(result) if result else None

    async def get_latest_markdown_by_user_course(
        self, user_id: int, course_id: str
    ) -> Optional[dict]:
        """Fetch latest markdown for a user's course."""
        async with self.get_connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    """
                    SELECT history_id, user_id, course_id, raw_markdown, created_at
                    FROM markdown_history
                    WHERE user_id = %s AND course_id = %s
                    ORDER BY created_at DESC
                    LIMIT 1
                    """,
                    (user_id, course_id),
                )
                result = await cur.fetchone()
                return dict(result) if result else None

    async def get_all_markdown_by_user_course(
        self, user_id: int, course_id: int
    ) -> list[dict]:
        """Fetch all markdown history for a user's course."""
        async with self.get_connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    """
                    SELECT history_id, user_id, course_id, raw_markdown, created_at
                    FROM markdown_history
                    WHERE user_id = %s AND course_id = %s
                    ORDER BY created_at DESC
                    """,
                    (user_id, course_id),
                )
                results = await cur.fetchall()
                return [dict(row) for row in results]

    async def insert_markdown(
        self, user_id: int, course_id: str, raw_markdown: str
    ) -> Optional[dict]:
        """Insert new markdown history record."""
        async with self.get_connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    """
                    INSERT INTO markdown_history (user_id, course_id, raw_markdown)
                    VALUES (%s, %s, %s)
                    RETURNING history_id, user_id, course_id, raw_markdown, created_at
                    """,
                    (user_id, course_id, raw_markdown),
                )
                await conn.commit()
                result = await cur.fetchone()
                return dict(result) if result else None


class DatabaseWrongQuestionService:
    """Service to manage wrong question analysis history."""

    _pool: Optional[AsyncConnectionPool] = None

    @classmethod
    async def get_pool(cls) -> AsyncConnectionPool:
        """Get or create async connection pool (shared with markdown service)."""
        if cls._pool is None:
            database_url = os.getenv("DATABASE_URL")
            if not database_url:
                raise ValueError("DATABASE_URL is required")

            # Clean up SQLAlchemy-style dialect prefix if present
            if "+asyncpg://" in database_url:
                database_url = database_url.replace(
                    "postgresql+asyncpg://", "postgresql://"
                )
            elif "+psycopg://" in database_url:
                database_url = database_url.replace("+psycopg", "")

            cls._pool = AsyncConnectionPool(
                conninfo=database_url,
                min_size=1,
                max_size=10,
                open=False,
            )
            await cls._pool.open()
        return cls._pool

    @classmethod
    @asynccontextmanager
    async def get_connection(cls):
        """Async context manager for database connections."""
        pool = await cls.get_pool()
        async with pool.connection() as conn:
            yield conn

    async def insert_analysis(
        self,
        user_id: int,
        course_id: str,
        analysis_data: dict,
        question_url: str,
        solution_url: str,
    ) -> Optional[dict]:
        """Insert wrong question analysis result.

        Args:
            user_id: User ID
            course_id: Course UUID string
            analysis_data: Dictionary containing explanation, latex, related_concepts, key_points
            question_url: S3 URL to question image
            solution_url: S3 URL to solution image

        Returns:
            Dictionary with history_id, user_id, course_id, analysis_json, created_at
        """
        # Prepare analysis JSON with all fields
        analysis_json = {
            "explanation": analysis_data.get("explanation", ""),
            "latex": analysis_data.get("latex", []),
            "related_concepts": analysis_data.get("related_concepts", []),
            "key_points": analysis_data.get("key_points", []),
            "question_url": question_url,
            "solution_url": solution_url,
        }
        analysis_json_string = json.dumps(analysis_json, ensure_ascii=False)

        async with self.get_connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    """
                    INSERT INTO wrong_question_analysis_history 
                    (user_id, course_id, analysis_json, analysis_json_string)
                    VALUES (%s, %s, %s, %s)
                    RETURNING history_id, user_id, course_id, analysis_json, analysis_json_string, created_at
                    """,
                    (user_id, course_id, Jsonb(analysis_json), analysis_json_string),
                )
                await conn.commit()
                result = await cur.fetchone()
                return dict(result) if result else None

    async def get_analysis_by_history_id(self, history_id: str) -> Optional[dict]:
        """Fetch analysis by history_id."""
        async with self.get_connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    """
                    SELECT history_id, user_id, course_id, analysis_json, analysis_json_string, created_at
                    FROM wrong_question_analysis_history
                    WHERE history_id = %s
                    """,
                    (history_id,),
                )
                result = await cur.fetchone()
                return dict(result) if result else None

    async def get_all_by_user_course(self, user_id: int, course_id: str) -> list[dict]:
        """Fetch all wrong question analyses for a user's course."""
        async with self.get_connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    """
                    SELECT history_id, user_id, course_id, analysis_json, created_at
                    FROM wrong_question_analysis_history
                    WHERE user_id = %s AND course_id = %s
                    ORDER BY created_at DESC
                    """,
                    (user_id, course_id),
                )
                results = await cur.fetchall()
                return [dict(row) for row in results]
