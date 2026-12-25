-- Security self-check. Paste into the Supabase SQL editor after the other three files here.
-- It creates two temporary users, tries things they must not be able to do, and rolls
-- everything back. Success ends with "ALL SECURITY CHECKS PASSED"; a failure raises an error.

begin;

create function pg_temp.act_as(p_role text, p_user uuid) returns void language plpgsql as $$
begin
  perform set_config('request.jwt.claims', json_build_object('sub', p_user, 'role', p_role)::text, true);
  perform set_config('role', p_role, true);
end $$;

-- Passes only if the statement is refused for lack of permission (42501).
create function pg_temp.must_be_denied(p_label text, p_sql text) returns void language plpgsql as $$
begin
  begin
    execute p_sql;
  exception when insufficient_privilege then
    return;
  end;
  raise exception 'FAILED: % was allowed', p_label;
end $$;

-- Passes only if the statement touches or returns exactly p_expected rows.
create function pg_temp.must_affect(p_label text, p_expected bigint, p_sql text) returns void language plpgsql as $$
declare n bigint;
begin
  execute p_sql;
  get diagnostics n = row_count;
  if n <> p_expected then
    raise exception 'FAILED: % (expected % rows, got %)', p_label, p_expected, n;
  end if;
end $$;

insert into auth.users (id, email, raw_user_meta_data) values
  ('00000000-0000-4000-8000-00000000000a', 'selfcheck-user@example.com', '{"display_name":"  Check User  "}'),
  ('00000000-0000-4000-8000-00000000000b', 'selfcheck-admin@example.com', '{}');
insert into public.admins values ('00000000-0000-4000-8000-00000000000b');
insert into public.videos (id, title, video_id, thumbnail_url, is_published) values
  ('00000000-0000-4000-8000-0000000000c1', 'Published', 'selfcheck_1', 'https://example.com/1.jpg', true),
  ('00000000-0000-4000-8000-0000000000c2', 'Draft',     'selfcheck_2', 'https://example.com/2.jpg', false);
insert into public.series (title) values ('selfcheck public'), ('selfcheck draft');
update public.videos v set series_id = s.id from public.series s
 where (v.video_id, s.title) in (('selfcheck_1', 'selfcheck public'), ('selfcheck_2', 'selfcheck draft'));
insert into public.my_list (user_id, video_id) values
  ('00000000-0000-4000-8000-00000000000b', '00000000-0000-4000-8000-0000000000c1');
insert into public.watch_history (user_id, video_id) values
  ('00000000-0000-4000-8000-00000000000b', '00000000-0000-4000-8000-0000000000c1');

do $$
declare
  usr constant uuid := '00000000-0000-4000-8000-00000000000a';
  adm constant uuid := '00000000-0000-4000-8000-00000000000b';
  t text;
begin
  if (select display_name from public.profiles where id = usr) is distinct from 'Check User' then
    raise exception 'FAILED: signup trigger did not create the profile';
  end if;
  if exists (select 1 from pg_class c where c.relnamespace = 'public'::regnamespace
             and c.relname in ('profiles','admins','categories','videos','my_list','watch_history')
             and not c.relrowsecurity) then
    raise exception 'FAILED: a table has RLS disabled';
  end if;

  -- Visitor, not logged in
  perform pg_temp.act_as('anon', null);
  perform pg_temp.must_affect('visitor sees published video', 1, $q$select 1 from public.videos where id = '00000000-0000-4000-8000-0000000000c1'$q$);
  perform pg_temp.must_affect('visitor sees draft', 0, $q$select 1 from public.videos where not is_published$q$);
  foreach t in array array['profiles', 'admins', 'my_list', 'watch_history'] loop
    perform pg_temp.must_be_denied('visitor reads ' || t, 'select * from public.' || t);
  end loop;
  perform pg_temp.must_be_denied('visitor adds video', $q$insert into public.videos (title, video_id, thumbnail_url) values ('x', 'selfcheck_3', 'https://x')$q$);
  perform pg_temp.must_be_denied('visitor uploads picture', $q$insert into storage.objects (bucket_id, name) values ('thumbnails', 'selfcheck.jpg')$q$);
  perform pg_temp.must_affect('visitor sees series of drafts', 1, $q$select 1 from public.series where title like 'selfcheck%'$q$);
  perform pg_temp.must_be_denied('visitor adds series', $q$insert into public.series (title) values ('x')$q$);
  perform pg_temp.must_be_denied('visitor lists users', 'select * from public.admin_list_users()');
  perform pg_temp.must_be_denied('visitor reads stats', 'select public.admin_stats()');

  -- Normal user
  perform pg_temp.act_as('authenticated', usr);
  if public.is_admin() then raise exception 'FAILED: normal user is admin'; end if;
  perform pg_temp.must_affect('user sees only own profile', 1, 'select 1 from public.profiles');
  perform pg_temp.must_affect('user renames self', 1, $q$update public.profiles set display_name = 'New' where id = '00000000-0000-4000-8000-00000000000a'$q$);
  perform pg_temp.must_affect('user renames others', 0, $q$update public.profiles set display_name = 'Hacked' where id <> '00000000-0000-4000-8000-00000000000a'$q$);
  perform pg_temp.must_be_denied('user forges join date', 'update public.profiles set created_at = now()');
  perform pg_temp.must_be_denied('user reads admins', 'select * from public.admins');
  perform pg_temp.must_be_denied('user makes self admin', $q$insert into public.admins values ('00000000-0000-4000-8000-00000000000a')$q$);
  perform pg_temp.must_affect('user sees draft', 0, 'select 1 from public.videos where not is_published');
  perform pg_temp.must_be_denied('user adds video', $q$insert into public.videos (title, video_id, thumbnail_url) values ('x', 'selfcheck_3', 'https://x')$q$);
  perform pg_temp.must_be_denied('user uploads picture', $q$insert into storage.objects (bucket_id, name) values ('thumbnails', 'selfcheck.jpg')$q$);
  perform pg_temp.must_affect('user sees series of drafts', 1, $q$select 1 from public.series where title like 'selfcheck%'$q$);
  perform pg_temp.must_be_denied('user adds series', $q$insert into public.series (title) values ('x')$q$);
  perform pg_temp.must_affect('user edits videos', 0, $q$update public.videos set title = 'Hacked'$q$);
  perform pg_temp.must_affect('user deletes videos', 0, 'delete from public.videos');
  perform pg_temp.must_be_denied('user adds category', $q$insert into public.categories (name, slug) values ('selfcheck', 'selfcheck')$q$);
  perform pg_temp.must_be_denied('user lists users', 'select * from public.admin_list_users()');
  perform pg_temp.must_be_denied('user reads stats', 'select public.admin_stats()');
  perform pg_temp.must_affect('user reads others lists', 0, 'select 1 from public.my_list');
  perform pg_temp.must_affect('user reads others history', 0, 'select 1 from public.watch_history');
  perform pg_temp.must_affect('user deletes others history', 0, 'delete from public.watch_history');
  perform pg_temp.must_be_denied('user writes others list', $q$insert into public.my_list (user_id, video_id) values ('00000000-0000-4000-8000-00000000000b', '00000000-0000-4000-8000-0000000000c1')$q$);
  perform public.record_watch('00000000-0000-4000-8000-0000000000c1');
  perform public.record_watch('00000000-0000-4000-8000-0000000000c1');
  perform pg_temp.must_affect('watching twice keeps one row', 1, 'select 1 from public.watch_history');

  -- Admin
  perform pg_temp.act_as('authenticated', adm);
  perform pg_temp.must_affect('admin sees draft', 1, $q$select 1 from public.videos where video_id = 'selfcheck_2'$q$);
  perform pg_temp.must_affect('admin publishes', 1, $q$update public.videos set is_published = true where video_id = 'selfcheck_2'$q$);
  perform pg_temp.must_affect('admin lists users with email', 2, $q$select 1 from public.admin_list_users() where email like 'selfcheck-%'$q$);
  if (public.admin_stats() ->> 'total_users')::int < 2 then raise exception 'FAILED: admin stats'; end if;

  perform set_config('role', 'none', true);

  -- Deleting an account removes everything that belongs to it
  delete from auth.users where id = usr;
  if exists (select 1 from public.profiles where id = usr)
     or exists (select 1 from public.watch_history where user_id = usr) then
    raise exception 'FAILED: account deletion left data behind';
  end if;
end $$;

select 'ALL SECURITY CHECKS PASSED' as result;

rollback;
