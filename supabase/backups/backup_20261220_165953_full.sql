-- PRITHVI LAB Logical Backup (Full)
-- Generated: 2026-12-20T16:59:53.567699
-- Database: Supabase (prithvi-lab)
-- Schema: public


-- Table: actors
CREATE TABLE IF NOT EXISTS public.actors (
    actor_id uuid NOT NULL DEFAULT gen_random_uuid(),
    actor_type text NOT NULL,
    display_name text NOT NULL,
    status text NOT NULL DEFAULT 'active'::text,
    user_id uuid
);

ALTER TABLE public.actors ADD CONSTRAINT actors_actor_type_check CHECK ((actor_type = ANY (ARRAY['teacher'::text, 'student'::text, 'guest'::text])));
ALTER TABLE public.actors ADD CONSTRAINT actors_display_name_check CHECK ((length(TRIM(BOTH FROM display_name)) > 0));
ALTER TABLE public.actors ADD CONSTRAINT actors_guest_cannot_link_user CHECK (((actor_type <> 'guest'::text) OR (user_id IS NULL)));
ALTER TABLE public.actors ADD CONSTRAINT actors_pkey PRIMARY KEY (actor_id);
ALTER TABLE public.actors ADD CONSTRAINT actors_status_check CHECK ((status = ANY (ARRAY['active'::text, 'suspended'::text, 'deactivated'::text])));

CREATE UNIQUE INDEX actors_pkey ON public.actors USING btree (actor_id);
CREATE UNIQUE INDEX actors_user_id_unique ON public.actors USING btree (user_id) WHERE (user_id IS NOT NULL);

-- Data for actors: 1662 rows
<memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755b40><memory at 0x10a755900><memory at 0x10a755b40><memory at 0x10a755900><memory at 0x10a755b40><memory at 0x10a755900><memory at 0x10a755b40><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80><memory at 0x10a755900><memory at 0x10a755a80>
-- End data for actors


-- Table: audit_events
CREATE TABLE IF NOT EXISTS public.audit_events (
    event_id uuid NOT NULL DEFAULT gen_random_uuid(),
    actor_id uuid,
    session_id uuid,
    classroom_id uuid,
    action text NOT NULL,
    details jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.audit_events ADD CONSTRAINT audit_events_action_check CHECK ((length(TRIM(BOTH FROM action)) > 0));
ALTER TABLE public.audit_events ADD CONSTRAINT audit_events_actor_id_fkey FOREIGN KEY (actor_id) REFERENCES actors(actor_id) ON DELETE RESTRICT;
ALTER TABLE public.audit_events ADD CONSTRAINT audit_events_classroom_id_fkey FOREIGN KEY (classroom_id) REFERENCES classrooms(classroom_id) ON DELETE RESTRICT;
ALTER TABLE public.audit_events ADD CONSTRAINT audit_events_pkey PRIMARY KEY (event_id);
ALTER TABLE public.audit_events ADD CONSTRAINT audit_events_session_id_fkey FOREIGN KEY (session_id) REFERENCES classroom_sessions(session_id) ON DELETE RESTRICT;

CREATE INDEX audit_events_classroom_idx ON public.audit_events USING btree (classroom_id, created_at DESC);
CREATE UNIQUE INDEX audit_events_pkey ON public.audit_events USING btree (event_id);
CREATE INDEX audit_events_session_idx ON public.audit_events USING btree (session_id, created_at DESC);

-- Data for audit_events: 868 rows
<memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755900><memory at 0x10a7559c0><memory at 0x10a755900><memory at 0x10a7559c0><memory at 0x10a755900><memory at 0x10a7559c0><memory at 0x10a755900><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80>
-- End data for audit_events


-- Table: classroom_groups
CREATE TABLE IF NOT EXISTS public.classroom_groups (
    group_id uuid NOT NULL DEFAULT gen_random_uuid(),
    session_id uuid NOT NULL,
    name text NOT NULL,
    created_at timestamp with time zone NOT NULL,
    status text NOT NULL DEFAULT 'active'::text,
    archived_at timestamp with time zone,
    runner_actor_id uuid
);

ALTER TABLE public.classroom_groups ADD CONSTRAINT classroom_groups_archived_at_check CHECK (((archived_at IS NULL) OR (archived_at >= created_at)));
ALTER TABLE public.classroom_groups ADD CONSTRAINT classroom_groups_id_session_unique UNIQUE (group_id, session_id);
ALTER TABLE public.classroom_groups ADD CONSTRAINT classroom_groups_name_check CHECK ((length(TRIM(BOTH FROM name)) > 0));
ALTER TABLE public.classroom_groups ADD CONSTRAINT classroom_groups_pkey PRIMARY KEY (group_id);
ALTER TABLE public.classroom_groups ADD CONSTRAINT classroom_groups_runner_actor_id_fkey FOREIGN KEY (runner_actor_id) REFERENCES actors(actor_id) ON DELETE RESTRICT;
ALTER TABLE public.classroom_groups ADD CONSTRAINT classroom_groups_session_id_fkey FOREIGN KEY (session_id) REFERENCES classroom_sessions(session_id) ON DELETE RESTRICT;
ALTER TABLE public.classroom_groups ADD CONSTRAINT classroom_groups_status_check CHECK ((status = ANY (ARRAY['active'::text, 'archived'::text])));

CREATE UNIQUE INDEX classroom_groups_active_name_unique ON public.classroom_groups USING btree (session_id, lower(TRIM(BOTH FROM name))) WHERE (status = 'active'::text);
CREATE UNIQUE INDEX classroom_groups_id_session_unique ON public.classroom_groups USING btree (group_id, session_id);
CREATE UNIQUE INDEX classroom_groups_pkey ON public.classroom_groups USING btree (group_id);
CREATE INDEX classroom_groups_session_idx ON public.classroom_groups USING btree (session_id);
CREATE INDEX classroom_groups_status_idx ON public.classroom_groups USING btree (session_id, status);

-- Data for classroom_groups: 591 rows
<memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755900><memory at 0x10a755780><memory at 0x10a755900><memory at 0x10a755780><memory at 0x10a755900><memory at 0x10a755780><memory at 0x10a755900><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780><memory at 0x10a755a80><memory at 0x10a755780>
-- End data for classroom_groups


-- Table: classroom_memberships
CREATE TABLE IF NOT EXISTS public.classroom_memberships (
    membership_id uuid NOT NULL DEFAULT gen_random_uuid(),
    classroom_id uuid NOT NULL,
    actor_id uuid NOT NULL,
    role text NOT NULL DEFAULT 'student'::text,
    status text NOT NULL DEFAULT 'active'::text,
    joined_at timestamp with time zone NOT NULL DEFAULT now(),
    removed_at timestamp with time zone,
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    updated_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.classroom_memberships ADD CONSTRAINT classroom_memberships_actor_id_fkey FOREIGN KEY (actor_id) REFERENCES actors(actor_id) ON DELETE CASCADE;
ALTER TABLE public.classroom_memberships ADD CONSTRAINT classroom_memberships_classroom_actor_unique UNIQUE (classroom_id, actor_id);
ALTER TABLE public.classroom_memberships ADD CONSTRAINT classroom_memberships_classroom_id_fkey FOREIGN KEY (classroom_id) REFERENCES classrooms(classroom_id) ON DELETE CASCADE;
ALTER TABLE public.classroom_memberships ADD CONSTRAINT classroom_memberships_pkey PRIMARY KEY (membership_id);
ALTER TABLE public.classroom_memberships ADD CONSTRAINT classroom_memberships_role_check CHECK ((role = 'student'::text));
ALTER TABLE public.classroom_memberships ADD CONSTRAINT classroom_memberships_status_check CHECK ((status = ANY (ARRAY['active'::text, 'removed'::text])));

CREATE INDEX classroom_memberships_actor_idx ON public.classroom_memberships USING btree (actor_id, status);
CREATE UNIQUE INDEX classroom_memberships_classroom_actor_unique ON public.classroom_memberships USING btree (classroom_id, actor_id);
CREATE INDEX classroom_memberships_classroom_idx ON public.classroom_memberships USING btree (classroom_id, status);
CREATE UNIQUE INDEX classroom_memberships_pkey ON public.classroom_memberships USING btree (membership_id);

-- Data for classroom_memberships: 185 rows
<memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755600><memory at 0x10a755b40><memory at 0x10a755600><memory at 0x10a755b40><memory at 0x10a755600><memory at 0x10a755b40><memory at 0x10a755600><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40><memory at 0x10a755780><memory at 0x10a755b40>
-- End data for classroom_memberships


-- Table: classroom_sessions
CREATE TABLE IF NOT EXISTS public.classroom_sessions (
    session_id uuid NOT NULL DEFAULT gen_random_uuid(),
    owner_actor_id uuid NOT NULL,
    join_code_hash text NOT NULL,
    created_at timestamp with time zone NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    status text NOT NULL DEFAULT 'active'::text,
    closed_at timestamp with time zone,
    classroom_id uuid,
    title text NOT NULL DEFAULT 'Investigation'::text,
    experiment_key text NOT NULL DEFAULT 'simple-pendulum'::text,
    experiment_version text NOT NULL DEFAULT '1.0.0'::text,
    access_mode text NOT NULL DEFAULT 'student_devices'::text,
    started_at timestamp with time zone,
    paused_at timestamp with time zone,
    access_epoch integer NOT NULL DEFAULT 0
);

ALTER TABLE public.classroom_sessions ADD CONSTRAINT classroom_sessions_access_epoch_check CHECK ((access_epoch >= 0));
ALTER TABLE public.classroom_sessions ADD CONSTRAINT classroom_sessions_access_mode_check CHECK ((access_mode = ANY (ARRAY['shared_device'::text, 'student_devices'::text])));
ALTER TABLE public.classroom_sessions ADD CONSTRAINT classroom_sessions_classroom_id_fkey FOREIGN KEY (classroom_id) REFERENCES classrooms(classroom_id) ON DELETE RESTRICT;
ALTER TABLE public.classroom_sessions ADD CONSTRAINT classroom_sessions_closed_at_check CHECK (((closed_at IS NULL) OR (closed_at >= created_at)));
ALTER TABLE public.classroom_sessions ADD CONSTRAINT classroom_sessions_experiment_key_check CHECK ((length(TRIM(BOTH FROM experiment_key)) > 0));
ALTER TABLE public.classroom_sessions ADD CONSTRAINT classroom_sessions_experiment_version_check CHECK ((length(TRIM(BOTH FROM experiment_version)) > 0));
ALTER TABLE public.classroom_sessions ADD CONSTRAINT classroom_sessions_expiry_check CHECK ((expires_at > created_at));
ALTER TABLE public.classroom_sessions ADD CONSTRAINT classroom_sessions_join_code_hash_check CHECK ((length(TRIM(BOTH FROM join_code_hash)) > 0));
ALTER TABLE public.classroom_sessions ADD CONSTRAINT classroom_sessions_join_code_unique UNIQUE (join_code_hash);
ALTER TABLE public.classroom_sessions ADD CONSTRAINT classroom_sessions_owner_actor_id_fkey FOREIGN KEY (owner_actor_id) REFERENCES actors(actor_id) ON DELETE RESTRICT;
ALTER TABLE public.classroom_sessions ADD CONSTRAINT classroom_sessions_pkey PRIMARY KEY (session_id);
ALTER TABLE public.classroom_sessions ADD CONSTRAINT classroom_sessions_status_check CHECK ((status = ANY (ARRAY['draft'::text, 'active'::text, 'paused'::text, 'closed'::text, 'expired'::text])));

CREATE INDEX classroom_sessions_classroom_idx ON public.classroom_sessions USING btree (classroom_id);
CREATE INDEX classroom_sessions_classroom_status_idx ON public.classroom_sessions USING btree (classroom_id, status);
CREATE UNIQUE INDEX classroom_sessions_join_code_unique ON public.classroom_sessions USING btree (join_code_hash);
CREATE INDEX classroom_sessions_owner_idx ON public.classroom_sessions USING btree (owner_actor_id);
CREATE UNIQUE INDEX classroom_sessions_pkey ON public.classroom_sessions USING btree (session_id);
CREATE INDEX classroom_sessions_status_expiry_idx ON public.classroom_sessions USING btree (status, expires_at);

-- Data for classroom_sessions: 483 rows
<memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0><memory at 0x10a755b40><memory at 0x10a7559c0>
-- End data for classroom_sessions


-- Table: classrooms
CREATE TABLE IF NOT EXISTS public.classrooms (
    classroom_id uuid NOT NULL DEFAULT gen_random_uuid(),
    owner_actor_id uuid NOT NULL,
    name text NOT NULL,
    grade_level text NOT NULL,
    academic_year text NOT NULL,
    status text NOT NULL DEFAULT 'active'::text,
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    updated_at timestamp with time zone NOT NULL DEFAULT now(),
    join_code_hash text,
    join_code_rotated_at timestamp with time zone
);

ALTER TABLE public.classrooms ADD CONSTRAINT classrooms_academic_year_check CHECK ((length(TRIM(BOTH FROM academic_year)) > 0));
ALTER TABLE public.classrooms ADD CONSTRAINT classrooms_grade_level_check CHECK ((length(TRIM(BOTH FROM grade_level)) > 0));
ALTER TABLE public.classrooms ADD CONSTRAINT classrooms_name_check CHECK ((length(TRIM(BOTH FROM name)) > 0));
ALTER TABLE public.classrooms ADD CONSTRAINT classrooms_owner_actor_id_fkey FOREIGN KEY (owner_actor_id) REFERENCES actors(actor_id) ON DELETE RESTRICT;
ALTER TABLE public.classrooms ADD CONSTRAINT classrooms_pkey PRIMARY KEY (classroom_id);
ALTER TABLE public.classrooms ADD CONSTRAINT classrooms_status_check CHECK ((status = ANY (ARRAY['active'::text, 'archived'::text])));

CREATE UNIQUE INDEX classrooms_join_code_unique ON public.classrooms USING btree (join_code_hash) WHERE (join_code_hash IS NOT NULL);
CREATE INDEX classrooms_owner_idx ON public.classrooms USING btree (owner_actor_id);
CREATE INDEX classrooms_owner_status_idx ON public.classrooms USING btree (owner_actor_id, status);
CREATE UNIQUE INDEX classrooms_pkey ON public.classrooms USING btree (classroom_id);

-- Data for classrooms: 614 rows
<memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a755b40><memory at 0x10a755840><memory at 0x10a755b40><memory at 0x10a755840><memory at 0x10a755b40><memory at 0x10a755840><memory at 0x10a755b40><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0><memory at 0x10a755840><memory at 0x10a7559c0>
-- End data for classrooms


-- Table: equipment_booking_events
CREATE TABLE IF NOT EXISTS public.equipment_booking_events (
    event_id uuid NOT NULL DEFAULT gen_random_uuid(),
    booking_id uuid NOT NULL,
    actor_id uuid NOT NULL,
    actor_role text NOT NULL,
    previous_status text,
    new_status text NOT NULL,
    reason text,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.equipment_booking_events ADD CONSTRAINT equipment_booking_events_actor_id_fkey FOREIGN KEY (actor_id) REFERENCES actors(actor_id);
ALTER TABLE public.equipment_booking_events ADD CONSTRAINT equipment_booking_events_booking_id_fkey FOREIGN KEY (booking_id) REFERENCES equipment_bookings(booking_id) ON DELETE CASCADE;
ALTER TABLE public.equipment_booking_events ADD CONSTRAINT equipment_booking_events_pkey PRIMARY KEY (event_id);

CREATE INDEX equipment_booking_events_booking_idx ON public.equipment_booking_events USING btree (booking_id, created_at);
CREATE UNIQUE INDEX equipment_booking_events_pkey ON public.equipment_booking_events USING btree (event_id);

-- Data for equipment_booking_events: 0 rows
-- End data for equipment_booking_events


-- Table: equipment_bookings
CREATE TABLE IF NOT EXISTS public.equipment_bookings (
    booking_id uuid NOT NULL DEFAULT gen_random_uuid(),
    booking_reference text NOT NULL,
    kit_id uuid NOT NULL,
    school_id uuid NOT NULL,
    requested_by uuid NOT NULL,
    assigned_teacher_id uuid,
    experiment_id text,
    purpose text NOT NULL DEFAULT ''::text,
    start_at timestamp with time zone NOT NULL,
    end_at timestamp with time zone NOT NULL,
    groups_count smallint NOT NULL DEFAULT 1,
    delivery_method text NOT NULL,
    delivery_location_id uuid,
    contact_person text NOT NULL DEFAULT ''::text,
    special_requirements text,
    safety_acknowledged boolean NOT NULL DEFAULT false,
    status text NOT NULL DEFAULT 'requested'::text,
    hub_notes text,
    cancellation_reason text,
    version integer NOT NULL DEFAULT 1,
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    updated_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.equipment_bookings ADD CONSTRAINT equipment_bookings_assigned_teacher_id_fkey FOREIGN KEY (assigned_teacher_id) REFERENCES actors(actor_id) ON DELETE SET NULL;
ALTER TABLE public.equipment_bookings ADD CONSTRAINT equipment_bookings_booking_reference_check CHECK ((length(TRIM(BOTH FROM booking_reference)) > 0));
ALTER TABLE public.equipment_bookings ADD CONSTRAINT equipment_bookings_booking_reference_key UNIQUE (booking_reference);
ALTER TABLE public.equipment_bookings ADD CONSTRAINT equipment_bookings_confirmed_no_overlap EXCLUDE USING gist (kit_id WITH =, tstzrange(start_at, end_at) WITH &&) WHERE ((status = ANY (ARRAY['approved'::text, 'preparing'::text, 'ready_for_collection'::text, 'dispatched'::text, 'received'::text, 'in_use'::text, 'return_requested'::text, 'return_in_transit'::text])));
ALTER TABLE public.equipment_bookings ADD CONSTRAINT equipment_bookings_delivery_location_id_fkey FOREIGN KEY (delivery_location_id) REFERENCES school_locations(location_id) ON DELETE SET NULL;
ALTER TABLE public.equipment_bookings ADD CONSTRAINT equipment_bookings_delivery_method_check CHECK ((delivery_method = ANY (ARRAY['delivery'::text, 'collection'::text])));
ALTER TABLE public.equipment_bookings ADD CONSTRAINT equipment_bookings_groups_count_check CHECK ((groups_count >= 1));
ALTER TABLE public.equipment_bookings ADD CONSTRAINT equipment_bookings_kit_id_fkey FOREIGN KEY (kit_id) REFERENCES equipment_kits(kit_id) ON DELETE RESTRICT;
ALTER TABLE public.equipment_bookings ADD CONSTRAINT equipment_bookings_order CHECK ((end_at > start_at));
ALTER TABLE public.equipment_bookings ADD CONSTRAINT equipment_bookings_pkey PRIMARY KEY (booking_id);
ALTER TABLE public.equipment_bookings ADD CONSTRAINT equipment_bookings_requested_by_fkey FOREIGN KEY (requested_by) REFERENCES actors(actor_id) ON DELETE RESTRICT;
ALTER TABLE public.equipment_bookings ADD CONSTRAINT equipment_bookings_school_id_fkey FOREIGN KEY (school_id) REFERENCES schools(school_id) ON DELETE RESTRICT;
ALTER TABLE public.equipment_bookings ADD CONSTRAINT equipment_bookings_status_check CHECK ((status = ANY (ARRAY['requested'::text, 'under_review'::text, 'alternative_proposed'::text, 'approved'::text, 'rejected'::text, 'preparing'::text, 'ready_for_collection'::text, 'dispatched'::text, 'received'::text, 'in_use'::text, 'return_requested'::text, 'return_in_transit'::text, 'returned'::text, 'inspection_pending'::text, 'completed'::text, 'cancelled'::text, 'exception'::text])));

CREATE UNIQUE INDEX equipment_bookings_booking_reference_key ON public.equipment_bookings USING btree (booking_reference);
CREATE INDEX equipment_bookings_confirmed_no_overlap ON public.equipment_bookings USING gist (kit_id, tstzrange(start_at, end_at)) WHERE (status = ANY (ARRAY['approved'::text, 'preparing'::text, 'ready_for_collection'::text, 'dispatched'::text, 'received'::text, 'in_use'::text, 'return_requested'::text, 'return_in_transit'::text]));
CREATE INDEX equipment_bookings_kit_idx ON public.equipment_bookings USING btree (kit_id, status);
CREATE UNIQUE INDEX equipment_bookings_pkey ON public.equipment_bookings USING btree (booking_id);
CREATE INDEX equipment_bookings_school_idx ON public.equipment_bookings USING btree (school_id, created_at DESC);
CREATE INDEX equipment_bookings_status_idx ON public.equipment_bookings USING btree (status, start_at);

-- Data for equipment_bookings: 0 rows
-- End data for equipment_bookings


-- Table: equipment_components
CREATE TABLE IF NOT EXISTS public.equipment_components (
    component_id uuid NOT NULL DEFAULT gen_random_uuid(),
    kit_id uuid NOT NULL,
    component_code text NOT NULL,
    name text NOT NULL,
    quantity_expected integer NOT NULL,
    quantity_present integer NOT NULL,
    condition text NOT NULL DEFAULT 'good'::text,
    is_safety_critical boolean NOT NULL DEFAULT false,
    notes text
);

ALTER TABLE public.equipment_components ADD CONSTRAINT equipment_components_component_code_check CHECK ((length(TRIM(BOTH FROM component_code)) > 0));
ALTER TABLE public.equipment_components ADD CONSTRAINT equipment_components_condition_check CHECK ((condition = ANY (ARRAY['new'::text, 'good'::text, 'fair'::text, 'damaged'::text, 'unsafe'::text])));
ALTER TABLE public.equipment_components ADD CONSTRAINT equipment_components_kit_code_unique UNIQUE (kit_id, component_code);
ALTER TABLE public.equipment_components ADD CONSTRAINT equipment_components_kit_id_fkey FOREIGN KEY (kit_id) REFERENCES equipment_kits(kit_id) ON DELETE CASCADE;
ALTER TABLE public.equipment_components ADD CONSTRAINT equipment_components_name_check CHECK ((length(TRIM(BOTH FROM name)) > 0));
ALTER TABLE public.equipment_components ADD CONSTRAINT equipment_components_pkey PRIMARY KEY (component_id);
ALTER TABLE public.equipment_components ADD CONSTRAINT equipment_components_quantity_expected_check CHECK ((quantity_expected >= 0));
ALTER TABLE public.equipment_components ADD CONSTRAINT equipment_components_quantity_present_check CHECK ((quantity_present >= 0));

CREATE UNIQUE INDEX equipment_components_kit_code_unique ON public.equipment_components USING btree (kit_id, component_code);
CREATE INDEX equipment_components_kit_idx ON public.equipment_components USING btree (kit_id);
CREATE UNIQUE INDEX equipment_components_pkey ON public.equipment_components USING btree (component_id);

-- Data for equipment_components: 0 rows
-- End data for equipment_components


-- Table: equipment_dispatches
CREATE TABLE IF NOT EXISTS public.equipment_dispatches (
    dispatch_id uuid NOT NULL DEFAULT gen_random_uuid(),
    booking_id uuid NOT NULL,
    kit_id uuid NOT NULL,
    dispatched_by uuid NOT NULL,
    method text NOT NULL,
    tracking_reference text,
    dispatched_at timestamp with time zone NOT NULL DEFAULT now(),
    expected_delivery_at timestamp with time zone,
    created_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.equipment_dispatches ADD CONSTRAINT equipment_dispatches_booking_id_fkey FOREIGN KEY (booking_id) REFERENCES equipment_bookings(booking_id) ON DELETE CASCADE;
ALTER TABLE public.equipment_dispatches ADD CONSTRAINT equipment_dispatches_booking_id_key UNIQUE (booking_id);
ALTER TABLE public.equipment_dispatches ADD CONSTRAINT equipment_dispatches_dispatched_by_fkey FOREIGN KEY (dispatched_by) REFERENCES actors(actor_id);
ALTER TABLE public.equipment_dispatches ADD CONSTRAINT equipment_dispatches_kit_id_fkey FOREIGN KEY (kit_id) REFERENCES equipment_kits(kit_id) ON DELETE RESTRICT;
ALTER TABLE public.equipment_dispatches ADD CONSTRAINT equipment_dispatches_method_check CHECK ((method = ANY (ARRAY['courier'::text, 'collection'::text, 'self'::text])));
ALTER TABLE public.equipment_dispatches ADD CONSTRAINT equipment_dispatches_pkey PRIMARY KEY (dispatch_id);

CREATE UNIQUE INDEX equipment_dispatches_booking_id_key ON public.equipment_dispatches USING btree (booking_id);
CREATE UNIQUE INDEX equipment_dispatches_pkey ON public.equipment_dispatches USING btree (dispatch_id);

-- Data for equipment_dispatches: 0 rows
-- End data for equipment_dispatches


-- Table: equipment_exceptions
CREATE TABLE IF NOT EXISTS public.equipment_exceptions (
    exception_id uuid NOT NULL DEFAULT gen_random_uuid(),
    kit_id uuid,
    booking_id uuid,
    exception_type text NOT NULL,
    severity text NOT NULL,
    description text NOT NULL,
    status text NOT NULL DEFAULT 'open'::text,
    reported_by uuid NOT NULL,
    assigned_to uuid,
    resolution text,
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    resolved_at timestamp with time zone
);

ALTER TABLE public.equipment_exceptions ADD CONSTRAINT equipment_exceptions_assigned_to_fkey FOREIGN KEY (assigned_to) REFERENCES actors(actor_id);
ALTER TABLE public.equipment_exceptions ADD CONSTRAINT equipment_exceptions_booking_id_fkey FOREIGN KEY (booking_id) REFERENCES equipment_bookings(booking_id) ON DELETE SET NULL;
ALTER TABLE public.equipment_exceptions ADD CONSTRAINT equipment_exceptions_description_check CHECK ((length(TRIM(BOTH FROM description)) > 0));
ALTER TABLE public.equipment_exceptions ADD CONSTRAINT equipment_exceptions_exception_type_check CHECK ((exception_type = ANY (ARRAY['kit_unavailable'::text, 'kit_damaged'::text, 'missing_component'::text, 'late_return'::text, 'lost_kit'::text, 'failed_inspection'::text, 'delivery_delay'::text, 'school_cancellation'::text, 'unsafe_material'::text, 'hub_closure'::text])));
ALTER TABLE public.equipment_exceptions ADD CONSTRAINT equipment_exceptions_kit_id_fkey FOREIGN KEY (kit_id) REFERENCES equipment_kits(kit_id) ON DELETE SET NULL;
ALTER TABLE public.equipment_exceptions ADD CONSTRAINT equipment_exceptions_pkey PRIMARY KEY (exception_id);
ALTER TABLE public.equipment_exceptions ADD CONSTRAINT equipment_exceptions_reported_by_fkey FOREIGN KEY (reported_by) REFERENCES actors(actor_id);
ALTER TABLE public.equipment_exceptions ADD CONSTRAINT equipment_exceptions_severity_check CHECK ((severity = ANY (ARRAY['low'::text, 'medium'::text, 'high'::text, 'critical'::text])));
ALTER TABLE public.equipment_exceptions ADD CONSTRAINT equipment_exceptions_status_check CHECK ((status = ANY (ARRAY['open'::text, 'acknowledged'::text, 'resolved'::text])));

CREATE INDEX equipment_exceptions_kit_idx ON public.equipment_exceptions USING btree (kit_id);
CREATE UNIQUE INDEX equipment_exceptions_pkey ON public.equipment_exceptions USING btree (exception_id);
CREATE INDEX equipment_exceptions_status_idx ON public.equipment_exceptions USING btree (status, severity);

-- Data for equipment_exceptions: 0 rows
-- End data for equipment_exceptions


-- Table: equipment_hubs
CREATE TABLE IF NOT EXISTS public.equipment_hubs (
    hub_id uuid NOT NULL DEFAULT gen_random_uuid(),
    cluster_id uuid,
    name text NOT NULL,
    address jsonb NOT NULL DEFAULT '{}'::jsonb,
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    updated_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.equipment_hubs ADD CONSTRAINT equipment_hubs_cluster_id_fkey FOREIGN KEY (cluster_id) REFERENCES hub_clusters(cluster_id) ON DELETE SET NULL;
ALTER TABLE public.equipment_hubs ADD CONSTRAINT equipment_hubs_name_check CHECK ((length(TRIM(BOTH FROM name)) > 0));
ALTER TABLE public.equipment_hubs ADD CONSTRAINT equipment_hubs_pkey PRIMARY KEY (hub_id);

CREATE INDEX equipment_hubs_active_idx ON public.equipment_hubs USING btree (is_active);
CREATE INDEX equipment_hubs_cluster_idx ON public.equipment_hubs USING btree (cluster_id);
CREATE UNIQUE INDEX equipment_hubs_pkey ON public.equipment_hubs USING btree (hub_id);

-- Data for equipment_hubs: 0 rows
-- End data for equipment_hubs


-- Table: equipment_kits
CREATE TABLE IF NOT EXISTS public.equipment_kits (
    kit_id uuid NOT NULL DEFAULT gen_random_uuid(),
    kit_code text NOT NULL,
    catalogue_code text NOT NULL,
    name text NOT NULL,
    description text NOT NULL DEFAULT ''::text,
    subject text NOT NULL,
    grade_min smallint,
    grade_max smallint,
    supported_experiments jsonb NOT NULL DEFAULT '[]'::jsonb,
    safety_requirements jsonb NOT NULL DEFAULT '[]'::jsonb,
    operating_instructions jsonb NOT NULL DEFAULT '[]'::jsonb,
    tags jsonb NOT NULL DEFAULT '[]'::jsonb,
    hub_id uuid NOT NULL,
    condition text NOT NULL DEFAULT 'good'::text,
    inspection_status text NOT NULL DEFAULT 'pending'::text,
    operational_status text NOT NULL DEFAULT 'active'::text,
    next_available_at timestamp with time zone,
    is_demo boolean NOT NULL DEFAULT false,
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    updated_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.equipment_kits ADD CONSTRAINT equipment_kits_catalogue_code_check CHECK ((length(TRIM(BOTH FROM catalogue_code)) > 0));
ALTER TABLE public.equipment_kits ADD CONSTRAINT equipment_kits_condition_check CHECK ((condition = ANY (ARRAY['new'::text, 'good'::text, 'fair'::text, 'damaged'::text, 'unsafe'::text])));
ALTER TABLE public.equipment_kits ADD CONSTRAINT equipment_kits_grade_max_check CHECK (((grade_max IS NULL) OR ((grade_max >= 6) AND (grade_max <= 12))));
ALTER TABLE public.equipment_kits ADD CONSTRAINT equipment_kits_grade_min_check CHECK (((grade_min IS NULL) OR ((grade_min >= 6) AND (grade_min <= 12))));
ALTER TABLE public.equipment_kits ADD CONSTRAINT equipment_kits_grade_range CHECK (((grade_min IS NULL) OR (grade_max IS NULL) OR (grade_max >= grade_min)));
ALTER TABLE public.equipment_kits ADD CONSTRAINT equipment_kits_hub_id_fkey FOREIGN KEY (hub_id) REFERENCES equipment_hubs(hub_id) ON DELETE RESTRICT;
ALTER TABLE public.equipment_kits ADD CONSTRAINT equipment_kits_inspection_status_check CHECK ((inspection_status = ANY (ARRAY['pending'::text, 'passed'::text, 'failed'::text, 'expired'::text])));
ALTER TABLE public.equipment_kits ADD CONSTRAINT equipment_kits_kit_code_check CHECK ((length(TRIM(BOTH FROM kit_code)) > 0));
ALTER TABLE public.equipment_kits ADD CONSTRAINT equipment_kits_kit_code_key UNIQUE (kit_code);
ALTER TABLE public.equipment_kits ADD CONSTRAINT equipment_kits_name_check CHECK ((length(TRIM(BOTH FROM name)) > 0));
ALTER TABLE public.equipment_kits ADD CONSTRAINT equipment_kits_operational_status_check CHECK ((operational_status = ANY (ARRAY['active'::text, 'maintenance'::text, 'retired'::text])));
ALTER TABLE public.equipment_kits ADD CONSTRAINT equipment_kits_pkey PRIMARY KEY (kit_id);
ALTER TABLE public.equipment_kits ADD CONSTRAINT equipment_kits_subject_check CHECK ((subject = ANY (ARRAY['physics'::text, 'chemistry'::text, 'mathematics'::text])));

CREATE INDEX equipment_kits_catalogue_idx ON public.equipment_kits USING btree (catalogue_code);
CREATE INDEX equipment_kits_demo_idx ON public.equipment_kits USING btree (is_demo);
CREATE INDEX equipment_kits_hub_idx ON public.equipment_kits USING btree (hub_id, operational_status);
CREATE UNIQUE INDEX equipment_kits_kit_code_key ON public.equipment_kits USING btree (kit_code);
CREATE UNIQUE INDEX equipment_kits_pkey ON public.equipment_kits USING btree (kit_id);
CREATE INDEX equipment_kits_subject_idx ON public.equipment_kits USING btree (subject, operational_status);

-- Data for equipment_kits: 0 rows
-- End data for equipment_kits


-- Table: equipment_notifications
CREATE TABLE IF NOT EXISTS public.equipment_notifications (
    notification_id uuid NOT NULL DEFAULT gen_random_uuid(),
    recipient_actor_id uuid NOT NULL,
    school_id uuid,
    hub_id uuid,
    kind text NOT NULL,
    title text NOT NULL,
    body text,
    booking_id uuid,
    kit_id uuid,
    read_at timestamp with time zone,
    created_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.equipment_notifications ADD CONSTRAINT equipment_notifications_booking_id_fkey FOREIGN KEY (booking_id) REFERENCES equipment_bookings(booking_id) ON DELETE SET NULL;
ALTER TABLE public.equipment_notifications ADD CONSTRAINT equipment_notifications_hub_id_fkey FOREIGN KEY (hub_id) REFERENCES equipment_hubs(hub_id) ON DELETE CASCADE;
ALTER TABLE public.equipment_notifications ADD CONSTRAINT equipment_notifications_kind_check CHECK ((length(TRIM(BOTH FROM kind)) > 0));
ALTER TABLE public.equipment_notifications ADD CONSTRAINT equipment_notifications_kit_id_fkey FOREIGN KEY (kit_id) REFERENCES equipment_kits(kit_id) ON DELETE SET NULL;
ALTER TABLE public.equipment_notifications ADD CONSTRAINT equipment_notifications_pkey PRIMARY KEY (notification_id);
ALTER TABLE public.equipment_notifications ADD CONSTRAINT equipment_notifications_recipient_actor_id_fkey FOREIGN KEY (recipient_actor_id) REFERENCES actors(actor_id);
ALTER TABLE public.equipment_notifications ADD CONSTRAINT equipment_notifications_school_id_fkey FOREIGN KEY (school_id) REFERENCES schools(school_id) ON DELETE CASCADE;
ALTER TABLE public.equipment_notifications ADD CONSTRAINT equipment_notifications_title_check CHECK ((length(TRIM(BOTH FROM title)) > 0));

CREATE UNIQUE INDEX equipment_notifications_pkey ON public.equipment_notifications USING btree (notification_id);
CREATE INDEX equipment_notifications_recipient_idx ON public.equipment_notifications USING btree (recipient_actor_id, created_at DESC);
CREATE INDEX equipment_notifications_unread_idx ON public.equipment_notifications USING btree (recipient_actor_id) WHERE (read_at IS NULL);

-- Data for equipment_notifications: 0 rows
-- End data for equipment_notifications


-- Table: equipment_returns
CREATE TABLE IF NOT EXISTS public.equipment_returns (
    return_id uuid NOT NULL DEFAULT gen_random_uuid(),
    booking_id uuid NOT NULL,
    kit_id uuid NOT NULL,
    requested_by uuid NOT NULL,
    receipt_method text NOT NULL,
    issues_reported text,
    requested_at timestamp with time zone NOT NULL DEFAULT now(),
    received_by uuid,
    received_at timestamp with time zone,
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    updated_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.equipment_returns ADD CONSTRAINT equipment_returns_booking_id_fkey FOREIGN KEY (booking_id) REFERENCES equipment_bookings(booking_id) ON DELETE CASCADE;
ALTER TABLE public.equipment_returns ADD CONSTRAINT equipment_returns_booking_id_key UNIQUE (booking_id);
ALTER TABLE public.equipment_returns ADD CONSTRAINT equipment_returns_kit_id_fkey FOREIGN KEY (kit_id) REFERENCES equipment_kits(kit_id) ON DELETE RESTRICT;
ALTER TABLE public.equipment_returns ADD CONSTRAINT equipment_returns_pkey PRIMARY KEY (return_id);
ALTER TABLE public.equipment_returns ADD CONSTRAINT equipment_returns_receipt_method_check CHECK ((receipt_method = ANY (ARRAY['collection'::text, 'drop_off'::text])));
ALTER TABLE public.equipment_returns ADD CONSTRAINT equipment_returns_received_by_fkey FOREIGN KEY (received_by) REFERENCES actors(actor_id);
ALTER TABLE public.equipment_returns ADD CONSTRAINT equipment_returns_requested_by_fkey FOREIGN KEY (requested_by) REFERENCES actors(actor_id);

CREATE UNIQUE INDEX equipment_returns_booking_id_key ON public.equipment_returns USING btree (booking_id);
CREATE UNIQUE INDEX equipment_returns_pkey ON public.equipment_returns USING btree (return_id);

-- Data for equipment_returns: 0 rows
-- End data for equipment_returns


-- Table: experiment_revisions
CREATE TABLE IF NOT EXISTS public.experiment_revisions (
    revision_id uuid NOT NULL DEFAULT gen_random_uuid(),
    experiment_id uuid NOT NULL,
    revision_number integer NOT NULL,
    snapshot jsonb NOT NULL,
    created_by_actor_id uuid NOT NULL,
    reason text NOT NULL,
    created_at timestamp with time zone NOT NULL
);

ALTER TABLE public.experiment_revisions ADD CONSTRAINT experiment_revisions_created_by_actor_id_fkey FOREIGN KEY (created_by_actor_id) REFERENCES actors(actor_id) ON DELETE RESTRICT;
ALTER TABLE public.experiment_revisions ADD CONSTRAINT experiment_revisions_experiment_id_fkey FOREIGN KEY (experiment_id) REFERENCES experiments(experiment_id) ON DELETE RESTRICT;
ALTER TABLE public.experiment_revisions ADD CONSTRAINT experiment_revisions_number_unique UNIQUE (experiment_id, revision_number);
ALTER TABLE public.experiment_revisions ADD CONSTRAINT experiment_revisions_pkey PRIMARY KEY (revision_id);
ALTER TABLE public.experiment_revisions ADD CONSTRAINT experiment_revisions_reason_check CHECK ((length(TRIM(BOTH FROM reason)) > 0));
ALTER TABLE public.experiment_revisions ADD CONSTRAINT experiment_revisions_revision_number_check CHECK ((revision_number > 0));
ALTER TABLE public.experiment_revisions ADD CONSTRAINT experiment_revisions_snapshot_check CHECK ((jsonb_typeof(snapshot) = 'object'::text));

CREATE INDEX experiment_revisions_created_idx ON public.experiment_revisions USING btree (experiment_id, created_at DESC);
CREATE UNIQUE INDEX experiment_revisions_number_unique ON public.experiment_revisions USING btree (experiment_id, revision_number);
CREATE UNIQUE INDEX experiment_revisions_pkey ON public.experiment_revisions USING btree (revision_id);

-- Data for experiment_revisions: 209 rows
<memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a755f00><memory at 0x10a755780><memory at 0x10a755f00><memory at 0x10a755780><memory at 0x10a755f00><memory at 0x10a755780><memory at 0x10a755f00><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780><memory at 0x10a7559c0><memory at 0x10a755780>
-- End data for experiment_revisions


-- Table: experiments
CREATE TABLE IF NOT EXISTS public.experiments (
    experiment_id uuid NOT NULL DEFAULT gen_random_uuid(),
    session_id uuid NOT NULL,
    group_id uuid NOT NULL,
    title text NOT NULL,
    configuration jsonb NOT NULL,
    prediction jsonb,
    simulation jsonb,
    theory jsonb,
    trials jsonb NOT NULL DEFAULT '[]'::jsonb,
    explanation text,
    status text NOT NULL DEFAULT 'draft'::text,
    revision_number integer NOT NULL DEFAULT 1,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL
);

ALTER TABLE public.experiments ADD CONSTRAINT experiments_configuration_check CHECK ((jsonb_typeof(configuration) = 'object'::text));
ALTER TABLE public.experiments ADD CONSTRAINT experiments_group_session_fk FOREIGN KEY (group_id, session_id) REFERENCES classroom_groups(group_id, session_id) ON DELETE RESTRICT;
ALTER TABLE public.experiments ADD CONSTRAINT experiments_id_session_unique UNIQUE (experiment_id, session_id);
ALTER TABLE public.experiments ADD CONSTRAINT experiments_pkey PRIMARY KEY (experiment_id);
ALTER TABLE public.experiments ADD CONSTRAINT experiments_prediction_check CHECK (((prediction IS NULL) OR (jsonb_typeof(prediction) = 'object'::text)));
ALTER TABLE public.experiments ADD CONSTRAINT experiments_revision_number_check CHECK ((revision_number > 0));
ALTER TABLE public.experiments ADD CONSTRAINT experiments_simulation_check CHECK (((simulation IS NULL) OR (jsonb_typeof(simulation) = 'object'::text)));
ALTER TABLE public.experiments ADD CONSTRAINT experiments_status_check CHECK ((status = ANY (ARRAY['draft'::text, 'in_progress'::text, 'submitted'::text, 'reviewed'::text])));
ALTER TABLE public.experiments ADD CONSTRAINT experiments_theory_check CHECK (((theory IS NULL) OR (jsonb_typeof(theory) = 'object'::text)));
ALTER TABLE public.experiments ADD CONSTRAINT experiments_title_check CHECK ((length(TRIM(BOTH FROM title)) > 0));
ALTER TABLE public.experiments ADD CONSTRAINT experiments_trials_check CHECK ((jsonb_typeof(trials) = 'array'::text));
ALTER TABLE public.experiments ADD CONSTRAINT experiments_updated_at_check CHECK ((updated_at >= created_at));

CREATE INDEX experiments_group_created_idx ON public.experiments USING btree (group_id, created_at DESC);
CREATE UNIQUE INDEX experiments_id_session_unique ON public.experiments USING btree (experiment_id, session_id);
CREATE UNIQUE INDEX experiments_pkey ON public.experiments USING btree (experiment_id);
CREATE INDEX experiments_session_status_idx ON public.experiments USING btree (session_id, status);
CREATE INDEX experiments_status_updated_idx ON public.experiments USING btree (status, updated_at DESC);

-- Data for experiments: 262 rows
<memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755b40><memory at 0x10a755600><memory at 0x10a755b40><memory at 0x10a755600><memory at 0x10a755b40><memory at 0x10a755600><memory at 0x10a755b40><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780>
-- End data for experiments


-- Table: group_access_credentials
CREATE TABLE IF NOT EXISTS public.group_access_credentials (
    credential_id uuid NOT NULL DEFAULT gen_random_uuid(),
    session_id uuid NOT NULL,
    group_id uuid NOT NULL,
    credential_hash text NOT NULL,
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    revoked_at timestamp with time zone,
    last_used_at timestamp with time zone
);

ALTER TABLE public.group_access_credentials ADD CONSTRAINT group_access_credentials_credential_hash_check CHECK ((length(TRIM(BOTH FROM credential_hash)) > 0));
ALTER TABLE public.group_access_credentials ADD CONSTRAINT group_access_credentials_group_session_fk FOREIGN KEY (group_id, session_id) REFERENCES classroom_groups(group_id, session_id) ON DELETE RESTRICT;
ALTER TABLE public.group_access_credentials ADD CONSTRAINT group_access_credentials_pkey PRIMARY KEY (credential_id);
ALTER TABLE public.group_access_credentials ADD CONSTRAINT group_access_credentials_session_group_unique UNIQUE (session_id, group_id);
ALTER TABLE public.group_access_credentials ADD CONSTRAINT group_access_credentials_session_id_fkey FOREIGN KEY (session_id) REFERENCES classroom_sessions(session_id) ON DELETE RESTRICT;

CREATE UNIQUE INDEX group_access_credentials_hash_unique ON public.group_access_credentials USING btree (credential_hash) WHERE (revoked_at IS NULL);
CREATE UNIQUE INDEX group_access_credentials_pkey ON public.group_access_credentials USING btree (credential_id);
CREATE UNIQUE INDEX group_access_credentials_session_group_unique ON public.group_access_credentials USING btree (session_id, group_id);

-- Data for group_access_credentials: 46 rows
<memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755900><memory at 0x10a755c00><memory at 0x10a755900><memory at 0x10a755c00><memory at 0x10a755900><memory at 0x10a755c00><memory at 0x10a755900><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780><memory at 0x10a755c00><memory at 0x10a755780>
-- End data for group_access_credentials


-- Table: group_memberships
CREATE TABLE IF NOT EXISTS public.group_memberships (
    membership_id uuid NOT NULL DEFAULT gen_random_uuid(),
    group_id uuid NOT NULL,
    actor_id uuid NOT NULL,
    joined_at timestamp with time zone NOT NULL,
    role text NOT NULL DEFAULT 'member'::text,
    is_active boolean NOT NULL DEFAULT true,
    session_id uuid NOT NULL
);

ALTER TABLE public.group_memberships ADD CONSTRAINT group_memberships_actor_id_fkey FOREIGN KEY (actor_id) REFERENCES actors(actor_id) ON DELETE RESTRICT;
ALTER TABLE public.group_memberships ADD CONSTRAINT group_memberships_actor_unique UNIQUE (group_id, actor_id);
ALTER TABLE public.group_memberships ADD CONSTRAINT group_memberships_group_id_fkey FOREIGN KEY (group_id) REFERENCES classroom_groups(group_id) ON DELETE RESTRICT;
ALTER TABLE public.group_memberships ADD CONSTRAINT group_memberships_group_session_fk FOREIGN KEY (group_id, session_id) REFERENCES classroom_groups(group_id, session_id) ON DELETE RESTRICT;
ALTER TABLE public.group_memberships ADD CONSTRAINT group_memberships_pkey PRIMARY KEY (membership_id);
ALTER TABLE public.group_memberships ADD CONSTRAINT group_memberships_role_check CHECK ((role = ANY (ARRAY['leader'::text, 'member'::text])));

CREATE INDEX group_memberships_active_idx ON public.group_memberships USING btree (group_id, is_active);
CREATE INDEX group_memberships_actor_idx ON public.group_memberships USING btree (actor_id);
CREATE UNIQUE INDEX group_memberships_actor_unique ON public.group_memberships USING btree (group_id, actor_id);
CREATE UNIQUE INDEX group_memberships_one_active_leader ON public.group_memberships USING btree (group_id) WHERE ((is_active = true) AND (role = 'leader'::text));
CREATE UNIQUE INDEX group_memberships_one_active_per_session ON public.group_memberships USING btree (session_id, actor_id) WHERE (is_active = true);
CREATE UNIQUE INDEX group_memberships_pkey ON public.group_memberships USING btree (membership_id);
CREATE INDEX group_memberships_session_actor_idx ON public.group_memberships USING btree (session_id, actor_id);

-- Data for group_memberships: 339 rows
<memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600><memory at 0x10a755780><memory at 0x10a755600>
-- End data for group_memberships


-- Table: group_role_assignments
CREATE TABLE IF NOT EXISTS public.group_role_assignments (
    assignment_id uuid NOT NULL DEFAULT gen_random_uuid(),
    session_id uuid NOT NULL,
    group_id uuid NOT NULL,
    actor_id uuid NOT NULL,
    role text NOT NULL,
    created_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.group_role_assignments ADD CONSTRAINT group_role_assignments_actor_id_fkey FOREIGN KEY (actor_id) REFERENCES actors(actor_id) ON DELETE RESTRICT;
ALTER TABLE public.group_role_assignments ADD CONSTRAINT group_role_assignments_group_session_fk FOREIGN KEY (group_id, session_id) REFERENCES classroom_groups(group_id, session_id) ON DELETE CASCADE;
ALTER TABLE public.group_role_assignments ADD CONSTRAINT group_role_assignments_member_unique UNIQUE (session_id, group_id, actor_id);
ALTER TABLE public.group_role_assignments ADD CONSTRAINT group_role_assignments_pkey PRIMARY KEY (assignment_id);
ALTER TABLE public.group_role_assignments ADD CONSTRAINT group_role_assignments_role_check CHECK ((role = ANY (ARRAY['experimenter'::text, 'recorder'::text, 'observer'::text, 'explainer'::text])));

CREATE INDEX group_role_assignments_group_idx ON public.group_role_assignments USING btree (group_id);
CREATE UNIQUE INDEX group_role_assignments_member_unique ON public.group_role_assignments USING btree (session_id, group_id, actor_id);
CREATE UNIQUE INDEX group_role_assignments_pkey ON public.group_role_assignments USING btree (assignment_id);
CREATE INDEX group_role_assignments_session_idx ON public.group_role_assignments USING btree (session_id);

-- Data for group_role_assignments: 0 rows
-- End data for group_role_assignments


-- Table: hub_clusters
CREATE TABLE IF NOT EXISTS public.hub_clusters (
    cluster_id uuid NOT NULL DEFAULT gen_random_uuid(),
    name text NOT NULL,
    region text NOT NULL,
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.hub_clusters ADD CONSTRAINT hub_clusters_name_check CHECK ((length(TRIM(BOTH FROM name)) > 0));
ALTER TABLE public.hub_clusters ADD CONSTRAINT hub_clusters_pkey PRIMARY KEY (cluster_id);
ALTER TABLE public.hub_clusters ADD CONSTRAINT hub_clusters_region_check CHECK ((length(TRIM(BOTH FROM region)) > 0));

CREATE UNIQUE INDEX hub_clusters_pkey ON public.hub_clusters USING btree (cluster_id);

-- Data for hub_clusters: 0 rows
-- End data for hub_clusters


-- Table: hub_memberships
CREATE TABLE IF NOT EXISTS public.hub_memberships (
    membership_id uuid NOT NULL DEFAULT gen_random_uuid(),
    hub_id uuid NOT NULL,
    actor_id uuid NOT NULL,
    role text NOT NULL DEFAULT 'operator'::text,
    status text NOT NULL DEFAULT 'active'::text,
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    updated_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.hub_memberships ADD CONSTRAINT hub_memberships_actor_id_fkey FOREIGN KEY (actor_id) REFERENCES actors(actor_id) ON DELETE CASCADE;
ALTER TABLE public.hub_memberships ADD CONSTRAINT hub_memberships_hub_actor_unique UNIQUE (hub_id, actor_id);
ALTER TABLE public.hub_memberships ADD CONSTRAINT hub_memberships_hub_id_fkey FOREIGN KEY (hub_id) REFERENCES equipment_hubs(hub_id) ON DELETE CASCADE;
ALTER TABLE public.hub_memberships ADD CONSTRAINT hub_memberships_pkey PRIMARY KEY (membership_id);
ALTER TABLE public.hub_memberships ADD CONSTRAINT hub_memberships_role_check CHECK ((role = ANY (ARRAY['operator'::text, 'manager'::text])));
ALTER TABLE public.hub_memberships ADD CONSTRAINT hub_memberships_status_check CHECK ((status = ANY (ARRAY['active'::text, 'removed'::text])));

CREATE INDEX hub_memberships_actor_idx ON public.hub_memberships USING btree (actor_id, status);
CREATE UNIQUE INDEX hub_memberships_hub_actor_unique ON public.hub_memberships USING btree (hub_id, actor_id);
CREATE INDEX hub_memberships_hub_idx ON public.hub_memberships USING btree (hub_id, status);
CREATE UNIQUE INDEX hub_memberships_pkey ON public.hub_memberships USING btree (membership_id);

-- Data for hub_memberships: 0 rows
-- End data for hub_memberships


-- Table: idempotency_records
CREATE TABLE IF NOT EXISTS public.idempotency_records (
    actor_id uuid NOT NULL,
    operation text NOT NULL,
    idempotency_key text NOT NULL,
    request_fingerprint text NOT NULL,
    result_reference text NOT NULL,
    created_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.idempotency_records ADD CONSTRAINT idempotency_records_actor_id_fkey FOREIGN KEY (actor_id) REFERENCES actors(actor_id) ON DELETE RESTRICT;
ALTER TABLE public.idempotency_records ADD CONSTRAINT idempotency_records_idempotency_key_check CHECK (((length(TRIM(BOTH FROM idempotency_key)) >= 1) AND (length(TRIM(BOTH FROM idempotency_key)) <= 200)));
ALTER TABLE public.idempotency_records ADD CONSTRAINT idempotency_records_operation_check CHECK (((length(TRIM(BOTH FROM operation)) >= 1) AND (length(TRIM(BOTH FROM operation)) <= 100)));
ALTER TABLE public.idempotency_records ADD CONSTRAINT idempotency_records_pkey PRIMARY KEY (actor_id, operation, idempotency_key);
ALTER TABLE public.idempotency_records ADD CONSTRAINT idempotency_records_request_fingerprint_check CHECK (((length(TRIM(BOTH FROM request_fingerprint)) >= 1) AND (length(TRIM(BOTH FROM request_fingerprint)) <= 512)));
ALTER TABLE public.idempotency_records ADD CONSTRAINT idempotency_records_result_reference_check CHECK (((length(TRIM(BOTH FROM result_reference)) >= 1) AND (length(TRIM(BOTH FROM result_reference)) <= 512)));

CREATE INDEX idempotency_records_created_idx ON public.idempotency_records USING btree (created_at);
CREATE UNIQUE INDEX idempotency_records_pkey ON public.idempotency_records USING btree (actor_id, operation, idempotency_key);

-- Data for idempotency_records: 28 rows
<memory at 0x10a755c00><memory at 0x10a755600><memory at 0x10a755c00><memory at 0x10a755600><memory at 0x10a755c00><memory at 0x10a755600><memory at 0x10a755c00><memory at 0x10a755600><memory at 0x10a755c00><memory at 0x10a755600><memory at 0x10a755c00><memory at 0x10a755600><memory at 0x10a755c00><memory at 0x10a755600><memory at 0x10a755c00><memory at 0x10a755600><memory at 0x10a755c00><memory at 0x10a755e40><memory at 0x10a755c00><memory at 0x10a755e40><memory at 0x10a755c00><memory at 0x10a755e40><memory at 0x10a755c00><memory at 0x10a755e40><memory at 0x10a755c00><memory at 0x10a755600><memory at 0x10a755c00><memory at 0x10a755600>
-- End data for idempotency_records


-- Table: kit_availability_blocks
CREATE TABLE IF NOT EXISTS public.kit_availability_blocks (
    block_id uuid NOT NULL DEFAULT gen_random_uuid(),
    kit_id uuid NOT NULL,
    reason text NOT NULL,
    starts_at timestamp with time zone NOT NULL,
    ends_at timestamp with time zone NOT NULL,
    notes text,
    created_by uuid NOT NULL,
    created_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.kit_availability_blocks ADD CONSTRAINT kit_availability_blocks_created_by_fkey FOREIGN KEY (created_by) REFERENCES actors(actor_id);
ALTER TABLE public.kit_availability_blocks ADD CONSTRAINT kit_availability_blocks_kit_id_fkey FOREIGN KEY (kit_id) REFERENCES equipment_kits(kit_id) ON DELETE CASCADE;
ALTER TABLE public.kit_availability_blocks ADD CONSTRAINT kit_availability_blocks_order CHECK ((ends_at > starts_at));
ALTER TABLE public.kit_availability_blocks ADD CONSTRAINT kit_availability_blocks_pkey PRIMARY KEY (block_id);
ALTER TABLE public.kit_availability_blocks ADD CONSTRAINT kit_availability_blocks_reason_check CHECK ((reason = ANY (ARRAY['maintenance'::text, 'closure'::text, 'hold'::text])));

CREATE INDEX kit_availability_blocks_kit_idx ON public.kit_availability_blocks USING btree (kit_id, starts_at, ends_at);
CREATE UNIQUE INDEX kit_availability_blocks_pkey ON public.kit_availability_blocks USING btree (block_id);

-- Data for kit_availability_blocks: 0 rows
-- End data for kit_availability_blocks


-- Table: kit_inspections
CREATE TABLE IF NOT EXISTS public.kit_inspections (
    inspection_id uuid NOT NULL DEFAULT gen_random_uuid(),
    kit_id uuid NOT NULL,
    booking_id uuid,
    inspector_id uuid NOT NULL,
    inspection_type text NOT NULL,
    outcome text NOT NULL,
    checklist jsonb NOT NULL DEFAULT '[]'::jsonb,
    damage_notes text,
    missing_component_notes text,
    cleaning_status text NOT NULL DEFAULT 'clean'::text,
    inspected_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.kit_inspections ADD CONSTRAINT kit_inspections_booking_id_fkey FOREIGN KEY (booking_id) REFERENCES equipment_bookings(booking_id) ON DELETE SET NULL;
ALTER TABLE public.kit_inspections ADD CONSTRAINT kit_inspections_cleaning_status_check CHECK ((cleaning_status = ANY (ARRAY['clean'::text, 'needs_cleaning'::text, 'in_progress'::text])));
ALTER TABLE public.kit_inspections ADD CONSTRAINT kit_inspections_inspection_type_check CHECK ((inspection_type = ANY (ARRAY['pre_dispatch'::text, 'return'::text, 'periodic'::text])));
ALTER TABLE public.kit_inspections ADD CONSTRAINT kit_inspections_inspector_id_fkey FOREIGN KEY (inspector_id) REFERENCES actors(actor_id);
ALTER TABLE public.kit_inspections ADD CONSTRAINT kit_inspections_kit_id_fkey FOREIGN KEY (kit_id) REFERENCES equipment_kits(kit_id) ON DELETE CASCADE;
ALTER TABLE public.kit_inspections ADD CONSTRAINT kit_inspections_outcome_check CHECK ((outcome = ANY (ARRAY['passed'::text, 'failed'::text, 'needs_maintenance'::text])));
ALTER TABLE public.kit_inspections ADD CONSTRAINT kit_inspections_pkey PRIMARY KEY (inspection_id);

CREATE INDEX kit_inspections_kit_idx ON public.kit_inspections USING btree (kit_id, inspected_at DESC);
CREATE UNIQUE INDEX kit_inspections_pkey ON public.kit_inspections USING btree (inspection_id);

-- Data for kit_inspections: 0 rows
-- End data for kit_inspections


-- Table: kit_inventory_events
CREATE TABLE IF NOT EXISTS public.kit_inventory_events (
    event_id uuid NOT NULL DEFAULT gen_random_uuid(),
    kit_id uuid NOT NULL,
    actor_id uuid,
    event_type text NOT NULL,
    details jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.kit_inventory_events ADD CONSTRAINT kit_inventory_events_actor_id_fkey FOREIGN KEY (actor_id) REFERENCES actors(actor_id);
ALTER TABLE public.kit_inventory_events ADD CONSTRAINT kit_inventory_events_event_type_check CHECK ((length(TRIM(BOTH FROM event_type)) > 0));
ALTER TABLE public.kit_inventory_events ADD CONSTRAINT kit_inventory_events_kit_id_fkey FOREIGN KEY (kit_id) REFERENCES equipment_kits(kit_id) ON DELETE CASCADE;
ALTER TABLE public.kit_inventory_events ADD CONSTRAINT kit_inventory_events_pkey PRIMARY KEY (event_id);

CREATE INDEX kit_inventory_events_kit_idx ON public.kit_inventory_events USING btree (kit_id, created_at DESC);
CREATE UNIQUE INDEX kit_inventory_events_pkey ON public.kit_inventory_events USING btree (event_id);

-- Data for kit_inventory_events: 0 rows
-- End data for kit_inventory_events


-- Table: kit_maintenance_records
CREATE TABLE IF NOT EXISTS public.kit_maintenance_records (
    maintenance_id uuid NOT NULL DEFAULT gen_random_uuid(),
    kit_id uuid NOT NULL,
    created_by uuid NOT NULL,
    maintenance_type text NOT NULL,
    description text NOT NULL,
    status text NOT NULL DEFAULT 'planned'::text,
    started_at timestamp with time zone,
    completed_at timestamp with time zone,
    next_review_at timestamp with time zone,
    created_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.kit_maintenance_records ADD CONSTRAINT kit_maintenance_records_created_by_fkey FOREIGN KEY (created_by) REFERENCES actors(actor_id);
ALTER TABLE public.kit_maintenance_records ADD CONSTRAINT kit_maintenance_records_description_check CHECK ((length(TRIM(BOTH FROM description)) > 0));
ALTER TABLE public.kit_maintenance_records ADD CONSTRAINT kit_maintenance_records_kit_id_fkey FOREIGN KEY (kit_id) REFERENCES equipment_kits(kit_id) ON DELETE CASCADE;
ALTER TABLE public.kit_maintenance_records ADD CONSTRAINT kit_maintenance_records_maintenance_type_check CHECK ((maintenance_type = ANY (ARRAY['cleaning'::text, 'repair'::text, 'replacement'::text, 'inspection_fix'::text, 'other'::text])));
ALTER TABLE public.kit_maintenance_records ADD CONSTRAINT kit_maintenance_records_pkey PRIMARY KEY (maintenance_id);
ALTER TABLE public.kit_maintenance_records ADD CONSTRAINT kit_maintenance_records_status_check CHECK ((status = ANY (ARRAY['planned'::text, 'in_progress'::text, 'completed'::text])));

CREATE INDEX kit_maintenance_kit_idx ON public.kit_maintenance_records USING btree (kit_id, created_at DESC);
CREATE UNIQUE INDEX kit_maintenance_records_pkey ON public.kit_maintenance_records USING btree (maintenance_id);

-- Data for kit_maintenance_records: 0 rows
-- End data for kit_maintenance_records


-- Table: kit_preparation_records
CREATE TABLE IF NOT EXISTS public.kit_preparation_records (
    preparation_id uuid NOT NULL DEFAULT gen_random_uuid(),
    kit_id uuid NOT NULL,
    booking_id uuid NOT NULL,
    prepared_by uuid NOT NULL,
    checklist jsonb NOT NULL DEFAULT '[]'::jsonb,
    outcome text NOT NULL,
    notes text,
    created_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.kit_preparation_records ADD CONSTRAINT kit_preparation_records_booking_id_fkey FOREIGN KEY (booking_id) REFERENCES equipment_bookings(booking_id) ON DELETE CASCADE;
ALTER TABLE public.kit_preparation_records ADD CONSTRAINT kit_preparation_records_booking_id_key UNIQUE (booking_id);
ALTER TABLE public.kit_preparation_records ADD CONSTRAINT kit_preparation_records_kit_id_fkey FOREIGN KEY (kit_id) REFERENCES equipment_kits(kit_id) ON DELETE RESTRICT;
ALTER TABLE public.kit_preparation_records ADD CONSTRAINT kit_preparation_records_outcome_check CHECK ((outcome = ANY (ARRAY['passed'::text, 'needs_attention'::text])));
ALTER TABLE public.kit_preparation_records ADD CONSTRAINT kit_preparation_records_pkey PRIMARY KEY (preparation_id);
ALTER TABLE public.kit_preparation_records ADD CONSTRAINT kit_preparation_records_prepared_by_fkey FOREIGN KEY (prepared_by) REFERENCES actors(actor_id);

CREATE UNIQUE INDEX kit_preparation_records_booking_id_key ON public.kit_preparation_records USING btree (booking_id);
CREATE UNIQUE INDEX kit_preparation_records_pkey ON public.kit_preparation_records USING btree (preparation_id);

-- Data for kit_preparation_records: 0 rows
-- End data for kit_preparation_records


-- Table: school_locations
CREATE TABLE IF NOT EXISTS public.school_locations (
    location_id uuid NOT NULL DEFAULT gen_random_uuid(),
    school_id uuid NOT NULL,
    label text NOT NULL,
    address jsonb NOT NULL DEFAULT '{}'::jsonb,
    is_default boolean NOT NULL DEFAULT false,
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    updated_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.school_locations ADD CONSTRAINT school_locations_label_check CHECK ((length(TRIM(BOTH FROM label)) > 0));
ALTER TABLE public.school_locations ADD CONSTRAINT school_locations_pkey PRIMARY KEY (location_id);
ALTER TABLE public.school_locations ADD CONSTRAINT school_locations_school_id_fkey FOREIGN KEY (school_id) REFERENCES schools(school_id) ON DELETE CASCADE;

CREATE UNIQUE INDEX school_locations_pkey ON public.school_locations USING btree (location_id);
CREATE INDEX school_locations_school_idx ON public.school_locations USING btree (school_id, is_active);

-- Data for school_locations: 0 rows
-- End data for school_locations


-- Table: school_memberships
CREATE TABLE IF NOT EXISTS public.school_memberships (
    membership_id uuid NOT NULL DEFAULT gen_random_uuid(),
    school_id uuid NOT NULL,
    actor_id uuid NOT NULL,
    role text NOT NULL DEFAULT 'teacher'::text,
    status text NOT NULL DEFAULT 'active'::text,
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    updated_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.school_memberships ADD CONSTRAINT school_memberships_actor_id_fkey FOREIGN KEY (actor_id) REFERENCES actors(actor_id) ON DELETE CASCADE;
ALTER TABLE public.school_memberships ADD CONSTRAINT school_memberships_pkey PRIMARY KEY (membership_id);
ALTER TABLE public.school_memberships ADD CONSTRAINT school_memberships_role_check CHECK ((role = ANY (ARRAY['teacher'::text, 'admin'::text])));
ALTER TABLE public.school_memberships ADD CONSTRAINT school_memberships_school_actor_unique UNIQUE (school_id, actor_id);
ALTER TABLE public.school_memberships ADD CONSTRAINT school_memberships_school_id_fkey FOREIGN KEY (school_id) REFERENCES schools(school_id) ON DELETE CASCADE;
ALTER TABLE public.school_memberships ADD CONSTRAINT school_memberships_status_check CHECK ((status = ANY (ARRAY['active'::text, 'removed'::text])));

CREATE INDEX school_memberships_actor_idx ON public.school_memberships USING btree (actor_id, status);
CREATE UNIQUE INDEX school_memberships_pkey ON public.school_memberships USING btree (membership_id);
CREATE UNIQUE INDEX school_memberships_school_actor_unique ON public.school_memberships USING btree (school_id, actor_id);
CREATE INDEX school_memberships_school_idx ON public.school_memberships USING btree (school_id, status);

-- Data for school_memberships: 0 rows
-- End data for school_memberships


-- Table: schools
CREATE TABLE IF NOT EXISTS public.schools (
    school_id uuid NOT NULL DEFAULT gen_random_uuid(),
    cluster_id uuid,
    name text NOT NULL,
    address jsonb NOT NULL DEFAULT '{}'::jsonb,
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    updated_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.schools ADD CONSTRAINT schools_cluster_id_fkey FOREIGN KEY (cluster_id) REFERENCES hub_clusters(cluster_id) ON DELETE SET NULL;
ALTER TABLE public.schools ADD CONSTRAINT schools_name_check CHECK ((length(TRIM(BOTH FROM name)) > 0));
ALTER TABLE public.schools ADD CONSTRAINT schools_pkey PRIMARY KEY (school_id);

CREATE INDEX schools_active_idx ON public.schools USING btree (is_active);
CREATE INDEX schools_cluster_idx ON public.schools USING btree (cluster_id);
CREATE UNIQUE INDEX schools_pkey ON public.schools USING btree (school_id);

-- Data for schools: 0 rows
-- End data for schools


-- Table: session_memberships
CREATE TABLE IF NOT EXISTS public.session_memberships (
    membership_id uuid NOT NULL DEFAULT gen_random_uuid(),
    session_id uuid NOT NULL,
    actor_id uuid NOT NULL,
    joined_at timestamp with time zone NOT NULL,
    role text NOT NULL DEFAULT 'participant'::text,
    is_active boolean NOT NULL DEFAULT true
);

ALTER TABLE public.session_memberships ADD CONSTRAINT session_memberships_actor_id_fkey FOREIGN KEY (actor_id) REFERENCES actors(actor_id) ON DELETE RESTRICT;
ALTER TABLE public.session_memberships ADD CONSTRAINT session_memberships_actor_unique UNIQUE (session_id, actor_id);
ALTER TABLE public.session_memberships ADD CONSTRAINT session_memberships_pkey PRIMARY KEY (membership_id);
ALTER TABLE public.session_memberships ADD CONSTRAINT session_memberships_role_check CHECK ((role = ANY (ARRAY['owner'::text, 'participant'::text])));
ALTER TABLE public.session_memberships ADD CONSTRAINT session_memberships_session_id_fkey FOREIGN KEY (session_id) REFERENCES classroom_sessions(session_id) ON DELETE RESTRICT;

CREATE INDEX session_memberships_active_idx ON public.session_memberships USING btree (session_id, is_active);
CREATE INDEX session_memberships_actor_idx ON public.session_memberships USING btree (actor_id);
CREATE UNIQUE INDEX session_memberships_actor_unique ON public.session_memberships USING btree (session_id, actor_id);
CREATE UNIQUE INDEX session_memberships_pkey ON public.session_memberships USING btree (membership_id);

-- Data for session_memberships: 336 rows
<memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755a80><memory at 0x10a755cc0><memory at 0x10a755a80><memory at 0x10a755cc0><memory at 0x10a755a80><memory at 0x10a755cc0><memory at 0x10a755a80><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600><memory at 0x10a755cc0><memory at 0x10a755600>
-- End data for session_memberships


-- Table: session_workspace_states
CREATE TABLE IF NOT EXISTS public.session_workspace_states (
    session_id uuid NOT NULL,
    active_group_id uuid,
    locked boolean NOT NULL DEFAULT false,
    updated_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.session_workspace_states ADD CONSTRAINT session_workspace_states_group_fk FOREIGN KEY (active_group_id, session_id) REFERENCES classroom_groups(group_id, session_id) ON DELETE RESTRICT;
ALTER TABLE public.session_workspace_states ADD CONSTRAINT session_workspace_states_pkey PRIMARY KEY (session_id);
ALTER TABLE public.session_workspace_states ADD CONSTRAINT session_workspace_states_session_id_fkey FOREIGN KEY (session_id) REFERENCES classroom_sessions(session_id) ON DELETE CASCADE;

CREATE UNIQUE INDEX session_workspace_states_pkey ON public.session_workspace_states USING btree (session_id);

-- Data for session_workspace_states: 46 rows
<memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755780><memory at 0x10a755900><memory at 0x10a755780><memory at 0x10a755900><memory at 0x10a755780><memory at 0x10a755900><memory at 0x10a755780><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600><memory at 0x10a755900><memory at 0x10a755600>
-- End data for session_workspace_states


-- Table: teacher_invitations
CREATE TABLE IF NOT EXISTS public.teacher_invitations (
    invitation_id uuid NOT NULL DEFAULT gen_random_uuid(),
    email text NOT NULL,
    token text NOT NULL,
    invited_by_actor_id uuid,
    expires_at timestamp with time zone NOT NULL,
    used_at timestamp with time zone,
    created_at timestamp with time zone NOT NULL DEFAULT now()
);

ALTER TABLE public.teacher_invitations ADD CONSTRAINT teacher_invitations_email_check CHECK ((length(TRIM(BOTH FROM email)) > 0));
ALTER TABLE public.teacher_invitations ADD CONSTRAINT teacher_invitations_invited_by_actor_id_fkey FOREIGN KEY (invited_by_actor_id) REFERENCES actors(actor_id) ON DELETE SET NULL;
ALTER TABLE public.teacher_invitations ADD CONSTRAINT teacher_invitations_pkey PRIMARY KEY (invitation_id);
ALTER TABLE public.teacher_invitations ADD CONSTRAINT teacher_invitations_token_check CHECK ((length(TRIM(BOTH FROM token)) > 0));
ALTER TABLE public.teacher_invitations ADD CONSTRAINT teacher_invitations_used_at_check CHECK (((used_at IS NULL) OR (used_at >= created_at)));

CREATE INDEX teacher_invitations_email_idx ON public.teacher_invitations USING btree (email);
CREATE UNIQUE INDEX teacher_invitations_email_unique ON public.teacher_invitations USING btree (email) WHERE (used_at IS NULL);
CREATE INDEX teacher_invitations_expires_idx ON public.teacher_invitations USING btree (expires_at);
CREATE UNIQUE INDEX teacher_invitations_pkey ON public.teacher_invitations USING btree (invitation_id);
CREATE INDEX teacher_invitations_token_idx ON public.teacher_invitations USING btree (token) WHERE (used_at IS NULL);
CREATE UNIQUE INDEX teacher_invitations_token_unique ON public.teacher_invitations USING btree (token) WHERE (used_at IS NULL);

-- Data for teacher_invitations: 133 rows
<memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755900><memory at 0x10a755840><memory at 0x10a755900><memory at 0x10a755840><memory at 0x10a755900><memory at 0x10a755840><memory at 0x10a755900><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840><memory at 0x10a755600><memory at 0x10a755840>
-- End data for teacher_invitations


-- Table: teacher_review_grants
CREATE TABLE IF NOT EXISTS public.teacher_review_grants (
    grant_id uuid NOT NULL DEFAULT gen_random_uuid(),
    teacher_actor_id uuid NOT NULL,
    session_id uuid NOT NULL,
    granted_at timestamp with time zone NOT NULL,
    experiment_id uuid,
    revoked_at timestamp with time zone
);

ALTER TABLE public.teacher_review_grants ADD CONSTRAINT teacher_review_grants_experiment_session_fk FOREIGN KEY (experiment_id, session_id) REFERENCES experiments(experiment_id, session_id) ON DELETE RESTRICT;
ALTER TABLE public.teacher_review_grants ADD CONSTRAINT teacher_review_grants_pkey PRIMARY KEY (grant_id);
ALTER TABLE public.teacher_review_grants ADD CONSTRAINT teacher_review_grants_revoked_at_check CHECK (((revoked_at IS NULL) OR (revoked_at >= granted_at)));
ALTER TABLE public.teacher_review_grants ADD CONSTRAINT teacher_review_grants_session_id_fkey FOREIGN KEY (session_id) REFERENCES classroom_sessions(session_id) ON DELETE RESTRICT;
ALTER TABLE public.teacher_review_grants ADD CONSTRAINT teacher_review_grants_teacher_actor_id_fkey FOREIGN KEY (teacher_actor_id) REFERENCES actors(actor_id) ON DELETE RESTRICT;

CREATE INDEX teacher_review_grants_active_idx ON public.teacher_review_grants USING btree (teacher_actor_id, session_id, revoked_at);
CREATE INDEX teacher_review_grants_experiment_idx ON public.teacher_review_grants USING btree (experiment_id) WHERE (experiment_id IS NOT NULL);
CREATE UNIQUE INDEX teacher_review_grants_pkey ON public.teacher_review_grants USING btree (grant_id);
CREATE INDEX teacher_review_grants_teacher_session_idx ON public.teacher_review_grants USING btree (teacher_actor_id, session_id);

-- Data for teacher_review_grants: 171 rows
<memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755b40><memory at 0x10a755cc0><memory at 0x10a755b40><memory at 0x10a755cc0><memory at 0x10a755b40><memory at 0x10a755cc0><memory at 0x10a755b40><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0><memory at 0x10a755840><memory at 0x10a755cc0>
-- End data for teacher_review_grants


-- Table: teacher_reviews
CREATE TABLE IF NOT EXISTS public.teacher_reviews (
    review_id uuid NOT NULL DEFAULT gen_random_uuid(),
    experiment_id uuid NOT NULL,
    reviewer_actor_id uuid NOT NULL,
    decision text NOT NULL,
    feedback text NOT NULL,
    created_at timestamp with time zone NOT NULL,
    reviewed_revision_number integer
);

ALTER TABLE public.teacher_reviews ADD CONSTRAINT teacher_reviews_decision_check CHECK ((decision = ANY (ARRAY['approved'::text, 'needs_revision'::text, 'feedback_only'::text, 'accepted'::text, 'returned_for_correction'::text, 'rejected'::text])));
ALTER TABLE public.teacher_reviews ADD CONSTRAINT teacher_reviews_experiment_id_fkey FOREIGN KEY (experiment_id) REFERENCES experiments(experiment_id) ON DELETE RESTRICT;
ALTER TABLE public.teacher_reviews ADD CONSTRAINT teacher_reviews_feedback_check CHECK ((length(TRIM(BOTH FROM feedback)) > 0));
ALTER TABLE public.teacher_reviews ADD CONSTRAINT teacher_reviews_pkey PRIMARY KEY (review_id);
ALTER TABLE public.teacher_reviews ADD CONSTRAINT teacher_reviews_reviewed_revision_number_check CHECK (((reviewed_revision_number IS NULL) OR (reviewed_revision_number > 0)));
ALTER TABLE public.teacher_reviews ADD CONSTRAINT teacher_reviews_reviewer_actor_id_fkey FOREIGN KEY (reviewer_actor_id) REFERENCES actors(actor_id) ON DELETE RESTRICT;

CREATE INDEX teacher_reviews_experiment_created_idx ON public.teacher_reviews USING btree (experiment_id, created_at DESC);
CREATE UNIQUE INDEX teacher_reviews_pkey ON public.teacher_reviews USING btree (review_id);
CREATE INDEX teacher_reviews_reviewer_idx ON public.teacher_reviews USING btree (reviewer_actor_id);

-- Data for teacher_reviews: 29 rows
<memory at 0x10a755a80><memory at 0x10a755cc0><memory at 0x10a755a80><memory at 0x10a755cc0><memory at 0x10a755a80><memory at 0x10a755cc0><memory at 0x10a755a80><memory at 0x10a755cc0><memory at 0x10a755a80><memory at 0x10a755cc0><memory at 0x10a755a80><memory at 0x10a755cc0><memory at 0x10a755a80><memory at 0x10a755cc0><memory at 0x10a755a80><memory at 0x10a755cc0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a7559c0><memory at 0x10a755a80><memory at 0x10a755cc0><memory at 0x10a755a80><memory at 0x10a755cc0><memory at 0x10a755a80>
-- End data for teacher_reviews

