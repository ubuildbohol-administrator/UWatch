import { supabase, run } from './supabase.js';
import { $, h, icon, initPage, load, message, formatDate, toast, withBusy } from './ui.js';
import { videoCard, openFromUrl, CARD_FIELDS } from './videos.js';

const myList = {
  table: 'my_list', date: 'created_at', title: 'My List',
  empty: 'Nothing saved yet. Use the plus button on any video to keep it here.',
};
const history = {
  table: 'watch_history', date: 'last_watched_at', title: 'Watch history', clear: 'Delete all history',
  empty: 'Videos you play while logged in will show up here.',
};

const { user } = await initPage('My account');
if (!user) {
  $('main').replaceChildren(message('Log in to see your account',
    'My List and watch history need an account. Watching does not.',
    h('a', { class: 'button primary', href: '/login?next=/account' }, 'Log in'),
    h('a', { class: 'button', href: '/signup?next=/account' }, 'Sign up')));
} else {
  const sections = { profile: h('section', { class: 'profile' }), list: h('section', { id: 'my-list' }), history: h('section') };
  $('main').replaceChildren(...Object.values(sections));
  load(sections.profile, profile);
  load(sections.history, () => savedVideos(history, sections.history));
  await load(sections.list, () => savedVideos(myList, sections.list));
  if (location.hash === '#my-list') sections.list.scrollIntoView();
  openFromUrl();
}

async function profile() {
  const { display_name: name } = await run(supabase.from('profiles').select('display_name').eq('id', user.id).single());
  const button = h('button', { class: 'primary' }, 'Save name');
  const input = h('input', { value: name, maxLength: 50, required: true, autocomplete: 'nickname' });
  return [
    h('div', { class: 'avatar big', 'aria-hidden': 'true' }, name[0].toUpperCase()),
    h('div', {}, h('h1', { class: 'poster' }, name), h('p', { class: 'muted' }, user.email)),
    h('form', { class: 'inline-form', onsubmit: (event) => {
      event.preventDefault();
      withBusy(button, async () => {
        const value = input.value.trim();
        if (!value) return toast('Enter a display name.');
        await run(supabase.from('profiles').update({ display_name: value }).eq('id', user.id));
        input.value = value;
        $('.profile h1').textContent = value;
        $('.avatar.big').textContent = value[0].toUpperCase();
        toast('Name saved.');
      });
    } }, h('label', {}, 'Display name', input), button),
  ];
}

// shortcut: shows the latest 200 entries, add paging if people need to go further back
async function savedVideos(kind, section) {
  const rows = await run(supabase.from(kind.table).select(`video_id,${kind.date},video:videos(${CARD_FIELDS})`)
    .eq('user_id', user.id).order(kind.date, { ascending: false }).limit(200));
  const reload = () => load(section, () => savedVideos(kind, section));

  const remove = (button, videoId) => withBusy(button, async () => {
    let query = supabase.from(kind.table).delete().eq('user_id', user.id);
    if (videoId) query = query.eq('video_id', videoId);
    await run(query);
    await reload();
  });

  const clear = kind.clear && rows.length > 0 && h('button', { class: 'small danger', onclick: () => {
    if (confirm('Delete your whole watch history? This cannot be undone.')) remove(clear);
  } }, kind.clear);

  return [
    h('div', { class: 'section-head' }, h('h2', {}, kind.title), clear),
    rows.length === 0 ? h('p', { class: 'muted' }, kind.empty) : h('ul', { class: 'grid' }, rows.map((row) => {
      const button = h('button', { class: 'round tiny', title: 'Remove', onclick: () => remove(button, row.video_id),
        'aria-label': `Remove ${row.video?.title ?? 'unavailable video'}` }, icon('close'));
      const details = h('div', { class: 'card-meta' },
        h('span', { class: 'muted' }, kind.clear ? `Watched ${formatDate(row[kind.date])}` : `Added ${formatDate(row[kind.date])}`), button);
      // Row Level Security hides the video when it has been unpublished.
      return row.video ? videoCard(row.video, details)
        : h('li', { class: 'card' }, h('p', { class: 'muted' }, 'This video is no longer available.'), details);
    })),
  ];
}
