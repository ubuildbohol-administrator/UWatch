// Everything that shows a video: cards, rows, the hover preview, the details dialog and My List buttons.
import { supabase, run } from './supabase.js';
import { getProvider } from './players/index.js';
import { h, icon, user, load, toast, errorText, formatDate, watchUrl } from './ui.js';

export const CARD_FIELDS = 'id,title,description,provider,video_id,thumbnail_url,category_id,created_at';

export const playLink = (video, ...extra) =>
  h('a', { class: 'button primary', href: `${watchUrl(video.id)}#play` }, icon('play'), 'Play', ...extra);

export const signupUrl = (next = location.pathname + location.search) => `/signup?next=${encodeURIComponent(next)}`;

// Artwork that upgrades to the sharper version if the provider has one,
// unless an admin chose a custom thumbnail.
export function artwork(video) {
  const image = h('img', { src: video.thumbnail_url, alt: '' });
  const provider = getProvider(video.provider);
  if (provider && video.thumbnail_url === provider.thumbnailUrl(video.video_id)) {
    const large = new Image();
    // YouTube answers with a 120px placeholder when there is no large version.
    large.onload = () => { if (large.naturalWidth > 120) image.src = large.src; };
    large.src = provider.largeThumbnailUrl(video.video_id);
  }
  return image;
}

// ---- My List

let saved; // Promise of a Set of video ids, fetched once per page.
const savedIds = () => saved ??= run(supabase.from('my_list').select('video_id').eq('user_id', user.id))
  .then((rows) => new Set(rows.map((row) => row.video_id)));

export function listButton(video, compact = false) {
  const label = (isSaved) => (isSaved ? 'In My List' : 'My List');
  if (!user) {
    return h('a', { class: compact ? 'button round' : 'button', href: signupUrl(watchUrl(video.id)),
      title: compact && 'Sign up to save to My List', 'aria-label': `Sign up to save ${video.title} to My List` },
    icon('plus'), !compact && 'My List');
  }
  const button = h('button', { class: compact ? 'round' : '', 'data-list': video.id });
  const draw = (el, isSaved) => {
    el.replaceChildren(icon(isSaved ? 'check' : 'plus'));
    if (!el.classList.contains('round')) el.append(label(isSaved));
    el.title = isSaved ? 'Remove from My List' : 'Add to My List';
    el.setAttribute('aria-label', `${el.title}: ${video.title}`);
    el.setAttribute('aria-pressed', isSaved);
  };
  // The same video can have a button in the hero, the preview and the dialog at once.
  const drawAll = (isSaved) => [button, ...document.querySelectorAll(`[data-list="${video.id}"]`)]
    .forEach((el) => draw(el, isSaved));

  draw(button, false);
  savedIds().then((ids) => draw(button, ids.has(video.id))).catch(console.error);
  button.addEventListener('click', async () => {
    if (button.hasAttribute('aria-disabled')) return;
    button.setAttribute('aria-disabled', 'true');
    try {
      const ids = await savedIds().catch((error) => { saved = undefined; throw error; });
      const table = supabase.from('my_list');
      if (ids.has(video.id)) {
        await run(table.delete().eq('user_id', user.id).eq('video_id', video.id));
        ids.delete(video.id);
      } else {
        await run(table.upsert({ user_id: user.id, video_id: video.id }, { ignoreDuplicates: true }));
        ids.add(video.id);
      }
      drawAll(ids.has(video.id));
      toast(ids.has(video.id) ? 'Added to My List' : 'Removed from My List');
    } catch (error) {
      console.error(error);
      toast(errorText(error));
    } finally {
      button.removeAttribute('aria-disabled');
    }
  });
  return button;
}

// ---- Cards

const cardVideos = new WeakMap();

// A plain click opens the details. Without scripting, or in a new tab, the link goes to the watch page.
export function videoCard(video, ...extra) {
  const link = h('a', { class: 'card-link', href: watchUrl(video.id), onclick: (event) => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    openDetails(video);
  } },
  h('img', { loading: 'lazy', src: video.thumbnail_url, alt: '', width: 320, height: 180 }),
  h('span', { class: 'card-title' }, video.title));
  cardVideos.set(link, video);
  return h('li', { class: 'card' }, link, ...extra);
}

export const videoGrid = (videos) => h('ul', { class: 'grid' }, videos.map((video) => videoCard(video)));

export function videoRow(name, videos, href) {
  const strip = h('ul', { class: 'strip' }, videos.map((video) => videoCard(video)));
  const step = () => strip.clientWidth - 2 * parseFloat(getComputedStyle(strip).paddingLeft);
  const move = (direction) => strip.scrollBy({ left: direction * step(),
    behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  const back = h('button', { class: 'nudge nudge-back', 'aria-label': `Back in ${name}`, onclick: () => move(-1) }, icon('left'));
  const next = h('button', { class: 'nudge nudge-next', 'aria-label': `More in ${name}`, onclick: () => move(1) }, icon('right'));
  const pages = h('div', { class: 'pages', 'aria-hidden': 'true' });

  const update = () => {
    const room = strip.scrollWidth - strip.clientWidth;
    back.hidden = strip.scrollLeft < 8;
    next.hidden = strip.scrollLeft > room - 8;
    const count = room > 8 ? Math.ceil(room / step() - 0.05) + 1 : 0;
    const current = room > 8 ? Math.round((strip.scrollLeft / room) * (count - 1)) : 0;
    pages.replaceChildren(...Array.from({ length: count }, (_, i) => h('i', { class: i === current ? 'on' : '' })));
  };
  strip.addEventListener('scroll', () => { hidePeek(); update(); }, { passive: true });
  new ResizeObserver(update).observe(strip);

  return h('section', { class: 'row' },
    h('div', { class: 'row-head' },
      h('h2', {}, href ? h('a', { href }, name, h('span', { class: 'see-all' }, 'See all', icon('right'))) : name), pages),
    h('div', { class: 'strip-frame' }, strip, back, next));
}

// ---- Hover preview (mouse only; keyboard and touch use the details dialog)

let peek;
let peekTimer;
function hidePeek() {
  clearTimeout(peekTimer);
  peek?.remove();
  peek = undefined;
}

if (matchMedia('(hover: hover) and (pointer: fine)').matches) {
  document.addEventListener('pointerover', (event) => {
    if (peek?.contains(event.target)) return;
    const link = event.target.closest?.('.card-link');
    clearTimeout(peekTimer);
    if (peek) hidePeek();
    if (link && !link.closest('dialog')) peekTimer = setTimeout(() => showPeek(link), 450);
  });
  document.documentElement.addEventListener('pointerleave', hidePeek);
  addEventListener('keydown', hidePeek);
}

function showPeek(link) {
  const video = cardVideos.get(link);
  const box = link.querySelector('img').getBoundingClientRect();
  if (!link.isConnected || !box.width) return;
  const width = Math.max(300, box.width * 1.35);
  const page = document.documentElement.clientWidth;
  const left = Math.min(Math.max(box.left + box.width / 2 - width / 2, 12), page - width - 12);
  const more = h('button', { class: 'round', tabIndex: -1, title: 'More info', 'aria-label': `More about ${video.title}`,
    onclick: () => { hidePeek(); openDetails(video); } }, icon('down'));
  peek = h('div', { class: 'peek' },
    h('a', { href: `${watchUrl(video.id)}#play`, tabIndex: -1, 'aria-label': `Play ${video.title}` }, artwork(video)),
    h('div', { class: 'peek-body' },
      h('div', { class: 'actions' },
        h('a', { class: 'button primary round', href: `${watchUrl(video.id)}#play`, tabIndex: -1, title: 'Play', 'aria-label': `Play ${video.title}` }, icon('play')),
        listButton(video, true), more),
      h('strong', {}, video.title),
      video.description && h('p', {}, video.description)));
  peek.style.width = `${width}px`;
  peek.style.left = `${left}px`;
  peek.style.top = `${Math.max(scrollY + box.top - (width * 9 / 16 - box.height) / 2 - 24, scrollY + 8)}px`;
  peek.style.transformOrigin = `${box.left + box.width / 2 - left}px 35%`;
  document.body.append(peek);
}

// ---- Details dialog, addressable as ?info=<id> so it can be shared and closed with the back button

const infoId = () => new URLSearchParams(location.search).get('info');
let dialog;

export function openDetails(video) {
  const url = new URL(location.href);
  url.searchParams.set('info', video.id);
  if (infoId()) history.replaceState(history.state, '', url);
  else history.pushState({ opened: true }, '', url);
  showDetails(video);
}

function showDetails(video) {
  hidePeek();
  if (!dialog) {
    dialog = h('dialog', { class: 'details', 'aria-labelledby': 'details-title',
      onclick: (event) => { if (event.target === dialog) dialog.close(); },
      onclose: () => {
        if (!infoId()) return; // Closed by the back button.
        if (history.state?.opened) { history.back(); return; }
        const url = new URL(location.href);
        url.searchParams.delete('info');
        history.replaceState(null, '', url);
      } });
    document.body.append(dialog);
  }
  const more = h('div', { class: 'details-more' });
  dialog.replaceChildren(h('div', { class: 'details-body' },
    h('button', { class: 'round details-close', 'aria-label': 'Close', onclick: () => dialog.close() }, icon('close')),
    h('div', { class: 'details-art' }, artwork(video)),
    h('div', { class: 'details-text' },
      h('h2', { id: 'details-title', class: 'poster' }, video.title),
      h('div', { class: 'actions' }, playLink(video), listButton(video)),
      video.description && h('p', { class: 'description' }, video.description),
      h('p', { class: 'muted' }, `Added ${formatDate(video.created_at)}`)),
    more));
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
  load(more, async () => {
    const { title, videos } = await relatedVideos(video, 9);
    return videos.length > 0 && [h('h3', {}, title), videoGrid(videos)];
  });
}

addEventListener('popstate', () => { if (!infoId()) dialog?.close(); else openFromUrl(); });

// Opens the dialog when the page address asks for it.
export async function openFromUrl() {
  const id = infoId();
  if (!/^[0-9a-f-]{36}$/i.test(id ?? '')) return;
  const { data } = await supabase.from('videos').select(CARD_FIELDS).eq('id', id).maybeSingle();
  if (data && infoId() === id) showDetails(data);
}

// ---- Related

export async function relatedVideos(video, limit) {
  const others = () => supabase.from('videos').select(CARD_FIELDS).eq('is_published', true)
    .neq('id', video.id).order('created_at', { ascending: false }).limit(limit);
  const videos = video.category_id ? await run(others().eq('category_id', video.category_id)) : [];
  if (videos.length) return { title: 'More like this', videos };
  return { title: 'More to watch', videos: await run(others()) };
}
