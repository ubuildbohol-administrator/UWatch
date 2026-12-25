// To add a video host: write a module with the same exports as youtube.js and register it here.
// The key is the value stored in videos.provider.
import * as youtube from './youtube.js';

const providers = { youtube };

export const getProvider = (name) => providers[name];

export function parseLink(link) {
  for (const [provider, module] of Object.entries(providers)) {
    const videoId = module.parseLink(link);
    if (videoId) return { provider, videoId };
  }
  return null;
}
