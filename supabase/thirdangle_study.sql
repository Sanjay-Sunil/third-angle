-- Third Angle human study: one submission per email, insert-only for the public (anon) key.
create table if not exists public.thirdangle_responses (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  name text not null check (char_length(name) between 1 and 80),
  email text not null check (email ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$' and char_length(email) <= 120),
  background text check (char_length(background) <= 80),
  answers jsonb not null,
  meta jsonb
);
create unique index if not exists thirdangle_responses_email_once on public.thirdangle_responses (lower(email));
alter table public.thirdangle_responses enable row level security;
drop policy if exists thirdangle_insert_only on public.thirdangle_responses;
create policy thirdangle_insert_only on public.thirdangle_responses for insert to anon with check (true);
revoke select, update, delete on public.thirdangle_responses from anon, authenticated;
grant insert on public.thirdangle_responses to anon;

-- Lets the page check up front whether an email already submitted (returns only true/false).
create or replace function public.thirdangle_has_submitted(p_email text) returns boolean
language sql security definer set search_path = public stable as $$
  select exists (select 1 from public.thirdangle_responses where lower(email) = lower(trim(p_email)));
$$;
revoke all on function public.thirdangle_has_submitted(text) from public;
grant execute on function public.thirdangle_has_submitted(text) to anon;
