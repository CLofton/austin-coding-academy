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

## Turn on real accounts (Supabase magic link + Google)

1. Create a free Supabase project. Copy the Project URL and the anon public key.
2. In Supabase SQL editor run:

```sql
create table lesson_progress (
  user_id uuid not null default auth.uid() references auth.users on delete cascade,
  lesson_id text not null,
  completed_at timestamptz not null default now(),
  primary key (user_id, lesson_id)
);
alter table lesson_progress enable row level security;
create policy "own rows" on lesson_progress for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);
```

3. Auth → URL configuration: Site URL = the live site; add redirect URLs for `/learn/python/first-program/` and `/account/`.
4. Optional Google: Auth → Providers → Google, paste a Google Cloud OAuth client ID/secret.
5. Rebuild:

```bash
ACA_AUTH_PROVIDER=supabase ACA_SUPABASE_URL=https://xxxx.supabase.co \
ACA_SUPABASE_ANON_KEY=... ACA_GOOGLE=1 python3 build.py
```

The anon key is public by design. Row level security keeps each learner to their own rows.

## Copy rules

Name is always styled **AustIn Coding Academy**. 100% free, one CTA ("Sign up and start learning"), no application, waitlist or payment.
Banned in output: in-person, campus, evening, corporate, team training, tuition, cohort, office hours, hire-a-grad, old school names.
Check: `rg -i -e 'in-person|in person|campus|evening|corporate|team training|tuition|cohort|zollege|mindpress school|austin ai academy' docs`
