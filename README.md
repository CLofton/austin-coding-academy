# AustIn Coding Academy site

Free coding and AI school. Static site, built by `build.py` into `docs/` (GitHub Pages serves `main:/docs`).

- Temporary address: https://clofton.github.io/austin-coding-academy/
- austincodingacademy.com is **not** connected. Do not point DNS here until registrar access and the right to use the name are confirmed.

## Build

```bash
python3 build.py                                  # GitHub Pages project URL (base /austin-coding-academy)
ACA_BASE= python3 build.py                        # custom domain at the root
ACA_CONTACT_EMAIL=you@example.com python3 build.py
```

Commit `docs/` after building.

## Layout

| Path | What |
| --- | --- |
| `content/python_lessons.py` | Python from zero lessons (9), with in-browser code boxes |
| `content/projects/<slug>/` | Project sources (lesson, build guide, blueprint, starter zip), rebranded at build time |
| `static/js/auth.js` | Sign-up, log-in, progress. Providers: `local` (browser storage, default) and `supabase` |
| `static/js/app.js` | Page wiring: forms, account page, lesson progress |
| `static/js/runner.js` | In-browser Python (Pyodide from jsDelivr) |
| `build.py` | Pages, scrubbing rules, starter-zip repack |

Routes: `/`, `/courses/`, `/signup/`, `/login/`, `/account/`, `/about/`, `/contact/`, `/learn/<course>/`, `/learn/<course>/<lesson>/`.
Sign-up sends the learner to `/learn/python/first-program/?welcome=1`.

## Accounts (Supabase)

Live accounts use Supabase project `rkseqgeuvfzagawvsdss` ("aca", us-east-1, free plan). The project URL and publishable key are in `build.py` (public by design). Schema is in `supabase/migrations/`. Row level security limits each learner to their own rows.

Dashboard settings (the connector cannot set these):
1. Authentication → URL Configuration: Site URL `https://clofton.github.io/austin-coding-academy/`; Redirect URLs add `https://clofton.github.io/austin-coding-academy/**` and `http://localhost:8765/**`.
2. Authentication → Sign In / Providers → Google (optional): needs a Google Cloud OAuth client ID and secret. Then rebuild with `ACA_GOOGLE=1`.
3. For volume, add custom SMTP (Authentication → Emails → SMTP). The built-in sender is rate limited.

To fall back to browser-only storage: `ACA_AUTH_PROVIDER=local python3 build.py`.

## Copy rules

Name is always styled **AustIn Coding Academy**. 100% free, one CTA ("Sign up and start learning"), no application, waitlist or payment.
Banned in output: in-person, campus, evening, corporate, team training, tuition, cohort, office hours, hire-a-grad, old school names.
Check: `rg -i -e 'in-person|in person|campus|evening|corporate|team training|tuition|cohort|zollege|mindpress school|austin ai academy' docs`
