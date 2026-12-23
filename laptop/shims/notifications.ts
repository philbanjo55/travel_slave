// Web stand-in for expo-notifications (laptop version): the laptop sends no
// notifications, so every call answers "not allowed" / does nothing.
export const AndroidImportance = { MIN: 1, LOW: 2, DEFAULT: 3, HIGH: 4, MAX: 5 } as const;
export const SchedulableTriggerInputTypes = {
  CALENDAR: 'calendar', DAILY: 'daily', WEEKLY: 'weekly', MONTHLY: 'monthly', YEARLY: 'yearly', DATE: 'date', TIME_INTERVAL: 'timeInterval',
} as const;
const NO = { status: 'denied', granted: false, canAskAgain: false, expires: 'never' } as const;
export async function getPermissionsAsync() { return NO; }
export async function requestPermissionsAsync() { return NO; }
export async function scheduleNotificationAsync(_req?: any): Promise<string> { return ''; }
export async function cancelScheduledNotificationAsync(_id?: string): Promise<void> {}
export async function cancelAllScheduledNotificationsAsync(): Promise<void> {}
export async function getAllScheduledNotificationsAsync(): Promise<any[]> { return []; }
export async function setNotificationChannelAsync(_id?: string, _ch?: any): Promise<null> { return null; }
export function setNotificationHandler(_h?: any): void {}
export function clearLastNotificationResponse(): void {}
export async function clearLastNotificationResponseAsync(): Promise<void> {}
export function useLastNotificationResponse(): null { return null; }
export async function getLastNotificationResponseAsync(): Promise<null> { return null; }
const sub = { remove() {} };
export function addNotificationResponseReceivedListener(_f?: any) { return sub; }
export function addNotificationReceivedListener(_f?: any) { return sub; }
