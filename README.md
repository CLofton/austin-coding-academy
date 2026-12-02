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

## Build options

| Variable | Default | Purpose |
|---|---|---|
| `ACA_BASE` | `/austin-coding-academy` | URL path prefix. Set it to an empty value for a root domain. |
| `ACA_OUT` | `docs` | Output folder. |
| `ACA_AUTH_PROVIDER` | `supabase` | `local` builds a browser-only demo with no email. |

## Flip to austincodingacademy.com (root domain)

Do these in order. The site works at the old address until step 4.

1. DNS (at the domain's DNS host): point `austincodingacademy.com` at GitHub Pages with four A records
   `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`, and `www` as a CNAME to `clofton.github.io`.
2. Rebuild for the root and add the CNAME file:
   ```
   cd /workspace/austin-coding-academy-site
   ACA_BASE= python3 build.py
   echo austincodingacademy.com > docs/CNAME
   git add -A && git commit -m "Serve from austincodingacademy.com" && git push origin main
   ```
   (`build.py` wipes `docs/`, so write the CNAME after the build, every time.)
3. Pages custom domain, then HTTPS:
   ```
   gh api -X PUT repos/CLofton/austin-coding-academy/pages -f cname=austincodingacademy.com
   gh api -X PUT repos/CLofton/austin-coding-academy/pages -F https_enforced=true   # once the certificate is ready
   ```
4. Supabase dashboard, Authentication > URL Configuration: set Site URL to `https://austincodingacademy.com` and add
   `https://austincodingacademy.com/**` to Redirect URLs. Magic links return to the wrong place until this is done.
5. Check: `NODE_PATH=<puppeteer-core dir> node tests/clickpath.js https://austincodingacademy.com/`
