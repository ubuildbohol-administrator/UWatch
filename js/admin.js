import { supabase, run } from './supabase.js';
import { getProvider, parseLink } from './players/index.js';
import { $, h, initPage, load, message, formatDate, toast, watchUrl, withBusy } from './ui.js';

const PAGE_SIZE = 50;

const { user } = await initPage('Admin');
if (user) load($('main'), adminPage);
else location.replace('/login?next=/admin');

// This check only picks what to draw. Every query below is also refused by the database for non-admins.
async function adminPage() {
  if (!await run(supabase.rpc('is_admin'))) {
    return message('Admins only', 'Your account does not have access to this page.',
      h('a', { class: 'button', href: '/' }, 'Back to videos'));
  }

  const totals = h('div');
  const panel = h('div');
  const views = { Videos: videosView, Categories: categoriesView, Users: usersView };
  const tabs = Object.entries(views).map(([name, view]) => h('button', { onclick: () => open(name, view) }, name));
  const open = (name, view) => {
    closeEditor();
    tabs.forEach((tab) => tab.setAttribute('aria-pressed', tab.textContent === name));
    load(panel, view);
  };
  load(totals, totalsView);
  open('Videos', videosView);
  return [h('h1', {}, 'Admin'), totals, h('div', { class: 'tabs-bar' }, tabs), panel];
}

async function totalsView() {
  const stats = await run(supabase.rpc('admin_stats'));
  return h('div', { class: 'totals' },
    h('div', {}, h('strong', {}, stats.total_users), 'Users'),
    h('div', {}, h('strong', {}, stats.new_users_week), 'New users in the last 7 days'),
    h('div', { class: 'wide' }, h('h2', {}, 'Most watched'),
      stats.most_watched.length
        ? h('ol', {}, stats.most_watched.map((video) => h('li', {}, h('a', { href: watchUrl(video.id) }, video.title),
          ` ${video.viewers} ${video.viewers === 1 ? 'viewer' : 'viewers'}`)))
        : h('p', { class: 'muted' }, 'No views from logged-in users yet.')));
}

// Builds a table that fetches one page at a time. query() must return a fresh query with an exact count.
function pagedTable(query, headings, renderRow, empty) {
  const box = h('div');
  let page = 0;
  const go = (next) => { page = next; return refresh(); };
  const refresh = () => load(box, async () => {
    let { data, count, error } = await query().range(page * PAGE_SIZE, (page + 1) * PAGE_SIZE - 1);
    if (page > 0 && (error?.code === 'PGRST103' || data?.length === 0)) { // The last row on this page was deleted.
      page = 0;
      ({ data, count, error } = await query().range(0, PAGE_SIZE - 1));
    }
    if (error) throw error;
    if (!data.length) return h('p', { class: 'muted' }, empty);
    const pages = Math.ceil(count / PAGE_SIZE);
    return [
      h('div', { class: 'table' }, h('table', {},
        h('thead', {}, h('tr', {}, headings.map((heading) => h('th', { scope: 'col' }, heading)))),
        h('tbody', {}, data.map((item) => h('tr', {}, renderRow(item).map((cell) => h('td', {}, cell))))))),
      pages > 1 && h('div', { class: 'actions' },
        h('button', { disabled: page === 0, onclick: () => go(page - 1) }, 'Previous'),
        `Page ${page + 1} of ${pages}`,
        h('button', { disabled: page + 1 >= pages, onclick: () => go(page + 1) }, 'Next')),
    ];
  });
  refresh();
  return { box, refresh };
}

// ---- Videos

let removePreview;
function closeEditor() {
  removePreview?.();
  removePreview = undefined;
}

async function videosView() {
  const categories = await run(supabase.from('categories').select('id,name').order('sort_order').order('name'));
  const editorSlot = h('div');

  const close = () => { closeEditor(); editorSlot.replaceChildren(); };
  const edit = (video) => {
    close();
    editorSlot.append(videoEditor(video, categories, close, () => { close(); table.refresh(); }));
    editorSlot.scrollIntoView({ block: 'nearest' });
    editorSlot.querySelector('input').focus();
  };

  const table = pagedTable(
    () => supabase.from('videos').select('*,category:categories(name)', { count: 'exact' })
      .order('created_at', { ascending: false }).order('id'),
    ['', 'Title', 'Category', 'Status', 'Actions'],
    (video) => {
      const toggle = h('button', { class: 'small', onclick: () => withBusy(toggle, async () => {
        await run(supabase.from('videos').update({ is_published: !video.is_published }).eq('id', video.id));
        await table.refresh();
      }) }, video.is_published ? 'Unpublish' : 'Publish');
      const remove = h('button', { class: 'small danger', onclick: () => {
        if (!confirm(`Delete “${video.title}”? It is also removed from every list and watch history. This cannot be undone.`)) return;
        withBusy(remove, async () => {
          await run(supabase.from('videos').delete().eq('id', video.id));
          close();
          await table.refresh();
        });
      } }, 'Delete');
      return [
        h('img', { class: 'thumb', loading: 'lazy', src: video.thumbnail_url, alt: '' }),
        h('a', { href: watchUrl(video.id) }, video.title),
        video.category?.name ?? 'None',
        `${video.is_published ? 'Published' : 'Unpublished'}${video.is_featured ? ', featured' : ''}`,
        h('div', { class: 'actions' }, h('button', { class: 'small', onclick: () => edit(video) }, 'Edit'), toggle, remove),
      ];
    },
    'No videos yet. Add the first one with a YouTube link.',
  );

  return [h('button', { class: 'primary', onclick: () => edit(null) }, 'Add video'), h('br'), h('br'), editorSlot, table.box];
}

function videoEditor(video, categories, onCancel, onSaved) {
  let source = null; // { provider, videoId } from the link
  const preview = h('div', { class: 'player' });
  const status = h('p', { class: 'muted', role: 'status' });
  const link = h('input', { name: 'link', required: true, placeholder: 'https://www.youtube.com/watch?v=…', oninput: readLink });
  const thumbnail = h('input', { name: 'thumbnail_url', type: 'url', pattern: 'https://.*', required: true, title: 'Must start with https://' });
  const save = h('button', { class: 'primary' }, 'Save video');

  function readLink() {
    const next = parseLink(link.value);
    link.setCustomValidity(next ? '' : 'Paste a YouTube watch, youtu.be, shorts or embed link.');
    if (next && source && next.provider === source.provider && next.videoId === source.videoId) return;

    const automatic = source && getProvider(source.provider).thumbnailUrl(source.videoId);
    closeEditor();
    source = next;
    if (!source) {
      status.textContent = link.value ? 'That is not a YouTube video link.' : 'Paste a link to see a preview.';
      return;
    }
    const provider = getProvider(source.provider);
    if (!thumbnail.value || thumbnail.value === automatic) thumbnail.value = provider.thumbnailUrl(source.videoId);
    status.textContent = `Video ID: ${source.videoId}. Play the preview to check it works.`;
    removePreview = provider.mount(preview, source.videoId, {
      onError: (text) => { status.textContent = `Problem with this video: ${text}`; },
    });
  }

  const form = h('form', { class: 'editor', onsubmit: (event) => {
    event.preventDefault();
    withBusy(save, async () => {
      const fields = form.elements;
      const values = {
        title: fields.title.value.trim(),
        description: fields.description.value.trim(),
        provider: source.provider,
        video_id: source.videoId,
        thumbnail_url: thumbnail.value.trim(),
        category_id: fields.category_id.value || null,
        is_featured: fields.is_featured.checked,
        is_published: fields.is_published.checked,
      };
      const table = supabase.from('videos');
      const { error } = await (video ? table.update(values).eq('id', video.id) : table.insert(values));
      if (error?.code === '23505') throw new Error('This YouTube video has already been added.');
      if (error) throw error;
      toast('Video saved.');
      onSaved();
    });
  } },
  h('div', {},
    h('h2', {}, video ? 'Edit video' : 'Add video'),
    h('label', {}, 'YouTube link', link),
    h('label', {}, 'Title', h('input', { name: 'title', maxLength: 200, required: true, pattern: '.*\\S.*', value: video?.title ?? '' })),
    h('label', {}, 'Description', h('textarea', { name: 'description', rows: 5, maxLength: 5000, value: video?.description ?? '' })),
    h('label', {}, 'Category', h('select', { name: 'category_id' },
      h('option', { value: '' }, 'None'),
      categories.map((c) => h('option', { value: c.id, selected: c.id === video?.category_id }, c.name)))),
    h('label', {}, 'Thumbnail address', thumbnail)),
  h('div', {},
    h('h3', {}, 'Preview'), preview, status,
    h('label', { class: 'check' }, h('input', { type: 'checkbox', name: 'is_published', checked: video?.is_published }), 'Published'),
    h('label', { class: 'check' }, h('input', { type: 'checkbox', name: 'is_featured', checked: video?.is_featured }), 'Featured on the home page'),
    h('p', { class: 'muted' }, 'If several videos are featured, the home page picks one on each visit.'),
    h('div', { class: 'actions' }, save, h('button', { type: 'button', onclick: onCancel }, 'Cancel'))));

  if (video) {
    link.value = getProvider(video.provider)?.pageUrl(video.video_id) ?? '';
    thumbnail.value = video.thumbnail_url;
  }
  // Wait until the caller has put the form on the page: the player needs a visible container.
  setTimeout(readLink);
  return form;
}

// ---- Categories

const slugify = (text) => text.normalize('NFKD').toLowerCase()
  .replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

function categoriesView() {
  const box = h('div');
  const reload = () => load(box, () => categoryForms(reload));
  reload();
  return box;
}

async function categoryForms(reload) {
  const categories = await run(supabase.from('categories').select('*').order('sort_order').order('name'));

  const categoryForm = (category) => {
    const save = h('button', { class: category ? 'small' : 'primary' }, category ? 'Save' : 'Add category');
    const remove = category && h('button', { type: 'button', class: 'small danger', onclick: () => {
      if (!confirm(`Delete “${category.name}”? Its videos stay on the site without a category.`)) return;
      withBusy(remove, async () => {
        await run(supabase.from('categories').delete().eq('id', category.id));
        await reload();
      });
    } }, 'Delete');
    const form = h('form', { class: 'inline-form', onsubmit: (event) => {
      event.preventDefault();
      withBusy(save, async () => {
        const name = form.elements.name.value.trim();
        const slug = slugify(form.elements.slug.value || name);
        if (!name || !slug) throw new Error('Enter a name, and a web address using letters a to z or numbers.');
        const values = { name, slug, sort_order: Number(form.elements.sort_order.value) };
        const table = supabase.from('categories');
        const { error } = await (category ? table.update(values).eq('id', category.id) : table.insert(values));
        if (error?.code === '23505') throw new Error('Another category already uses that name or web address.');
        if (error) throw error;
        toast('Category saved.');
        await reload();
      });
    } },
    h('label', {}, 'Name', h('input', { name: 'name', maxLength: 60, required: true, value: category?.name ?? '' })),
    h('label', {}, 'Web address', h('input', { name: 'slug', maxLength: 60, placeholder: 'Made from the name', value: category?.slug ?? '' })),
    h('label', { class: 'order' }, 'Order', h('input', { name: 'sort_order', type: 'number', step: 1, min: -9999, max: 9999, required: true, value: category?.sort_order ?? categories.length })),
    save, remove);
    return form;
  };

  return [
    h('p', { class: 'muted' }, 'Lower order numbers appear first on the home page.'),
    categoryForm(null),
    categories.length ? h('ul', {}, categories.map((c) => h('li', { class: 'category' }, categoryForm(c))))
      : h('p', { class: 'muted' }, 'No categories yet.'),
  ];
}

// ---- Users

function usersView() {
  return pagedTable(
    () => supabase.rpc('admin_list_users', {}, { count: 'exact' }).order('created_at', { ascending: false }).order('id'),
    ['Name', 'Email', 'Joined', 'Last seen', 'Videos watched'],
    (person) => [person.display_name, person.email ?? '', formatDate(person.created_at), formatDate(person.last_seen_at), person.videos_watched],
    'No users yet.',
  ).box;
}
