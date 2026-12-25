-- Full database setup. Run once in the Supabase SQL editor on a new project.
-- Everything is in one transaction: if any statement fails, nothing is applied.

begin;

-- ---------------------------------------------------------------- Tables

create table public.profiles (
  id           uuid primary key references auth.users (id) on delete cascade,
  display_name text not null check (char_length(btrim(display_name)) between 1 and 50),
  created_at   timestamptz not null default now(),
  last_seen_at timestamptz not null default now()
);

create table public.admins (
  user_id uuid primary key references auth.users (id) on delete cascade
);

create table public.categories (
  id         bigint generated always as identity primary key,
  name       text not null unique check (char_length(btrim(name)) between 1 and 60),
  slug       text not null unique check (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
  sort_order integer not null default 0
);

create table public.videos (
  id            uuid primary key default gen_random_uuid(),
  title         text not null check (char_length(btrim(title)) between 1 and 200),
  description   text not null default '' check (char_length(description) <= 5000),
  provider      text not null default 'youtube',
  video_id      text not null check (video_id <> ''),
  thumbnail_url text not null check (thumbnail_url ~ '^https://'),
  -- Deleting a category keeps its videos; they become uncategorised.
  category_id   bigint references public.categories (id) on delete set null,
  is_featured   boolean not null default false,
  is_published  boolean not null default false,
  created_at    timestamptz not null default now(),
  unique (provider, video_id),
  check (provider <> 'youtube' or video_id ~ '^[A-Za-z0-9_-]{11}$')
);

create table public.my_list (
  user_id    uuid not null references auth.users (id) on delete cascade,
  video_id   uuid not null references public.videos (id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (user_id, video_id)
);

create table public.watch_history (
  user_id         uuid not null references auth.users (id) on delete cascade,
  video_id        uuid not null references public.videos (id) on delete cascade,
  last_watched_at timestamptz not null default now(),
  primary key (user_id, video_id)
);

-- ---------------------------------------------------------------- Indexes
-- Primary keys and unique constraints already cover lookups by user, slug and provider id.

create index videos_category_created_idx on public.videos (category_id, created_at desc);
create index videos_created_idx          on public.videos (created_at desc);
create index videos_featured_idx         on public.videos (created_at desc) where is_featured and is_published;
create index my_list_video_idx           on public.my_list (video_id);
create index watch_history_video_idx     on public.watch_history (video_id);
create index watch_history_recent_idx    on public.watch_history (user_id, last_watched_at desc);
create index profiles_created_idx        on public.profiles (created_at desc);

-- ---------------------------------------------------------------- Functions

create function public.is_admin()
returns boolean
language sql stable security definer set search_path = ''
as $$
  select exists (select 1 from public.admins where user_id = (select auth.uid()));
$$;

create function public.handle_new_user()
returns trigger
language plpgsql security definer set search_path = ''
as $$
begin
  insert into public.profiles (id, display_name)
  values (
    new.id,
    coalesce(
      nullif(btrim(left(btrim(new.raw_user_meta_data ->> 'display_name'), 50)), ''),
      nullif(btrim(left(split_part(new.email, '@', 1), 50)), ''),
      'Viewer'
    )
  );
  return new;
end;
$$;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- Called on page load. Writes at most once every five minutes per user.
create function public.touch_last_seen()
returns void
language sql security definer set search_path = ''
as $$
  update public.profiles
     set last_seen_at = now()
   where id = (select auth.uid())
     and last_seen_at < now() - interval '5 minutes';
$$;

-- Runs as the caller, so the watch_history policies below still apply.
create function public.record_watch(p_video_id uuid)
returns void
language sql security invoker set search_path = ''
as $$
  insert into public.watch_history (user_id, video_id)
  values ((select auth.uid()), p_video_id)
  on conflict (user_id, video_id) do update set last_watched_at = now();
$$;

-- The only way user emails leave the auth schema.
create function public.admin_list_users()
returns table (
  id uuid, display_name text, email text,
  created_at timestamptz, last_seen_at timestamptz, videos_watched bigint
)
language plpgsql stable security definer set search_path = ''
as $$
begin
  if not public.is_admin() then
    raise exception 'Admin access required' using errcode = '42501';
  end if;
  return query
    select p.id, p.display_name, u.email::text, p.created_at, p.last_seen_at,
           (select count(*) from public.watch_history w where w.user_id = p.id)
      from public.profiles p
      join auth.users u on u.id = p.id;
end;
$$;

create function public.admin_stats()
returns json
language plpgsql stable security definer set search_path = ''
as $$
begin
  if not public.is_admin() then
    raise exception 'Admin access required' using errcode = '42501';
  end if;
  return json_build_object(
    'total_users', (select count(*) from public.profiles),
    'new_users_week', (select count(*) from public.profiles where created_at >= now() - interval '7 days'),
    'most_watched', (
      select coalesce(json_agg(t), '[]'::json)
        from (
          select v.id, v.title, count(*) as viewers
            from public.watch_history w
            join public.videos v on v.id = w.video_id
           group by v.id, v.title
           order by count(*) desc, v.title
           limit 10
        ) t
    )
  );
end;
$$;

-- ---------------------------------------------------------------- Row Level Security

alter table public.profiles      enable row level security;
alter table public.admins        enable row level security;
alter table public.categories    enable row level security;
alter table public.videos        enable row level security;
alter table public.my_list       enable row level security;
alter table public.watch_history enable row level security;

create policy "Read own profile" on public.profiles
  for select to authenticated using (id = (select auth.uid()));
create policy "Update own profile" on public.profiles
  for update to authenticated
  using (id = (select auth.uid())) with check (id = (select auth.uid()));

-- admins has no policies and no grants on purpose: nobody can read or write it through the API.

create policy "Anyone reads categories" on public.categories
  for select to anon, authenticated using (true);
create policy "Admins manage categories" on public.categories
  for all to authenticated
  using ((select public.is_admin())) with check ((select public.is_admin()));

create policy "Anyone reads published videos" on public.videos
  for select to anon, authenticated using (is_published);
create policy "Admins manage videos" on public.videos
  for all to authenticated
  using ((select public.is_admin())) with check ((select public.is_admin()));

create policy "Own list" on public.my_list
  for all to authenticated
  using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));

create policy "Own history" on public.watch_history
  for all to authenticated
  using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));

-- ---------------------------------------------------------------- Privileges
-- Start from nothing, because Supabase's default grants differ between projects.

revoke all on public.profiles, public.admins, public.categories, public.videos,
              public.my_list, public.watch_history from anon, authenticated;

grant select on public.categories, public.videos to anon, authenticated;
grant insert, update, delete on public.categories, public.videos to authenticated;
grant select on public.profiles to authenticated;
grant update (display_name) on public.profiles to authenticated;
grant select, insert, delete on public.my_list to authenticated;
grant select, insert, update, delete on public.watch_history to authenticated;

revoke all on function public.is_admin(), public.handle_new_user(), public.touch_last_seen(),
                       public.record_watch(uuid), public.admin_list_users(), public.admin_stats()
  from public, anon, authenticated;

grant execute on function public.is_admin(), public.touch_last_seen(), public.record_watch(uuid),
                          public.admin_list_users(), public.admin_stats()
  to authenticated;

-- ---------------------------------------------------------------- Accounts created before this script

insert into public.profiles (id, display_name, created_at)
select id, coalesce(nullif(btrim(left(split_part(email, '@', 1), 50)), ''), 'Viewer'), created_at
  from auth.users
on conflict (id) do nothing;

commit;
