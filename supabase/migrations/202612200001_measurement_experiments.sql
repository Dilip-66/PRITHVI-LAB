-- Measurement experiments (Vernier caliper & micrometer screw gauge)
--
-- Backward-compatible extension of the existing experiments table:
--   * every existing row keeps its pendulum evidence unchanged and is
--     classified as 'simple-pendulum';
--   * configuration becomes nullable so a measurement experiment never has
--     to store a fabricated pendulum configuration;
--   * measurement_evidence holds the instrument specification, the
--     prediction and the preserved raw readings for measurement attempts.
--
-- This migration has NOT been applied to the shared Supabase database.

ALTER TABLE public.experiments
    ADD COLUMN IF NOT EXISTS experiment_type TEXT NOT NULL
        DEFAULT 'simple-pendulum'
        CHECK (
            experiment_type IN (
                'simple-pendulum',
                'vernier-caliper',
                'micrometer'
            )
        ),
    ADD COLUMN IF NOT EXISTS measurement_evidence JSONB
        CHECK (
            measurement_evidence IS NULL
            OR jsonb_typeof(measurement_evidence) = 'object'
        );

-- Pendulum rows always have a configuration; measurement rows do not.
ALTER TABLE public.experiments
    ALTER COLUMN configuration DROP NOT NULL;

-- A measurement experiment must carry measurement evidence, and a
-- pendulum experiment must carry its configuration. Existing rows satisfy
-- the second branch because experiment_type defaults to 'simple-pendulum'
-- and their configuration is already populated.
ALTER TABLE public.experiments
    ADD CONSTRAINT experiments_evidence_shape_check
    CHECK (
        (
            experiment_type = 'simple-pendulum'
            AND configuration IS NOT NULL
        )
        OR (
            experiment_type <> 'simple-pendulum'
            AND measurement_evidence IS NOT NULL
        )
    );

CREATE INDEX IF NOT EXISTS experiments_type_status_idx
    ON public.experiments (experiment_type, status);
