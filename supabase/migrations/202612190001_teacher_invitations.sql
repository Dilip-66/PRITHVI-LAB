-- PRITHVI LAB
-- Teacher invitations: trusted, controlled teacher provisioning.
--
-- Teacher actors are NOT self-provisioned. An existing teacher (or the
-- bootstrap administrator) creates an invitation for a specific email.
-- The invitee signs up with Supabase and presents the invitation token
-- to /api/v1/teacher/auth/sync, which validates the token against this
-- table before creating a teacher actor.
--
-- A teacher actor can only be created when:
--   1. An unexpired, unused invitation exists for the user's email, AND
--   2. The invitation token presented matches the stored token.
--
-- This prevents students and arbitrary authenticated users from
-- self-promoting to teacher.

BEGIN;

CREATE TABLE public.teacher_invitations (
    invitation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    email TEXT NOT NULL
        CHECK (length(trim(email)) > 0),

    token TEXT NOT NULL
        CHECK (length(trim(token)) > 0),

    invited_by_actor_id UUID
        REFERENCES public.actors(actor_id) ON DELETE SET NULL,

    expires_at TIMESTAMPTZ NOT NULL,

    used_at TIMESTAMPTZ,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT teacher_invitations_used_at_check
        CHECK (used_at IS NULL OR used_at >= created_at)
);

CREATE UNIQUE INDEX teacher_invitations_email_unique
    ON public.teacher_invitations (email)
    WHERE used_at IS NULL;

CREATE UNIQUE INDEX teacher_invitations_token_unique
    ON public.teacher_invitations (token)
    WHERE used_at IS NULL;

CREATE INDEX teacher_invitations_email_idx
    ON public.teacher_invitations (email);

CREATE INDEX teacher_invitations_token_idx
    ON public.teacher_invitations (token)
    WHERE used_at IS NULL;

CREATE INDEX teacher_invitations_expires_idx
    ON public.teacher_invitations (expires_at);

ALTER TABLE public.teacher_invitations ENABLE ROW LEVEL SECURITY;

COMMIT;
