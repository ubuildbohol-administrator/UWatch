// Run with: node --test
import test from 'node:test';
import assert from 'node:assert/strict';
import { parseLink } from '../js/players/youtube.js';

const ID = 'dQw4w9WgXcQ';

test('extracts the ID from every supported link type', () => {
  for (const link of [
    `https://www.youtube.com/watch?v=${ID}`,
    `https://www.youtube.com/watch?list=PL123&v=${ID}&t=42s`,
    `https://m.youtube.com/watch?v=${ID}`,
    `https://music.youtube.com/watch?v=${ID}`,
    `https://youtu.be/${ID}?si=abc`,
    `https://www.youtube.com/shorts/${ID}?feature=share`,
    `https://www.youtube.com/embed/${ID}?rel=0`,
    `https://www.youtube-nocookie.com/embed/${ID}`,
    `https://www.youtube.com/live/${ID}`,
    `  youtube.com/watch?v=${ID}  `,
  ]) assert.equal(parseLink(link), ID, link);
});

test('rejects anything else', () => {
  for (const link of [
    '', 'hello', `https://vimeo.com/${ID}`, `https://youtube.com.evil.com/watch?v=${ID}`,
    `https://evilyoutube.com/watch?v=${ID}`, 'https://www.youtube.com/watch?v=short',
    'https://www.youtube.com/@channel', `https://www.youtube.com/watch?v=${ID}extra`,
    `javascript:alert(1)//youtube.com/watch?v=${ID}`,
  ]) assert.equal(parseLink(link), null, link);
});
