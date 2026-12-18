"""Explicit persistence serializers for PRITHVI LAB domain models.

Domain models remain independent of PostgreSQL. These functions translate
between immutable domain objects and database records.
"""

from collections.abc import Mapping
from typing import Any

from app.models.identity import Actor, ActorStatus, ActorType
from app.models.classroom import (
    ClassroomSession,
    SessionStatus,
    SessionMembership,
    SessionMemberRole,
    ClassroomGroup,
    GroupStatus,
    GroupMembership,
    GroupMemberRole,
    TeacherReviewGrant,
)


# ---------------------------------------------------------------------
# ACTORS
# ---------------------------------------------------------------------

def actor_to_record(actor: Actor) -> dict[str, Any]:
    return {
        "actor_id": actor.actor_id,
        "actor_type": actor.actor_type.value,
        "display_name": actor.display_name,
        "status": actor.status.value,
        "user_id": actor.user_id,
    }


def actor_from_record(row: Mapping[str, Any]) -> Actor:
    return Actor(
        actor_id=row["actor_id"],
        actor_type=ActorType(row["actor_type"]),
        display_name=row["display_name"],
        status=ActorStatus(row["status"]),
        user_id=row["user_id"],
    )


# ---------------------------------------------------------------------
# CLASSROOM SESSIONS
# ---------------------------------------------------------------------

def session_to_record(
    session: ClassroomSession,
) -> dict[str, Any]:
    return {
        "session_id": session.session_id,
        "owner_actor_id": session.owner_actor_id,
        "join_code_hash": session.join_code_hash,
        "created_at": session.created_at,
        "expires_at": session.expires_at,
        "status": session.status.value,
        "closed_at": session.closed_at,
    }


def session_from_record(
    row: Mapping[str, Any],
) -> ClassroomSession:
    return ClassroomSession(
        session_id=row["session_id"],
        owner_actor_id=row["owner_actor_id"],
        join_code_hash=row["join_code_hash"],
        created_at=row["created_at"],
        expires_at=row["expires_at"],
        status=SessionStatus(row["status"]),
        closed_at=row["closed_at"],
    )


# ---------------------------------------------------------------------
# SESSION MEMBERSHIPS
# ---------------------------------------------------------------------

def session_membership_to_record(
    membership: SessionMembership,
) -> dict[str, Any]:
    return {
        "membership_id": membership.membership_id,
        "session_id": membership.session_id,
        "actor_id": membership.actor_id,
        "joined_at": membership.joined_at,
        "role": membership.role.value,
        "is_active": membership.is_active,
    }


def session_membership_from_record(
    row: Mapping[str, Any],
) -> SessionMembership:
    return SessionMembership(
        membership_id=row["membership_id"],
        session_id=row["session_id"],
        actor_id=row["actor_id"],
        joined_at=row["joined_at"],
        role=SessionMemberRole(row["role"]),
        is_active=row["is_active"],
    )


# ---------------------------------------------------------------------
# CLASSROOM GROUPS
# ---------------------------------------------------------------------

def group_to_record(
    group: ClassroomGroup,
) -> dict[str, Any]:
    return {
        "group_id": group.group_id,
        "session_id": group.session_id,
        "name": group.name,
        "created_at": group.created_at,
        "status": group.status.value,
        "archived_at": group.archived_at,
    }


def group_from_record(
    row: Mapping[str, Any],
) -> ClassroomGroup:
    return ClassroomGroup(
        group_id=row["group_id"],
        session_id=row["session_id"],
        name=row["name"],
        created_at=row["created_at"],
        status=GroupStatus(row["status"]),
        archived_at=row["archived_at"],
    )


# ---------------------------------------------------------------------
# GROUP MEMBERSHIPS
# ---------------------------------------------------------------------

def group_membership_to_record(
    membership: GroupMembership,
) -> dict[str, Any]:
    return {
        "membership_id": membership.membership_id,
        "group_id": membership.group_id,
        "session_id": membership.session_id,
        "actor_id": membership.actor_id,
        "joined_at": membership.joined_at,
        "role": membership.role.value,
        "is_active": membership.is_active,
    }


def group_membership_from_record(
    row: Mapping[str, Any],
) -> GroupMembership:
    return GroupMembership(
        membership_id=row["membership_id"],
        group_id=row["group_id"],
        session_id=row["session_id"],
        actor_id=row["actor_id"],
        joined_at=row["joined_at"],
        role=GroupMemberRole(row["role"]),
        is_active=row["is_active"],
    )


# ---------------------------------------------------------------------
# TEACHER REVIEW GRANTS
# ---------------------------------------------------------------------

def review_grant_to_record(
    grant: TeacherReviewGrant,
) -> dict[str, Any]:
    return {
        "grant_id": grant.grant_id,
        "teacher_actor_id": grant.teacher_actor_id,
        "session_id": grant.session_id,
        "granted_at": grant.granted_at,
        "experiment_id": grant.experiment_id,
        "revoked_at": grant.revoked_at,
    }


def review_grant_from_record(
    row: Mapping[str, Any],
) -> TeacherReviewGrant:
    return TeacherReviewGrant(
        grant_id=row["grant_id"],
        teacher_actor_id=row["teacher_actor_id"],
        session_id=row["session_id"],
        granted_at=row["granted_at"],
        experiment_id=row["experiment_id"],
        revoked_at=row["revoked_at"],
    )