import { SITE_NAME } from '../config.js';
import { supabase, run } from './supabase.js';
import { $, h, icon, initPage, categoriesInUse, load, message, user } from './ui.js';
import { artwork, listButton, openDetails, openFromUrl, playLink, signupUrl, videoGrid, videoRow, CARD_FIELDS } from './videos.js';

const ROW_SIZE = 24;
const GRID_SIZE = 200; // shortcut: search and category pages stop here, add paging when a category outgrows it

const params = new URLSearchParams(location.search);
const category = params.get('category');
const main = $('main');

const browseLink = () => h('a', { class: 'button', href: '/' }, 'Browse all videos');
const published = () =>
  supabase.from('videos').select(CARD_FIELDS).eq('is_published', true).order('created_at', { ascending: false });

await initPage(params.get('q') ? `Search: ${params.get('q')}` : '');
setUpSearch();
if (params.has('q')) load(main, () => searchPage(params.get('q')));
else if (category) load(main, categoryPage);
else load(main, homePage, homeSkeleton);
openFromUrl();

// ---- Search as you type

function setUpSearch() {
  const input = $('.search input');
  let timer;
  const search = () => {
    clearTimeout(timer);
    const text = input.value.trim();
    const mobile = matchMedia('(max-width: 760px)').matches;
    const showHome = !text && !mobile;
    history.replaceState(null, '', showHome ? '/' : `/?q=${encodeURIComponent(text)}`);
    document.body.classList.toggle('searching', !showHome);
    scrollTo(0, 0);
    if (showHome) load(main, homePage, homeSkeleton);
    // Keep the old results until the new ones arrive, so the page does not flash on every letter.
    else refresh(text);
  };
  let latest = 0;
  const refresh = async (text) => {
    const turn = ++latest;
    const next = h('div');
    await load(next, () => searchPage(text));
    if (turn === latest && input.value.trim() === text) {
      document.body.classList.remove('has-hero');
      main.replaceChildren(...next.childNodes);
    }
  };
  input.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(search, 250); });
  input.form.addEventListener('submit', (event) => { event.preventDefault(); search(); input.blur(); });
  if (params.has('q') && !params.get('q')) input.focus();
}

async function searchPage(text) {
  document.body.classList.remove('has-hero');
  if (!text) {
    const [videos, categories] = await Promise.all([run(published().limit(ROW_SIZE)), run(categoriesInUse())]);
    if (!videos.length) return emptySite();
    return [
      categories.length > 0 && h('nav', { class: 'actions category-links', 'aria-label': 'Categories' },
        categories.map((c) => h('a', { class: 'button small', href: `/?category=${c.slug}` }, c.name))),
      h('h1', { class: 'page-title' }, 'Newest videos'), videoGrid(videos),
    ];
  }
  const pattern = `%${text.replace(/[\\%_]/g, '\\$&')}%`;
  const videos = await run(published().ilike('title', pattern).limit(GRID_SIZE));
  if (!videos.length) {
    return message(`Nothing called “${text}”`, 'Check the spelling, or try one word from the title.', browseLink());
  }
  return [h('h1', { class: 'page-title', role: 'status' },
    `${videos.length === GRID_SIZE ? 'First ' : ''}${videos.length} ${videos.length === 1 ? 'result' : 'results'} for “${text}”`), videoGrid(videos)];
}

// ---- Category

async function categoryPage() {
  const found = await run(supabase.from('categories').select('id,name').eq('slug', category).maybeSingle());
  if (!found) return message('Category not found', 'It may have been renamed or removed.', browseLink());
  document.title = `${found.name} · ${document.title}`;
  const videos = await run(published().eq('category_id', found.id).limit(GRID_SIZE));
  if (!videos.length) return message(found.name, 'There are no videos in this category yet.', browseLink());
  return [
    h('h1', { class: 'page-title poster' }, found.name),
    videos.length === GRID_SIZE && h('p', { class: 'muted' }, `Showing the newest ${GRID_SIZE}.`),
    videoGrid(videos),
  ];
}

// ---- Home

const emptySite = () => message('Nothing to watch yet', 'New videos will appear here as soon as they are published.');

async function homePage() {
  const [candidates, newest, categories, uncategorised, list, history] = await Promise.all([
    // Featured videos first, then the newest as a fallback.
    run(supabase.from('videos').select(`${CARD_FIELDS},is_featured`).eq('is_published', true)
      .order('is_featured', { ascending: false }).order('created_at', { ascending: false }).limit(10)),
    run(published().limit(ROW_SIZE)),
    run(supabase.from('categories').select(`id,name,slug,videos(${CARD_FIELDS})`)
      .eq('videos.is_published', true).order('sort_order').order('name')
      .order('created_at', { referencedTable: 'videos', ascending: false })
      .limit(ROW_SIZE, { referencedTable: 'videos' })),
    run(published().is('category_id', null).limit(ROW_SIZE)),
    personalRow('my_list', 'created_at'),
    personalRow('watch_history', 'last_watched_at'),
  ]);
  if (!candidates.length) return emptySite();

  const featured = candidates.filter((video) => video.is_featured);
  const rows = [
    history.length && videoRow('Watch again', history),
    list.length && videoRow('My List', list, '/account#my-list'),
    // With only a few videos this row would just repeat the ones below it.
    newest.length > 8 && videoRow(`New on ${SITE_NAME}`, newest.slice(0, 12)),
    ...categories.filter((c) => c.videos.length).map((c) => videoRow(c.name, c.videos, `/?category=${c.slug}`)),
    uncategorised.length && videoRow(categories.some((c) => c.videos.length) ? 'More videos' : 'All videos', uncategorised),
  ].filter(Boolean);
  if (!user) rows.splice(Math.min(2, rows.length), 0, invite());

  document.body.classList.add('has-hero');
  return [hero(featured[Math.floor(Math.random() * featured.length)] ?? candidates[0]), ...rows];
}

// Personal rows are extras: if one fails, the rest of the page still shows.
async function personalRow(table, date) {
  if (!user) return [];
  const { data, error } = await supabase.from(table).select(`video:videos(${CARD_FIELDS})`)
    .eq('user_id', user.id).order(date, { ascending: false }).limit(ROW_SIZE);
  if (error) console.error(error);
  return (data ?? []).map((row) => row.video).filter(Boolean);
}

function hero(video) {
  return h('section', { class: 'hero' },
    h('div', { class: 'hero-art' }, artwork(video)),
    h('div', { class: 'hero-text' },
      h('h1', { class: video.title.length > 32 ? 'poster long' : 'poster' }, video.title),
      video.description && h('p', {}, video.description),
      h('div', { class: 'actions' }, playLink(video),
        h('button', { onclick: () => openDetails(video) }, icon('info'), 'More info'),
        listButton(video, true))));
}

const invite = () => h('aside', { class: 'invite' },
  h('p', {}, h('strong', {}, 'Keep your place.'), ' A free account remembers what you watched and what you want to watch next.'),
  h('a', { class: 'button', href: signupUrl('/') }, 'Sign up free'));

function homeSkeleton() {
  document.body.classList.add('has-hero');
  const row = () => h('div', { class: 'row' }, h('div', { class: 'bone bone-title' }),
    h('div', { class: 'strip' }, Array.from({ length: 7 }, () => h('div', { class: 'bone bone-card' }))));
  return h('div', { class: 'skeleton', role: 'status', 'aria-label': 'Loading' }, h('div', { class: 'hero' }), row(), row());
}
