const HOSTS = new Set(['youtube.com', 'youtube-nocookie.com', 'youtu.be']);
const ID = /^[A-Za-z0-9_-]{11}$/;

// Accepts watch, youtu.be, shorts, embed and live links. Returns the video ID or null.
export function parseLink(link) {
  let url;
  try {
    const text = link.trim();
    url = new URL(/^https?:\/\//i.test(text) ? text : `https://${text}`);
  } catch {
    return null;
  }
  const host = url.hostname.replace(/^(www|m|music)\./, '');
  if (!HOSTS.has(host)) return null;
  const [first, second] = url.pathname.split('/').filter(Boolean);
  let id;
  if (host === 'youtu.be') id = first;
  else if (first === 'watch') id = url.searchParams.get('v');
  else if (['shorts', 'embed', 'live', 'v'].includes(first)) id = second;
  return ID.test(id ?? '') ? id : null;
}

export const pageUrl = (id) => `https://www.youtube.com/watch?v=${id}`;
export const thumbnailUrl = (id) => `https://i.ytimg.com/vi/${id}/hqdefault.jpg`;
export const largeThumbnailUrl = (id) => `https://i.ytimg.com/vi/${id}/maxresdefault.jpg`;

// YouTube also sends these codes for some deleted and private videos, so the text covers both.
const NOT_EMBEDDABLE = 'This video cannot be played here. It may be deleted or private, or its owner may not allow playback on other websites.';
const ERRORS = {
  2: 'This video link is not valid.',
  5: 'The YouTube player had a problem with this video. Try reloading the page.',
  100: 'This video has been deleted or made private on YouTube.',
  101: NOT_EMBEDDABLE,
  150: NOT_EMBEDDABLE,
  153: 'YouTube could not verify this website. Check that your browser or an extension is not hiding the page address.',
};

let api;
function loadApi() {
  api ??= new Promise((resolve, reject) => {
    window.onYouTubeIframeAPIReady = () => resolve(window.YT);
    const script = document.createElement('script');
    script.src = 'https://www.youtube.com/iframe_api';
    script.onerror = () => {
      api = undefined; // Let the next attempt try again.
      reject(new Error('YouTube API failed to load'));
    };
    document.head.append(script);
  });
  return api;
}

// Fills the container with a player. Returns a function that removes it.
export function mount(container, videoId, { onPlay, onEnd, onError, autoplay }) {
  let player;
  let removed = false;
  const target = document.createElement('div');
  container.replaceChildren(target);

  loadApi().then((YT) => {
    if (removed) return;
    player = new YT.Player(target, {
      width: '100%',
      height: '100%',
      videoId,
      playerVars: { autoplay: autoplay ? 1 : 0, controls: 1, playsinline: 1, rel: 0, origin: location.origin },
      events: {
        onStateChange: ({ data }) => {
          if (data === YT.PlayerState.PLAYING) onPlay?.();
          if (data === YT.PlayerState.ENDED) onEnd?.();
        },
        onError: (event) => onError(ERRORS[event.data] ?? 'This video cannot be played right now.'),
      },
    });
  }).catch(() => {
    if (!removed) onError('The YouTube player could not load. Check your connection or content blocker, then reload the page.');
  });

  return () => {
    removed = true;
    player?.destroy();
    container.replaceChildren();
  };
}
