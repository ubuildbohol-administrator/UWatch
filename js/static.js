// Pages with fixed text: privacy and 404.
import { CONTACT_EMAIL } from '../config.js';
import { $, h, initPage, message } from './ui.js';

const contact = $('#contact');
if (contact && CONTACT_EMAIL) {
  contact.replaceChildren('email ', h('a', { href: `mailto:${CONTACT_EMAIL}?subject=Delete my account` }, CONTACT_EMAIL));
}
$('#missing')?.replaceWith(message('Page not found', 'That address does not match anything here.',
  h('a', { class: 'button primary', href: '/' }, 'Browse videos')));
await initPage($('main').dataset.title);
