# UWatch

A video streaming site with a rows-by-category layout. Videos are hosted on YouTube and embedded with the official player. It is plain HTML, CSS and JavaScript with Supabase for data and login. There is no build step.

## Files

```
config.js                    Supabase URL, anon key, site name, contact email
*.html                       One file per page
css/style.css                All styling
js/supabase.js               Supabase client
js/ui.js                     Header, footer, loading and error states
js/videos.js                 Cards, rows, hover preview and details window
fonts/                       Archivo (open font licence, in LICENSE.txt)
js/thumbnails.js             Thumbnail pictures: crop, upload, delete
js/players/                  Video hosts, chosen by the videos.provider column
js/home.js, watch.js, ...    One module per page
supabase/schema.sql          Tables, triggers, functions, security policies
supabase/thumbnails-and-categories.sql   Picture uploads and the starting categories
supabase/series.sql          Series and episode numbers
supabase/email-templates/    Emails to paste into Supabase, Authentication > Emails (picture: email-header.png)
supabase/test_security.sql   Security self-check, rolls itself back
tests/                       YouTube link tests (node --test)
vercel.json                  Clean URLs and headers
```

## 1. Set up Supabase

1. Create a project at [supabase.com](https://supabase.com).
2. Open **SQL Editor**, paste all of `supabase/schema.sql` and run it once. Then do the same with `supabase/thumbnails-and-categories.sql` and `supabase/series.sql`.
3. In a new query, paste and run `supabase/test_security.sql`. It should end with `ALL SECURITY CHECKS PASSED`. It leaves nothing behind.
4. Under **Authentication > Sign In / Providers > Email**, keep **Confirm email** on and set the minimum password length to 8.
5. Copy the project URL and the **anon** (or **publishable**) key from the project's API settings into `config.js`. Set `SITE_NAME` and `CONTACT_EMAIL` there too.

The anon key is meant to be public, because the database policies do the protecting. Never put the `service_role` or secret key in this project.

### Email delivery

Supabase's built-in email service is for testing. It allows only a few messages an hour and may deliver only to members of your Supabase team. Before real visitors sign up, connect your own provider under **Authentication > Emails > SMTP Settings**.

## 2. Make the first admin

1. Sign up on the site and confirm your email.
2. In the Supabase SQL Editor, run this with your address:

```sql
insert into public.admins (user_id)
select id from auth.users where email = 'you@example.com';
```

3. Reload the site. **Admin** appears in the header.

Admins can only be added or removed here. The website has no way to do it, on purpose. To remove one:

```sql
delete from public.admins
where user_id = (select id from auth.users where email = 'you@example.com');
```

## 3. Run it locally

You need [Node.js](https://nodejs.org) for a small web server. Opening the HTML files directly will not work.

```
npx serve -l 5500
```

Open <http://localhost:5500>. For email links to work locally, add `http://localhost:5500/**` to the redirect URLs in step 5.

Run the link tests with `node --test`.

## 4. Deploy on Vercel

**With Git:** push this folder to a repository, then in Vercel choose **Add New > Project** and import it. Set the framework preset to **Other** and leave the build command empty.

**With the command line:** run `npx vercel --prod` in this folder. It is already linked to the `uwatch-ph` project, live at <https://uwatch-ph.vercel.app>.

`vercel.json` turns on clean URLs and sends `Referrer-Policy: strict-origin-when-cross-origin`, which YouTube embeds need.

## 5. Set the login URLs in Supabase

Do this after the first deploy, or email links will go to the wrong place. Under **Authentication > URL Configuration**:

- **Site URL:** `https://uwatch-ph.vercel.app`, or your own domain
- **Redirect URLs**, one line each:
  - `https://uwatch-ph.vercel.app/**`
  - `https://your-domain.com/**` if you have one
  - `http://localhost:5500/**` for local work

The site always sends people back to the address they are using. Supabase only allows it if that address is on this list. Vercel preview deployments have their own addresses, so add those too if you want to test login there.

## Everyday tasks

- **Make a series:** in the video form choose **Series > New series**, then give each video its episode number. Browsing pages show a series once, as its first published episode, and each episode leads to the next.
- **Delete someone's account:** Supabase dashboard, **Authentication > Users**, delete the user. Their profile, list and history go with it.
- **Change the name or logo:** `SITE_NAME` in `config.js`, `logo.svg`, and the same drawing in `eyes()` in `js/ui.js`. In the header the logo stands in for a leading "U" in the name. Colors are at the top of `css/style.css`.
- **Add another video host:** copy `js/players/youtube.js`, keep the same exports, and register it in `js/players/index.js`. The registered name is stored in `videos.provider`.

## Good to know

- Watching needs an account; browsing does not. The site hides the player from visitors, but the videos themselves stay public on YouTube.
- "Most watched" counts each person once per video. Deleting history lowers the count.
- Deleting a category keeps its videos. They appear under "More videos".
- Search and category pages show the newest 200 matches, and My List and history show the latest 200.
- YouTube decides whether a video can be embedded. Play the preview in the admin form before publishing.
- Read `privacy.html` before launch and adapt it to your country's rules. It is a plain description of what this code does, not legal advice.
