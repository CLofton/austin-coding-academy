-- Applied to Supabase project rkseqgeuvfzagawvsdss on 2026-12-02 (America/Chicago).
-- Profile fields collected at sign-up. name stays the display name.
alter table public.profiles
  add column if not exists first_name text,
  add column if not exists last_name text,
  add column if not exists phone text,
  add column if not exists learning_goals text;

alter table public.profiles
  drop constraint if exists profiles_first_name_len,
  drop constraint if exists profiles_last_name_len,
  drop constraint if exists profiles_phone_len,
  drop constraint if exists profiles_learning_goals_len;

alter table public.profiles
  add constraint profiles_first_name_len check (first_name is null or char_length(first_name) <= 100),
  add constraint profiles_last_name_len check (last_name is null or char_length(last_name) <= 100),
  add constraint profiles_phone_len check (phone is null or char_length(phone) <= 40),
  add constraint profiles_learning_goals_len check (learning_goals is null or char_length(learning_goals) <= 2000);

update public.profiles
  set first_name = nullif(btrim(name), '')
  where first_name is null and name is not null;

grant update (name, first_name, last_name, phone, learning_goals) on public.profiles to authenticated;

create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  fn text := nullif(btrim(coalesce(
    new.raw_user_meta_data ->> 'first_name',
    new.raw_user_meta_data ->> 'name',
    new.raw_user_meta_data ->> 'full_name',
    '')), '');
  ln text := nullif(btrim(coalesce(new.raw_user_meta_data ->> 'last_name', '')), '');
  ph text := nullif(btrim(coalesce(new.raw_user_meta_data ->> 'phone', '')), '');
  goals text := nullif(btrim(coalesce(new.raw_user_meta_data ->> 'learning_goals', '')), '');
  display text;
begin
  display := nullif(btrim(concat_ws(' ', fn, ln)), '');
  insert into public.profiles (id, email, name, first_name, last_name, phone, learning_goals)
  values (new.id, new.email, display, fn, ln, ph, goals)
  on conflict (id) do nothing;
  return new;
end;
$$;

revoke execute on function public.handle_new_user() from public, anon, authenticated;
