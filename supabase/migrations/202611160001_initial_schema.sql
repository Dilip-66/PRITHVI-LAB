-- PRITHVI LAB
-- Initial relational schema
-- PostgreSQL / Supabase
--
-- Domain ownership rules:
--   * A session is owned by one non-guest actor.
--   * A group belongs to exactly one session.
--   * An experiment belongs permanently to exactly one group.
--   * Teacher review requires an explicit, active-at-review-time grant.
--   * Experiment revisions and teacher reviews are append-only.
--   * Idempotency records survive process restarts.

-- ============================================================
-- 1. ACTORS
-- ============================================================

CREATE TABLE public.actors (
    actor_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    actor_type TEXT NOT NULL
        CHECK (actor_type IN ('teacher', 'student', 'guest')),

    display_name TEXT NOT NULL
        CHECK (length(trim(display_name)) > 0),

    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'suspended', 'deactivated')),

    user_id UUID,

    CONSTRAINT actors_guest_cannot_link_user
        CHECK (actor_type <> 'guest' OR user_id IS NULL)
);

CREATE UNIQUE INDEX actors_user_id_unique
    ON public.actors (user_id)
    WHERE user_id IS NOT NULL;


-- ============================================================
-- 2. CLASSROOM SESSIONS
-- ============================================================

CREATE TABLE public.classroom_sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    owner_actor_id UUID NOT NULL
        REFERENCES public.actors(actor_id) ON DELETE RESTRICT,

    join_code_hash TEXT NOT NULL
        CHECK (length(trim(join_code_hash)) > 0),

    created_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,

    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'closed', 'expired')),

    closed_at TIMESTAMPTZ,

    CONSTRAINT classroom_sessions_expiry_check
        CHECK (expires_at > created_at),

    CONSTRAINT classroom_sessions_closed_at_check
        CHECK (closed_at IS NULL OR closed_at >= created_at),

    CONSTRAINT classroom_sessions_join_code_unique
        UNIQUE (join_code_hash)
);

CREATE INDEX classroom_sessions_owner_idx
    ON public.classroom_sessions (owner_actor_id);

CREATE INDEX classroom_sessions_status_expiry_idx
    ON public.classroom_sessions (status, expires_at);


-- A session may be created by a teacher or student, but never a guest.
CREATE OR REPLACE FUNCTION public.validate_session_owner()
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

    IF owner_type IS NULL OR owner_type = 'guest' THEN
        RAISE EXCEPTION
            'A classroom session owner must be a teacher or student actor.';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER classroom_sessions_validate_owner
BEFORE INSERT OR UPDATE OF owner_actor_id
ON public.classroom_sessions
FOR EACH ROW
EXECUTE FUNCTION public.validate_session_owner();


-- Session ownership is permanent.
CREATE OR REPLACE FUNCTION public.prevent_session_owner_change()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.owner_actor_id IS DISTINCT FROM OLD.owner_actor_id THEN
        RAISE EXCEPTION 'Classroom session ownership cannot be changed.';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER classroom_sessions_owner_immutable
BEFORE UPDATE OF owner_actor_id
ON public.classroom_sessions
FOR EACH ROW
EXECUTE FUNCTION public.prevent_session_owner_change();


-- ============================================================
-- 3. SESSION MEMBERSHIPS
-- ============================================================

CREATE TABLE public.session_memberships (
    membership_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    session_id UUID NOT NULL
        REFERENCES public.classroom_sessions(session_id)
        ON DELETE RESTRICT,

    actor_id UUID NOT NULL
        REFERENCES public.actors(actor_id)
        ON DELETE RESTRICT,

    joined_at TIMESTAMPTZ NOT NULL,

    role TEXT NOT NULL DEFAULT 'participant'
        CHECK (role IN ('owner', 'participant')),

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    CONSTRAINT session_memberships_actor_unique
        UNIQUE (session_id, actor_id)
);

CREATE INDEX session_memberships_actor_idx
    ON public.session_memberships (actor_id);

CREATE INDEX session_memberships_active_idx
    ON public.session_memberships (session_id, is_active);


-- ============================================================
-- 4. CLASSROOM GROUPS
-- ============================================================

CREATE TABLE public.classroom_groups (
    group_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    session_id UUID NOT NULL
        REFERENCES public.classroom_sessions(session_id)
        ON DELETE RESTRICT,

    name TEXT NOT NULL
        CHECK (length(trim(name)) > 0),

    created_at TIMESTAMPTZ NOT NULL,

    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'archived')),

    archived_at TIMESTAMPTZ,

    CONSTRAINT classroom_groups_archived_at_check
        CHECK (archived_at IS NULL OR archived_at >= created_at),

    -- Required as the target of composite foreign keys below.
    CONSTRAINT classroom_groups_id_session_unique
        UNIQUE (group_id, session_id)
);

CREATE INDEX classroom_groups_session_idx
    ON public.classroom_groups (session_id);

CREATE INDEX classroom_groups_status_idx
    ON public.classroom_groups (session_id, status);


-- ============================================================
-- 5. GROUP MEMBERSHIPS
-- ============================================================

CREATE TABLE public.group_memberships (
    membership_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    group_id UUID NOT NULL
        REFERENCES public.classroom_groups(group_id)
        ON DELETE RESTRICT,

    actor_id UUID NOT NULL
        REFERENCES public.actors(actor_id)
        ON DELETE RESTRICT,

    joined_at TIMESTAMPTZ NOT NULL,

    role TEXT NOT NULL DEFAULT 'member'
        CHECK (role IN ('leader', 'member')),

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    CONSTRAINT group_memberships_actor_unique
        UNIQUE (group_id, actor_id)
);

CREATE INDEX group_memberships_actor_idx
    ON public.group_memberships (actor_id);

CREATE INDEX group_memberships_active_idx
    ON public.group_memberships (group_id, is_active);


-- ============================================================
-- 6. EXPERIMENTS
-- ============================================================

CREATE TABLE public.experiments (
    experiment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Persistence-level session scope. The Python Experiment model
    -- obtains this through its group; it is not a separate domain field.
    session_id UUID NOT NULL,

    group_id UUID NOT NULL,

    title TEXT NOT NULL
        CHECK (length(trim(title)) > 0),

    configuration JSONB NOT NULL
        CHECK (jsonb_typeof(configuration) = 'object'),

    prediction JSONB
        CHECK (prediction IS NULL OR jsonb_typeof(prediction) = 'object'),

    simulation JSONB
        CHECK (simulation IS NULL OR jsonb_typeof(simulation) = 'object'),

    theory JSONB
        CHECK (theory IS NULL OR jsonb_typeof(theory) = 'object'),

    -- Each item represents one TrialEvidence object.
    trials JSONB NOT NULL DEFAULT '[]'::JSONB
        CHECK (jsonb_typeof(trials) = 'array'),

    explanation TEXT,

    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (
            status IN ('draft', 'in_progress', 'submitted', 'reviewed')
        ),

    revision_number INTEGER NOT NULL DEFAULT 1
        CHECK (revision_number > 0),

    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,

    CONSTRAINT experiments_updated_at_check
        CHECK (updated_at >= created_at),

    -- Ensures that this group belongs to this exact session.
    CONSTRAINT experiments_group_session_fk
        FOREIGN KEY (group_id, session_id)
        REFERENCES public.classroom_groups(group_id, session_id)
        ON DELETE RESTRICT,

    -- Required for session-scoped teacher review grants.
    CONSTRAINT experiments_id_session_unique
        UNIQUE (experiment_id, session_id)
);

CREATE INDEX experiments_group_created_idx
    ON public.experiments (group_id, created_at DESC);

CREATE INDEX experiments_session_status_idx
    ON public.experiments (session_id, status);

CREATE INDEX experiments_status_updated_idx
    ON public.experiments (status, updated_at DESC);


-- Prevent duplicate trial numbers in the current aggregate.
CREATE OR REPLACE FUNCTION public.validate_experiment_trials()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF EXISTS (
        SELECT 1
          FROM jsonb_array_elements(NEW.trials) AS trial
         GROUP BY trial ->> 'trial_number'
        HAVING count(*) > 1
    ) THEN
        RAISE EXCEPTION
            'Trial numbers must be unique within an experiment.';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER experiments_validate_trials
BEFORE INSERT OR UPDATE OF trials
ON public.experiments
FOR EACH ROW
EXECUTE FUNCTION public.validate_experiment_trials();


-- An experiment can never be transferred to another group or session.
CREATE OR REPLACE FUNCTION public.prevent_experiment_ownership_change()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.group_id IS DISTINCT FROM OLD.group_id
       OR NEW.session_id IS DISTINCT FROM OLD.session_id THEN
        RAISE EXCEPTION
            'Experiment ownership is permanent and cannot be changed.';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER experiments_ownership_immutable
BEFORE UPDATE OF group_id, session_id
ON public.experiments
FOR EACH ROW
EXECUTE FUNCTION public.prevent_experiment_ownership_change();


-- ============================================================
-- 7. EXPERIMENT REVISIONS
-- ============================================================

CREATE TABLE public.experiment_revisions (
    revision_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    experiment_id UUID NOT NULL
        REFERENCES public.experiments(experiment_id)
        ON DELETE RESTRICT,

    revision_number INTEGER NOT NULL
        CHECK (revision_number > 0),

    snapshot JSONB NOT NULL
        CHECK (jsonb_typeof(snapshot) = 'object'),

    created_by_actor_id UUID NOT NULL
        REFERENCES public.actors(actor_id)
        ON DELETE RESTRICT,

    reason TEXT NOT NULL
        CHECK (length(trim(reason)) > 0),

    created_at TIMESTAMPTZ NOT NULL,

    CONSTRAINT experiment_revisions_number_unique
        UNIQUE (experiment_id, revision_number)
);

CREATE INDEX experiment_revisions_created_idx
    ON public.experiment_revisions (experiment_id, created_at DESC);


-- ============================================================
-- 8. TEACHER REVIEW GRANTS
-- ============================================================

CREATE TABLE public.teacher_review_grants (
    grant_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    teacher_actor_id UUID NOT NULL
        REFERENCES public.actors(actor_id)
        ON DELETE RESTRICT,

    session_id UUID NOT NULL
        REFERENCES public.classroom_sessions(session_id)
        ON DELETE RESTRICT,

    granted_at TIMESTAMPTZ NOT NULL,

    -- NULL means permission covers any experiment in the session.
    experiment_id UUID,

    revoked_at TIMESTAMPTZ,

    CONSTRAINT teacher_review_grants_revoked_at_check
        CHECK (revoked_at IS NULL OR revoked_at >= granted_at),

    -- If experiment_id is supplied, it must belong to this session.
    CONSTRAINT teacher_review_grants_experiment_session_fk
        FOREIGN KEY (experiment_id, session_id)
        REFERENCES public.experiments(experiment_id, session_id)
        ON DELETE RESTRICT
);

CREATE INDEX teacher_review_grants_teacher_session_idx
    ON public.teacher_review_grants (teacher_actor_id, session_id);

CREATE INDEX teacher_review_grants_experiment_idx
    ON public.teacher_review_grants (experiment_id)
    WHERE experiment_id IS NOT NULL;

CREATE INDEX teacher_review_grants_active_idx
    ON public.teacher_review_grants (
        teacher_actor_id,
        session_id,
        revoked_at
    );


CREATE OR REPLACE FUNCTION public.validate_teacher_review_grant()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    actor_type_value TEXT;
BEGIN
    SELECT actor_type
      INTO actor_type_value
      FROM public.actors
     WHERE actor_id = NEW.teacher_actor_id;

    IF actor_type_value IS DISTINCT FROM 'teacher' THEN
        RAISE EXCEPTION
            'Only teacher actors can receive teacher-review grants.';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER teacher_review_grants_validate_teacher
BEFORE INSERT OR UPDATE OF teacher_actor_id
ON public.teacher_review_grants
FOR EACH ROW
EXECUTE FUNCTION public.validate_teacher_review_grant();


-- ============================================================
-- 9. TEACHER REVIEWS
-- ============================================================

CREATE TABLE public.teacher_reviews (
    review_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    experiment_id UUID NOT NULL
        REFERENCES public.experiments(experiment_id)
        ON DELETE RESTRICT,

    reviewer_actor_id UUID NOT NULL
        REFERENCES public.actors(actor_id)
        ON DELETE RESTRICT,

    decision TEXT NOT NULL
        CHECK (decision IN ('approved', 'needs_revision', 'feedback_only')),

    feedback TEXT NOT NULL
        CHECK (length(trim(feedback)) > 0),

    created_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX teacher_reviews_experiment_created_idx
    ON public.teacher_reviews (experiment_id, created_at DESC);

CREATE INDEX teacher_reviews_reviewer_idx
    ON public.teacher_reviews (reviewer_actor_id);


-- A review must be written by a teacher with a grant that was valid
-- at the review timestamp. A session-wide grant or experiment-specific
-- grant is accepted.
CREATE OR REPLACE FUNCTION public.validate_teacher_review()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    experiment_session_id UUID;
    reviewer_type TEXT;
BEGIN
    SELECT session_id
      INTO experiment_session_id
      FROM public.experiments
     WHERE experiment_id = NEW.experiment_id;

    SELECT actor_type
      INTO reviewer_type
      FROM public.actors
     WHERE actor_id = NEW.reviewer_actor_id;

    IF reviewer_type IS DISTINCT FROM 'teacher' THEN
        RAISE EXCEPTION
            'Only teacher actors can submit teacher reviews.';
    END IF;

    IF NOT EXISTS (
        SELECT 1
          FROM public.teacher_review_grants AS grant_record
         WHERE grant_record.teacher_actor_id = NEW.reviewer_actor_id
           AND grant_record.session_id = experiment_session_id
           AND (
                grant_record.experiment_id IS NULL
                OR grant_record.experiment_id = NEW.experiment_id
           )
           AND grant_record.granted_at <= NEW.created_at
           AND (
                grant_record.revoked_at IS NULL
                OR grant_record.revoked_at >= NEW.created_at
           )
    ) THEN
        RAISE EXCEPTION
            'Teacher has no valid review grant for this experiment.';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER teacher_reviews_validate_permission
BEFORE INSERT
ON public.teacher_reviews
FOR EACH ROW
EXECUTE FUNCTION public.validate_teacher_review();


-- ============================================================
-- 10. DURABLE IDEMPOTENCY
-- ============================================================

CREATE TABLE public.idempotency_records (
    actor_id UUID NOT NULL
        REFERENCES public.actors(actor_id)
        ON DELETE RESTRICT,

    operation TEXT NOT NULL
        CHECK (length(trim(operation)) BETWEEN 1 AND 100),

    idempotency_key TEXT NOT NULL
        CHECK (length(trim(idempotency_key)) BETWEEN 1 AND 200),

    request_fingerprint TEXT NOT NULL
        CHECK (length(trim(request_fingerprint)) BETWEEN 1 AND 512),

    result_reference TEXT NOT NULL
        CHECK (length(trim(result_reference)) BETWEEN 1 AND 512),

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    PRIMARY KEY (actor_id, operation, idempotency_key)
);

CREATE INDEX idempotency_records_created_idx
    ON public.idempotency_records (created_at);


-- ============================================================
-- 11. APPEND-ONLY RECORD PROTECTION
-- ============================================================

CREATE OR REPLACE FUNCTION public.prevent_record_mutation()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION
        'This record is immutable; create a new record instead.';
END;
$$;

CREATE TRIGGER experiment_revisions_append_only
BEFORE UPDATE OR DELETE
ON public.experiment_revisions
FOR EACH ROW
EXECUTE FUNCTION public.prevent_record_mutation();

CREATE TRIGGER teacher_reviews_append_only
BEFORE UPDATE OR DELETE
ON public.teacher_reviews
FOR EACH ROW
EXECUTE FUNCTION public.prevent_record_mutation();


-- ============================================================
-- 12. ROW LEVEL SECURITY
-- ============================================================
-- No client-facing policies are created in this migration.
-- Access is intended through the trusted backend. Do not expose
-- the Supabase service-role key to the browser or mobile client.

ALTER TABLE public.actors ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.classroom_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.session_memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.classroom_groups ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.group_memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.experiments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.experiment_revisions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.teacher_review_grants ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.teacher_reviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.idempotency_records ENABLE ROW LEVEL SECURITY;

-- ============================================================
-- 13. ADDITIONAL PROTECTIONS
-- ============================================================

-- Actor type and external identity are permanent.
CREATE OR REPLACE FUNCTION public.prevent_actor_identity_change()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.actor_type IS DISTINCT FROM OLD.actor_type
       OR NEW.user_id IS DISTINCT FROM OLD.user_id THEN
        RAISE EXCEPTION
            'Actor type and linked user identity cannot be changed.';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER actors_identity_immutable
BEFORE UPDATE OF actor_type, user_id
ON public.actors
FOR EACH ROW
EXECUTE FUNCTION public.prevent_actor_identity_change();


-- ============================================================
-- 14. ADDITIONAL INTEGRITY TRIGGERS
-- ============================================================

-- Prevent classroom groups from being transferred between sessions.
CREATE OR REPLACE FUNCTION public.prevent_group_session_change()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.session_id IS DISTINCT FROM OLD.session_id THEN
        RAISE EXCEPTION
            'A classroom group cannot be transferred to another session.';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER classroom_groups_session_immutable
BEFORE UPDATE ON public.classroom_groups
FOR EACH ROW
EXECUTE FUNCTION public.prevent_group_session_change();


-- Preserve teacher review grant identity and scope.
-- Only allow revocation; never allow a revoked grant to be reactivated or altered.
CREATE OR REPLACE FUNCTION public.prevent_review_grant_scope_change()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.grant_id IS DISTINCT FROM OLD.grant_id
       OR NEW.teacher_actor_id IS DISTINCT FROM OLD.teacher_actor_id
       OR NEW.session_id IS DISTINCT FROM OLD.session_id
       OR NEW.experiment_id IS DISTINCT FROM OLD.experiment_id
       OR NEW.granted_at IS DISTINCT FROM OLD.granted_at THEN
        RAISE EXCEPTION
            'Teacher review grant identity and scope cannot be changed.';
    END IF;

    IF OLD.revoked_at IS NOT NULL
       AND NEW.revoked_at IS DISTINCT FROM OLD.revoked_at THEN
        RAISE EXCEPTION
            'A revoked teacher review grant cannot be changed.';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER teacher_review_grants_scope_immutable
BEFORE UPDATE ON public.teacher_review_grants
FOR EACH ROW
EXECUTE FUNCTION public.prevent_review_grant_scope_change();
