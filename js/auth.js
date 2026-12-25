// Login, signup, forgot password and reset password.
import { supabase, run, authLinkError } from './supabase.js';
import { $, h, initPage, errorText, withBusy } from './ui.js';

const page = $('main').dataset.page;
const form = $('form');
const note = $('#note');
const field = (name) => form.elements[name].value;

function show(isError, ...content) {
  note.classList.toggle('error', isError);
  note.replaceChildren(...content);
  note.hidden = false;
}

// Only follow ?next= to a page on this site.
const params = new URLSearchParams(location.search);
function nextUrl() {
  try {
    const url = new URL(params.get('next') ?? '/', location.origin);
    if (url.origin === location.origin) return url.href;
  } catch { /* not a URL */ }
  return '/';
}
document.querySelectorAll('[data-keep-next]').forEach((link) => { link.search = location.search; });

const confirmRedirect = `${location.origin}/login`;

const submit = {
  async login() {
    const { error } = await supabase.auth.signInWithPassword({ email: field('email'), password: field('password') });
    if (error?.code === 'email_not_confirmed') {
      const resend = h('button', { type: 'button', class: 'small', onclick: () => withBusy(resend, async () => {
        await run(supabase.auth.resend({ type: 'signup', email: field('email'), options: { emailRedirectTo: confirmRedirect } }));
        show(false, 'Confirmation email sent. Check your inbox.');
      }, showError) }, 'Send it again');
      show(true, 'Confirm your email first, using the link we sent you. ', resend);
      return;
    }
    if (error) throw error;
    location.assign(nextUrl());
  },

  async signup() {
    const { session } = await run(supabase.auth.signUp({
      email: field('email'),
      password: field('password'),
      options: { data: { display_name: field('display_name') }, emailRedirectTo: confirmRedirect },
    }));
    if (session) return location.assign(nextUrl()); // Email confirmation is switched off in Supabase.
    form.hidden = true;
    // Same text whether or not the address is already registered, so accounts cannot be probed.
    show(false, `Check ${field('email')} for a confirmation link. If you already have an account, log in instead.`);
  },

  async forgot() {
    await run(supabase.auth.resetPasswordForEmail(field('email'), { redirectTo: `${location.origin}/reset-password` }));
    form.hidden = true;
    show(false, 'If that address has an account, a reset link is on its way.');
  },

  async reset() {
    await run(supabase.auth.updateUser({ password: field('password') }));
    form.hidden = true;
    show(false, 'Your password has been changed. ', h('a', { href: '/' }, 'Start watching'));
  },
};

const showError = (error) => show(true, errorText(error));

const { user } = await initPage(document.title);
showPosters();
if (authLinkError) show(true, `${authLinkError}. Request a new link and try again.`);

if (page === 'reset') {
  if (user) form.hidden = false;
  else show(true, 'This reset link is invalid or has expired. ', h('a', { href: '/forgot-password' }, 'Send a new one'));
} else if (user && page !== 'forgot') {
  location.replace(nextUrl());
}

// Decoration only, so any failure just leaves the plain background.
async function showPosters() {
  const { data } = await supabase.from('videos').select('thumbnail_url').eq('is_published', true)
    .order('created_at', { ascending: false }).limit(12);
  if (data?.length < 6) return;
  const wall = Array.from({ length: 72 }, (_, i) => h('img', { src: data[(i * 5 + Math.floor(i / 8)) % data.length].thumbnail_url, alt: '' }));
  document.body.prepend(h('div', { class: 'poster-wall', 'aria-hidden': 'true' }, h('div', {}, wall)));
}

form.addEventListener('submit', (event) => {
  event.preventDefault();
  note.hidden = true;
  withBusy(form.querySelector('button'), submit[page], showError);
});
