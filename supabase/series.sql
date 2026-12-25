-- Series: videos that belong together and play in episode order.
-- Run in the Supabase SQL editor after schema.sql. Running it again is safe.

begin;

create table if not exists public.series (
  id    bigint generated always as identity primary key,
  title text not null unique check (char_length(btrim(title)) between 1 and 200)
);

-- Deleting a series keeps its videos; they become single videos.
alter table public.videos
  add column if not exists series_id bigint references public.series (id) on delete set null,
  add column if not exists episode_number integer not null default 1 check (episode_number between 1 and 9999);

create index if not exists videos_series_idx on public.videos (series_id, episode_number);

alter table public.series enable row level security;
revoke all on public.series from anon, authenticated;
grant select on public.series to anon, authenticated;
grant insert, update, delete on public.series to authenticated;

-- A series stays private until one of its episodes is published.
drop policy if exists "Anyone reads series with published episodes" on public.series;
create policy "Anyone reads series with published episodes" on public.series
  for select to anon, authenticated
  using (exists (select 1 from public.videos v where v.series_id = series.id and v.is_published));

drop policy if exists "Admins manage series" on public.series;
create policy "Admins manage series" on public.series
  for all to authenticated
  using ((select public.is_admin())) with check ((select public.is_admin()));

commit;

notify pgrst, 'reload schema';

select 'SERIES READY' as result;
