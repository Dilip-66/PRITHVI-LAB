-- Bisection Method experiment type support.
--
-- Backward compatible: adds the new experiment_type value without
-- touching existing pendulum, vernier/micrometer or calorimetry rows.
-- Existing measurement_evidence JSONB column is reused for bisection
-- evidence (kind = "bisection-method").
--
-- DO NOT apply this migration automatically to shared Supabase.

ALTER TABLE public.experiments
    DROP CONSTRAINT IF EXISTS experiments_experiment_type_check;

ALTER TABLE public.experiments
    ADD CONSTRAINT experiments_experiment_type_check
    CHECK (experiment_type IN (
        'simple-pendulum',
        'vernier-caliper',
        'micrometer',
        'solution-calorimetry',
        'bisection-method'
    ));
