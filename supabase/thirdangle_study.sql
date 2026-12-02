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

-- 2 Dec (later): the leaderboard RPC is superseded below by the 4-set version; keep this one
-- only as a fallback for any row that predates the split and never migrates cleanly.
create or replace function public.thirdangle_leaderboard_legacy(p_email text default null, p_limit int default 20)
returns table(name text, correct int, total int, elapsed_seconds numeric, is_me boolean)
language sql security definer set search_path = public stable as $$
  select r.name, r.correct, r.total, r.elapsed_seconds,
         (p_email is not null and lower(r.email) = lower(trim(p_email))) as is_me
  from public.thirdangle_responses r
  where r.correct is not null
  order by r.correct desc, r.elapsed_seconds asc nulls last
  limit greatest(1, least(p_limit, 100));
$$;
revoke all on function public.thirdangle_leaderboard_legacy(text, int) from public;

-- 3 Dec: split the single 40-question study into four 10-question sets with scores that
-- accumulate as each set finishes, an avatar, and a resumable "login" by email that works
-- across browsers/devices (not just localStorage).

create table if not exists public.thirdangle_players (
  email text primary key,
  name text not null check (char_length(name) between 1 and 80),
  avatar text not null default '🙂',
  background text check (char_length(background) <= 80),
  created_at timestamptz not null default now()
);
alter table public.thirdangle_players enable row level security;
revoke all on public.thirdangle_players from anon, authenticated;

create table if not exists public.thirdangle_set_responses (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  email text not null references public.thirdangle_players(email),
  set_no int not null check (set_no between 1 and 4),
  answers jsonb not null,
  meta jsonb,
  correct int,
  total int,
  elapsed_seconds numeric,
  unique (email, set_no)
);
alter table public.thirdangle_set_responses enable row level security;
revoke all on public.thirdangle_set_responses from anon, authenticated;

create or replace function public.thirdangle_score_set_row() returns trigger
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
drop trigger if exists thirdangle_score_set_row_trg on public.thirdangle_set_responses;
create trigger thirdangle_score_set_row_trg before insert on public.thirdangle_set_responses
  for each row execute function public.thirdangle_score_set_row();

-- Login / register: called with just an email to check for an existing player and their progress
-- (returns null if the email is new), or with name/avatar/background too, to create or update it.
create or replace function public.thirdangle_login(p_email text, p_name text default null,
  p_avatar text default null, p_background text default null) returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  v_email text := lower(trim(p_email));
  v_player record;
begin
  if p_name is not null then
    insert into public.thirdangle_players (email, name, avatar, background)
      values (v_email, p_name, coalesce(p_avatar, '🙂'), p_background)
    on conflict (email) do update set name = excluded.name,
      avatar = coalesce(excluded.avatar, public.thirdangle_players.avatar),
      background = coalesce(excluded.background, public.thirdangle_players.background);
  end if;
  select * into v_player from public.thirdangle_players where email = v_email;
  if not found then
    return null;
  end if;
  return jsonb_build_object(
    'name', v_player.name, 'avatar', v_player.avatar, 'background', v_player.background,
    'sets', coalesce((
      select jsonb_agg(jsonb_build_object('set_no', set_no, 'correct', correct, 'total', total) order by set_no)
      from public.thirdangle_set_responses where email = v_email
    ), '[]'::jsonb)
  );
end;
$$;
revoke all on function public.thirdangle_login(text, text, text, text) from public;
grant execute on function public.thirdangle_login(text, text, text, text) to anon;

-- Submit exactly one 10-question set. Scoring happens here in Postgres via the trigger above --
-- the page never receives a correct answer. A unique (email, set_no) means a set can't be redone.
create or replace function public.thirdangle_submit_set(p_email text, p_set_no int,
  p_answers jsonb, p_meta jsonb default null) returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  v_email text := lower(trim(p_email));
begin
  if not exists (select 1 from public.thirdangle_players where email = v_email) then
    raise exception 'unknown player: register with thirdangle_login first';
  end if;
  insert into public.thirdangle_set_responses (email, set_no, answers, meta)
    values (v_email, p_set_no, p_answers, p_meta)
  on conflict (email, set_no) do nothing;
  return public.thirdangle_login(v_email);
end;
$$;
revoke all on function public.thirdangle_submit_set(text, int, jsonb, jsonb) from public;
grant execute on function public.thirdangle_submit_set(text, int, jsonb, jsonb) to anon;

-- Public leaderboard: accumulated score across whatever sets each player has finished, with avatar.
-- Dropped first because its return shape changed (added avatar/sets_done) -- CREATE OR REPLACE
-- cannot change a function's return type.
drop function if exists public.thirdangle_leaderboard(text, int);
create or replace function public.thirdangle_leaderboard(p_email text default null, p_limit int default 20)
returns table(name text, avatar text, correct bigint, total bigint, sets_done bigint, is_me boolean)
language sql security definer set search_path = public stable as $$
  select p.name, p.avatar, coalesce(sum(s.correct), 0), coalesce(sum(s.total), 0), count(s.*),
         (p_email is not null and p.email = lower(trim(p_email))) as is_me
  from public.thirdangle_players p
  join public.thirdangle_set_responses s on s.email = p.email
  group by p.email, p.name, p.avatar
  having count(s.*) > 0
  order by sum(s.correct) desc, sum(s.total) asc
  limit greatest(1, least(p_limit, 100));
$$;
revoke all on function public.thirdangle_leaderboard(text, int) from public;
grant execute on function public.thirdangle_leaderboard(text, int) to anon;

-- Migrate the earlier full-40 submissions (made before the 4-set split) into the new shape, so
-- those three people keep their leaderboard spot. Splits their answers by the same four 10-item
-- chunks the current build uses (seed 3 over the 40-item subset) -- order doesn't matter since
-- each chunk is matched by item id, not position.
insert into public.thirdangle_players (email, name, avatar, background)
  select lower(trim(email)), name, '🙂', background from public.thirdangle_responses
  where correct is not null
on conflict (email) do nothing;

insert into public.thirdangle_set_responses (email, set_no, answers, meta, correct, total, elapsed_seconds)
  select lower(trim(r.email)), g.set_no,
    (select coalesce(jsonb_object_agg(e.key, e.value), '{}'::jsonb)
       from jsonb_each(r.answers) e where e.key = any(g.ids)),
    r.meta,
    (select count(*) filter (where lower(trim(k.answer)) = lower(trim(r.answers -> k.id ->> 'answer')))
       from public.thirdangle_answer_key k where k.id = any(g.ids)),
    array_length(g.ids, 1),
    null
  from public.thirdangle_responses r
  cross join lateral (values
    (1, array['mirror-L2-0004','match-L2-0002','match-L3-0002','mirror-L2-0000','count-L2-0001','count-L3-0003','count-L2-0003','mirror-L5-0000','match-L1-0003','mirror-L4-0004']),
    (2, array['mirror-L1-0003','mirror-L1-0002','mirror-L4-0005','count-L4-0001','match-L1-0000','match-L4-0002','match-L2-0005','match-L3-0005','count-L2-0004','count-L4-0002']),
    (3, array['match-L4-0000','match-L1-0002','count-L1-0004','count-L1-0003','count-L3-0001','mirror-L6-0002','match-L4-0003','mirror-L3-0001','mirror-L3-0003','match-L3-0001']),
    (4, array['mirror-L5-0003','mirror-L6-0000','mirror-L1-0001','mirror-L2-0002','count-L3-0002','count-L1-0001','mirror-L4-0003','count-L4-0004','mirror-L5-0004','match-L2-0003'])
  ) as g(set_no, ids)
  where r.correct is not null
on conflict (email, set_no) do nothing;
