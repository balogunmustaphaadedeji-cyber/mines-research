-- Correct the v2.1.1/v2.1.2 migration seed typo.
-- ₦100 is 10,000 kobo. Only correct the untouched original seed pair;
-- preserve any price that an administrator has since configured.
UPDATE public.app_settings AS kobo
SET value_json = jsonb_build_object('value', 10000),
    updated_at = NOW()
WHERE kobo.key = 'price_per_round_kobo'
  AND kobo.value_json ->> 'value' = '100'
  AND EXISTS (
      SELECT 1
      FROM public.app_settings AS naira
      WHERE naira.key = 'price_per_round_naira'
        AND naira.value_json ->> 'value' = '100'
  );
