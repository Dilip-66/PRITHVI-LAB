-- Solution calorimetry experiment type.
--
-- Backward-compatible extension of the experiment_type domain: every
-- existing pendulum, Vernier caliper and micrometer row keeps its type,
-- configuration and evidence unchanged. Only the CHECK constraint is
-- replaced, and the measurement_evidence column already exists.
--
-- This migration has NOT been applied to the shared Supabase database.
-- Until it is, the backend rejects solution-calorimetry saves with an
-- explicit error instead of an opaque constraint violation.

ALTER TABLE public.experiments
    DROP CONSTRAINT IF EXISTS experiments_experiment_type_check;

ALTER TABLE public.experiments
    ADD CONSTRAINT experiments_experiment_type_check
    CHECK (
        experiment_type IN (
            'simple-pendulum',
            'vernier-caliper',
            'micrometer',
            'solution-calorimetry'
        )
    );
