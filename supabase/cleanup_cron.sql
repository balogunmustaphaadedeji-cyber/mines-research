-- Run this once in the Supabase SQL Editor after applying migrations.
-- If pg_cron is not enabled for your project, enable it under Database > Extensions first.
CREATE EXTENSION IF NOT EXISTS pg_cron WITH SCHEMA pg_catalog;

CREATE OR REPLACE FUNCTION public.cleanup_expired_predictions()
RETURNS TABLE(deleted_predictions BIGINT, deleted_reviews BIGINT)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
  pred_ids INTEGER[];
  del_preds BIGINT := 0;
  del_revs BIGINT := 0;
BEGIN
  SELECT ARRAY_AGG(id) INTO pred_ids
  FROM public.predictions
  WHERE expires_at IS NOT NULL AND expires_at < NOW();

  IF pred_ids IS NOT NULL THEN
    DELETE FROM public.round_reviews
    WHERE prediction_id = ANY(pred_ids);
    GET DIAGNOSTICS del_revs = ROW_COUNT;

    DELETE FROM public.predictions
    WHERE id = ANY(pred_ids);
    GET DIAGNOSTICS del_preds = ROW_COUNT;
  END IF;

  RETURN QUERY SELECT del_preds, del_revs;
END;
$$;

REVOKE ALL ON FUNCTION public.cleanup_expired_predictions() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.cleanup_expired_predictions() TO postgres, service_role;

-- Remove an older job with the same name before scheduling the current one.
SELECT cron.unschedule(jobid)
FROM cron.job
WHERE jobname = 'mines-research-expired-history-cleanup';

SELECT cron.schedule(
  'mines-research-expired-history-cleanup',
  '0 * * * *',
  'SELECT * FROM public.cleanup_expired_predictions();'
);

-- Verify that the hourly job exists:
-- SELECT jobid, schedule, command, active FROM cron.job
-- WHERE jobname = 'mines-research-expired-history-cleanup';
