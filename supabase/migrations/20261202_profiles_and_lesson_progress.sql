-- Applied to Supabase project rkseqgeuvfzagawvsdss ("aca", us-east-1) on 2026-12-01 (CST).
create table public.profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  email text,
  name text,
  created_at timestamptz not null default now()
);

create table public.lesson_progress (
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  lesson_id text not null check (char_length(lesson_id) between 1 and 200),
  completed_at timestamptz not null default now(),
  primary key (user_id, lesson_id)
);

alter table public.profiles enable row level security;
alter table public.lesson_progress enable row level security;

revoke all on public.profiles from anon, authenticated;
revoke all on public.lesson_progress from anon, authenticated;
grant select on public.profiles to authenticated;
grant update (name) on public.profiles to authenticated;
grant select, insert, delete on public.lesson_progress to authenticated;

create policy "profiles: read own" on public.profiles for select to authenticated
  using ((select auth.uid()) = id);
create policy "profiles: update own" on public.profiles for update to authenticated
  using ((select auth.uid()) = id) with check ((select auth.uid()) = id);

create policy "progress: read own" on public.lesson_progress for select to authenticated
  using ((select auth.uid()) = user_id);
create policy "progress: insert own" on public.lesson_progress for insert to authenticated
  with check ((select auth.uid()) = user_id);
create policy "progress: delete own" on public.lesson_progress for delete to authenticated
  using ((select auth.uid()) = user_id);

create function public.handle_new_user()
returns trigger language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles (id, email, name)
  values (new.id, new.email, nullif(btrim(coalesce(new.raw_user_meta_data ->> 'name', new.raw_user_meta_data ->> 'full_name', '')), ''))
  on conflict (id) do nothing;
  return new;
end;
$$;
revoke execute on function public.handle_new_user() from public, anon, authenticated;

create trigger on_auth_user_created after insert on auth.users
  for each row execute function public.handle_new_user();

-- Supabase's own RLS helper was callable through the API; lock it down.
revoke execute on function public.rls_auto_enable() from public, anon, authenticated;
