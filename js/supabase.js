import { createClient } from 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.121.0/+esm';
import { SUPABASE_URL, SUPABASE_ANON_KEY } from '../config.js';

export const isConfigured = !/YOUR-/.test(SUPABASE_URL + SUPABASE_ANON_KEY);

// Expired email links come back as "#error_description=...". Read it before the client handles the URL.
export const authLinkError = new URLSearchParams(location.hash.slice(1)).get('error_description');

export const supabase = createClient(SUPABASE_URL, SUPABASE_ANON_KEY);

// Resolves to the data, or throws, so callers handle every failure in one place.
export async function run(query) {
  const { data, error } = await query;
  if (error) throw error;
  return data;
}
