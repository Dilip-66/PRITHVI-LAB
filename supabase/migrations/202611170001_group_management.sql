-- Phase 4.4: Classroom group management invariants.

BEGIN;

-- Backfill the owning session for every existing group membership.
ALTER TABLE public.group_memberships
    ADD COLUMN session_id UUID;

UPDATE public.group_memberships AS gm
SET session_id = cg.session_id
FROM public.classroom_groups AS cg
WHERE cg.group_id = gm.group_id;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM public.group_memberships
        WHERE session_id IS NULL
    ) THEN
        RAISE EXCEPTION
            'Cannot backfill group_memberships.session_id.';
    END IF;

    IF EXISTS (
        SELECT session_id, actor_id
        FROM public.group_memberships
        WHERE is_active = TRUE
        GROUP BY session_id, actor_id
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION
            'Existing students have multiple active group assignments. '
            'Resolve duplicates before applying Phase 4.4.';
    END IF;

    IF EXISTS (
        SELECT group_id
        FROM public.group_memberships
        WHERE is_active = TRUE AND role = 'leader'
        GROUP BY group_id
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION
            'Existing groups have multiple active leaders. '
            'Resolve duplicates before applying Phase 4.4.';
    END IF;

    IF EXISTS (
        SELECT session_id, lower(trim(name))
        FROM public.classroom_groups
        WHERE status = 'active'
        GROUP BY session_id, lower(trim(name))
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION
            'Existing sessions have duplicate active group names. '
            'Rename duplicates before applying Phase 4.4.';
    END IF;
END;
$$;

ALTER TABLE public.group_memberships
    ALTER COLUMN session_id SET NOT NULL;

ALTER TABLE public.group_memberships
    ADD CONSTRAINT group_memberships_group_session_fk
    FOREIGN KEY (group_id, session_id)
    REFERENCES public.classroom_groups (group_id, session_id)
    ON DELETE RESTRICT;

-- A student can have only one active group assignment per session.
CREATE UNIQUE INDEX group_memberships_one_active_per_session
    ON public.group_memberships (session_id, actor_id)
    WHERE is_active = TRUE;

-- At most one active leader per group.
CREATE UNIQUE INDEX group_memberships_one_active_leader
    ON public.group_memberships (group_id)
    WHERE is_active = TRUE AND role = 'leader';

-- Active group names must be unique within a session, case-insensitively.
CREATE UNIQUE INDEX classroom_groups_active_name_unique
    ON public.classroom_groups (session_id, lower(trim(name)))
    WHERE status = 'active';

CREATE INDEX group_memberships_session_actor_idx
    ON public.group_memberships (session_id, actor_id);

COMMIT;
