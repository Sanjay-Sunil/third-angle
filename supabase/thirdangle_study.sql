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

-- Gamified scoring (2 Dec): a private answer key, a score computed at insert time, and two
-- security-definer RPCs that hand back only aggregate numbers, never the key or other rows.

create table if not exists public.thirdangle_answer_key (
  id text primary key,
  answer text not null
);
alter table public.thirdangle_answer_key enable row level security;
revoke all on public.thirdangle_answer_key from anon, authenticated;

insert into public.thirdangle_answer_key (id, answer) values
  ('mirror-L2-0002', 'same'),
  ('mirror-L6-0000', 'A'),
  ('match-L1-0000', 'C'),
  ('mirror-L2-0004', 'same'),
  ('match-L4-0002', 'C'),
  ('count-L2-0004', '9'),
  ('match-L4-0000', 'B'),
  ('count-L3-0003', '10'),
  ('mirror-L5-0000', 'same'),
  ('mirror-L4-0005', 'mirror'),
  ('mirror-L1-0003', 'mirror'),
  ('mirror-L1-0001', 'mirror'),
  ('mirror-L4-0003', 'mirror'),
  ('count-L2-0001', '7'),
  ('mirror-L5-0003', 'mirror'),
  ('match-L2-0005', 'B'),
  ('match-L1-0003', 'C'),
  ('match-L2-0003', 'D'),
  ('count-L1-0004', '5'),
  ('count-L2-0003', '7'),
  ('match-L2-0002', 'B'),
  ('mirror-L5-0004', 'same'),
  ('match-L4-0003', 'D'),
  ('match-L3-0002', 'B'),
  ('count-L1-0001', '6'),
  ('count-L4-0004', '15'),
  ('match-L3-0001', 'C'),
  ('mirror-L3-0001', 'mirror'),
  ('mirror-L3-0003', 'mirror'),
  ('match-L1-0002', 'D'),
  ('count-L3-0001', '11'),
  ('count-L4-0002', '15'),
  ('mirror-L1-0002', 'same'),
  ('mirror-L2-0000', 'same'),
  ('count-L1-0003', '5'),
  ('match-L3-0005', 'B'),
  ('mirror-L4-0004', 'same'),
  ('count-L3-0002', '12'),
  ('count-L4-0001', '17'),
  ('mirror-L6-0002', 'D')
on conflict (id) do update set answer = excluded.answer;

alter table public.thirdangle_responses add column if not exists correct int;
alter table public.thirdangle_responses add column if not exists total int;
alter table public.thirdangle_responses add column if not exists elapsed_seconds numeric;

create or replace function public.thirdangle_score_row() returns trigger
language plpgsql security definer set search_path = public as $$
declare
  n_correct int;
  n_total int;
begin
  select count(*), count(*) filter (
    where lower(trim(k.answer)) = lower(trim(NEW.answers -> (k.id) ->> 'answer'))
  ) into n_total, n_correct
  from public.thirdangle_answer_key k
  where NEW.answers ? k.id;
  NEW.correct := n_correct;
  NEW.total := n_total;
  NEW.elapsed_seconds := case
    when NEW.meta ->> 'started' is not null and NEW.meta ->> 'finished' is not null
    then extract(epoch from (NEW.meta ->> 'finished')::timestamptz - (NEW.meta ->> 'started')::timestamptz)
    else null
  end;
  return NEW;
end;
$$;
drop trigger if exists thirdangle_score_row_trg on public.thirdangle_responses;
create trigger thirdangle_score_row_trg before insert on public.thirdangle_responses
  for each row execute function public.thirdangle_score_row();

-- Returns the caller's own score after they submit (or on a repeat visit with the same email).
create or replace function public.thirdangle_score_submission(p_email text) returns jsonb
language sql security definer set search_path = public stable as $$
  select jsonb_build_object('correct', correct, 'total', total)
  from public.thirdangle_responses where lower(email) = lower(trim(p_email)) limit 1;
$$;
revoke all on function public.thirdangle_score_submission(text) from public;
grant execute on function public.thirdangle_score_submission(text) to anon;

-- Public leaderboard: display name, score and time only -- never email or raw answers.
create or replace function public.thirdangle_leaderboard(p_email text default null, p_limit int default 20)
returns table(name text, correct int, total int, elapsed_seconds numeric, is_me boolean)
language sql security definer set search_path = public stable as $$
  select r.name, r.correct, r.total, r.elapsed_seconds,
         (p_email is not null and lower(r.email) = lower(trim(p_email))) as is_me
  from public.thirdangle_responses r
  where r.correct is not null
  order by r.correct desc, r.elapsed_seconds asc nulls last
  limit greatest(1, least(p_limit, 100));
$$;
revoke all on function public.thirdangle_leaderboard(text, int) from public;
grant execute on function public.thirdangle_leaderboard(text, int) to anon;
