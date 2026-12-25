import { supabase, run } from './supabase.js';
import { getProvider, parseLink } from './players/index.js';
import { $, h, icon, initPage, load, message, formatDate, toast, watchUrl, withBusy } from './ui.js';
import { artwork } from './videos.js';
import { preparePicture, removePicture, uploadPicture } from './thumbnails.js';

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
  const views = { Videos: videosView, Series: seriesView, Categories: categoriesView, Users: usersView };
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

let cleanUpEditor;
function closeEditor() {
  cleanUpEditor?.();
  cleanUpEditor = undefined;
}

// Null means supabase/series.sql has not been run yet; everything else keeps working without it.
async function fetchSeries() {
  const { data, error } = await supabase.from('series')
    .select('id,title,videos(id,title,episode_number,is_published)').order('title')
    .order('episode_number', { referencedTable: 'videos' }).order('created_at', { referencedTable: 'videos' });
  if (error?.code === 'PGRST205') return null;
  if (error) throw error;
  return data;
}

function videosView() {
  const box = h('div');
  const reload = () => { closeEditor(); return load(box, () => videosTable(reload)); };
  reload();
  return box;
}

async function videosTable(reload) {
  const [categories, series] = await Promise.all([
    run(supabase.from('categories').select('id,name').order('sort_order').order('name')), fetchSeries(),
  ]);
  const editorSlot = h('div');

  const close = () => { closeEditor(); editorSlot.replaceChildren(); };
  const edit = (video) => {
    close();
    editorSlot.append(videoEditor(video, categories, series, close, reload));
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
          await removePicture(video.thumbnail_url);
          await reload();
        });
      } }, 'Delete');
      return [
        h('img', { class: 'thumb', loading: 'lazy', src: video.thumbnail_url, alt: '' }),
        h('div', {}, h('a', { href: watchUrl(video.id) }, video.title), video.series_id && h('div', { class: 'muted' },
          `Episode ${video.episode_number} of ${series?.find((s) => s.id === video.series_id)?.title}`)),
        video.category?.name ?? 'None',
        `${video.is_published ? 'Published' : 'Unpublished'}${video.is_featured ? ', featured' : ''}`,
        h('div', { class: 'actions' }, h('button', { class: 'small', onclick: () => edit(video) }, 'Edit'), toggle, remove),
      ];
    },
    'No videos yet. Add the first one with a YouTube link.',
  );

  return [h('button', { class: 'primary', onclick: () => edit(null) }, 'Add video'), h('br'), h('br'), editorSlot, table.box];
}

function videoEditor(video, categories, series, onCancel, onSaved) {
  let source = null; // { provider, videoId } from the link
  let picture = null; // { blob, url } chosen now, uploaded on save
  let customUrl = ''; // The saved thumbnail, when it is not the one from YouTube
  let stopPlayer;

  // ---- Fields

  const link = h('input', { name: 'link', required: true, placeholder: 'https://www.youtube.com/watch?v=…', oninput: readLink });
  const title = h('input', { name: 'title', maxLength: 200, required: true, pattern: '.*\\S.*', value: video?.title ?? '', oninput: drawText });
  const description = h('textarea', { name: 'description', rows: 7, maxLength: 5000, value: video?.description ?? '', oninput: drawText });
  const category = h('select', { name: 'category_id', onchange: drawText },
    h('option', { value: '' }, 'None'),
    categories.map((c) => h('option', { value: c.id, selected: c.id === video?.category_id }, c.name)));

  // The number follows the last episode until someone types their own.
  const seriesName = h('input', { name: 'series_title', maxLength: 200, pattern: '.*\\S.*', oninput: drawText });
  const seriesNameField = h('label', {}, 'Series name', seriesName);
  const episode = h('input', { name: 'episode_number', type: 'number', min: 1, max: 9999, step: 1, required: true, oninput: drawText });
  const episodeHint = h('small');
  const episodeField = h('label', {}, 'Episode number', episode, episodeHint);
  const seriesSelect = h('select', { name: 'series_id', onchange: () => { suggestEpisode(); drawText(); } },
    h('option', { value: '' }, 'Not part of a series'),
    series?.map((s) => h('option', { value: s.id, selected: s.id === video?.series_id }, s.title)),
    h('option', { value: 'new' }, 'New series…'));
  const chosenSeries = () => series?.find((s) => String(s.id) === seriesSelect.value);
  const otherEpisodes = () => (chosenSeries()?.videos ?? []).filter((other) => other.id !== video?.id);
  function suggestEpisode() {
    episode.value = video?.series_id && String(video.series_id) === seriesSelect.value ? video.episode_number
      : Math.max(0, ...otherEpisodes().map((other) => other.episode_number)) + 1;
  }

  const file = h('input', { type: 'file', class: 'sr-only', accept: 'image/jpeg,image/png,image/webp', 'aria-describedby': 'picture-hint',
    onchange: () => { choosePicture(file.files[0]); file.value = ''; } });
  const dropArt = h('span', { class: 'drop-art' });
  const dropLabel = h('strong');
  const drop = h('label', { class: 'drop',
    ondragover: (event) => { event.preventDefault(); drop.classList.add('over'); },
    ondragleave: () => drop.classList.remove('over'),
    ondrop: (event) => {
      event.preventDefault();
      drop.classList.remove('over');
      choosePicture(event.dataTransfer.files[0]);
    } },
  file, dropArt, h('span', {}, dropLabel, h('small', { id: 'picture-hint' }, 'Drop a JPG, PNG or WebP here, or click to choose. It is cropped to 16:9.')));
  const useAutomatic = h('button', { type: 'button', class: 'small', onclick: () => {
    dropPicture();
    customUrl = '';
    drawPicture();
    file.focus();
  } }, 'Use the YouTube picture');

  const toggle = (name, checked, label, hint) => h('label', { class: 'switch' },
    h('span', {}, label, h('small', {}, hint)), h('input', { type: 'checkbox', role: 'switch', name, checked }));

  // ---- Preview

  const stage = h('div', { class: 'stage' });
  const status = h('p', { class: 'stage-status', role: 'status' });
  const previewTitle = h('p', { class: 'poster' });
  const previewCategory = h('p', { class: 'muted' });
  const previewText = h('p', { class: 'preview-text' });

  const automaticUrl = () => (source ? getProvider(source.provider).thumbnailUrl(source.videoId) : '');
  const pictureUrl = () => picture?.url || customUrl || automaticUrl();

  function say(text, isError = false) {
    status.textContent = text;
    status.classList.toggle('error', isError);
  }

  function dropPicture() {
    if (picture) URL.revokeObjectURL(picture.url);
    picture = null;
  }

  async function choosePicture(chosen) {
    if (!chosen) return;
    drop.setAttribute('aria-busy', 'true');
    try {
      const blob = await preparePicture(chosen);
      if (!form.isConnected) return;
      dropPicture();
      picture = { blob, url: URL.createObjectURL(blob) };
      drawPicture();
    } catch (error) {
      toast(error.message);
    } finally {
      drop.removeAttribute('aria-busy');
    }
  }

  function drawPicture() {
    stopPlayer?.();
    stopPlayer = undefined;
    const url = pictureUrl();
    const own = Boolean(picture || customUrl);
    dropArt.replaceChildren(url ? h('img', { src: url, alt: '' }) : icon('picture'));
    dropLabel.textContent = own ? 'Replace picture' : 'Upload a picture';
    useAutomatic.hidden = !own || !source;

    const art = source ? artwork({ provider: source.provider, video_id: source.videoId, thumbnail_url: url })
      : url && h('img', { src: url, alt: '' });
    stage.replaceChildren(...[
      art || h('div', { class: 'stage-empty' }, icon('picture'), h('p', {}, 'Your video appears here')),
      source && h('button', { type: 'button', class: 'stage-play', 'aria-label': 'Play the video here', onclick: play }, icon('play')),
    ].filter(Boolean));
    say(source ? 'Press play to check that the video works.' : 'Paste a YouTube link to start.');
  }

  function play() {
    say('Playing from YouTube.');
    stopPlayer = getProvider(source.provider).mount(stage, source.videoId, {
      autoplay: true,
      onPlay: () => say('This video works.'),
      onError: (text) => say(text, true),
    });
  }

  function drawText() {
    previewTitle.textContent = title.value.trim() || 'Title';
    previewTitle.classList.toggle('blank', !title.value.trim());
    const isNew = seriesSelect.value === 'new';
    seriesNameField.hidden = seriesName.disabled = !isNew;
    episodeField.hidden = episode.disabled = !seriesSelect.value;
    seriesName.required = isNew;
    const taken = otherEpisodes().find((other) => other.episode_number === Number(episode.value));
    episodeHint.textContent = taken ? `“${taken.title}” already has this number.` : 'Episodes play in this order. Number 1 comes first.';
    const show = isNew ? seriesName.value.trim() || 'New series' : chosenSeries()?.title;
    previewCategory.textContent = [show && `Episode ${episode.value} of ${show}`,
      category.value ? category.selectedOptions[0].text : 'No category'].filter(Boolean).join(', ');
    previewText.textContent = description.value.trim() || 'The description shows here.';
    previewText.classList.toggle('blank', !description.value.trim());
  }

  function readLink() {
    const next = parseLink(link.value);
    link.setCustomValidity(next ? '' : 'Paste a YouTube watch, youtu.be, shorts or embed link.');
    if (!next || next.provider !== source?.provider || next.videoId !== source?.videoId) {
      source = next;
      drawPicture();
    }
    if (!next && link.value) say('That is not a YouTube video link.', true);
  }

  // ---- Save

  const save = h('button', { class: 'primary' }, 'Save video');
  const form = h('form', { class: 'editor', onsubmit: (event) => {
    event.preventDefault();
    withBusy(save, async () => {
      const uploaded = picture && await uploadPicture(picture.blob);
      const values = {
        title: title.value.trim(),
        description: description.value.trim(),
        provider: source.provider,
        video_id: source.videoId,
        thumbnail_url: uploaded || customUrl || automaticUrl(),
        category_id: category.value || null,
        is_featured: form.elements.is_featured.checked,
        is_published: form.elements.is_published.checked,
      };
      try {
        if (series) {
          values.series_id = seriesSelect.value === 'new' ? await createSeries(seriesName.value.trim()) : seriesSelect.value || null;
          if (values.series_id) values.episode_number = Number(episode.value);
        }
        const table = supabase.from('videos');
        await run(video ? table.update(values).eq('id', video.id) : table.insert(values));
      } catch (error) {
        if (uploaded) await removePicture(uploaded);
        throw error.code === '23505' ? new Error('This YouTube video has already been added.') : error;
      }
      if (video && video.thumbnail_url !== values.thumbnail_url) await removePicture(video.thumbnail_url);
      toast('Video saved.');
      onSaved();
    });
  } },
  h('h2', {}, video ? 'Edit video' : 'Add video'),
  h('div', { class: 'editor-fields' },
    h('label', {}, 'YouTube link', link),
    h('label', {}, 'Title', title),
    h('label', {}, 'Description', description),
    h('label', {}, 'Category', category),
    series ? [h('label', {}, 'Series', seriesSelect), seriesNameField, episodeField]
      : h('p', { class: 'field muted' }, 'To group videos into a series, run supabase/series.sql in the Supabase SQL editor.'),
    h('div', { class: 'field' }, h('span', {}, 'Thumbnail'), drop, useAutomatic),
    toggle('is_published', video?.is_published, 'Published', 'Visitors can find and watch it.'),
    toggle('is_featured', video?.is_featured, 'Featured', 'Can lead the home page. With several, each visit shows one.')),
  h('section', { class: 'preview', 'aria-label': 'Preview' },
    h('h3', {}, 'Preview'),
    h('div', { class: 'preview-card' }, stage, h('div', { class: 'preview-body' }, previewTitle, previewCategory, previewText)),
    status),
  h('div', { class: 'actions editor-actions' }, save, h('button', { type: 'button', onclick: onCancel }, 'Cancel')));

  cleanUpEditor = () => { stopPlayer?.(); dropPicture(); };
  if (video) {
    const provider = getProvider(video.provider);
    link.value = provider?.pageUrl(video.video_id) ?? '';
    if (video.thumbnail_url !== provider?.thumbnailUrl(video.video_id)) customUrl = video.thumbnail_url;
  }
  suggestEpisode();
  drawText();
  drawPicture();
  readLink();
  if (!link.value) say('Paste a YouTube link to start.');
  return form;
}

// Reuses a series that already has this name, so saving again after an error does not fail.
const createSeries = async (title) =>
  (await run(supabase.from('series').upsert({ title }, { onConflict: 'title' }).select('id').single())).id;

// ---- Series

function seriesView() {
  const box = h('div');
  const reload = () => load(box, () => seriesForms(reload));
  reload();
  return box;
}

async function seriesForms(reload) {
  const series = await fetchSeries();
  if (!series) return message('One step left', 'Run supabase/series.sql in the Supabase SQL editor, then reload this page.');
  if (!series.length) return h('p', { class: 'muted' }, 'No series yet. Add or edit a video and choose “New series”.');
  return h('ul', {}, series.map((item) => {
    const save = h('button', { class: 'small' }, 'Save');
    const remove = h('button', { type: 'button', class: 'small danger', onclick: () => {
      if (!confirm(`Delete the series “${item.title}”? Its videos stay on the site as single videos.`)) return;
      withBusy(remove, async () => {
        await run(supabase.from('series').delete().eq('id', item.id));
        await reload();
      });
    } }, 'Delete');
    const name = h('input', { maxLength: 200, required: true, pattern: '.*\\S.*', value: item.title });
    return h('li', { class: 'category' },
      h('form', { class: 'inline-form', onsubmit: (event) => {
        event.preventDefault();
        withBusy(save, async () => {
          await run(supabase.from('series').update({ title: name.value.trim() }).eq('id', item.id));
          toast('Series saved.');
          await reload();
        });
      } }, h('label', {}, 'Name', name), save, remove),
      item.videos.length ? h('ol', { class: 'admin-episodes' }, item.videos.map((video) => h('li', { value: video.episode_number },
        h('a', { href: watchUrl(video.id) }, video.title), !video.is_published && h('span', { class: 'muted' }, ' (unpublished)'))))
        : h('p', { class: 'muted' }, 'No episodes yet.'));
  }));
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
