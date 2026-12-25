-- Picture uploads for video thumbnails, and the starting set of categories.
-- Run in the Supabase SQL editor after schema.sql. Running it again is safe: nothing is duplicated or overwritten.

begin;

-- ---------------------------------------------------------------- Thumbnail pictures
-- Anyone can view a picture by its address. Only admins can list, add, replace or delete them.
-- The admin page always sends a 1280 x 720 JPEG, so the limits here are tight on purpose.

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('thumbnails', 'thumbnails', true, 2097152, array['image/jpeg'])
on conflict (id) do update
  set public = excluded.public, file_size_limit = excluded.file_size_limit, allowed_mime_types = excluded.allowed_mime_types;

drop policy if exists "Admins manage thumbnails" on storage.objects;
create policy "Admins manage thumbnails" on storage.objects
  for all to authenticated
  using (bucket_id = 'thumbnails' and (select public.is_admin()))
  with check (bucket_id = 'thumbnails' and (select public.is_admin()));

-- ---------------------------------------------------------------- Categories
-- They share one order number, so they sort by name after any you made yourself with a lower number.
-- Visitors only see a category once it has a published video.

insert into public.categories (name, slug, sort_order) values
  ('Action',                  'action',              100),
  ('Adventure',               'adventure',           100),
  ('Anime',                   'anime',               100),
  ('Children & Family',       'children-family',     100),
  ('Classics',                'classics',            100),
  ('Comedies',                'comedies',            100),
  ('Crime',                   'crime',               100),
  ('Cult Movies',             'cult-movies',         100),
  ('Documentaries',           'documentaries',       100),
  ('Docuseries',              'docuseries',          100),
  ('Dramas',                  'dramas',              100),
  ('Fantasy',                 'fantasy',             100),
  ('Filipino',                'filipino',            100),
  ('Food & Travel',           'food-travel',         100),
  ('Historical',              'historical',          100),
  ('Holidays',                'holidays',            100),
  ('Horror',                  'horror',              100),
  ('Independent',             'independent',         100),
  ('International',           'international',       100),
  ('K-Dramas',                'k-dramas',            100),
  ('LGBTQ+',                  'lgbtq',               100),
  ('Music & Musicals',        'music-musicals',      100),
  ('Mysteries',               'mysteries',           100),
  ('Reality TV',              'reality-tv',          100),
  ('Romance',                 'romance',             100),
  ('Sci-Fi',                  'sci-fi',              100),
  ('Science & Nature',        'science-nature',      100),
  ('Short Films',             'short-films',         100),
  ('Sports',                  'sports',              100),
  ('Stand-Up Comedy',         'stand-up-comedy',     100),
  ('Talk & Variety Shows',    'talk-variety-shows',  100),
  ('Teen',                    'teen',                100),
  ('Thrillers',               'thrillers',           100),
  ('True Crime',              'true-crime',          100),
  ('War & Military',          'war-military',        100),
  ('Westerns',                'westerns',            100)
on conflict do nothing;

commit;

select (select count(*) from public.categories) as categories,
       (select public from storage.buckets where id = 'thumbnails') as picture_uploads_ready;
