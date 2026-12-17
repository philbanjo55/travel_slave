import React, { useEffect, useMemo, useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, ActivityIndicator, Modal, ScrollView } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { format, parseISO } from 'date-fns';
import { colors, spacing, radius } from '../../theme';
import { ClaudeSpend, DayChange, EarlierDiff, PlanRun, clock12, clockAt, dateAt, dayChanges, dayClockAt, earlierDiff, earlierDiffers, earlierWords, fetchClaudeSpend, labelMinutes, SavedSpend, savedClaudeSpend, spendLine, tzMinutes } from '../../services/planner';
import { VERDICT_COLOR, VERDICT_TEXT, isLightOnly, planTen, planVisits, planKindPlain, tenPct, tenShown, tenText, tenVerdict, tileWords } from '../../services/plannerWords';
import { TWeek, samePlace } from '../../services/plannerWeekPure';
import { failReplanNow, useReplanNow } from '../../services/replanNowStore';
import { usePlanningStatus, weatherOf } from '../../services/planningStatus';
import { useReplanMode, MODE_SUB, replanTitle } from '../../services/onePass';
import { replanFromNow } from '../../services/replanFromNow';
import { errText } from '../../utils/errText';
import ProgressBar from '../ProgressBar';
import { ReplanProgress, DayPlanner } from './DayPlannerHints';
import { MiniCurve } from './TChart';
import { PlanCheckRow, headline, scopeWords, usePlanReview } from './PlanCheck';
import { auditLines, busyToday, missingWords, tierWords, useWeekAudit } from '../../services/weekAudit';
import { DARK_HEAD, changeCount, darkPart, lowerWhyLine, mineDarkPlaces, moveReasons, placeChanges, skipWhy, weekdayOf } from '../../services/plannerDay';
import { tripMs } from '../../services/cardWeather';
import { endsAfterDark } from '../../services/stopPagePure';
import { TellTRow } from './TellT';
import { shortStop } from './DayTimeline';
import NightlyToggle from './NightlyToggle';
import { useNow } from './CameraView';
import { supabase } from '../../services/supabase';
import type { DayScore } from '../../services/plannerDay';
import type { ReviewBar } from '../../services/dayReviewPure';
import { MISSED_RED } from './MarkShot';
import { useDayBarFolded } from '../../services/dayBarFold';
import { StreakLine } from './StreakWarning';
import type { StreakShown } from '../../services/streakPure';

// Planner redesign, option 3 "Week strip on top" (Phil, 28 Nov 2026; mockup https://claude.ai/artifact/6bFbuwwtbZDFQLeDVYQ7Po).
// The pieces the trip page uses when OPTION3_UI is on: the one Re-plan button with T's plan time under it, the week strip
// (one tile per day: T's number and how many changes), the day bar (T's number vs yours, the plan check only when it
// found something, Use T's plan, Tell T) and the trip's ⋯ menu (nightly alert, Claude spend, the old Planner screens).

// ----- Ages, not clock times (Phil, 29 Nov 2026: "I wanna know how long ago it was, not what time it was") ------------------

function ageWords(iso: string | null | undefined, now: number): string | null {
  const t = iso ? Date.parse(iso) : NaN;
  if (!Number.isFinite(t)) return null;
  const min = Math.max(0, (now - t) / 60000);
  if (min < 1) return 'just now';
  if (min < 60) return `${Math.round(min)} min`;
  if (min < 48 * 60) return `${Math.round(min / 60)} h`;
  return `${Math.round(min / 1440)} days`;
}
const agoWords = (iso: string | null | undefined, now: number) => { const a = ageWords(iso, now); return a == null ? null : a === 'just now' ? a : `${a} ago`; };
const oldWords = (iso: string | null | undefined, now: number) => { const a = ageWords(iso, now); return a == null ? null : a === 'just now' ? 'new' : `${a} old`; };

// The forecast a day's plan stands on: when it was made, and from when the forecast reaches the day (RPC t_day_forecast).
type DayFc = { forecast_at: string | null; reach_from: string | null; days: number };
const dayFcCache = new Map<string, DayFc>();
function useDayForecast(tripId: string | null, date: string, planAt: string | null): DayFc | null {
  const key = `${tripId}|${date}|${planAt}`;
  const [fc, setFc] = useState<DayFc | null>(dayFcCache.get(key) ?? null);
  useEffect(() => {
    if (!tripId) return;
    let alive = true;
    setFc(dayFcCache.get(key) ?? null);
    supabase.rpc('t_day_forecast', { p_trip: tripId, p_date: date, p_plan_at: planAt }).then(({ data, error }) => {
      if (!alive || error || !data) return;
      dayFcCache.set(key, data as DayFc);
      setFc(data as DayFc);
    });
    return () => { alive = false; };
  }, [key]);
  return fc;
}

// ----- Re-plan from now on --------------------------------------------------------------------------------------------

// over: the trip is over (oldPlanner tripIsOver; sweep 2, A-1): the bar says so and offers no Re-plan (the server's mode
// still reads "tomorrow on" after the last day: T's routing is not changed here).
export function ReplanFromNowBar({ tripId, tripTitle, run, tz, forecastTo, nowLabel, over }: { tripId: string; tripTitle?: string; run: PlanRun | null; tz?: string; forecastTo?: string | null; nowLabel?: string | null; over?: boolean }) {
  const now = useReplanNow(tripId);
  const planning = usePlanningStatus(tripId);
  const mode = useReplanMode(tripId);
  const [starting, setStarting] = useState(false);
  const busy = starting || now.phase === 'running';
  const go = async () => {
    setStarting(true);
    try { await replanFromNow(tripId, tripTitle); } catch (e: any) { failReplanNow(tripId, errText(e)); }
    setStarting(false);
  };
  const s = planning.kind === 'running' ? planning.status : null;
  const later = planning.kind === 'running';
  const done = later && s && (s.status === 'queued' || s.status === 'running') ? s.night : 0;
  const total = later && s && (s.status === 'queued' || s.status === 'running') ? s.nights : 0;
  // The weather T has, always on show (Phil, 28 Nov 2026: "It needs to be obvious when a weather pull happens"): when
  // the newest forecast came in, in the trip's time like the rest of the line, and a green line while a pull runs.
  const wx = weatherOf(tripId);
  const clockNow = useNow(30_000);
  const wxOld = oldWords(wx.at, clockNow);
  if (over) {
    return (
      <View style={styles.rpWrap}>
        <View style={styles.rpCard} accessibilityLabel={`The trip is over. Nothing left to re-plan${nowLabel ? `. ${nowLabel} there now` : ''}`}>
          <View style={[styles.rpGo, styles.rpGoOff]}><Ionicons name="checkmark" size={17} color={colors.textSecondary} /></View>
          <View style={{ flex: 1, gap: 2 }}>
            <Text style={styles.rpText}>The trip is over</Text>
            <Text style={styles.rpLine} numberOfLines={1}>Nothing left to re-plan</Text>
          </View>
        </View>
      </View>
    );
  }
  const planned = run ? `T planned ${agoWords(run.created_at, clockNow)}${wxOld ? ` · T's forecast ${wxOld}` : ''} ${forecastTo ? ` · forecast ${forecastTo}` : isLightOnly(run) ? ' · typical weather' : ''}` : 'Not planned yet';
  return (
    <View style={styles.rpWrap}>
      <TouchableOpacity onPress={go} disabled={busy} style={[styles.rpCard, busy && { opacity: 0.75 }]} activeOpacity={0.8} accessibilityRole="button"
        accessibilityState={{ disabled: busy, busy }} accessibilityLabel={`Re-plan: ${mode === 'rest' ? 'from tomorrow on' : 'from now on'}${mode ? `, ${MODE_SUB[mode]}` : ''}. ${busy ? 'Re-planning now' : 'Plan again and Re-plan now with the cameras in one'}`}>
        <View style={styles.rpGo}>
          {busy || later ? <ActivityIndicator size="small" color="#000000" /> : <Ionicons name="refresh" size={17} color="#000000" />}
        </View>
        <View style={{ flex: 1, gap: 2 }}>
          <Text style={styles.rpText}>{busy || later ? 'Re-planning…' : replanTitle(mode)}</Text>
          {now.phase === 'error' ? <Text style={styles.rpErr} numberOfLines={3}>{now.message}</Text>
            : now.phase === 'running' || later ? null
            : wx.pulling ? <Text style={[styles.rpLine, styles.rpThere]} numberOfLines={1} accessibilityLabel="Getting the newest weather">Getting the newest weather…</Text>
            : <View accessibilityLabel={nowLabel ? `${planned}. ${nowLabel} there now` : planned}>
                <Text style={styles.rpLine} numberOfLines={2}>{planned}</Text>
                {/* the trip's own time on its own line, so it never breaks as "7:52 PM / there" (T18) */}
                {nowLabel ? <Text style={[styles.rpLine, styles.rpThere]} numberOfLines={1}>{nowLabel} there</Text> : null}
              </View>}
        </View>
      </TouchableOpacity>
      {now.phase === 'running' ? <ReplanProgress tripId={tripId} />
        : (later || starting) && now.phase !== 'error' ? (() => {
          // Two stages with words on screen (Phil, 28 Nov 2026: the bar was an empty grey line: its label is for
          // screen readers only and nothing filled it while the forecast downloaded).
          const fc = planning.kind === 'running' && !!planning.forecast;
          const txt = fc ? 'Getting the newest forecast' : 'Planning the later days';
          // How new the forecast is (Phil, 28 Nov 2026): a second tap within 20 min reuses the last pull, so say when.
          const fa = !fc && planning.kind === 'running' && planning.forecastAt ? `weather from ${clockAt(new Date(planning.forecastAt), tz)}` : null;
          return <ProgressBar label={fa ? `${txt}, ${fa}` : txt} text={txt} detail={fa} compact steps={['Forecast', 'Days']} step={fc || !total ? (fc ? 0 : 1) : 1}
            within={fc || !total ? null : Math.max(0.04, done / total)} count={fc ? 'step 1 of 2' : total ? `${done} of ${total} days` : 'step 2 of 2'} />;
        })()
        : null}
    </View>
  );
}

// The NOW line on today's timeline: what time it is where the trip is, between the last stop begun and the next.
export function NowLine({ label }: { label: string }) {
  return (
    <View style={styles.nowRow} accessibilityLabel={`Now, ${label} trip time`}>
      <Text style={styles.nowPill}>NOW {label}</Text>
      <View style={styles.nowLn} />
    </View>
  );
}

// ----- Week strip -----------------------------------------------------------------------------------------------------

// earlier (today only): T's plan and your list differed in the part of the day that is over (NEWER-1): the tile no longer
// says 'matches T', it says 'rest matches' (plannerWords tileWords).
// unknown: T's week is not read yet (loading, or no signal and nothing saved): the tile says nothing, never "no plan" (R3-13).
// fixed (round 15, N7-4): of the changes, places left out whose rows are under way (counted, but Accept cannot change them)
export type WeekTile = { t: number | null; changes: number; moves: number; planned: boolean; past: boolean; curve: number[] | null; light: boolean; earlier?: boolean; unknown?: boolean; fixed?: number };

// One tile per trip day from the week of T plans the trip page already reads (planner.week): the day number (how good
// the day is for shooting, out of 10) and how many stops T's plan changes on that day against the day as it stands.
// extra (parity Q-03 / Q-14): the nailed places and the time now, so a tile's number and curve are the opened day's.
export function weekTiles(week: TWeek | null, days: any[], tierOf: (id: string) => string | null | undefined, today: string, tz?: string, todayOver = false, nowMin?: number | null,
  extra: { nailed?: Set<string> | null; nowMs?: number | null } = {}): Map<string, WeekTile> {
  const out = new Map<string, WeekTile>();
  for (const d of days) {
    if (!d.date) continue;
    const td = week?.byDate.get(d.date);
    const past = d.date < today || (todayOver && d.date === today);
    // A finished day reads the same on every tile (T19, 1 Dec 2026: Fri and Sat showed a dash, Sun and Mon numbers,
    // only because T's week still held plans for Sun and Mon): history, no chance number, no curve.
    if (past) { out.set(d.date, { t: null, changes: 0, moves: 0, planned: !!td?.best, past, curve: null, light: false }); continue; }
    if (!td?.best) { out.set(d.date, { t: null, changes: 0, moves: 0, planned: false, past, curve: null, light: true, unknown: !week }); continue; }
    // ONE day number with the day bar (parity Q-03): T's plan by the opened day's rules (plannerWords planTen)
    const ten = { mine: td.mine, nailed: extra.nailed ?? null, nowMs: d.date === today ? extra.nowMs ?? null : null };
    const t = planTen(td.best, tierOf, ten);
    const ch: DayChange[] = past ? [] : dayChanges(d.stops ?? [], days, td.mine, td.best, td.run?.params?.tz ?? tz, tierOf, d.date === today ? nowMin : null, today);
    // The tile's curve: the chance at each visit the number counts, in time order (parity Q-14: today's visits that are
    // over leave the curve as they leave the number).
    const vs = planVisits(td.best, tierOf, ten).filter(v => v.start).sort((a, b) => a.start!.localeCompare(b.start!));
    const curve = vs.length >= 2 ? vs.map(v => Math.round(v.shown * 100)) : vs.length === 1 ? [Math.round(vs[0].shown * 100), Math.round(vs[0].shown * 100)] : null;
    // The count is places in or out of the day; a stop only shifted in time is not a 'change' on the tile (Sat read "12
    // changes"). ONE count with the day card (round 12, R4-7: Wed "7 changes" over a card of 2 chips): plannerDay changeCount,
    // a place once (two left-out visits of it are one change), and the card shows a chip for each.
    const cc = changeCount(ch, week);
    const earlier = d.date === today && nowMin != null && earlierDiffers(earlierDiff(d.stops ?? [], td.best, td.run?.params?.tz ?? tz, tierOf, nowMin));
    out.set(d.date, { t, changes: cc.total, moves: cc.moves, planned: true, past, curve, light: isLightOnly(td.run), earlier, fixed: cc.fixed });
  }
  return out;
}

export function WeekStrip({ days, tiles, activeIndex, allOn, allCount, todayIndex, onDay, onAll, onLongDay }: {
  days: any[]; tiles: Map<string, WeekTile>; activeIndex: number; allOn: boolean; allCount: number; todayIndex: number;
  onDay: (i: number) => void; onAll: () => void; onLongDay: (d: any) => void;
}) {
  return (
    <>
      <TouchableOpacity style={[styles.tile, allOn && styles.tileOn]} onPress={onAll} accessibilityRole="tab"
        accessibilityState={{ selected: allOn }} accessibilityLabel={`Stops: all ${allCount} places`}>
        <Text style={styles.tileA}>ALL</Text>
        <Text style={styles.tileB}>{allCount}</Text>
        <Text style={[styles.tileC, styles.tileGrey]}>places</Text>
      </TouchableOpacity>
      {days.map((d: any, i: number) => {
        const on = !allOn && i === activeIndex;
        const tile = d.date ? tiles.get(d.date) : undefined;
        const today = i === todayIndex;
        const { text: sub, label: subLabel } = tileWords(tile);
        return (
          <TouchableOpacity key={d.id} style={[styles.tile, today && styles.tileToday, on && styles.tileOn]} onPress={() => onDay(i)} onLongPress={() => onLongDay(d)}
            accessibilityRole="tab" accessibilityState={{ selected: on }}
            accessibilityLabel={`Day ${d.day_number}${d.date ? `, ${format(parseISO(d.date), 'EEE MMM d')}` : ''}${today ? ', today' : ''}${tile?.light && tile.planned && !tile.past ? ', no forecast yet' : tile?.t != null ? `, ${tenText(tile.t)} out of 10` : ''}${subLabel ? `, ${subLabel}` : ''}`}>
            <Text style={[styles.tileA, (today || on) && { color: colors.signalOk }]}>{d.date ? format(parseISO(d.date), 'EEE d').toUpperCase() : `DAY ${d.day_number}`}</Text>
            <Text style={[styles.tileB, (tile?.past || (tile?.light && !tile.past)) && styles.tileGrey, tile?.t != null && !tile.light && !tile.past && tenVerdict(tile.t) === 'good' && { color: colors.signalOk }]}>{tile?.past ? '✓' : tile?.t != null && !tile.light ? tenText(tile.t) : '–'}</Text>
            <MiniCurve values={tile?.curve ?? null} width={48} height={14} dim={!!tile?.light || !!tile?.past} />
            <Text style={[styles.tileC, (!tile?.changes || tile.past) && styles.tileGrey, on && { color: colors.signalOk }]} numberOfLines={1} adjustsFontSizeToFit minimumFontScale={0.75}>{tile?.unknown && !tile.past ? '' : tile && !tile.planned && !tile.past ? 'no plan' : tile?.light && !tile.past ? 'no forecast' : sub}</Text>
            {today ? <View style={[styles.mark, { backgroundColor: colors.signalOk }]} accessibilityLabel="TODAY" /> : null}
            {d.checked || d.review ? <View style={[styles.mark, { top: 14, backgroundColor: d.checked ? colors.signalOk : '#d4a017' }]} /> : null}
          </TouchableOpacity>
        );
      })}
    </>
  );
}

// ----- Timeline words -------------------------------------------------------------------------------------------------

// Why T leaves one of your stops off this day, in a few words: where it went, or that it is nailed / skipped.
// One answer with the chip and Details (round 15, N7-5): plannerDay skipWhy.
export function skipWords(planner: DayPlanner | null, stopId: string, date: string, today: string, name?: string | null): string {
  const w = skipWhy(planner as any, stopId, date, today, name);
  if (w.kind === 'nailed') return 'T leaves it out: nailed';
  // T keeps another visit of the place this same day (round 8, NEWER-3): say which, not "T skips this"
  if (w.kind === 'kept') return `T keeps the ${clock12(w.visit.start, planner?.run?.params?.tz)} visit`;
  return w.kind === 'moved' ? `T moved it to ${format(parseISO(w.to.date), 'EEE')}` : 'T skips this';
}
// The faded chip on the day bar, from the same answer: "− Snake River Overlook → Wed", "− Snake River Overlook 9:45 AM"
// (T keeps another visit of it), "− Willow Flats Overlook".
export function outChip(planner: DayPlanner | null, c: { stop_id: string; name: string; was?: string | null }, date: string, today: string): string {
  const w = skipWhy(planner as any, c.stop_id, date, today, c.name);
  return `− ${shortName(c.name)}${w.kind === 'moved' ? ` → ${weekdayOf(w.to.date)}` : w.kind === 'kept' && c.was ? ` ${c.was}` : ''}`;
}
export const sameStop = (planner: DayPlanner | null, a: string, b: string) => samePlace(planner?.week ?? null, a, b);

// ----- Day bar --------------------------------------------------------------------------------------------------------

const AMBER = '#e0b34a';
// the review's counts: nailed green, go back amber, missed red (mockup "End-of-Day Review")
const REVIEW_TONE = { ok: colors.signalOk, warn: AMBER, bad: MISSED_RED } as const;
const shortName = (n: string) => n.split(/\s+[—–-]\s+|\s+\+\s+/)[0];
const hm = (m: number) => `${Math.floor(m / 60)} h ${String(Math.round(m % 60)).padStart(2, '0')}`;

// The day card, planner look round 2 (Phil, 28 Nov 2026): T's number big with two thin bars against yours, the driving
// against yours, T's changes as short chips (a tap says why), the plan check as one amber row only when it found
// something, and Tell T | Use T's plan. Details holds the rest (every reason, the week, an OK plan check, day weather).
export function DayBar({ tripId, date, planner, score, past, places, onUse, details, weather, days, weekSame, earlier, newestAt, dayReview, reviewLine, onReview, onNotDone, streak }: {
  tripId: string; date: string; planner: DayPlanner | null; score: DayScore | null; past: boolean; places: string[];
  onUse: () => void; details: string[]; weather?: React.ReactNode; days?: any[]; weekSame?: boolean;
  // End-of-day review (Phil, 6 Dec 2026; services/dayReviewPure reviewBar): what the bar of a day that is over says.
  // done = "Today is done" + Review your day; reviewed = "<Weekday> reviewed" + the counts (reviewLine = T's re-plan
  // from the marks); past = an earlier day never reviewed ("Review this day"). onNotDone undoes an early "Done for today".
  dayReview?: ReviewBar | null; reviewLine?: string | null; onReview?: () => void; onNotDone?: () => void;
  // when T's newest plan of the trip was made (the Re-plan bar's "T planned ..."): today's Details says that plan kept
  // this day's when it is newer (round 10, NEW-5)
  newestAt?: string | null;
  // today only: what T's plan and your list did differently in the part of the day that is over (NEWER-1)
  earlier?: EarlierDiff | null;
  // today only (the trip page passes it for today): a streak on the range (services/streak), one line, folded or open
  streak?: StreakShown | null;
}) {
  const [open, setOpen] = useState(false);
  // folded to one line (Phil, 8 Dec 2026, #43): T's number, the change count and the buttons; warnings still show
  const [folded, setFolded] = useDayBarFolded();
  // T re-planned after this day's plan was made and left this day as it was (a rest-of-trip re-plan starts from it)
  const keptBy = !!newestAt && !!planner?.run && !past && date === dateAt(planner.run.params?.tz)
    && Date.parse(newestAt) - Date.parse(planner.run.created_at) > 5 * 60_000;
  const [tell, setTell] = useState<string | null>(null);
  const [sel, setSel] = useState<string | null>(null);
  const [checkOpen, setCheckOpen] = useState(false);
  const review = usePlanReview(tripId, date);
  const flagged = !!review && review.verdict !== 'ok' && (review.flags ?? []).some(f => f.severity !== 'info');
  // Week audit: rated places still wanted that are nowhere in T's week (asked again when T's plan changes).
  const missing = useWeekAudit(past ? null : tripId, planner?.run?.id ?? null);
  // the places on this day (your rows and T's visits) are never "left out" of it (NEW-4), nor are places under way or
  // still ahead TODAY on any day's bar (round 8, NEWER-4: Wed said "Not in T's week: Jenny Lake" and "Left out for bigger
  // shots: Taggart & Bradley Lakes" while both were under way on Tue's list: the server's audit counts the week from now
  // on and a visit that has begun is no longer in it)
  const tzB: string | undefined = planner?.run?.params?.tz;
  const todayB = dateAt(tzB);
  const nowB = Math.floor(Date.now() / 60000);
  const onDayNames = useMemo(() => [
    ...((days ?? []).find((d: any) => d.date === date)?.stops ?? []).map((s: any) => s.name),
    ...(planner?.best?.visits ?? []).map(v => v.name),
    ...busyToday(days, planner?.week?.byDate.get(todayB)?.best?.visits as any, todayB, tzMinutes(new Date(nowB * 60000).toISOString(), tzB) ?? 0, nowB * 60000, labelMinutes),
  ], [days, date, planner?.best, planner?.week, todayB, Math.floor(nowB / 5), tzB]);
  // only places on no day of your list ahead (round 15, N7-9): a place on your list goes on its own day's faded row and chip
  const aud = useMemo(() => auditLines(missing, date, onDayNames, days, true), [missing, date, onDayNames, days]);
  const [missOpen, setMissOpen] = useState(false);
  const tz: string | undefined = planner?.run?.params?.tz;
  const dayWords = format(parseISO(date), 'EEE d MMM');
  const nowMinB = tzMinutes(new Date(nowB * 60000).toISOString(), tzB);
  // Tell T's examples (services/tellHint). Today (round 15, R3-8: "skip T.A. Moulton Barn today" named the stop under way,
  // "nailed Shane Cabins" a stop not yet shot): dayStops = stops not begun yet, shotStops = stops already begun.
  const { dayStops, shotStops } = useMemo(() => {
    const out: string[] = [], shot: string[] = [];
    const rows = [...((days ?? []).find((d: any) => d.date === date)?.stops ?? [])]
      .sort((x: any, y: any) => (labelMinutes(x.time_label) ?? 1e4) - (labelMinutes(y.time_label) ?? 1e4));
    for (const st of rows) {
      // a place already nailed is no example ("nailed Glacier View" on Thu for a nailed place: T20, round 8)
      if (!st.shot_type || st.shot_type === 'logistics' || planner?.nailed?.has(st.id)) continue;
      const a = labelMinutes(st.time_label);
      const n = shortStop(st.name);
      if (!n) continue;
      if (date === todayB && a != null && nowMinB != null && a <= nowMinB) { if (!shot.includes(n)) shot.push(n); continue; }
      if (!out.includes(n)) out.push(n);
    }
    return { dayStops: out, shotStops: date === todayB ? shot.filter(n => !out.includes(n)) : null };
  }, [days, date, planner?.nailed, todayB, nowMinB != null ? Math.floor(nowMinB / 5) : null]);
  const dayFc = useDayForecast(past ? null : tripId, date, planner?.run?.created_at ?? null);
  const clockNow = useNow(30_000);
  // A day that is over is history (App walk-through T7, 1 Dec 2026: finished days still said "Not planned yet: tap
  // Re-plan", "← Teton Park Road from Mon", "+1 time move", "59 min less driving than yours"): one line, and the
  // timeline below shows the stops, their times and Phil's marks.
  if (past) {
    const rb = dayReview ?? null;
    // The day's review is saved: "<Weekday> reviewed", the counts in their colours, T's re-plan from the marks. A tap
    // opens the review again (marks and notes can still be changed).
    if (rb?.kind === 'reviewed') {
      return (
        <TouchableOpacity key="reviewed" style={styles.bar} onPress={onReview} disabled={!onReview} activeOpacity={0.8}
          accessibilityRole="button" accessibilityLabel={`${rb.label}${reviewLine ? `. ${reviewLine}` : ''}`}>
          <Text style={styles.rvTitle}>{rb.title}</Text>
          {rb.parts.length ? (
            <Text style={styles.rvSum}>
              {rb.parts.map((p, i) => (
                <Text key={p.text}>{i ? <Text style={styles.rvDot}> · </Text> : null}<Text style={{ color: REVIEW_TONE[p.tone] }}>{p.text}</Text></Text>
              ))}
            </Text>
          ) : null}
          {reviewLine ? <Text style={styles.rvSub}>{reviewLine}</Text> : null}
        </TouchableOpacity>
      );
    }
    // Today is over (its last stop ended, or "Done for today"): one button opens the review.
    if (rb?.kind === 'done') {
      return (
        <View key="done" style={styles.bar}>
          <Text style={styles.rvTitle} accessibilityLabel={rb.title}>{rb.title}</Text>
          <Text style={styles.rvSub}>{rb.sub}</Text>
          {rb.canReview && onReview ? (
            <TouchableOpacity style={styles.rvBtn} onPress={onReview} activeOpacity={0.85} accessibilityRole="button" accessibilityLabel="Review your day">
              <Text style={styles.useText}>Review your day</Text>
            </TouchableOpacity>
          ) : null}
          {rb.early && onNotDone ? (
            <TouchableOpacity onPress={onNotDone} hitSlop={{ top: 8, bottom: 8, left: 8, right: 8 }} accessibilityRole="button" accessibilityLabel="Not done yet">
              <Text style={styles.link}>Not done yet</Text>
            </TouchableOpacity>
          ) : null}
        </View>
      );
    }
    return (
      // own key: the bar of a day ahead is a different view, so this label is never left on it (emulator run 1 Dec 2026:
      // every day after a finished one still carried "This day is over" for screen readers)
      <View key="over" style={styles.bar} accessibilityLabel="This day is over">
        <Text style={styles.rvSub}>This day is over.</Text>
        {rb?.kind === 'past' && rb.canReview && onReview ? (
          <TouchableOpacity style={[styles.rvBtn, styles.rvBtnQuiet]} onPress={onReview} activeOpacity={0.85} accessibilityRole="button" accessibilityLabel="Review this day">
            <Text style={styles.rvBtnQuietText}>Review this day</Text>
          </TouchableOpacity>
        ) : null}
      </View>
    );
  }
  if (!planner?.run || !score) {
    // Not read yet is not "not planned" (round 10, R3-13: an offline start said "Not planned yet: tap Re-plan from now on"
    // for a few seconds before the plan saved on the phone showed; Re-plan cannot work with no signal).
    return (
      <View style={styles.bar}>
        <Text style={styles.barSub}>{!planner ? "Loading T's plan…" : planner.run ? 'T has no plan for this day yet.'
          : planner.offline ? "No signal, and T's plan for this day is not saved on this phone." : 'Not planned yet: tap Re-plan from now on.'}</Text>
        {streak ? <StreakLine streak={streak} tz={tz} /> : null}
        {weather}
      </View>
    );
  }
  const real = score.changes.filter(c => c.kind !== 'skipped');
  const moves = real.filter(c => c.kind === 'moved');
  const adds = real.filter(c => c.kind === 'added');
  // the places T leaves out of the day, one chip each (round 12, R4-7: the tile counts them, so the card shows them)
  const outs = placeChanges(score.changes, planner.week ?? null).filter(c => c.kind === 'skipped');
  const cnt = changeCount(score.changes, planner.week ?? null);
  const todayO = dateAt(tz);
  // T's own plan for the day runs past sunset (round 12, R3-4): said on the bar, Use T's plan stays (T is not changed here)
  const posOf = new Map<string, any>((days ?? []).flatMap((d: any) => d.stops ?? []).map((x: any) => [x.id, x]));
  const tDark = endsAfterDark((planner.best?.visits ?? []).filter(v => !v.booked && !v.done && v.start && v.end && planner.tiers.get(v.stop_id))
    .map(v => ({ name: v.name, start: Date.parse(v.start!), end: Date.parse(v.end!), lat: posOf.get(v.stop_id)?.lat, lng: posOf.get(v.stop_id)?.lng })));
  // round 15 (R3-4): sunset and T's dark (civil dusk) both named, and "on your list too" where your own row ends after sunset
  const mineDark = tDark.length ? mineDarkPlaces((days ?? []).find((d: any) => d.date === date)?.stops ?? [], l => tripMs(date, labelMinutes(l), tz)) : null;
  const tDarkText = tDark.length ? `${DARK_HEAD}: ${tDark.map(x => darkPart(x, tz, !!mineDark?.has(shortStop(x.name).toLowerCase()))).join('; ')}` : null;
  const reasonOf = (c: DayChange) => moveReasons([c], planner, date)[0] ?? null;
  // the plan on screen, for the plan check to say whether it checked this one (round 13, N5-1)
  const shownPlan = { id: planner.run.id ?? null, made: planner.run.created_at ?? null, visits: (planner.best?.visits ?? []) as any[] };
  const checkOf = review ? scopeWords(review, shownPlan, tz) : { scope: 'this' as const, words: '' };
  const dayOf = (n: number | null | undefined) => (days ?? []).find((d: any) => d.day_number === n)?.date ?? null;
  // No forecast reaches this day yet: its numbers are typical light, not weather, so no score is shown as if it were one.
  const typicalDay = isLightOnly(planner.run);
  // The day number: how good the day is for shooting, out of 10 (the average chance over T's rated stops).
  const tNum = typicalDay ? '–' : tenText(score.ten);
  const mineNum = tenText(score.tenMine);
  const tV = typicalDay ? null : tenVerdict(score.ten);
  const tD = planner.best?.drive_minutes ?? null, yD = planner.mine?.drive_minutes ?? null;
  // Your day IS T's plan: no stop in or out, no time moved (dayChanges), and (today) nothing different in the part that is
  // over (NEWER-1, round 8: Tue read "matches T" while T's plan had Cunningham at 7:15 AM and your list Taggart from 6:30).
  // rest = from now on it matches, but earlier today it did not: "REST OF TODAY" and one line saying what differed.
  const restSame = score.changes.length === 0;
  const rest = restSame && earlierDiffers(earlier);
  const onT = restSame && !rest;
  const same = restSame;   // nothing ahead to compare with your own list
  const dd = tD != null && yD != null ? Math.round(tD - yD) : null;
  const selC = sel ? real.find(c => c.stop_id === sel) ?? outs.find(c => c.stop_id === sel) ?? null : null;
  // the folded card's one count (#43): the same words as the open card's count line
  const foldCount = cnt.total ? `${cnt.total} change${cnt.total === 1 ? '' : 's'}: ${cnt.in} in, ${cnt.out} out` : onT ? "Your list = T's plan" : rest ? 'Matches T from now on' : moves.length ? `${moves.length} new time${moves.length === 1 ? '' : 's'}` : 'Open';
  // When the forecast will reach a day too far out for one (Phil, 29 Nov 2026).
  const reachDay = dayFc?.reach_from && dayFc.reach_from > format(new Date(clockNow), 'yyyy-MM-dd') ? format(parseISO(dayFc.reach_from), 'EEE d MMM') : null;
  return (
    <View key="plan" style={styles.bar}>
      {!past && streak ? <StreakLine streak={streak} tz={tz} /> : null}
      {!past && typicalDay ? (
        <View style={styles.fcLine} accessibilityLabel="Too far out for a forecast. Planned on typical light.">
          <Ionicons name="cloud-offline-outline" size={14} color="#d9b45a" />
          <Text style={[styles.fcText, { color: '#d9b45a' }]} numberOfLines={1}>Too far out for a forecast · planned on typical light</Text>
        </View>
      ) : null}
      {/* One weather age on the page (T8, 1 Dec 2026: "Forecast 1 h old", "weather 33 min old" and "Updated 20m ago"
          together): the Re-plan bar's "weather N min old" is it; this bar no longer repeats it. */}
      {folded ? (
        <TouchableOpacity style={styles.vs} onPress={() => setFolded(false)} activeOpacity={0.8} accessibilityRole="button"
          accessibilityLabel={`${onT ? 'This day' : rest ? 'Rest of today' : "T's day"}: ${tNum} out of 10${tV ? `, ${VERDICT_TEXT[tV]} day` : ''}. ${foldCount}. Open the day card`}>
          <View>
            <Text style={styles.vsLab}>{onT ? 'THIS DAY' : rest ? 'REST OF TODAY' : "T'S PLAN"}</Text>
            <Text style={[styles.barBig, tV ? { color: VERDICT_COLOR[tV] } : null]}>{tNum}<Text style={styles.barOf}>{tNum === '–' ? '' : ' /10'}</Text></Text>
          </View>
          <Text style={[styles.foldWord, { flex: 1 }]} numberOfLines={1}>{typicalDay ? 'No forecast yet' : tV ? `${VERDICT_TEXT[tV]} day` : ''}</Text>
          <Text style={styles.foldCnt} numberOfLines={1}>{foldCount} ⌄</Text>
        </TouchableOpacity>
      ) : (
      <View style={styles.vs}>
        <View accessibilityLabel={`${onT ? 'This day' : rest ? 'Rest of today' : "T's day"}: ${tNum} out of 10`}>
          <Text style={styles.vsLab}>{onT ? 'THIS DAY' : rest ? 'REST OF TODAY' : "T'S PLAN"}</Text>
          <Text style={[styles.barBig, tV ? { color: VERDICT_COLOR[tV] } : null]}>{tNum}<Text style={styles.barOf}>{tNum === '–' ? '' : ' /10'}</Text></Text>
        </View>
        <View style={styles.cmp}>
          {typicalDay ? <Text style={styles.yoursLine} accessibilityLabel="No forecast for this day yet">No forecast for this day yet. T re-plans it when the forecast reaches it{reachDay ? ` (${reachDay})` : ''}.</Text>
          : score.ten != null ? (
            <>
              <View style={styles.cbar}><View style={[styles.cbarFill, { width: `${Math.round(10 * Math.min(10, score.ten))}%`, backgroundColor: colors.signalOk }]} /></View>
              {/* Your list's own bar and number only when it differs from T's plan (T3, 1 Dec 2026: "On T's plan" sat
                  next to "your order 4" and "37 min less driving than yours"). */}
              {!same ? <View style={styles.cbar}><View style={[styles.cbarFill, { width: `${Math.round(10 * Math.min(10, score.tenMine ?? 0))}%`, backgroundColor: '#666666' }]} /></View> : null}
              <Text style={styles.yoursLine} accessibilityLabel={`How good the day is for shooting: ${tV ? VERDICT_TEXT[tV] : ''}${same ? '' : `. Your own list ${mineNum} out of 10`}`}>
                {tV ? `${VERDICT_TEXT[tV]} day` : 'day for shooting'}{same ? '' : ` · your own list ${mineNum}/10`}
              </Text>
              {/* T's day below your own list: one short line why (NEW-6, round 5) */}
              {!same && score.tenMine != null && tenShown(score.ten) < tenShown(score.tenMine) ? (
                <Text style={styles.yoursLine} accessibilityLabel={`Why T's day is lower: ${lowerWhyLine(score.changes, planner, date)}`}>{lowerWhyLine(score.changes, planner, date)}</Text>
              ) : null}
            </>
          ) : <Text style={styles.yoursLine}>nothing to shoot on T's plan this day</Text>}
        </View>
        <View style={styles.foldCol}>
          <TouchableOpacity onPress={() => setFolded(true)} hitSlop={{ top: 10, bottom: 6, left: 10, right: 6 }} accessibilityRole="button"
            accessibilityLabel="Fold the day card to one line">
            <Text style={styles.link}>Fold ⌃</Text>
          </TouchableOpacity>
          <TouchableOpacity onPress={() => setOpen(o => !o)} hitSlop={{ top: 6, bottom: 10, left: 10, right: 6 }} accessibilityRole="button"
            accessibilityLabel={open ? 'Hide the details' : 'Show the details of this plan'}>
            <Text style={styles.link}>{open ? 'Less' : 'Details'} ›</Text>
          </TouchableOpacity>
        </View>
      </View>
      )}
      {!folded && tD != null ? (
        <Text style={styles.drive} accessibilityLabel={`${same ? '' : "T's plan: "}${hm(tD)} driving${!same && dd ? `, ${Math.abs(dd)} minutes ${dd < 0 ? 'less' : 'more'} than your own list` : ''}`}>
          🚗  <Text style={styles.driveB}>{hm(tD)}</Text> driving
          {!same && dd != null && Math.abs(dd) >= 5 ? (
            <Text>
              <Text style={{ color: dd < 0 ? colors.signalOk : AMBER, fontWeight: '800' }}> · {Math.abs(dd)} min {dd < 0 ? 'less' : 'more'}</Text>
              <Text style={styles.driveSub}> than your own list ({hm(yD!)})</Text>
            </Text>
          ) : null}
        </Text>
      ) : null}
      {/* Which list is on screen (T3b): the timeline below is your list with T's changes drawn in. */}
      {!folded && !same ? <Text style={styles.yoursLine}>Below: your list, with T's changes in green and the stops T leaves out faded.</Text> : null}
      {!folded && rest && earlier ? <Text style={styles.yoursLine} accessibilityLabel={`Matches T from now on. ${earlierWords(earlier)}`}>Matches T from now on. {earlierWords(earlier)}</Text> : null}
      {/* what differed in the part of today that is over, also on a day that still has changes ahead (round 15, N7-4) */}
      {!folded && !restSame && earlier && earlierDiffers(earlier) ? <Text style={styles.yoursLine} accessibilityLabel={earlierWords(earlier)}>{earlierWords(earlier)}</Text> : null}
      {score.late ? <Text style={styles.warnText}>Re-plan came at {clock12(planner.run.created_at, tz)}, after the first stop: go by your plan for it.</Text> : null}
      {!folded && cnt.total ? (
        <Text style={styles.cntLine} accessibilityLabel={`${cnt.total} change${cnt.total === 1 ? '' : 's'}: ${cnt.in} in, ${cnt.out} out`}>
          {cnt.total} change{cnt.total === 1 ? '' : 's'}: {cnt.in} in, {cnt.out} out{moves.length ? ` · ${moves.length} new time${moves.length === 1 ? '' : 's'}` : ''}
        </Text>
      ) : null}
      {!folded && (adds.length || moves.length || outs.length) ? (
        <View style={styles.chips}>
          {adds.map(c => {
            const fromD = c.fromDay ? dayOf(c.fromDay) : null;
            // A day that is over is never named (walk-through T6): the stop just reads as added.
            const from = fromD && fromD >= dateAt(tz) ? fromD : null;
            const label = from && from !== date ? `← ${shortName(c.name)} from ${format(parseISO(from), 'EEE')}` : `+ ${shortName(c.name)}${c.now ? ` at ${c.now.replace(/:00 /, ' ')}` : ''}`;
            // the time keeps its AM / PM (round 10, R3-5: "+ Shane Cabins 7" read like a name or a count): "+ Shane Cabins at 7 AM"
            const isAdd = !(from && from !== date);
            return (
              <TouchableOpacity key={c.stop_id} onPress={() => setSel(x => (x === c.stop_id ? null : c.stop_id))} style={[styles.chip, isAdd && styles.chipAdd, sel === c.stop_id && styles.chipOn]}
                accessibilityRole="button" accessibilityLabel={`${label}. Why`}>
                <Text style={[styles.chipT, isAdd && { color: '#bfe3cc' }]} numberOfLines={1}>{label}</Text>
              </TouchableOpacity>
            );
          })}
          {outs.map(c => {
            const label = outChip(planner, c, date, todayO);
            return (
              <TouchableOpacity key={`out-${c.stop_id}`} onPress={() => setSel(x => (x === c.stop_id ? null : c.stop_id))} style={[styles.chip, styles.chipOut, sel === c.stop_id && styles.chipOn]}
                accessibilityRole="button" accessibilityLabel={`${label}. Why`}>
                <Text style={[styles.chipT, { color: '#9a9a9a' }]} numberOfLines={1}>{label}</Text>
              </TouchableOpacity>
            );
          })}
          {moves.length ? (
            <TouchableOpacity onPress={() => setSel(x => (x === 'moves' ? null : 'moves'))} style={[styles.chip, styles.chipMore]} accessibilityRole="button"
              accessibilityLabel={`${moves.length} time moves. Show them`}>
              <Text style={[styles.chipT, { color: colors.signalOk }]}>+{moves.length} time move{moves.length === 1 ? '' : 's'} ›</Text>
            </TouchableOpacity>
          ) : null}
        </View>
      ) : null}
      {!folded && selC ? <Text style={styles.reason}>{reasonOf(selC)}</Text> : null}
      {!folded && sel === 'moves' ? moves.map(c => <Text key={c.stop_id} style={styles.reason}>· {reasonOf(c)}</Text>) : null}
      {!past && aud.big.length ? (
        <TouchableOpacity onPress={() => setMissOpen(o => !o)} style={styles.warnRow} accessibilityRole="button"
          accessibilityLabel={`Not in T's week: ${aud.big.map(x => x.place).join(', ')}`}>
          <Text style={styles.warnRowT} numberOfLines={missOpen ? undefined : 1}>
            ⚠ Not in T's week: {missOpen ? tierWords(aud.big) : missingWords(aud.big)} {missOpen ? '⌃' : '›'}
          </Text>
          {missOpen ? <Text style={[styles.warnRowT, { opacity: 0.75, marginTop: 3 }]}>Still wanted, but no day holds {aud.big.length === 1 ? 'it' : 'them'}. Re-plan, or tell T which to drop.</Text> : null}
        </TouchableOpacity>
      ) : null}
      {/* The real reason a place is out of T's week, where the server gives it (X3, 1 Dec 2026). A, B, C left out of a
          full week is the tier rule working, a plain line, not a warning (Phil, 29 Nov 2026). */}
      {!folded && !past && aud.gear.length ? (
        <Text style={styles.leftOut} accessibilityLabel={`Needs the rental gear${aud.gearBack ? `, back ${aud.gearBack}` : ''}: ${tierWords(aud.gear)}`}>
          Needs the rental gear{aud.gearBack ? ` (back ${aud.gearBack})` : ''}: {tierWords(aud.gear)}
        </Text>
      ) : null}
      {!folded && !past && aud.lower.length ? (
        <Text style={styles.leftOut} accessibilityLabel={`Left out for bigger shots: ${tierWords(aud.lower)}`}>
          Left out for bigger shots: {tierWords(aud.lower)}
        </Text>
      ) : null}
      {!folded && !past && aud.unknown.length ? (
        <Text style={styles.leftOut} accessibilityLabel={`Not in T's week: ${tierWords(aud.unknown)}`}>
          Not in T's week: {tierWords(aud.unknown)}
        </Text>
      ) : null}
      {tDarkText ? (
        <View style={styles.warnRow} accessibilityLabel={tDarkText}>
          <Text style={styles.warnRowT} numberOfLines={3}>⚠ {tDarkText}</Text>
        </View>
      ) : null}
      {flagged && review ? (
        <TouchableOpacity onPress={() => setCheckOpen(o => !o)} style={styles.warnRow} accessibilityRole="button"
          accessibilityLabel={`Claude's plan check${checkOf.words}: ${headline(review)}. ${checkOpen ? 'Hide' : 'Show'} details`}>
          <Text style={styles.warnRowT} numberOfLines={3}>⚠ {checkOf.scope === 'older' ? `Older plan's check: ` : ''}{headline(review)} {checkOpen ? '⌃' : '›'}</Text>
        </TouchableOpacity>
      ) : null}
      {flagged && checkOpen ? <PlanCheckRow tripId={tripId} date={date} tz={tz} onTellT={setTell} startOpen plan={shownPlan} /> : null}
      {past ? <Text style={styles.barSub}>This day is over: nothing to change.</Text> : (
        <TellTRow tripId={tripId} date={date} dayLabel={dayWords} places={places} open={tell} onOpened={() => setTell(null)} dayStops={dayStops} shotStops={shotStops}
          when={date === todayB ? 'today' : format(parseISO(date), 'EEE')}
          side={weekSame ? (
            <View style={[styles.useBtn, styles.useSame]} accessibilityRole="button" accessibilityState={{ disabled: true }}
              accessibilityLabel="Already on T's plan: every day ahead matches it">
              <Text style={[styles.useText, styles.useSameText]}>On T's plan ✓</Text>
            </View>
          ) : real.length || score.reasons.length ? (
            <TouchableOpacity onPress={onUse} style={styles.useBtn} activeOpacity={0.85} accessibilityRole="button" accessibilityLabel="Use T's plan: Show T's changes on the timeline">
              <Text style={styles.useText}>Use T's plan</Text>
            </TouchableOpacity>
          ) : null} />
      )}
      {!folded && open ? (
        <View style={styles.details}>
          {/* This day's own plan time, said as such (NEW-5, round 5): the Re-plan bar's "T planned 2 h ago" is T's newest
              plan of the week, which can be newer than this day's ("made Mon 9:24 PM" read as a contradiction). */}
          <Text style={styles.detailLine} accessibilityLabel={`This day's plan: made ${dayClockAt(planner.run.created_at, tz)}${keptBy ? `; T's ${clock12(newestAt!, tz)} plan changed only later days` : ''}`}>{(() => { const k = planKindPlain(planner.run).replace(/^T's /, ''); return `This day's plan: ${k === 'plan' ? '' : `${k}, `}made ${dayClockAt(planner.run.created_at, tz)}${keptBy ? `; T's ${clock12(newestAt!, tz)} plan changed only later days` : ''}`; })()}</Text>
          {/* how the day number is made (round 12, T5 / R3-10): read like one stop at the average chance */}
          {!typicalDay && score.ten != null && tV ? (
            <Text style={styles.detailLine} accessibilityLabel={`Day number: ${tNum}/10, T's stops average ${tenPct(score.ten)}%, ${VERDICT_TEXT[tV]}`}>{`${tNum}/10: T's stops average ${tenPct(score.ten)}%, a ${VERDICT_TEXT[tV]}`}</Text>
          ) : null}
          {details.map(d => <Text key={d} style={styles.detailLine}>· {d}</Text>)}
          {!flagged && review ? <PlanCheckRow tripId={tripId} date={date} tz={tz} onTellT={setTell} plan={shownPlan} /> : null}
          {weather}
        </View>
      ) : null}
    </View>
  );
}

// ----- Trip ⋯ menu ----------------------------------------------------------------------------------------------------

export function TripMenu({ visible, onClose, tripId, tripTitle, tripTz, onOpenPlanner }: {
  visible: boolean; onClose: () => void; tripId: string; tripTitle: string; tripTz?: string | null;
  onOpenPlanner: () => void;
}) {
  const insets = useSafeAreaInsets();
  const [spend, setSpend] = useState<ClaudeSpend | null>(null);
  // no signal: the phone's last answer with its time, else 'not available offline' once the call fails (never an
  // endless 'loading', offline sweep 2)
  const [saved, setSaved] = useState<SavedSpend | null>(null);
  const [spendFailed, setSpendFailed] = useState(false);
  useEffect(() => {
    if (!visible) return;
    let live = true;
    setSpendFailed(false);
    savedClaudeSpend().then(x => { if (live) setSaved(x); });
    fetchClaudeSpend().then(x => { if (!live) return; if (x) setSpend(x); else setSpendFailed(true); })
      .catch(() => { if (live) setSpendFailed(true); });
    return () => { live = false; };
  }, [visible]);
  const spendText = spend ? spendLine(spend)
    : saved ? `${spendLine(saved.spend)} · saved ${dayClockAt(saved.at, tripTz ?? undefined)}${spendFailed ? ', no signal' : ''}`
    : spendFailed ? 'Claude spend: not available offline' : 'Claude spend: loading…';
  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <TouchableOpacity style={styles.dim} activeOpacity={1} onPress={onClose} accessibilityLabel="Close the menu" />
      <View style={[styles.sheet, { paddingBottom: spacing.lg + insets.bottom }]}>
        <ScrollView contentContainerStyle={{ gap: spacing.sm }}>
          <Text style={styles.sheetTitle}>{tripTitle}</Text>
          <NightlyToggle tripId={tripId} tripTitle={tripTitle} tripTz={tripTz} />
          <Text style={styles.menuLine}>{spendText}</Text>
          <TouchableOpacity style={styles.menuBtn} onPress={() => { onClose(); onOpenPlanner(); }} accessibilityRole="button"
            accessibilityLabel="Open the Planner">
            <Ionicons name="sparkles-outline" size={16} color={colors.textPrimary} />
            <Text style={styles.menuText}>All planner views (plans, subjects, map, setup)</Text>
          </TouchableOpacity>
          <TouchableOpacity style={[styles.menuBtn, { justifyContent: 'center' }]} onPress={onClose} accessibilityRole="button">
            <Text style={styles.menuText}>Close</Text>
          </TouchableOpacity>
        </ScrollView>
      </View>
    </Modal>
  );
}

// Days of the trip the stop page's days row lists: T's verdict per day from the week.
export function useStableWeek(week: TWeek | null | undefined): TWeek | null {
  const [w, setW] = useState<TWeek | null>(week ?? null);
  useEffect(() => { if (week) setW(week); }, [week]);
  return useMemo(() => w, [w]);
}

const styles = StyleSheet.create({
  rpWrap: { paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.xs, gap: 6 },
  rpCard: { minHeight: 48, flexDirection: 'row', gap: 10, alignItems: 'center', paddingHorizontal: 12, paddingVertical: 9, borderRadius: 12,
    borderWidth: 1, borderColor: '#262626', backgroundColor: '#131313' },
  rpGo: { width: 30, height: 30, borderRadius: 15, backgroundColor: colors.textPrimary, alignItems: 'center', justifyContent: 'center' },
  rpText: { fontSize: 14, fontWeight: '700', color: colors.textPrimary },
  rpGoOff: { backgroundColor: '#262626' },
  rpSub: { fontSize: 11, color: colors.textSecondary },
  rpLine: { fontSize: 11, color: colors.textSecondary },
  rpThere: { color: colors.signalOk, fontWeight: '700' },
  nowRow: { flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 8, marginBottom: 2 },
  nowPill: { fontSize: 10, fontWeight: '800', letterSpacing: 0.8, color: '#000000', backgroundColor: colors.signalOk, borderRadius: 10, paddingHorizontal: 8, paddingVertical: 3, overflow: 'hidden' },
  nowLn: { flex: 1, height: 2, backgroundColor: colors.signalOk },
  rpErr: { fontSize: 12, color: '#e74c3c' },
  tile: { width: 62, paddingHorizontal: 7, paddingTop: 6, paddingBottom: 5, marginRight: 6, borderRadius: 10, borderWidth: 1, borderColor: '#262626', backgroundColor: colors.surface, gap: 2 },
  tileOn: { borderColor: colors.signalOk, backgroundColor: '#0f1913' },
  tileToday: {},
  tileA: { fontSize: 9, fontWeight: '800', letterSpacing: 1, color: '#8a8a8a' },
  tileB: { fontFamily: 'Georgia', fontSize: 19, lineHeight: 22, color: colors.textPrimary },
  tileC: { fontSize: 9, fontWeight: '700', color: '#8a8a8a' },
  tileGrey: { color: '#8a8a8a', fontWeight: '700' },
  mark: { position: 'absolute', top: 6, right: 6, width: 5, height: 5, borderRadius: 3 },
  bar: {
    marginHorizontal: spacing.lg, marginTop: spacing.sm, marginBottom: spacing.xs, paddingHorizontal: 12, paddingVertical: 11, gap: 9,
    borderRadius: 14, borderWidth: 1, borderColor: '#262626', backgroundColor: colors.surface,
  },
  barHead: { flexDirection: 'row', alignItems: 'baseline', gap: spacing.sm },
  barBig: { fontFamily: 'Georgia', fontSize: 30, lineHeight: 32, color: colors.textPrimary },
  barOf: { fontFamily: 'Roboto', fontSize: 12, color: colors.textSecondary },
  vs: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  vsLab: { fontSize: 10, letterSpacing: 1.1, fontWeight: '800', color: colors.signalOk },
  cmp: { flex: 1, gap: 4 },
  cbar: { height: 5, borderRadius: 3, backgroundColor: '#222222', overflow: 'hidden' },
  cbarFill: { height: 5, borderRadius: 3 },
  yoursLine: { fontSize: 11, color: '#8a8a8a' },
  fcLine: { flexDirection: 'row', alignItems: 'center', gap: 6, marginBottom: 8 },
  fcText: { fontSize: 13, color: '#cccccc', flexShrink: 1 },
  drive: { fontSize: 12, color: '#dddddd' },
  driveB: { fontWeight: '700' },
  driveSub: { color: '#8a8a8a' },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  chip: { borderRadius: 99, paddingHorizontal: 9, paddingVertical: 4, borderWidth: 1, borderColor: '#333333', maxWidth: '100%' },
  chipAdd: { borderColor: '#2f5c43', backgroundColor: '#0f1913' },
  chipOn: { borderColor: colors.textPrimary },
  chipMore: { borderColor: 'transparent', paddingLeft: 2 },
  chipOut: { borderStyle: 'dashed', borderColor: '#3a3a3a' },
  cntLine: { fontSize: 11, color: '#8a8a8a', paddingHorizontal: 2 },
  chipT: { fontSize: 11, color: '#dddddd' },
  reason: { fontSize: 11.5, color: '#bbbbbb', lineHeight: 16 },
  warnRow: { backgroundColor: '#1a160b', borderWidth: 1, borderColor: '#3a2f12', borderRadius: 9, paddingHorizontal: 9, paddingVertical: 6 },
  warnRowT: { fontSize: 11, color: '#e9d39a' },
  leftOut: { fontSize: 11, color: '#8a8a8a', paddingHorizontal: 2 },
  warnText: { fontSize: 12, color: colors.textPrimary, borderLeftWidth: 2, borderLeftColor: colors.textPrimary, paddingLeft: 8 },
  barSub: { flex: 1, fontSize: 12, color: colors.textSecondary, lineHeight: 17 },
  link: { fontSize: 12, fontWeight: '700', color: colors.signalOk },
  foldCol: { alignItems: 'flex-end', gap: 8 },
  foldWord: { fontSize: 12, color: '#dddddd' },
  foldCnt: { fontSize: 12, fontWeight: '700', color: colors.signalOk, flexShrink: 1, textAlign: 'right' },
  rvTitle: { fontSize: 15, fontWeight: '600', color: colors.textPrimary },
  rvSub: { fontSize: 12, color: colors.textSecondary, lineHeight: 17 },
  rvSum: { fontSize: 13, fontWeight: '600', color: '#dddddd' },
  rvDot: { color: colors.textSecondary, fontWeight: '400' },
  rvBtn: { minHeight: 44, alignItems: 'center', justifyContent: 'center', borderRadius: radius.sm, backgroundColor: colors.textPrimary },
  rvBtnQuiet: { backgroundColor: 'transparent', borderWidth: 1, borderColor: '#333333' },
  rvBtnQuietText: { fontSize: 14, fontWeight: '600', color: '#dddddd' },
  warn: { fontSize: 12, color: colors.textPrimary, borderLeftWidth: 2, borderLeftColor: colors.textPrimary, paddingLeft: 8 },
  useBtn: { flex: 1.4, minHeight: 44, alignItems: 'center', justifyContent: 'center', borderRadius: radius.sm, backgroundColor: colors.textPrimary },
  useSame: { backgroundColor: 'transparent', borderWidth: 1, borderColor: colors.border },
  useSameText: { color: colors.textSecondary },
  useText: { fontSize: 14, fontWeight: '700', color: colors.textInverse },
  details: { gap: 4, borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border, paddingTop: 8 },
  detailLine: { fontSize: 12, color: colors.textSecondary, lineHeight: 17 },
  dim: { flex: 1, backgroundColor: 'rgba(0,0,0,0.55)' },
  sheet: { backgroundColor: '#141414', borderTopLeftRadius: 14, borderTopRightRadius: 14, borderTopWidth: StyleSheet.hairlineWidth, borderColor: '#333333', padding: spacing.lg, maxHeight: '80%' },
  sheetTitle: { fontSize: 16, fontWeight: '700', color: colors.textPrimary },
  menuLine: { fontSize: 12, color: colors.textSecondary },
  menuBtn: { minHeight: 44, flexDirection: 'row', alignItems: 'center', gap: spacing.sm, paddingHorizontal: spacing.md, borderRadius: radius.sm, borderWidth: StyleSheet.hairlineWidth, borderColor: colors.border },
  menuText: { fontSize: 14, color: colors.textPrimary },
});
