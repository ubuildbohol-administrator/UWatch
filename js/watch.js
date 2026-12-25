import { supabase, run } from './supabase.js';
import { getProvider } from './players/index.js';
import { $, h, initPage, load, message, toast } from './ui.js';
import { listButton, openFromUrl, relatedVideos, signupUrl, videoRow } from './videos.js';

const id = new URLSearchParams(location.search).get('id') ?? '';
const { user } = await initPage('Watch');

load($('main'), async () => {
  // A malformed id would be a database error, so treat it as simply not found.
  const video = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(id)
    && await run(supabase.from('videos').select('*').eq('id', id).maybeSingle());
  if (!video) {
    return message('Video not found', 'It may have been removed or unpublished.',
      h('a', { class: 'button', href: '/' }, 'Browse videos'));
  }
  document.title = document.title.replace('Watch', () => video.title);

  const related = h('div');
  load(related, async () => {
    const { title, videos } = await relatedVideos(video, 24);
    return videos.length > 0 && videoRow(title, videos);
  });
  return [
    h('div', { class: 'theater' }, ...player(video)),
    h('div', { class: 'watch-info' },
      h('div', { class: 'watch-main' },
        !video.is_published && h('p', { class: 'notice' }, 'This video is unpublished. Only admins can see this page.'),
        h('h1', { class: 'poster' }, video.title),
        h('p', { class: 'description' }, video.description)),
      h('div', { class: 'watch-side' },
        h('div', { class: 'actions' }, listButton(video), shareButton()),
        !user && h('p', { class: 'muted' }, h('a', { href: signupUrl() }, 'Sign up free'),
          ' to keep a watch history and build your own list.'))),
    related,
  ];
});
openFromUrl();

function shareButton() {
  return h('button', { onclick: async () => {
    const url = location.origin + location.pathname + location.search;
    try {
      await navigator.clipboard.writeText(url);
      toast('Link copied');
    } catch {
      prompt('Copy this link', url);
    }
  } }, 'Copy link');
}

function player(video) {
  const frame = h('div', { class: 'player' });
  const problem = h('div', { class: 'notice error', role: 'alert', hidden: true });
  const provider = getProvider(video.provider);
  // Shown under the player, never over it.
  const onError = (text) => {
    problem.replaceChildren(text, ' ',
      provider && h('a', { href: provider.pageUrl(video.video_id), target: '_blank', rel: 'noopener' }, 'Open the original page'));
    problem.hidden = false;
  };
  if (!provider) {
    problem.textContent = 'This video uses a player this site does not support.';
    problem.hidden = false;
    return [problem];
  }

  let recorded = false;
  provider.mount(frame, video.video_id, {
    onError,
    autoplay: location.hash === '#play', // Only after pressing Play, not on a shared link.
    async onPlay() {
      problem.hidden = true;
      if (!user || recorded) return;
      recorded = true;
      const { error } = await supabase.rpc('record_watch', { p_video_id: video.id });
      if (error) {
        recorded = false; // Try again the next time playback starts.
        console.error(error);
        toast('This video could not be added to your watch history.');
      }
    },
  });
  return [frame, problem];
}
