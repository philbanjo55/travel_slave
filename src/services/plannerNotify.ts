import { Platform } from 'react-native';
import * as Notifications from 'expo-notifications';
import AsyncStorage from '@react-native-async-storage/async-storage';

import { supabase } from './supabase';
import { readyTimeLocal as readyAt } from './alertTime';

// TEST app only: one local notification a day once T's evening plan is in. T makes it at about
// 8:45 PM in the trip's own time zone, so the alert fires at 9:15 PM trip time, shown in the phone's
// time (walk-through T21, 1 Dec 2026: it used to fire at 20:15 UTC = 1:15 PM in Jackson, before the
// plan). Local, so it needs no push server or Firebase.
const KEY = 'planner_nightly';
const CHANNEL = 'planner';
export type Nightly = { id: string; tripId: string; hour: number; minute: number; title?: string; v?: number; tz?: string | null };
const WORDS_V = 3; // bump when the notification's words or time rule change, so a set reminder is rescheduled

// The phone's hour and minute for 9:15 PM where the trip is.
export function readyTimeLocal(tz?: string | null): { hour: number; minute: number } {
  return readyAt(tz ?? null);
}

async function tripTz(tripId: string): Promise<string | null> {
  try {
    const { data } = await supabase.from('trips').select('timezone').eq('id', tripId).maybeSingle();
    return (data as any)?.timezone ?? null;
  } catch { return null; }
}

let handlerSet = false;
export function setupPlannerNotifications() {
  if (handlerSet) return;
  handlerSet = true;
  Notifications.setNotificationHandler({
    handleNotification: async () => ({ shouldShowBanner: true, shouldShowList: true, shouldPlaySound: false, shouldSetBadge: false }),
  });
}

export async function nightlyState(): Promise<Nightly | null> {
  try { const v = await AsyncStorage.getItem(KEY); return v ? JSON.parse(v) : null; } catch { return null; }
}

export async function disableNightly() {
  const cur = await nightlyState();
  if (cur) { try { await Notifications.cancelScheduledNotificationAsync(cur.id); } catch { /* already gone */ } }
  try { await AsyncStorage.removeItem(KEY); } catch { /* nothing to remove */ }
}

// Returns an error to show, or null when the reminder is set.
export async function enableNightly(tripId: string, tripTitle: string, tz?: string | null): Promise<string | null> {
  let perm = await Notifications.getPermissionsAsync();
  if (!perm.granted) perm = await Notifications.requestPermissionsAsync();
  if (!perm.granted) return 'Notifications are off for the TEST app. Turn them on in the phone settings.';
  if (Platform.OS === 'android') {
    await Notifications.setNotificationChannelAsync(CHANNEL, { name: 'Planner brief', importance: Notifications.AndroidImportance.DEFAULT });
  }
  await disableNightly();
  const zone = tz ?? await tripTz(tripId);
  const { hour, minute } = readyTimeLocal(zone);
  const id = await Notifications.scheduleNotificationAsync({
    content: { title: `Planner · ${tripTitle}`, body: "T's evening plan is in. Tap for the brief.", data: { kind: 'planner_brief', tripId } },
    trigger: { type: Notifications.SchedulableTriggerInputTypes.DAILY, hour, minute, channelId: CHANNEL },
  });
  try { await AsyncStorage.setItem(KEY, JSON.stringify({ id, tripId, hour, minute, title: tripTitle, v: WORDS_V, tz: zone })); } catch { /* still scheduled */ }
  return null;
}

// After a time-zone change (travel, clocks going back) or a new ready time,
// 9:15 PM trip time is a different phone time: move the reminder. Also run
// at app start, so an update that moves the time takes effect at once.
export async function refreshNightly(tripTitle?: string, tz?: string | null) {
  const cur = await nightlyState();
  if (!cur) return;
  const zone = tz ?? cur.tz ?? await tripTz(cur.tripId);
  const t = readyTimeLocal(zone);
  if (t.hour !== cur.hour || t.minute !== cur.minute || cur.v !== WORDS_V || (zone && zone !== cur.tz)) {
    await enableNightly(cur.tripId, tripTitle ?? cur.title ?? 'Trip', zone);
  }
}
