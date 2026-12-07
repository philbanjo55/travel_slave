import { useState } from 'react';
import * as ImagePicker from 'expo-image-picker';
import * as FileSystem from 'expo-file-system/legacy';
import { supabase } from '../services/supabase';
import { useTripStore } from '../store/tripStore';
import { downloadPhoto } from '../services/photoCache';
import { uploadResultText } from '../utils/uploadResult';

const STORAGE_BUCKET = 'photos';
const SUPABASE_URL = 'https://ohshrzlvvxyovcjmdajc.supabase.co';

export type PhotoType = 'reference' | 'field';

export const BORROWED_MESSAGE = 'This photo is from your real trip. Open the real trip to change or remove it.';

// The reason without a second "Upload failed:" in front (uploadToStorage already says it).
const failReason = (err: any) => String(err?.message || 'unknown error').replace(/^Upload failed:\s*/i, '');

async function uploadToStorage(stopId: string, uri: string): Promise<{ id: string; storage_url: string }> {
  const photoId = `${Date.now()}-${Math.random().toString(36).slice(2)}`;
  const filename = `${stopId}/${photoId}.jpg`;

  const base64 = await FileSystem.readAsStringAsync(uri, {
    encoding: FileSystem.EncodingType.Base64,
  });

  const binaryString = global.atob
    ? global.atob(base64)
    : Buffer.from(base64, 'base64').toString('binary');
  const bytes = new Uint8Array(binaryString.length);
  for (let i = 0; i < binaryString.length; i++) {
    bytes[i] = binaryString.charCodeAt(i);
  }

  const { error: uploadError } = await supabase.storage
    .from(STORAGE_BUCKET)
    .upload(filename, bytes, {
      contentType: 'image/jpeg',
      upsert: true,
    });

  if (uploadError) throw new Error(`Upload failed: ${uploadError.message}`);

  const storage_url = `${SUPABASE_URL}/storage/v1/object/public/${STORAGE_BUCKET}/${filename}`;
  return { id: photoId, storage_url };
}

// groupStopIds: the stops sharing this stop's photos (linked repeat visits);
// a new photo goes to the end of the whole group's order.
export function usePhotoUpload(stopId: string, groupStopIds?: string[]) {
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState('');
  // photos of a multi-photo pick already uploaded, of all picked (progress bar only); null when not uploading several
  const [uploadCount, setUploadCount] = useState<{ done: number; total: number; type: PhotoType } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const { refreshCurrentTrip } = useTripStore();
  const ownStopIds = groupStopIds?.length ? groupStopIds : [stopId];
  // the photos of the last pick that did not upload (Retry sends only these: no second copy of the ones that went)
  const [failed, setFailed] = useState<{ uris: string[]; type: PhotoType } | null>(null);

  const uploadSinglePhoto = async (uri: string, photoType: PhotoType): Promise<{ id: string; storage_url: string }> => {
    const { id: photoId, storage_url } = await uploadToStorage(stopId, uri);

    const { data: existing } = await supabase
      .from('stop_photos')
      .select('position')
      .in('stop_id', groupStopIds?.length ? groupStopIds : [stopId])
      .eq('photo_type', photoType)
      .order('position', { ascending: false })
      .limit(1);
    const nextPos = existing?.length ? (existing[0].position + 1) : 0;

    const { data: inserted, error: insertError } = await supabase
      .from('stop_photos')
      .insert({ stop_id: stopId, storage_url, position: nextPos, photo_type: photoType })
      .select('id')
      .single();

    if (insertError) {
      // the file is not listed anywhere: take it off again so a retry leaves no stray copy (bug hunt 2, R7)
      const path = storage_url.split(`/public/${STORAGE_BUCKET}/`)[1];
      if (path) supabase.storage.from(STORAGE_BUCKET).remove([path]).catch(() => {});
      throw insertError;
    }

    const dbId = inserted?.id || photoId;
    await downloadPhoto(dbId, storage_url).catch(() => {});
    return { id: dbId, storage_url };
  };

  // Picks one photo from the library and adds it to the stop's reference
  // photos. Returns the new photo, or null if cancelled or it failed.
  const pickOne = async (photoType: PhotoType = 'reference'): Promise<{ id: string; storage_url: string } | null> => {
    setError(null);
    const { status } = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (status !== 'granted') { setError('Camera roll permission required'); return null; }
    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      quality: 0.8,
    });
    if (result.canceled || !result.assets?.[0]) return null;
    setUploading(true);
    try {
      const photo = await uploadSinglePhoto(result.assets[0].uri, photoType);
      refreshCurrentTrip().catch(() => {});
      return photo;
    } catch (err: any) {
      setError(`Upload failed: ${failReason(err)}`);
      return null;
    } finally {
      setUploading(false);
    }
  };

  const pickAndUpload = async (photoType: PhotoType = 'reference') => {
    setError(null);
    const { status } = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (status !== 'granted') { setError('Camera roll permission required'); return; }

    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      allowsMultipleSelection: true,
      quality: 0.8,
      orderedSelection: true,
      selectionLimit: 10,
    });

    if (result.canceled || !result.assets?.length) return;
    await uploadMany(result.assets.map(a => a.uri), photoType);
  };

  // Uploads each photo on its own (bug hunt 2, R7, 7 Dec 2026: one failure stopped the rest, the ones that had gone were
  // not shown until the next reload, and picking them all again made copies): the stop's photos are read again whenever
  // any went, the screen says "3 of 5 uploaded", and the failed ones are kept for Retry.
  const uploadMany = async (uris: string[], photoType: PhotoType) => {
    setError(null);
    setFailed(null);
    setUploading(true);
    const total = uris.length;
    const bad: string[] = [];
    let reason: string | null = null;
    try {
      for (let i = 0; i < total; i++) {
        setUploadProgress(total > 1 ? `${i + 1}/${total}` : '');
        setUploadCount(total > 1 ? { done: i, total, type: photoType } : null);
        try { await uploadSinglePhoto(uris[i], photoType); }
        catch (err: any) { bad.push(uris[i]); reason = reason ?? failReason(err); }
      }
      if (total > 1) setUploadCount({ done: total - bad.length, total, type: photoType });
      if (bad.length < total) await refreshCurrentTrip().catch(() => {});
      if (bad.length) { setFailed({ uris: bad, type: photoType }); setError(uploadResultText(total - bad.length, total, reason)); }
    } finally {
      setUploading(false);
      setUploadProgress('');
      setUploadCount(null);
    }
  };
  // Sends again only the photos of the last pick that failed.
  const retryFailed = async () => { if (failed && !uploading) await uploadMany(failed.uris, failed.type); };

  const takePhoto = async (photoType: PhotoType = 'field') => {
    setError(null);
    const { status } = await ImagePicker.requestCameraPermissionsAsync();
    if (status !== 'granted') { setError('Camera permission required'); return; }

    const result = await ImagePicker.launchCameraAsync({ quality: 0.8 });
    if (result.canceled || !result.assets[0]) return;

    await uploadMany([result.assets[0].uri], photoType);
  };

  const deletePhoto = async (photoId: string) => {
    setError(null);
    try {
      const { data: photo, error: readErr } = await supabase
        .from('stop_photos')
        .select('storage_url, stop_id')
        .eq('id', photoId)
        .single();
      if (readErr) throw readErr;
      // A practice trip shows the main trip's photos. Those are never removed from here:
      // only a photo that belongs to this stop (or its linked repeat visits) can go.
      if (!ownStopIds.includes((photo as any)?.stop_id)) {
        setError(BORROWED_MESSAGE);
        return;
      }

      // The row goes first: if that fails nothing has changed. Removing the
      // file afterwards can only leave an unused file behind, never a photo
      // on the list whose image is gone.
      const { error: delErr } = await supabase.from('stop_photos').delete().eq('id', photoId);
      if (delErr) throw delErr;

      if (photo?.storage_url) {
        const storagePath = photo.storage_url.split(`/public/${STORAGE_BUCKET}/`)[1];
        if (storagePath) {
          const { error: fileErr } = await supabase.storage.from(STORAGE_BUCKET).remove([storagePath]);
          if (fileErr) console.warn('Photo file left in storage:', storagePath, fileErr.message);
        }
      }
      await refreshCurrentTrip();
    } catch (err: any) {
      setError(`Delete failed: ${err?.message || 'check your connection'}`);
    }
  };

  // Puts `photoId` first in `orderedIds` (the stop's photos of one type, in
  // their current order) and renumbers positions 0..n-1. Needs a connection.
  const makeFirst = async (photoId: string, orderedIds: string[]): Promise<boolean> => {
    const wanted = [photoId, ...orderedIds.filter(id => id !== photoId)];
    try {
      // Only this trip's own photos are renumbered; the main trip's photos shown on a practice trip keep their order.
      const { data: rows, error: rowsErr } = await supabase.from('stop_photos').select('id, stop_id').in('id', wanted);
      if (rowsErr) throw rowsErr;
      const own = new Set((rows ?? []).filter((r: any) => ownStopIds.includes(r.stop_id)).map((r: any) => r.id));
      if (!own.has(photoId)) { setError(BORROWED_MESSAGE); return false; }
      const ids = wanted.filter(id => own.has(id));
      // All positions saved at once; the trip reload that re-sorts the list
      // runs in the background, so the caller can confirm straight away.
      const results = await Promise.all(ids.map((id, i) =>
        supabase.from('stop_photos').update({ position: i }).eq('id', id)));
      const failed = results.find(r => r.error);
      if (failed) throw failed.error;
      refreshCurrentTrip().catch(() => {});
      return true;
    } catch (err: any) {
      setError(`Could not reorder photos${err.message ? `: ${err.message}` : ''}`);
      return false;
    }
  };

  return { pickAndUpload, pickOne, takePhoto, deletePhoto, makeFirst, uploading, uploadProgress, uploadCount, error, failedCount: failed?.uris.length ?? 0, retryFailed };
}
