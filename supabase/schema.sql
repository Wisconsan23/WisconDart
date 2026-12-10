-- WisconDart: databaseschema voor Supabase. Eenmalig uitvoeren in Supabase > SQL Editor > New query > Run.
-- Veilig om opnieuw te draaien (idempotent).

-- Instellingen: één rij met de deadline (start eerste partij: vr 11 dec 2026, 19:00 GMT = 20:00 NL).
create table if not exists public.settings (
  id int primary key default 1 check (id = 1),
  deadline timestamptz not null
);
insert into public.settings (id, deadline) values (1, '2026-12-11T19:00:00Z')
  on conflict (id) do nothing;

create table if not exists public.profiles (
  id uuid primary key references auth.users on delete cascade,
  display_name text not null,
  is_admin boolean not null default false,
  created_at timestamptz not null default now()
);

create table if not exists public.brackets (
  user_id uuid primary key references auth.users on delete cascade,
  picks jsonb not null default '[]'::jsonb,       -- 127 slotnummers (of null), zie wiscondart/bracket.py
  jokers jsonb not null default '[]'::jsonb,      -- 2 slotnummers van ongeplaatste spelers
  status text not null default 'draft' check (status in ('draft', 'submitted')),
  submitted_at timestamptz,
  updated_at timestamptz not null default now()
);
-- Voor de join brackets -> profiles(display_name) in PostgREST
do $$ begin
  alter table public.brackets add constraint brackets_profile_fk foreign key (user_id) references public.profiles(id) on delete cascade;
exception when duplicate_object then null; end $$;

create table if not exists public.results (
  match_no int primary key check (match_no between 0 and 126),
  winner_slot int not null check (winner_slot between 0 and 127),
  score text,
  source text,
  updated_at timestamptz not null default now()
);

-- Hulpfuncties
create or replace function public.before_deadline() returns boolean
  language sql stable security definer set search_path = public
  as $$ select now() < (select deadline from public.settings where id = 1) $$;

create or replace function public.is_admin() returns boolean
  language sql stable security definer set search_path = public
  as $$ select coalesce((select is_admin from public.profiles where id = auth.uid()), false) $$;

create or replace function public.touch_updated_at() returns trigger language plpgsql as $$
begin new.updated_at = now(); return new; end $$;
drop trigger if exists brackets_touch on public.brackets;
create trigger brackets_touch before update on public.brackets for each row execute function public.touch_updated_at();
drop trigger if exists results_touch on public.results;
create trigger results_touch before update on public.results for each row execute function public.touch_updated_at();

-- Profiel automatisch aanmaken bij registratie (naam uit de registratie)
create or replace function public.handle_new_user() returns trigger
  language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles (id, display_name)
  values (new.id, coalesce(nullif(trim(new.raw_user_meta_data->>'display_name'), ''), split_part(new.email, '@', 1)))
  on conflict (id) do nothing;
  return new;
end $$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users for each row execute function public.handle_new_user();

-- Deelnemerslijst (naam + status, zonder picks) voor iedereen die is ingelogd, ook vóór de deadline
create or replace view public.participants with (security_invoker = false) as
  select p.id, p.display_name, coalesce(b.status, 'draft') as status, b.submitted_at
  from public.profiles p left join public.brackets b on b.user_id = p.id;
revoke all on public.participants from anon;
grant select on public.participants to authenticated;

-- Row Level Security
alter table public.settings enable row level security;
alter table public.profiles enable row level security;
alter table public.brackets enable row level security;
alter table public.results enable row level security;

drop policy if exists settings_read on public.settings;
create policy settings_read on public.settings for select using (true);

drop policy if exists profiles_read on public.profiles;
create policy profiles_read on public.profiles for select to authenticated using (true);
-- geen update-policy: is_admin en namen wijzig je alleen via de SQL Editor

drop policy if exists brackets_read on public.brackets;
create policy brackets_read on public.brackets for select to authenticated
  using (user_id = auth.uid() or (not public.before_deadline() and status = 'submitted'));
drop policy if exists brackets_insert on public.brackets;
create policy brackets_insert on public.brackets for insert to authenticated
  with check (user_id = auth.uid() and public.before_deadline());
drop policy if exists brackets_update on public.brackets;
create policy brackets_update on public.brackets for update to authenticated
  using (user_id = auth.uid() and public.before_deadline())
  with check (user_id = auth.uid() and public.before_deadline());

drop policy if exists results_read on public.results;
create policy results_read on public.results for select using (true);
drop policy if exists results_write on public.results;
create policy results_write on public.results for all to authenticated
  using (public.is_admin()) with check (public.is_admin());

-- Rechten voor de Data API. Expliciet, zodat het ook werkt als "Grant API access to new tables automatically" uit
-- staat. RLS hierboven bepaalt daarna welke rijen iemand echt mag zien of wijzigen.
grant usage on schema public to anon, authenticated, service_role;
grant select on public.settings to anon, authenticated;
grant select on public.profiles to authenticated;
grant select, insert, update on public.brackets to authenticated;
grant select on public.results to anon, authenticated;
grant insert, update, delete on public.results to authenticated;
grant all on public.settings, public.profiles, public.brackets, public.results to service_role;
grant execute on function public.before_deadline(), public.is_admin() to anon, authenticated, service_role;

-- Admin: na de deadline een concept alsnog laten meedoen (ook los in admin_late_submit.sql)

-- Lijst met niet-ingediende brackets, alleen voor de admin en alleen na de deadline. Geen picks zelf, alleen tellingen.
create or replace function public.admin_drafts()
returns table (user_id uuid, display_name text, filled int, jokers int)
language sql stable security definer set search_path = public as $$
  select p.id, p.display_name,
         (select count(*) from jsonb_array_elements(b.picks) x where x <> 'null'::jsonb)::int,
         coalesce(jsonb_array_length(b.jokers), 0)
  from public.profiles p join public.brackets b on b.user_id = p.id
  where public.is_admin() and not public.before_deadline() and b.status <> 'submitted'
  order by p.display_name
$$;

-- Zet de status op 'ingediend'. Verandert alleen de status, nooit de voorspellingen.
create or replace function public.admin_submit(target uuid)
returns void language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then
    raise exception 'Alleen de beheerder mag dit.';
  end if;
  if public.before_deadline() then
    raise exception 'Kan pas na de deadline; daarvoor dient de speler zelf in.';
  end if;
  update public.brackets set status = 'submitted', submitted_at = now() where user_id = target;
end
$$;

revoke execute on function public.admin_drafts(), public.admin_submit(uuid) from public, anon;
grant execute on function public.admin_drafts(), public.admin_submit(uuid) to authenticated;

-- Jezelf admin maken (na registreren in de app; vul je eigen e-mailadres in):
-- update public.profiles set is_admin = true where id = (select id from auth.users where email = 'JOUW@EMAIL');
