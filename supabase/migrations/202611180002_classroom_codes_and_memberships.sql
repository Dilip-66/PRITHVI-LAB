-- PRITHVI LAB
-- Classroom join codes + persistent classroom memberships
--
-- Account-based student identity: a student signs up with Supabase Auth
-- (actor of type 'student' linked by user_id). A classroom code grants
-- MEMBERSHIP only — it is never a login credential, and it carries no
-- permissions beyond "may see this classroom in their workspace".
--
--   * classrooms.join_code_hash — HMAC digest of the 6-char code
--     (domain-separated with the 'classroom:' prefix so digests can
--     never collide with investigation-session codes).
--   * Raw codes are shown once at generation/rotation; only digests
--     are persisted.
--   * classroom_memberships — one active row per (classroom, actor).
--     Teachers revoke by flipping status to 'removed'.

BEGIN;

ALTER TABLE public.classrooms
    ADD COLUMN join_code_hash TEXT,
    ADD COLUMN join_code_rotated_at TIMESTAMPTZ;

CREATE UNIQUE INDEX classrooms_join_code_unique
    ON public.classrooms (join_code_hash)
    WHERE join_code_hash IS NOT NULL;

CREATE TABLE public.classroom_memberships (
    membership_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    classroom_id UUID NOT NULL
        REFERENCES public.classrooms(classroom_id) ON DELETE CASCADE,

    actor_id UUID NOT NULL
        REFERENCES public.actors(actor_id) ON DELETE CASCADE,

    role TEXT NOT NULL DEFAULT 'student'
        CHECK (role IN ('student')),

    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'removed')),

    joined_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    removed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT classroom_memberships_classroom_actor_unique
        UNIQUE (classroom_id, actor_id)
);

CREATE INDEX classroom_memberships_actor_idx
    ON public.classroom_memberships (actor_id, status);

CREATE INDEX classroom_memberships_classroom_idx
    ON public.classroom_memberships (classroom_id, status);

ALTER TABLE public.classroom_memberships ENABLE ROW LEVEL SECURITY;

COMMIT;
