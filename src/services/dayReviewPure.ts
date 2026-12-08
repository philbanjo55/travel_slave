// End-of-day review (TEST app, Phil 6 Dec 2026: "when a final stop is done or I mark the day done, I go thru and review
// and mark etc."; mockup "End-of-Day Review"). The rules of the review, with no React and no network, so they run in
// node: tools/day_number/day_review_test.ts.
//   - which stops of a day get a card (rated photo stops, one card per place, in time order);
//   - what each card shows as its mark (the stop's own mark first; "reviewed as missed" from the review record, since
//     "no mark" and "Missed it" are both stored as no mark on the stop);
//   - the day bar's words ("Today is done · 5 stops · none marked yet", "Sunday reviewed · 3 nailed · 1 go back · 1 missed");
//   - what the cameras saw over a stay ("peaks out" / "peaks hidden" / "cloud on the tops");
//   - how a save changes the record kept on the phone.
import { markedVisitDates, shortStop } from './dayOrder';

export type ReviewStatus = 'nailed' | 'got' | 'missed';
export type MarkStatus = 'nailed' | 'got' | null;
export type ReviewItem = { status?: ReviewStatus | null; note?: string | null };
export type ReviewItems = Record<string, ReviewItem>;
export type DayReview = {
  trip_id: string; trip_date: string; done_at: string | null; reviewed_at: string | null; items: ReviewItems; updated_at?: string | null;
  // this phone only: the Re-plan the review's Save started (never sent to the server)
  replan?: { at: string; error?: string | null } | null;
};
export type ReviewSetting = { tier?: string | null; shot_status?: string | null };
export type ReviewCard = {
  key: string;                 // the place (its name, lower case)
  stopId: string;              // the place's first visit of the day: marks, notes and photos go to it
  stopIds: string[];           // every visit of the place on this day
  name: string;
  tier: string;
  timeLabel: string | null;    // the first visit's time, as the day page writes it
  startMin: number | null;
  minutes: number | null;      // the first visit's length
  timeText: string;            // "7:15 AM", "9:00 AM – 1:05 PM", "7:30 AM & 12:45 PM"
  mark: MarkStatus;            // the place's mark when it was earned on THIS day (null when it was earned on another day)
  // the place's mark earned on another day (bug hunt 2, R2): shown as a small hint ("Go back · Sun"), never as this day's
  // mark, and a tap in this review never lowers or clears it
  elsewhere: { status: 'nailed' | 'got'; date: string } | null;
};

export const placeKey = (n: any) => String(n ?? '').trim().toLowerCase();

// "8:05 AM" <-> minutes after midnight (planner.ts labelMinutes / minutesLabel, kept here so this file stays pure)
export function labelMin(label: string | null | undefined): number | null {
  const m = String(label ?? '').replace(/^~\s*/, '').match(/^(\d+):(\d+)\s*(AM|PM)$/i);
  if (!m) return null;
  let h = parseInt(m[1], 10) % 12;
  if (m[3].toUpperCase() === 'PM') h += 12;
  return h * 60 + parseInt(m[2], 10);
}
export function minLabel(min: number): string {
  const h = Math.floor(min / 60) % 24, m = Math.round(min % 60);
  return `${h % 12 === 0 ? 12 : h % 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`;
}

const LONG_STAY_MIN = 90;   // from here a card shows the stay's end too ("9:00 AM – 1:05 PM")

// The day's review cards: every RATED photo stop on the day's page (a tier, not a logistics row: hotels, flights,
// dinners and unrated stops are left out), in time order, repeat visits of one place as one card (same name, as the
// Stops page and the server's marks join visits).
// markOn (bug hunt 2, R2, 7 Dec 2026): stop id -> the date of the visit that earned the place's mark (dayOrder
// markedVisitDates, reviewMarkDates below). A mark is one per place across the trip, so Sunday's "Go back" at Snake River
// showed lit on Tuesday's review and Tuesday's "Missed it" erased it on every visit. With markOn, a card shows the mark
// only on the day that earned it; on other days it is the card's `elsewhere` hint. No markOn (or no date for the mark):
// the mark is taken as this day's, as before.
export function reviewStops(day: { date?: string | null; stops?: any[] | null } | null | undefined,
                            settings: Map<string, ReviewSetting> | null | undefined,
                            markOn?: Map<string, string> | null): ReviewCard[] {
  const rows = [...(day?.stops ?? [])].filter(s => s?.id)
    .map((s, i) => ({ s, i, m: labelMin(s.time_label) }))
    .sort((a, b) => (a.m ?? 1e6) - (b.m ?? 1e6) || a.i - b.i);
  const out = new Map<string, ReviewCard & { times: string[] }>();
  for (const { s, m } of rows) {
    if (!s.shot_type || s.shot_type === 'logistics') continue;
    const set = settings?.get(s.id);
    if (!set?.tier) continue;
    let mark: MarkStatus = set.shot_status === 'nailed' ? 'nailed' : set.shot_status === 'got' ? 'got' : null;
    let elsewhere: ReviewCard['elsewhere'] = null;
    const on = mark && day?.date ? markOn?.get(s.id) ?? null : null;
    if (mark && on && on !== day?.date) { elsewhere = { status: mark, date: on }; mark = null; }
    const key = placeKey(s.name) || s.id;
    const was = out.get(key);
    if (was) {
      was.stopIds.push(s.id);
      if (s.time_label) was.times.push(String(s.time_label));
      // a mark is per place: the stronger one if two visits ever disagree
      if (mark === 'nailed' || (mark === 'got' && !was.mark)) was.mark = mark;
      if (!was.elsewhere && elsewhere && !was.mark) was.elsewhere = elsewhere;
      if (was.mark) was.elsewhere = null;
      continue;
    }
    const minutes = s.duration_minutes != null && Number.isFinite(Number(s.duration_minutes)) ? Number(s.duration_minutes) : null;
    out.set(key, {
      key, stopId: s.id, stopIds: [s.id], name: String(s.name ?? ''), tier: String(set.tier),
      timeLabel: s.time_label ?? null, startMin: m, minutes, timeText: '', mark, elsewhere, times: s.time_label ? [String(s.time_label)] : [],
    });
  }
  return [...out.values()].map(({ times, ...c }) => {
    const first = times[0] ?? '';
    const stay = first && c.startMin != null && c.minutes != null && c.minutes >= LONG_STAY_MIN && times.length === 1
      ? `${first} – ${minLabel(c.startMin + c.minutes)}` : first;
    return { ...c, timeText: times.length > 1 ? times.slice(0, 3).join(' & ') : stay };
  });
}

// The mark this day holds for the place: a mark made in this day's review and still waiting to be sent (pending: this
// day's only), else the place's mark when this day earned it.
export function ownMark(card: Pick<ReviewCard, 'stopIds' | 'mark'>, pending?: Map<string, MarkStatus> | null): MarkStatus {
  let mark: MarkStatus = card.mark;
  if (pending) for (const id of card.stopIds) if (pending.has(id)) mark = pending.get(id) ?? null;
  return mark;
}
// What a card shows as its mark: the day's own mark (ownMark), else "missed" when the review says so. A mark made anywhere
// else in the app (the stop page, a hold on the day card) shows here too, on the day of the visit that earned it. When the
// place's mark was earned on another day, the card shows what this day's review itself recorded (bug hunt 2, R2: a later
// Nailed no longer rewrites an earlier day's review).
export function cardStatus(card: Pick<ReviewCard, 'stopIds' | 'mark'> & { elsewhere?: ReviewCard['elsewhere'] }, items: ReviewItems | null | undefined,
                           pending?: Map<string, MarkStatus> | null): ReviewStatus | null {
  const mark = ownMark(card, pending);
  if (mark) return mark;
  const rec = card.stopIds.map(id => items?.[id]?.status).find(x => !!x) ?? null;
  if (card.elsewhere && rec) return rec;
  return card.stopIds.some(id => items?.[id]?.status === 'missed') ? 'missed' : null;
}
const RANK: Record<string, number> = { got: 1, nailed: 2 };
// Does a tap in the review change the place's mark (the stop's mark, which T plans from), or only this day's record?
//   - Missed it: only when this day holds the mark (a mark earned on another day is never cleared from here);
//   - Nailed it / Go back: when this day holds the mark or the place has none; over a mark earned on another day only
//     when it is higher (Nailed over Sunday's Go back), never a lower or equal one (Go back never undoes a Nailed).
export function reviewSendsMark(card: Pick<ReviewCard, 'stopIds' | 'mark' | 'elsewhere'>, status: ReviewStatus,
                                pending?: Map<string, MarkStatus> | null): boolean {
  const own = ownMark(card, pending);
  if (status === 'missed') return own != null;
  if (own != null || !card.elsewhere) return true;
  return (RANK[status] ?? 0) > (RANK[card.elsewhere.status] ?? 0);
}
// The small hint on a card whose place was marked on another day: "Go back · Sun", "Nailed · Sat".
export function elsewhereHint(e: ReviewCard['elsewhere'] | null | undefined): string | null {
  if (!e) return null;
  return `${e.status === 'nailed' ? 'Nailed' : 'Go back'} · ${weekdayLong(e.date).slice(0, 3)}`;
}
// Which day earned each place's mark (dayOrder markedVisitDates: the latest visit of the place on or before the day it
// was marked, in the trip's zone; T's visits count when the week is given). stop id -> date.
export function reviewMarkDates(settings: Map<string, { shot_status?: string | null; shot_at?: string | null }> | null | undefined,
                                days: any[] | null | undefined, tz?: string | null,
                                tVisits: { name?: string | null; date?: string | null; start?: string | null }[] = []): Map<string, string> {
  const rows = [...(settings ?? new Map()).entries()].map(([stop_id, v]) => ({ stop_id, shot_status: v?.shot_status ?? null, shot_at: v?.shot_at ?? null }));
  return markedVisitDates(rows, days ?? [], tz ?? null, tVisits);
}
// The day as the review shows it: one entry per card (by its first visit's id), the status as shown and the note.
export function dayStatuses(cards: ReviewCard[], items: ReviewItems | null | undefined, pending?: Map<string, MarkStatus> | null): ReviewItems {
  const out: ReviewItems = {};
  for (const c of cards) {
    const note = c.stopIds.map(id => items?.[id]?.note).find(n => !!n) ?? null;
    out[c.stopId] = { status: cardStatus(c, items, pending), note };
  }
  return out;
}

export type ReviewCounts = { nailed: number; got: number; missed: number; marked: number; total: number };
// Counts of a set of items: how many nailed / go back / missed, how many marked at all, of how many.
export function reviewSummary(items: ReviewItems | null | undefined): ReviewCounts {
  const c: ReviewCounts = { nailed: 0, got: 0, missed: 0, marked: 0, total: 0 };
  for (const it of Object.values(items ?? {})) {
    c.total++;
    if (it?.status === 'nailed') c.nailed++;
    else if (it?.status === 'got') c.got++;
    else if (it?.status === 'missed') c.missed++;
  }
  c.marked = c.nailed + c.got + c.missed;
  return c;
}
export type Tone = 'ok' | 'warn' | 'bad';
// "3 nailed" (green) · "1 go back" (amber) · "1 missed" (red); nothing for a count of 0.
export function summaryParts(c: ReviewCounts): { text: string; tone: Tone }[] {
  const out: { text: string; tone: Tone }[] = [];
  if (c.nailed) out.push({ text: `${c.nailed} nailed`, tone: 'ok' });
  if (c.got) out.push({ text: `${c.got} go back`, tone: 'warn' });
  if (c.missed) out.push({ text: `${c.missed} missed`, tone: 'bad' });
  return out;
}
// "5 stops · none marked yet" / "5 stops · 2 marked" (the bar of a day that is done)
export const stopsLine = (c: ReviewCounts) =>
  `${c.total} stop${c.total === 1 ? '' : 's'} · ${c.marked ? `${c.marked} marked` : 'none marked yet'}`;
// "3 of 5 marked" (the review's top line)
export const markedLine = (c: ReviewCounts) => `${c.marked} of ${c.total} marked`;

const WD = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const ymd = (date: string | null | undefined) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(date ?? '')); return m ? [+m[1], +m[2], +m[3]] : null; };
// "2026-12-06" -> "Sunday" (the date is already the trip's own: no time zone)
export function weekdayLong(date: string | null | undefined): string {
  const p = ymd(date);
  return p ? WD[new Date(Date.UTC(p[0], p[1] - 1, p[2])).getUTCDay()] : '';
}
// "Sunday 6 Dec" (the review's header)
export function dayTitle(date: string | null | undefined): string {
  const p = ymd(date);
  return p ? `${weekdayLong(date)} ${p[2]} ${MON[p[1] - 1]}` : '';
}

// The day bar of a day that is done.
//   done     today is over (the clock, or Phil's "Done for today") and not reviewed yet: "Today is done", the white
//            "Review your day" button; early = Phil called it before the last stop ended (it can be undone)
//   reviewed a saved review: "<Weekday> reviewed" and the counts
//   past     an earlier day never reviewed: "This day is over." and, with rated stops on it, "Review this day"
//   null     the day is not over (or still ahead)
export type ReviewBar =
  | { kind: 'done'; title: string; sub: string; canReview: boolean; early: boolean }
  | { kind: 'reviewed'; title: string; parts: { text: string; tone: Tone }[]; label: string }
  | { kind: 'past'; canReview: boolean };
export function reviewBar(o: { date: string; today: string; clockOver: boolean; review: Pick<DayReview, 'done_at' | 'reviewed_at'> | null | undefined; counts: ReviewCounts }): ReviewBar | null {
  if (!o.date || o.date > o.today) return null;
  const isToday = o.date === o.today;
  if (isToday && !o.clockOver && !o.review?.done_at) return null;
  if (o.review?.reviewed_at && o.counts.total > 0) {
    const parts = summaryParts(o.counts);
    const title = `${weekdayLong(o.date)} reviewed`;
    return { kind: 'reviewed', title, parts, label: `${title}${parts.length ? `. ${parts.map(p => p.text).join(', ')}` : ''}` };
  }
  if (isToday) return { kind: 'done', title: 'Today is done', sub: o.counts.total ? stopsLine(o.counts) : 'No rated stops today', canReview: o.counts.total > 0, early: !o.clockOver };
  return { kind: 'past', canReview: o.counts.total > 0 };
}

// ----- What the cameras saw (RPC t_day_seen: per local hour, T's own truth rule) ---------------------------------------

export type SeenHour = { hour: number; out: boolean; cams?: number; tops?: boolean };
export type SeenWord = 'out' | 'hidden' | 'tops';
export const SEEN_TEXT: Record<SeenWord, string> = { out: 'peaks out', hidden: 'peaks hidden', tops: 'cloud on the tops' };
// Over a stay (start minute, length): peaks out if the cameras saw them in any hour of the stay (the day check's
// whole-stay rule, 4 Dec 2026); else hidden, said as "cloud on the tops" when at least half of those hours read the
// cloud as only touching the tops. With no reading during the stay, the nearest hour within one hour of it. null = unknown.
export function seenWord(seen: SeenHour[] | null | undefined, startMin: number | null | undefined, minutes: number | null | undefined): SeenWord | null {
  if (!seen?.length || startMin == null) return null;
  const a = Math.floor(startMin / 60), b = Math.floor((startMin + Math.max(1, Number(minutes ?? 0) || 0) - 1) / 60);
  let rows = seen.filter(h => h && Number.isFinite(h.hour) && h.hour >= a && h.hour <= b);
  if (!rows.length) {
    const near = seen.filter(h => h && Number.isFinite(h.hour) && (h.hour === a - 1 || h.hour === b + 1))
      .sort((x, y) => Math.abs(x.hour * 60 + 30 - startMin) - Math.abs(y.hour * 60 + 30 - startMin))[0];
    rows = near ? [near] : [];
  }
  if (!rows.length) return null;
  if (rows.some(h => h.out)) return 'out';
  return rows.filter(h => h.tops).length * 2 >= rows.length ? 'tops' : 'hidden';
}

export const GOOD_ODDS_PCT = 70;   // plannerWords GOOD_AT: "Good bet" from 70%
// "T said good odds at 4 · peaks out at 3": only when both are known for at least one stop.
export function oddsLine(cards: { pct: number | null; seen: SeenWord | null }[]): string | null {
  if (!cards.some(c => c.pct != null) || !cards.some(c => c.seen != null)) return null;
  const good = cards.filter(c => c.pct != null && c.pct >= GOOD_ODDS_PCT).length;
  const out = cards.filter(c => c.seen === 'out').length;
  return `T said good odds at ${good} · peaks out at ${out}`;
}
// A card's meta line parts: "7:15 AM", "T said 58%" (the sky word is drawn in its own colour beside them).
export function metaParts(card: Pick<ReviewCard, 'timeText'>, pct: number | null): string[] {
  return [card.timeText || null, pct != null ? `T said ${pct}%` : null].filter(Boolean) as string[];
}

// ----- After the save ---------------------------------------------------------------------------------------------------

// The trip days after `date`: "Mon–Thu", "Mon" for one day, null for none (the last day's review re-plans nothing).
export function laterDays(dates: (string | null | undefined)[], date: string): string | null {
  const later = dates.filter((d): d is string => !!d && d > date).sort();
  if (!later.length) return null;
  const a = weekdayLong(later[0]).slice(0, 3), b = weekdayLong(later[later.length - 1]).slice(0, 3);
  return later.length === 1 ? a : `${a}–${b}`;
}
// The Save button: today "Save and plan tomorrow"; an earlier day "Save and re-plan"; "Save" when there is nothing left
// to plan (the trip's last day, or the trip is over) or T does not plan the trip.
export function saveLabel(o: { date: string; today: string; dates: (string | null | undefined)[]; tPlans: boolean; tripOver?: boolean }): { text: string; replan: boolean } {
  const ahead = o.dates.some(d => !!d && d > o.date && d >= o.today) && !o.tripOver;
  if (!o.tPlans || !ahead) return { text: 'Save', replan: false };
  return o.date === o.today ? { text: 'Save and plan tomorrow', replan: true } : { text: 'Save and re-plan', replan: true };
}
// The reviewed bar's last line: "T is re-planning Mon–Thu from your marks…" until T's newest plan is newer than the
// review's Re-plan, then "T re-planned Mon–Thu from your marks". Nothing when the review started no Re-plan (or it is
// 15 minutes old with no new plan: the Re-plan bar above says what happened).
// planning (batch 7 Dec 2026): what the app's shared planning store says about the Re-plan the Save started. The line
// read "T re-planned" a moment after Save while the later days were still being planned (the rest-of-trip draft takes
// ~20-90 s and a plan of the last later day can be newer than the Save before the draft ends): while T is still at it
// the line says so, with the same progress the Re-plan bar shows; a draft that ended in an error says T has not.
export type ReviewReplanProgress = { running: boolean; forecast?: boolean; done?: number; total?: number; failed?: boolean };
const REPLAN_WAIT_MS = 15 * 60_000;
export function replanLine(o: { replan: DayReview['replan']; newestPlanAt: string | null | undefined; nowMs: number; range: string | null;
                                 planning?: ReviewReplanProgress | null }): string | null {
  if (!o.replan?.at || !o.range) return null;
  const at = Date.parse(o.replan.at);
  if (!Number.isFinite(at)) return null;
  const busy = `T is re-planning ${o.range} from your marks…`;
  const pl = o.planning;
  if (pl?.running) {
    const step = pl.forecast ? 'getting the newest forecast' : pl.total ? `${Math.min(pl.done ?? 0, pl.total)} of ${pl.total} days` : null;
    return step ? `${busy} · ${step}` : busy;
  }
  if (pl?.failed) return 'T has not re-planned yet: tap Re-plan';
  const newest = o.newestPlanAt ? Date.parse(o.newestPlanAt) : NaN;
  if (Number.isFinite(newest) && newest >= at - 5000) return `T re-planned ${o.range} from your marks`;
  if (o.replan.error) return 'T has not re-planned yet: tap Re-plan';
  return o.nowMs - at < REPLAN_WAIT_MS ? busy : null;
}
// "Teton Point Turnout is back on Mon": the first missed place T's plans visit on a later day.
export function backOnLine(missed: string[], week: { date: string; names: (string | null | undefined)[] }[], date: string): string | null {
  const days = week.filter(d => d.date > date).sort((a, b) => a.date.localeCompare(b.date));
  for (const name of missed) {
    const k = placeKey(name);
    const d = k ? days.find(x => x.names.some(n => placeKey(n) === k)) : null;
    if (d) return `${shortStop(name)} is back on ${weekdayLong(d.date).slice(0, 3)}`;
  }
  return null;
}

// ----- The record on the phone ------------------------------------------------------------------------------------------

// One save: items merged field by field (a note-only save keeps the status), done / reviewed true = stamp if not set,
// false = clear, undefined / null = leave. marks = stop marks still to be sent (stop id -> nailed / got / null).
// markAt = when each mark was earned (the visit's start, bug hunt 2, R2): a review done late, or a mark that waited for
// signal, is not dated when it was sent.
export type ReviewPatch = { items?: ReviewItems | null; done?: boolean | null; reviewed?: boolean | null; marks?: Record<string, MarkStatus> | null;
                            markAt?: Record<string, string> | null };
export function mergeItems(a: ReviewItems | null | undefined, b: ReviewItems | null | undefined): ReviewItems {
  const out: ReviewItems = {};
  for (const [k, v] of Object.entries(a ?? {})) out[k] = { ...v };
  for (const [k, v] of Object.entries(b ?? {})) out[k] = { ...(out[k] ?? {}), ...v };
  return out;
}
// The same merge as the server's day_review_save, so the phone's copy and the server's agree.
export function applyPatch(r: DayReview | null | undefined, tripId: string, date: string, p: ReviewPatch, nowIso: string): DayReview {
  const base: DayReview = r ? { ...r } : { trip_id: tripId, trip_date: date, done_at: null, reviewed_at: null, items: {} };
  return {
    ...base,
    items: mergeItems(base.items, p.items),
    done_at: p.done == null ? base.done_at : p.done ? base.done_at ?? nowIso : null,
    reviewed_at: p.reviewed == null ? base.reviewed_at : p.reviewed ? base.reviewed_at ?? nowIso : null,
    updated_at: nowIso,
  };
}
// Two saves of the same day waiting to be sent become one (the later one wins field by field).
export function mergePatch(a: ReviewPatch, b: ReviewPatch): ReviewPatch {
  return {
    items: mergeItems(a.items, b.items),
    done: b.done == null ? a.done ?? null : b.done,
    reviewed: b.reviewed == null ? a.reviewed ?? null : b.reviewed,
    marks: { ...(a.marks ?? {}), ...(b.marks ?? {}) },
    ...(a.markAt || b.markAt ? { markAt: { ...(a.markAt ?? {}), ...(b.markAt ?? {}) } } : {}),
  };
}
