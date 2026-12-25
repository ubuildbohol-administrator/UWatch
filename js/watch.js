import { supabase, run } from './supabase.js';
import { getProvider } from './players/index.js';
import { $, h, icon, initPage, load, message, toast, watchUrl } from './ui.js';
import { artwork, episodeCount, episodeList, listButton, openFromUrl, relatedVideos, seriesOf, signupUrl, videoRow } from './videos.js';

const NEXT_AFTER = 8; // Seconds between the end of an episode and the next one.

const pageId = () => new URLSearchParams(location.search).get('id') ?? '';
const { user } = await initPage('Watch');
const siteTitle = document.title;
let shownId;
let stopPlaying = () => {};

show(location.hash === '#play'); // Only after pressing Play, not on a shared link.
openFromUrl();
addEventListener('popstate', () => { if (pageId() !== shownId) show(false); });

function show(autoplay) {
  const id = shownId = pageId();
  stopPlaying();
  stopPlaying = () => {};
  document.title = siteTitle;
  return load($('main'), async () => {
    // A malformed id would be a database error, so treat it as simply not found.
    const video = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(id)
      && await run(supabase.from('videos').select('*').eq('id', id).maybeSingle());
    if (!video) {
      return message('Video not found', 'It may have been removed or unpublished.',
        h('a', { class: 'button', href: '/' }, 'Browse videos'));
    }
    const series = await seriesOf(video);
    if (id !== shownId) return null; // Another episode was opened while this one loaded.
    document.title = siteTitle.replace('Watch', () => video.title);

    const position = series?.episodes.findIndex((episode) => episode.id === id);
    const next = series?.episodes[position + 1];
    const related = h('div');
    load(related, async () => {
      const { title, videos } = await relatedVideos(video, 24);
      return videos.length > 0 && videoRow(title, videos);
    });
    return [
      h('div', { class: 'theater' }, ...(user ? player(video, next, autoplay) : [signInGate(video)])),
      h('div', { class: 'watch-info' },
        h('div', { class: 'watch-main' },
          !video.is_published && h('p', { class: 'notice' }, 'This video is unpublished. Only admins can see this page.'),
          h('h1', { class: 'poster' }, video.title),
          series && h('p', {}, h('strong', {}, `Episode ${video.episode_number}`), ` of ${series.title}`),
          h('p', { class: 'description' }, video.description)),
        h('div', { class: 'watch-side' },
          h('div', { class: 'actions' },
            next && h('button', { class: 'primary', onclick: () => open(next) }, 'Next episode', icon('right')),
            listButton(video), shareButton()))),
      series && h('section', { class: 'watch-episodes' },
        h('div', { class: 'section-head' }, h('h2', {}, 'Episodes'), h('span', { class: 'muted' }, episodeCount(series))),
        episodeList(series, id)),
      related,
    ];
  });
}

// Changes episode without leaving the page, so the browser still allows it to play with sound.
function open(video) {
  history.pushState(null, '', watchUrl(video.id));
  scrollTo(0, 0);
  show(true);
}

// shortcut: this hides the player, not the video, which anyone can still find on YouTube.
// Paid or private videos would need a host that checks who is watching.
function signInGate(video) {
  const next = `${watchUrl(video.id)}#play`;
  return h('div', { class: 'player gate' }, artwork(video),
    h('div', { class: 'gate-text' },
      h('h2', {}, 'Sign in to watch'),
      h('p', {}, 'An account is free and keeps your list and watch history.'),
      h('div', { class: 'actions' },
        h('a', { class: 'button primary', href: signupUrl(next) }, 'Sign up free'),
        h('a', { class: 'button', href: `/login?next=${encodeURIComponent(next)}` }, 'Log in'))));
}

function shareButton() {
  return h('button', { onclick: async () => {
    const url = location.origin + watchUrl(shownId);
    try {
      await navigator.clipboard.writeText(url);
      toast('Link copied');
    } catch {
      prompt('Copy this link', url);
    }
  } }, 'Copy link');
}

function player(video, next, autoplay) {
  const frame = h('div', { class: 'player' });
  const problem = h('div', { class: 'notice error', role: 'alert', hidden: true });
  const upNext = h('div', { class: 'notice up-next', role: 'status', hidden: true });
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

  let countdown;
  const cancelNext = () => { clearInterval(countdown); upNext.hidden = true; };
  const offerNext = () => {
    let seconds = NEXT_AFTER;
    const left = h('span', { 'aria-hidden': 'true' }, ` in ${seconds}`);
    upNext.replaceChildren(
      h('span', {}, h('strong', {}, `Episode ${next.episode_number}: ${next.title}`), left),
      h('span', { class: 'actions' },
        h('button', { class: 'small primary', onclick: () => open(next) }, icon('play'), 'Play now'),
        h('button', { class: 'small', onclick: cancelNext }, 'Cancel')));
    upNext.hidden = false;
    clearInterval(countdown);
    countdown = setInterval(() => {
      seconds -= 1;
      left.textContent = ` in ${seconds}`;
      if (seconds > 0) return;
      cancelNext();
      open(next);
    }, 1000);
  };

  let recorded = false;
  const unmount = provider.mount(frame, video.video_id, {
    onError,
    autoplay,
    onEnd: () => next && offerNext(),
    async onPlay() {
      problem.hidden = true;
      cancelNext();
      if (recorded) return;
      recorded = true;
      const { error } = await supabase.rpc('record_watch', { p_video_id: video.id });
      if (error) {
        recorded = false; // Try again the next time playback starts.
        console.error(error);
        toast('This video could not be added to your watch history.');
      }
    },
  });
  stopPlaying = () => { cancelNext(); unmount(); };
  return [frame, problem, upNext];
}
