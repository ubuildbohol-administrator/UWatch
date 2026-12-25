// Uploaded thumbnail pictures, kept in the public "thumbnails" bucket in Supabase Storage.
import { supabase } from './supabase.js';

const WIDTH = 1280;
const HEIGHT = 720;
const bucket = supabase.storage.from('thumbnails');

// Crops the picture to the 16:9 shape every page shows. Re-encoding also keeps files small and drops camera and location data.
export async function preparePicture(file) {
  let picture;
  try {
    picture = await createImageBitmap(file);
  } catch {
    throw new Error('That file could not be opened as a picture. Use a JPG, PNG or WebP.');
  }
  const scale = Math.max(WIDTH / picture.width, HEIGHT / picture.height);
  const width = picture.width * scale;
  const height = picture.height * scale;
  const canvas = document.createElement('canvas');
  canvas.width = WIDTH;
  canvas.height = HEIGHT;
  const context = canvas.getContext('2d');
  context.imageSmoothingQuality = 'high';
  context.drawImage(picture, (WIDTH - width) / 2, (HEIGHT - height) / 2, width, height);
  picture.close();
  const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', .88));
  if (!blob) throw new Error('That picture could not be prepared. Try a smaller one.');
  return blob;
}

// Returns the picture's public address.
export async function uploadPicture(blob) {
  const path = `${crypto.randomUUID()}.jpg`;
  const { error } = await bucket.upload(path, blob, { contentType: 'image/jpeg', cacheControl: '31536000' });
  if (/bucket not found/i.test(error?.message)) {
    throw new Error('Picture uploads are not set up yet. Run supabase/thumbnails-and-categories.sql in the Supabase SQL editor.');
  }
  if (error) throw error;
  return bucket.getPublicUrl(path).data.publicUrl;
}

// Deletes the file behind an address if it is one of our uploads. A leftover file is harmless, so a failure is only logged.
export async function removePicture(url) {
  const folder = bucket.getPublicUrl('').data.publicUrl;
  if (!url.startsWith(folder)) return;
  const { error } = await bucket.remove([url.slice(folder.length)]);
  if (error) console.warn('old thumbnail not deleted', error);
}
