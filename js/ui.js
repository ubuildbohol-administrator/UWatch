import { SITE_NAME } from '../config.js';
import { supabase, run, isConfigured } from './supabase.js';

// Builds an element. Children are added as text nodes, never parsed as HTML,
// so user and database text cannot inject markup.
export function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value == null || value === false) continue;
    if (key.startsWith('on')) el.addEventListener(key.slice(2), value);
    else if (key in el) el[key] = value;
    else el.setAttribute(key, value);
  }
  el.append(...children.flat().filter((child) => child != null && child !== false));
  return el;
}

function svg(tag, props, ...children) {
  const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, value] of Object.entries(props)) el.setAttribute(key, value);
  el.append(...children);
  return el;
}

const ICONS = {
  play: 'M7 4.500v15l13-7.500z',
  plus: 'M12 5v14M5 12h14',
  check: 'M4.500 12.500l5 5 10-11',
  info: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 11v5.500M12 7.500v.1',
  close: 'M6 6l12 12M18 6L6 18',
  left: 'M15 5l-7 7 7 7',
  right: 'M9 5l7 7-7 7',
  down: 'M6 9l6 6 6-6',
  search: 'M10.500 17a6.500 6.500 0 1 0 0-13 6.500 6.500 0 0 0 0 13zM15.500 15.500L20.500 20.500',
  picture: 'M4 5h16v14H4zM4 16l4.500-4.500 4 4 3-3L20 17M15.500 9v.1',
  home: 'M4 11l8-7 8 7v9h-5.500v-6h-5v6H4z',
  person: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4.500 20.500c.8-4 3.800-6 7.500-6s6.700 2 7.500 6',
};
export const icon = (name) => svg('svg', { viewBox: '0 0 24 24', class: `icon icon-${name}`, 'aria-hidden': 'true' },
  svg('path', { d: ICONS[name] }));

export const $ = (selector) => document.querySelector(selector);
export const watchUrl = (id) => `/watch?id=${encodeURIComponent(id)}`;
export const formatDate = (value) => new Date(value).toLocaleDateString(undefined, { dateStyle: 'medium' });

// The logo as live shapes, so the eyes can blink while loading and look around on empty pages.
// Keep it in step with logo.svg.
function eyes() {
  const eye = (cx, px) => svg('g', { class: 'eye' },
    svg('circle', { cx, cy: 17, r: 10, class: 'eye-white' }),
    svg('circle', { cx: px, cy: 18, r: 6, class: 'pupil' }));
  return svg('svg', { viewBox: '0 0 64 64', class: 'eyes', 'aria-hidden': 'true' },
    svg('path', { d: 'M14 18v18a18 18 0 0 0 36 0V18', class: 'mark-u' }),
    svg('circle', { cx: 14, cy: 17, r: 14, class: 'mark-rim' }),
    svg('circle', { cx: 50, cy: 17, r: 14, class: 'mark-rim' }),
    eye(14, 16), eye(50, 48));
}

if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
  addEventListener('pointermove', (event) => {
    document.querySelectorAll('.message .eyes').forEach((el) => {
      const box = el.getBoundingClientRect();
      const x = event.clientX - (box.left + box.width / 2);
      const y = event.clientY - (box.top + box.height / 4);
      const reach = 3.5 / Math.max(Math.hypot(x, y), 1);
      el.style.setProperty('--look', `translate(${x * reach}px, ${y * reach}px)`);
    });
  }, { passive: true });
}

// ---- Page shell

export let user = null;

export async function initPage(title) {
  document.title = title ? `${title} · ${SITE_NAME}` : SITE_NAME;
  const params = new URLSearchParams(location.search);
  const searching = location.pathname === '/' && params.has('q');
  document.body.classList.toggle('searching', searching);

  const link = (href, ...content) => h('a', { href, 'aria-current': isCurrent(href) && 'page' }, ...content);
  const primary = h('nav', { class: 'primary-nav', 'aria-label': 'Main' }, link('/', 'Home'));
  const account = h('div', { class: 'account-nav' });
  const tabs = h('nav', { class: 'tabs', 'aria-label': 'Main' },
    link('/', icon('home'), 'Home'), link('/?q=', icon('search'), 'Search'));

  $('header').replaceChildren(
    h('a', { class: 'brand', href: '/', 'aria-label': `${SITE_NAME} home` },
      h('img', { src: '/logo.svg', alt: '', width: 34, height: 34 }),
      // The mark is already a U, so it stands in for the first letter.
      h('span', {}, SITE_NAME.replace(/^U/, ''))),
    primary,
    h('form', { class: 'search', action: '/', role: 'search' },
      icon('search'),
      h('input', { type: 'search', name: 'q', placeholder: 'Search titles', autocomplete: 'off',
        'aria-label': 'Search videos by title', value: params.get('q') ?? '' })),
    account,
  );
  $('footer').replaceChildren(
    h('p', {}, `Watch free with an account. Every video on ${SITE_NAME} is hosted and played by YouTube.`),
    h('a', { href: '/privacy' }, 'Privacy'),
  );
  const onScroll = () => $('header').classList.toggle('solid', scrollY > 20);
  addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  if (!isConfigured) {
    $('main').replaceChildren(message('Connect your database', 'Add your Supabase URL and anon key to config.js, then reload. The README has the steps.'));
    throw new Error('config.js still has placeholder values');
  }

  const { data: { session } } = await supabase.auth.getSession();
  user = session?.user ?? null;
  document.body.append(tabs);
  addCategoryMenu(primary);

  if (!user) {
    account.append(h('a', { class: 'quiet', href: '/login' }, 'Log in'), h('a', { class: 'button small', href: '/signup' }, 'Sign up'));
    tabs.append(link('/login', icon('person'), 'Log in'));
    return { user };
  }

  primary.append(h('a', { href: '/account#my-list' }, 'My List'));
  tabs.append(link('/account', icon('person'), 'Account'));
  const items = h('div', { class: 'menu-panel' },
    h('p', { class: 'muted' }, user.email),
    h('a', { href: '/account' }, 'My account'),
    h('button', { class: 'plain', onclick: logOut }, 'Log out'));
  account.append(menu(h('span', { class: 'avatar', title: 'Your account' }, icon('person')), 'Your account', items));

  // Only decides whether the link shows. The database enforces admin access.
  supabase.rpc('is_admin').then(({ data }) => data && items.children[1].after(h('a', { href: '/admin' }, 'Admin')));
  supabase.rpc('touch_last_seen').then(({ error }) => error && console.warn('last seen not saved', error));
  return { user };
}

function isCurrent(href) {
  const url = new URL(href, location.origin);
  if (url.pathname !== location.pathname) return false;
  const params = new URLSearchParams(location.search);
  return url.pathname !== '/' || (url.searchParams.has('q') === params.has('q') && !params.has('category'));
}

const menu = (label, name, panel) => h('details', { class: 'menu', name: 'menu' },
  h('summary', { 'aria-label': name }, label, icon('down')), panel);

addEventListener('click', (event) => {
  document.querySelectorAll('.menu[open]').forEach((el) => { if (!el.contains(event.target)) el.open = false; });
});
addEventListener('keydown', (event) => {
  const open = event.key === 'Escape' && $('.menu[open]');
  if (open) { open.open = false; open.querySelector('summary').focus(); }
});

export const categoriesInUse = () => supabase.from('categories').select('name,slug,videos!inner(id)')
  .eq('videos.is_published', true).order('sort_order').order('name').limit(1, { referencedTable: 'videos' });

// The menu is a convenience, so a failure here only leaves it out.
async function addCategoryMenu(nav) {
  try {
    const categories = await run(categoriesInUse());
    if (!categories.length) return;
    const current = new URLSearchParams(location.search).get('category');
    nav.children[0].after(menu('Categories', 'Categories', h('div', { class: 'menu-panel' }, categories.map((c) =>
      h('a', { href: `/?category=${c.slug}`, 'aria-current': c.slug === current && 'page' }, c.name)))));
  } catch (error) {
    console.warn('categories menu not loaded', error);
  }
}

async function logOut() {
  await supabase.auth.signOut({ scope: 'local' });
  location.assign('/');
}

// ---- States

export const loading = () => h('div', { class: 'loading', role: 'status' }, eyes(), h('span', { class: 'sr-only' }, 'Loading'));

export const message = (title, text, ...actions) =>
  h('div', { class: 'message' }, eyes(), h('h1', {}, title), h('p', {}, text), h('div', { class: 'actions' }, actions));

// Shows a placeholder, then the result of build(), or an error with a retry button.
export async function load(container, build, placeholder = loading) {
  container.replaceChildren(placeholder());
  try {
    container.replaceChildren(...[await build()].flat().filter(Boolean));
  } catch (error) {
    console.error(error);
    container.replaceChildren(message('This did not load', errorText(error),
      h('button', { onclick: () => load(container, build, placeholder) }, 'Try again')));
  }
}

export function errorText(error) {
  if (error.code === '23505') return 'That already exists.';
  if (error.code === '42501') return 'You do not have permission to do that.';
  if (/failed to fetch|networkerror|load failed/i.test(error.message)) return 'Could not reach the server. Check your connection.';
  return error.message || 'Something went wrong.';
}

let toastTimer;
export function toast(text) {
  let el = $('.toast');
  if (!el) el = h('div', { class: 'toast', role: 'status' });
  // An open dialog sits above everything else on the page, so the toast has to live inside it.
  ($('dialog[open]') ?? document.body).append(el);
  el.textContent = text;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, 4000);
}

// Disables the button while the action runs, and reports failures.
export async function withBusy(button, action, onError = (error) => toast(errorText(error))) {
  button.disabled = true;
  try {
    await action();
  } catch (error) {
    console.error(error);
    onError(error);
  } finally {
    button.disabled = false;
  }
}
