-- WisconDart: admin kan na de deadline een niet-ingediende bracket alsnog laten meedoen.
-- Draai dit één keer in Supabase: SQL Editor -> New query -> plakken -> Run. (Staat ook in schema.sql.)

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
