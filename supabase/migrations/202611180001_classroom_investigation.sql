-- PRITHVI LAB
-- Classroom Investigation Management
--
-- Adds the persistent classroom container and the investigation-session
-- layer on top of the existing session/group/experiment kernel.
--
-- Domain ownership rules (unchanged):
--   * An investigation session IS a classroom_sessions row (extended with
--     investigation metadata). Groups, experiments, revisions, grants,
--     reviews and idempotency therefore work exactly as before.
--   * A classroom belongs to exactly one teacher actor.
--   * A group belongs to exactly one session (as before); classrooms own
--     a roster of sessions, and new investigation sessions clone groups
--     and memberships from the classroom's previous session.
--   * Group-scoped access uses signed, scoped, revocable credentials.
--   * Experiment lifecycle and scientific calculations are unchanged.

BEGIN;

-- ============================================================
-- 1. PERSISTENT CLASSROOMS
-- ============================================================

CREATE TABLE public.classrooms (
    classroom_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    owner_actor_id UUID NOT NULL
        REFERENCES public.actors(actor_id) ON DELETE RESTRICT,

    name TEXT NOT NULL
        CHECK (length(trim(name)) > 0),

    grade_level TEXT NOT NULL
        CHECK (length(trim(grade_level)) > 0),

    academic_year TEXT NOT NULL
        CHECK (length(trim(academic_year)) > 0),

    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'archived')),

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX classrooms_owner_idx
    ON public.classrooms (owner_actor_id);

CREATE INDEX classrooms_owner_status_idx
    ON public.classrooms (owner_actor_id, status);

CREATE OR REPLACE FUNCTION public.validate_classroom_owner()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    owner_type TEXT;
BEGIN
    SELECT actor_type
      INTO owner_type
      FROM public.actors
     WHERE actor_id = NEW.owner_actor_id;

    IF owner_type IS DISTINCT FROM 'teacher' THEN
        RAISE EXCEPTION
            'A classroom must be owned by a teacher actor.';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER classrooms_validate_owner
BEFORE INSERT OR UPDATE OF owner_actor_id
ON public.classrooms
FOR EACH ROW
EXECUTE FUNCTION public.validate_classroom_owner();

CREATE OR REPLACE FUNCTION public.prevent_classroom_owner_change()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.owner_actor_id IS DISTINCT FROM OLD.owner_actor_id THEN
        RAISE EXCEPTION
            'Classroom ownership cannot be changed.';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER classrooms_owner_immutable
BEFORE UPDATE OF owner_actor_id
ON public.classrooms
FOR EACH ROW
EXECUTE FUNCTION public.prevent_classroom_owner_change();


-- ============================================================
-- 2. EXTEND CLASSROOM SESSIONS INTO INVESTIGATION SESSIONS
-- ============================================================
-- An investigation session is a classroom_sessions row with
-- investigation metadata. Draft/paused join the existing status
-- vocabulary. join_code_hash stays NOT NULL: drafts store a digest
-- of a random placeholder that is replaced when the session starts.

ALTER TABLE public.classroom_sessions
    ADD COLUMN classroom_id UUID
        REFERENCES public.classrooms(classroom_id) ON DELETE RESTRICT,
    ADD COLUMN title TEXT NOT NULL DEFAULT 'Investigation',
    ADD COLUMN experiment_key TEXT NOT NULL DEFAULT 'simple-pendulum'
        CHECK (length(trim(experiment_key)) > 0),
    ADD COLUMN experiment_version TEXT NOT NULL DEFAULT '1.0.0'
        CHECK (length(trim(experiment_version)) > 0),
    ADD COLUMN access_mode TEXT NOT NULL DEFAULT 'student_devices'
        CHECK (access_mode IN ('shared_device', 'student_devices')),
    ADD COLUMN started_at TIMESTAMPTZ,
    ADD COLUMN paused_at TIMESTAMPTZ,
    ADD COLUMN access_epoch INTEGER NOT NULL DEFAULT 0
        CHECK (access_epoch >= 0);

ALTER TABLE public.classroom_sessions
    DROP CONSTRAINT classroom_sessions_status_check;

ALTER TABLE public.classroom_sessions
    ADD CONSTRAINT classroom_sessions_status_check
    CHECK (status IN ('draft', 'active', 'paused', 'closed', 'expired'));

CREATE INDEX classroom_sessions_classroom_idx
    ON public.classroom_sessions (classroom_id);

CREATE INDEX classroom_sessions_classroom_status_idx
    ON public.classroom_sessions (classroom_id, status);


-- ============================================================
-- 3. GROUP RUNNER ACTORS
-- ============================================================
-- Each group receives a dedicated, non-login student actor
-- ("group runner") at session start. Scoped group credentials
-- resolve to this actor so the existing experiment domain and its
-- membership checks keep working unchanged, and revisions record
-- the group rather than a teacher or an external user.

ALTER TABLE public.classroom_groups
    ADD COLUMN runner_actor_id UUID
        REFERENCES public.actors(actor_id) ON DELETE RESTRICT;


-- ============================================================
-- 4. GROUP ACCESS CREDENTIALS (per-group PIN)
-- ============================================================

CREATE TABLE public.group_access_credentials (
    credential_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    session_id UUID NOT NULL
        REFERENCES public.classroom_sessions(session_id)
        ON DELETE RESTRICT,

    group_id UUID NOT NULL,

    credential_hash TEXT NOT NULL
        CHECK (length(trim(credential_hash)) > 0),

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    revoked_at TIMESTAMPTZ,
    last_used_at TIMESTAMPTZ,

    CONSTRAINT group_access_credentials_group_session_fk
        FOREIGN KEY (group_id, session_id)
        REFERENCES public.classroom_groups (group_id, session_id)
        ON DELETE RESTRICT,

    CONSTRAINT group_access_credentials_session_group_unique
        UNIQUE (session_id, group_id)
);

CREATE UNIQUE INDEX group_access_credentials_hash_unique
    ON public.group_access_credentials (credential_hash)
    WHERE revoked_at IS NULL;


-- ============================================================
-- 5. SHARED DEVICE WORKSPACE STATE
-- ============================================================

CREATE TABLE public.session_workspace_states (
    session_id UUID PRIMARY KEY
        REFERENCES public.classroom_sessions(session_id)
        ON DELETE CASCADE,

    active_group_id UUID,

    locked BOOLEAN NOT NULL DEFAULT FALSE,

    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT session_workspace_states_group_fk
        FOREIGN KEY (active_group_id, session_id)
        REFERENCES public.classroom_groups (group_id, session_id)
        ON DELETE RESTRICT
);


-- ============================================================
-- 6. GROUP ROLE ASSIGNMENTS
-- ============================================================
-- Session-scoped role assignments. A member holds at most one
-- role per group per session; a role may be held by one member
-- per group per session unless the teacher assigns multiple
-- members the same role (allowed deliberately).

CREATE TABLE public.group_role_assignments (
    assignment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    session_id UUID NOT NULL,

    group_id UUID NOT NULL,

    actor_id UUID NOT NULL
        REFERENCES public.actors(actor_id) ON DELETE RESTRICT,

    role TEXT NOT NULL
        CHECK (role IN ('experimenter', 'recorder', 'observer', 'explainer')),

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT group_role_assignments_group_session_fk
        FOREIGN KEY (group_id, session_id)
        REFERENCES public.classroom_groups (group_id, session_id)
        ON DELETE CASCADE,

    CONSTRAINT group_role_assignments_member_unique
        UNIQUE (session_id, group_id, actor_id)
);

CREATE INDEX group_role_assignments_session_idx
    ON public.group_role_assignments (session_id);

CREATE INDEX group_role_assignments_group_idx
    ON public.group_role_assignments (group_id);


-- ============================================================
-- 7. AUDIT EVENTS
-- ============================================================

CREATE TABLE public.audit_events (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    actor_id UUID
        REFERENCES public.actors(actor_id) ON DELETE RESTRICT,

    session_id UUID
        REFERENCES public.classroom_sessions(session_id) ON DELETE RESTRICT,

    classroom_id UUID
        REFERENCES public.classrooms(classroom_id) ON DELETE RESTRICT,

    action TEXT NOT NULL
        CHECK (length(trim(action)) > 0),

    details JSONB NOT NULL DEFAULT '{}'::jsonb,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX audit_events_session_idx
    ON public.audit_events (session_id, created_at DESC);

CREATE INDEX audit_events_classroom_idx
    ON public.audit_events (classroom_id, created_at DESC);


-- ============================================================
-- 8. TEACHER REVIEW DECISIONS + REVIEWED REVISION
-- ============================================================

ALTER TABLE public.teacher_reviews
    ADD COLUMN reviewed_revision_number INTEGER
    CHECK (
        reviewed_revision_number IS NULL
        OR reviewed_revision_number > 0
    );

ALTER TABLE public.teacher_reviews
    DROP CONSTRAINT teacher_reviews_decision_check;

ALTER TABLE public.teacher_reviews
    ADD CONSTRAINT teacher_reviews_decision_check
    CHECK (
        decision IN (
            'approved',
            'needs_revision',
            'feedback_only',
            'accepted',
            'returned_for_correction',
            'rejected'
        )
    );


-- ============================================================
-- 9. ROW LEVEL SECURITY
-- ============================================================
-- Backend-mediated access only, consistent with the existing schema.

ALTER TABLE public.classrooms ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.group_access_credentials ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.session_workspace_states ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.group_role_assignments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_events ENABLE ROW LEVEL SECURITY;

COMMIT;
