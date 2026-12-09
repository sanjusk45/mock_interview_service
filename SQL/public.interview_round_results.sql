CREATE TABLE IF NOT EXISTS public.interview_round_results (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    result_id         UUID NOT NULL REFERENCES public.interview_results(id) ON DELETE CASCADE,
    round             SMALLINT NOT NULL CHECK (round IN (1, 2, 3)),
    round_type        VARCHAR(20) NOT NULL CHECK (round_type IN ('MCQ', 'Voice', 'Coding')),
    score             NUMERIC(5, 2) NOT NULL,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_round_result UNIQUE (result_id, round)
);


CREATE INDEX IF NOT EXISTS idx_round_results_result_id ON public.interview_round_results(result_id);
 
CREATE TRIGGER trg_round_results_updated_at
BEFORE UPDATE ON public.interview_round_results
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();