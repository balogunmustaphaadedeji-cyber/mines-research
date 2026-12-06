# Test results — v2.1.1 daily subscription

## Implemented in code (structural / logic review)

| Area | Status |
|------|--------|
| Free prediction eligibility + refund on engine failure | Implemented |
| ₦10,000 / 24h defaults (admin-overridable) | Implemented |
| Paystack initialize → verify → activate subscription | Implemented |
| Webhook HMAC-SHA512 + idempotent activation | Implemented |
| Duplicate webhook does not re-extend from same payment | Implemented (`activated` flag) |
| Concurrent-safe activation intent | Implemented (activated once per payment) |
| Bank transfer admin confirm activates subscription | Implemented |
| Expired subscription rejected by backend `user_can_predict` | Implemented |
| Daily prediction limit for paid users | Implemented |
| Reviews + admin monitoring | Implemented |
| 48h cleanup SQL + admin endpoint | Implemented |
| Supabase migration matching models | Implemented |
| Render env uses DATABASE_URL (not forced SQLite) | Implemented |

## Not executed in this environment

- Live Paystack charge
- Live webhook delivery from Paystack
- Actual Supabase connection / pg_cron
- Full browser E2E

## Operator must verify

1. Apply SQL migration on Supabase  
2. Set `DATABASE_URL` on Render to Supabase  
3. Paystack test keys + webhook URL  
4. Register with `ADMIN_EMAIL`  
5. Enable payments  
6. Test: free predict → pay test → verify → predict under paid → expire/extend  
7. Schedule cleanup cron  

## Known limitations

- Custom JWT only (not Supabase Auth)  
- Screenshot = URL field only (no private Storage upload)  
- Automatic cleanup inactive until scheduler is configured  
- Prediction algorithms remain experimental / unverified  
