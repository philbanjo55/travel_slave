import React, { useEffect, useMemo, useRef, useState, useCallback } from 'react';
import {
  View, Text, StyleSheet, TouchableOpacity, ScrollView,
  FlatList, ActivityIndicator, Alert, AppState,
} from 'react-native';
import { SafeAreaView, useSafeAreaInsets } from 'react-native-safe-area-context';
import { useFocusEffect, useIsFocused, useNavigation, useRoute } from '@react-navigation/native';
import { Ionicons } from '@expo/vector-icons';
import { useTripStore, useTripData } from '../store/tripStore';
import { supabase, checkDayForDelete, deleteDay } from '../services/supabase';
import { calculateDriveTimesForTrip, recalculateTimeLabels } from '../services/driveTimes';
import { pullWeatherForTrip, WeatherRow, conditionIcon, readScore, cToF } from '../services/weather';
import { getCacheStatus } from '../services/database';
import DaySummary from '../components/DaySummary';
import DayWeatherOverview, { SkyCard, TDayWeather } from '../components/DayWeatherOverview';
import { pastVisitAt, tripMs } from '../services/cardWeather';
import { CAM_NOW_MIN, CamNow, camNowText, camerasDisagree, camerasNow, tVoteNow } from '../services/cameraAge';
import { useTCamerasNow, useTripCamerasNow } from '../components/planner/StopCameraHero';
import { colors, typography, spacing, radius } from '../theme';
import { minutesToHoursMin, addMinutesToTimeLabel } from '../utils/helpers';
import { format, parseISO } from 'date-fns';
import { IS_TEST_APP, OPTION3_UI, PLANNER_ON } from '../utils/variant';
import StopsView, { StopsTab } from '../components/StopsView';
import {
  fetchClaudeSpend, spendLine, fetchDayRuns, dayChanges, applyWeek, weekAppliedSince, isPastDay, canApply, changesLine,
  labelMinutes, clockAt, clock12, DayChange, earlierDiff, tStayFor, tStaysTo,
} from '../services/planner';
import { DayScoreCard, dayScore, moveReasons, useDayPlanner } from '../components/planner/DayPlannerHints';
import { chancePct, isLightOnly } from '../services/plannerWords';
import { bestDayRead } from '../services/bestDay';
import { acceptLine, mineDarkPlaces, weekDark } from '../services/plannerDay';
import { openVisit } from '../services/openVisit';
import { AsideCtx, asideSplit, lengthsFrom, nailedFrom, placeNameKey, wantedDayId, wantedLine, wantedLines } from '../services/wantedPure';
import { briefSeenAt } from '../services/plannerSeen';
import { GhostTag, TimelineRow, WantedHead, WantedRow, shortStop } from '../components/planner/DayTimeline';
import { useWanted } from '../services/wanted';
import { MarkShotLayer, MarkTarget } from '../components/planner/MarkShot';
import { onPlanLanded, useReplanNow } from '../services/replanNowStore';
import { lastPlanningStatus, usePlanningStatus } from '../services/planningStatus';
import { useStreak } from '../services/streak';
import PlanningStrip from '../components/planner/PlanningStrip';
import { acceptedText } from '../components/planner/PlanView';
import ProgressBar from '../components/ProgressBar';
import { errText } from '../utils/errText';
import { DayBar, NowLine, ReplanFromNowBar, TripMenu, WeekStrip, skipWords, weekTiles } from '../components/planner/Option3';
import { stopHint } from '../services/stopHint';
import { clockOrder, dayOver, driveBetween, drivePrev, nowPlace, overlapsByList, useDayDrives, useTripClock } from '../services/tripClock';
import { tripIsOver } from '../services/oldPlanner';
import { auditLines, busyToday, tierWords, useWeekAudit } from '../services/weekAudit';
import { useTripPlaces, useTripSettings } from '../services/stopsPage';
import { useTPlans } from '../services/weatherGridData';
import { saveDayReview, useDayReviews } from '../services/dayReview';
import { backOnLine, dayStatuses, laterDays, replanLine, reviewBar, reviewMarkDates, reviewStops, reviewSummary } from '../services/dayReviewPure';

// Accept T's plan from now on (27 Nov 2026: Phil's tap was applied on the server but the screen gave no sign and kept the
// old day): each real step of the accept as a bar. Checking = T's apply run as a preview on the server (rolled back),
// Moving = the same run applied, Reloading = the trip read again, Done = how many stops moved.
const ACCEPT_STEPS = ['Checking the plan', 'Moving stops', 'Reloading the trip', 'Done'];
type AcceptStep = { step: number; text?: string; error?: string; at: number };

// Today's date in the trip's time zone (the phone's date if the zone is unknown).
function tripToday(tz?: string): string {
  try { return new Intl.DateTimeFormat('en-CA', { timeZone: tz }).format(new Date()); }
  catch { return format(new Date(), 'yyyy-MM-dd'); }
}

export default function TripScreen() {
  const navigation = useNavigation<any>();
  // The SafeAreaView keeps the list clear of the phone's own buttons (T18). The Accept bar is drawn with position
  // absolute, bottom 0, which ignores the SafeAreaView's padding: it needs the bottom inset itself, else its Accept
  // button sits under Android's Home / Back buttons and a tap there presses Back (emulator run 1 Dec 2026: Accept never
  // applied on the robot trip; the same fix as 12 Nov 2026, lost in the T18 change).
  const insets = useSafeAreaInsets();
  const route = useRoute<any>();
  const { tripId } = route.params;
  // The weather grid button shows on trips T plans (its numbers are T's sources).
  const tPlans = useTPlans(OPTION3_UI ? tripId : null);
  const jumpDate: string | undefined = route.params?.date;
  const { loadTrip, isSyncing, setCurrentDay } = useTripStore();
  const loadFailedFor = useTripStore(s => s.loadFailedFor);
  // Only this trip's data: while another trip is in memory the page shows its spinner.
  const currentTripData = useTripData(tripId);
  // Every day's rows in clock order (App walk-through T1, 1 Dec 2026: Sat read 7:15, 8:15, 12:10, then 9:00 AM ...). The
  // stored positions can disagree with the times: on a practice trip training_sync gives the linked twins the real
  // trip's positions and times while the extra entries an Accept made keep the positions and times of that Accept, so
  // one day holds two stops at position 2, two at 4, two at 7. The page orders by each row's own time instead.
  const tripDays = useMemo(() => (currentTripData?.days ?? []).map((d: any) => ({ ...d, stops: clockOrder(d.stops ?? [], labelMinutes) })),
    [currentTripData]);
  // where each stop of the trip is (a card borrows a close-by stop's reading for its time: cardWeather, R3-1)
  const posOf = useMemo(() => {
    const m = new Map<string, { lat: number; lng: number }>();
    for (const d of currentTripData?.days ?? []) for (const st of d?.stops ?? []) if (st?.id && st.lat != null && st.lng != null) m.set(st.id, { lat: Number(st.lat), lng: Number(st.lng) });
    return (id: string) => m.get(id) ?? null;
  }, [currentTripData]);
  const tabScrollRef = useRef<React.ComponentRef<typeof ScrollView>>(null);
  const [activeDay, setActiveDay] = useState(0);
  // TEST app (Stops page, design "FINAL", Phil 16 Nov 2026): a first tab before the days shows every rated place
  // once, by rank. The day tabs work as before; the main app has no such tab.
  // Opens on the Stops page (Phil, 25 Nov 2026); a live trip still jumps to today's day (below).
  const [showStops, setShowStops] = useState(IS_TEST_APP);
  const [recalculating, setRecalculating] = useState(false);
  const [weatherUpdating, setWeatherUpdating] = useState(false);
  const [weatherProgress, setWeatherProgress] = useState<{ done: number; total: number } | null>(null);
  const [dayWeather, setDayWeather] = useState<Record<string, WeatherRow>>({});
  const [deletingDay, setDeletingDay] = useState(false);
  // TEST app only: the planner's read of the shown day, and a dot on the
  // Planner icon when there's a plan newer than the last brief Phil opened.
  const planner = useDayPlanner(PLANNER_ON ? tripId : null, tripDays[activeDay]?.date, tripDays);
  const [briefNew, setBriefNew] = useState(false);
  useFocusEffect(useCallback(() => {
    if (!PLANNER_ON) return;
    Promise.all([fetchDayRuns(tripId, 5), briefSeenAt(tripId)])
      .then(([runs, seen]) => setBriefNew(!!runs[0] && (!seen || runs[0].created_at > seen)))
      .catch(() => {});
  }, [tripId]));

  // Load on open, and again on coming back to this page if another trip was opened
  // in the meantime (a planner brief opens its trip on top). A new trip starts on its first day.
  const loadedFor = useRef<string | null>(null);
  // Read again when the page comes back and the last read is 15+ minutes old (29 Nov 2026: the trip page read its stops'
  // weather once per visit, so a page left open showed weather many hours old).
  const loadedAt = useRef(0);
  useFocusEffect(useCallback(() => {
    if (loadedFor.current !== tripId) {
      if (loadedFor.current) { setActiveDay(0); setCurrentDay(0); }
      loadedFor.current = tripId;
      loadedAt.current = Date.now(); loadTrip(tripId);
    } else if (useTripStore.getState().currentTripId !== tripId || Date.now() - loadedAt.current > 15 * 60_000) {
      loadedAt.current = Date.now(); loadTrip(tripId);
    }
  }, [tripId]));
  useEffect(() => {
    const sub = AppState.addEventListener('change', st => {
      if (st === 'active' && loadedFor.current === tripId && Date.now() - loadedAt.current > 15 * 60_000) { loadedAt.current = Date.now(); loadTrip(tripId); }
    });
    return () => sub.remove();
  }, [tripId]);

  // TEST app (redesign A1 + C2/C4): what T's best plan changes on the shown day, against the
  // day as it stands, and ghost mode (the day in the best plan's order, accept all or not now).
  const shownDay = tripDays[activeDay];
  const shownStops: any[] = shownDay?.stops ?? [];
  // the trip's own zone first (parity Q-17): today's tab, the clock and the plan's times all read one zone
  const planTz: string | undefined = currentTripData?.trip?.timezone ?? planner?.run?.params?.tz ?? undefined;
  const clock = useTripClock(planTz);   // the time where the trip is
  const shownNow = shownDay?.date && shownDay.date === clock.date ? clock.min : null;   // today: what is over is no change
  const changes = useMemo<DayChange[]>(() => (PLANNER_ON && planner?.best
    ? dayChanges(shownStops, tripDays, planner.mine, planner.best, planTz, id => planner.tiers.get(id) ?? null, shownNow, clock.date, clock.min) : []),
    [planner, shownStops, currentTripData, planTz, shownNow, clock.date, clock.min]);
  const score = PLANNER_ON && shownDay?.date ? dayScore(planner, shownDay.date, shownStops, changes) : null;
  // Today: what T's plan and your list did differently in the part of the day that is over (NEWER-1, round 8).
  const earlier = useMemo(() => (PLANNER_ON && planner?.best && shownNow != null
    ? earlierDiff(shownStops, planner.best, planTz, id => planner.tiers.get(id) ?? null, shownNow) : null),
    [planner, shownStops, planTz, shownNow]);
  const realChanges = changes.filter(c => c.kind !== 'skipped');
  const [ghost, setGhost] = useState(false);
  const [pop, setPop] = useState<string | null>(null);
  const [ghostPreview, setGhostPreview] = useState<any | null>(null);
  const [accepting, setAccepting] = useState(false);
  const [acceptStep, setAcceptStep] = useState<AcceptStep | null>(null);
  useEffect(() => {   // the Done / error line stays a few seconds after ghost mode closes
    if (!acceptStep || acceptStep.step < 3 && !acceptStep.error) return;
    const t = setTimeout(() => setAcceptStep(a => (a && a.at === acceptStep.at ? null : a)), acceptStep.error ? 15000 : 8000);
    return () => clearTimeout(t);
  }, [acceptStep]);
  const [ghostDetails, setGhostDetails] = useState(false);
  useEffect(() => { setGhost(false); setPop(null); }, [activeDay, planner?.run?.id]);
  // A day that is over: no changes to show or accept (past days never change).
  // Today counts as over once its last shoot stop has ended.
  const todayStops = tripDays.find((d: any) => d.date === clock.date)?.stops ?? [];
  const todayOver = OPTION3_UI && dayOver(todayStops, clock.min, labelMinutes);
  // End-of-day review (Phil, 6 Dec 2026): "Done for today" ends today's page early (the day bar and its rows read as
  // over). The week tiles, the forecast line and T's own re-plan keep going by the clock (todayOver).
  const focused = useIsFocused();
  const reviews = useDayReviews(OPTION3_UI ? tripId : null, focused);
  const doneEarly = OPTION3_UI && !todayOver && !!reviews.byDate.get(clock.date)?.done_at;
  const pastDay = !!shownDay?.date && (isPastDay(shownDay.date, planTz) || ((todayOver || doneEarly) && shownDay.date === clock.date));
  // The whole trip is over (sweep 2, A-1): after its last day, or its last day with every shoot stop ended. The Re-plan bar
  // then says so and offers nothing; the old Planner reads the same rule (oldPlanner tripIsOver).
  const tripOver = OPTION3_UI && tripIsOver(tripDays, clock.date, clock.min);
  // What accepting T's plan for the rest of the trip does (every day it changes, set aside,
  // tight connections), shown before Accept.
  // A preview that fails (no signal, server error, 20 s timeout) says so and can be tried again (27 Nov 2026: the
  // emulator's fault test; it used to spin for ever with Accept greyed out).
  const [previewErr, setPreviewErr] = useState<string | null>(null);
  // Week audit for the Accept preview: wanted places that are nowhere in the week being accepted (only asked while the bar is open).
  const weekMissing = useWeekAudit(ghost ? tripId : null, planner?.run?.id ?? null);
  const [previewTry, setPreviewTry] = useState(0);
  useEffect(() => {
    setPreviewErr(null);
    if (!ghost) { setGhostPreview(null); return; }
    let alive = true;
    // An answer with no preview in it says so and can be tried again (round 9, run 10: the bar kept its spinner for a
    // minute; an empty answer used to leave it spinning for ever).
    applyWeek(tripId, false).then(j => { if (!alive) return; if (j?.result) setGhostPreview(j.result); else setPreviewErr('no answer from T'); })
      .catch((e: any) => { if (alive) setPreviewErr(errText(e)); });
    return () => { alive = false; };
  }, [ghost, tripId, previewTry]);
  // Option 3 (Phil, 28 Nov 2026): the timeline is always T's day merged with yours (T's added stops dashed green, your
  // stops T leaves out faded with where they went); ghost then only opens the Accept bar.
  const merged = OPTION3_UI && !pastDay && !!planner?.best && !(IS_TEST_APP && showStops);
  const ghostRows = useMemo(() => {
    if (!(ghost || merged) || !planner?.best) return null;
    const today3 = tripToday(planTz);
    const say = (c: DayChange | undefined, item: any): string | null | undefined => {
      if (!OPTION3_UI) return undefined;
      if (!c) return null;
      if (c.kind === 'added') { const fd = tripDays.find((d: any) => d.day_number === c.fromDay)?.date; return fd && fd >= today3 ? `T adds this (from ${format(parseISO(fd), 'EEE')})` : 'T adds this'; }
      if (c.kind === 'moved') return c.was ? `T moves it from ${c.was}` : 'T moves it';
      return shownDay?.date ? skipWords(planner, item.id, shownDay.date, today3, item.name) : 'T skips this';
    };
    const byId = new Map(changes.map(c => [c.stop_id, c]));
    const rows: { item: any; tag: GhostTag; k: number }[] = [];
    // The stop page a T card opens (services/openVisit, one rule for every screen; 7 Dec 2026, F1 / F3 / F8): your row of the
    // place on this day, else your row of it not yet over (the one the "(from Thu)" names), else the place on no day; with
    // this day and T's time shown on it. A moved card opens your own row at T's time.
    const aside: any[] = (currentTripData as any)?.aside ?? [];
    const now = { date: today3, min: clock.min };
    const openOf = (c: DayChange, prefer: string) =>
      openVisit({ stopId: c.stop_id, name: c.name }, { date: shownDay?.date ?? null, time: c.now }, tripDays, now, aside, prefer);
    let last = -1;
    shownStops.forEach((s: any, i: number) => {
      const c = byId.get(s.id);
      // a row of your list keeps your own length, the end its stop page and the Stops page show (round 15, N7-1: Moulton
      // read 12:15 PM here, T's stay rounded up to 15 min, and 12:05 PM on its own page); when T's plan stays longer the
      // card says "T stays to 12:15 PM". A row with no length of its own takes T's.
      const at = c?.kind === 'moved' ? { ...s, time_label: c.now } : s;
      const tLen = c?.kind !== 'skipped' ? tStayFor(at, planner.best, planTz) : null;
      const own = Number(s.duration_minutes ?? 0) > 0;
      const stays = c?.kind !== 'skipped' ? tStaysTo(at, planner.best, planTz) : null;
      const item = !own && tLen ? { ...at, duration_minutes: tLen } : stays ? { ...at, t_stays_to: stays } : at;
      const m = labelMinutes(item.time_label);
      const k = i === 0 && m == null ? -1 : i === shownStops.length - 1 && m == null ? 1e5 : m ?? last;
      if (m != null) last = m;
      rows.push({ item, tag: { kind: c ? c.kind : 'same', change: c, say: say(c, item), ...(c?.kind === 'moved' ? { open: openOf(c, s.id) } : {}) }, k });
    });
    for (const c of changes.filter(x => x.kind === 'added')) {
      const open = openOf(c, c.fromStop ?? c.stop_id);
      // the card is drawn from the row its tap opens (N1: it showed Sunday's notes and photos and opened Thursday's row)
      const all = [...tripDays.flatMap((d: any) => d.stops ?? []), ...aside];
      const src = (open ? all.find((x: any) => x.id === open.stopId) : null) ?? all.find((x: any) => x.id === c.stop_id);
      const v = planner.best.visits.find(x => x.stop_id === c.stop_id);
      // T's own stay length on its row (round 12, R3-4: the after-sunset test reads the row's end)
      const tLen = v?.start && v?.end ? Math.round((Date.parse(v.end) - Date.parse(v.start)) / 60000) : null;
      rows.push({ item: { ...(src ?? { id: c.stop_id, name: c.name, shot_type: 'landscape' }), id: c.stop_id, time_label: c.now, ...(tLen && tLen > 0 ? { duration_minutes: tLen } : {}) }, tag: { kind: 'added', change: c, say: say(c, src ?? c), open },
                  k: labelMinutes(c.now) ?? (v ? 0 : 1e4) });
    }
    return rows.sort((a, b) => a.k - b.k);
  }, [ghost, merged, changes, shownStops, planner, currentTripData, planTz, shownDay?.date, Math.floor(clock.min / 5)]);
  // T's plan past sunset on any day Accept would apply (the day bar's own test, every day from now on)
  const acceptDark = useMemo(() => {
    if (!ghost || !planner?.week) return null;
    const pos = new Map<string, any>(tripDays.flatMap((d: any) => d.stops ?? []).map((x: any) => [x.id, x]));
    // "on your list too" where your own rows of that day end after sunset at the same place (round 15, R3-4)
    const mineOn = (date: string) => mineDarkPlaces(tripDays.find((d: any) => d.date === date)?.stops ?? [], l => tripMs(date, labelMinutes(l), planTz));
    return weekDark(planner.week, clock.date, Date.now(), planner.tiers, id => pos.get(id), planTz, mineOn);
  }, [ghost, planner, tripDays, clock.date, planTz]);
  // The trip's clock for Accept's "Wanted, not today" words (TEST app): a visit already over keeps no place (F5).
  const asideLen = useMemo(() => lengthsFrom(tripDays), [tripDays]);
  const { settings: asideSet } = useTripSettings(OPTION3_UI ? tripId : null);
  const asideNailed = useMemo(() => nailedFrom(currentTripData, asideSet), [currentTripData, asideSet]);
  // The shown day's review (services/dayReviewPure): its rated places, what each is marked (the stop's mark, a mark
  // still waiting for signal, or "Missed it" from the review's record), and what the day bar says once the day is over.
  const [doneAsk, setDoneAsk] = useState(false);
  useEffect(() => { setDoneAsk(false); }, [activeDay]);
  // a mark shows on the day of the visit that earned it (bug hunt 2, R2), as on the review
  const reviewMarkOn = useMemo(() => (OPTION3_UI ? reviewMarkDates(asideSet, tripDays, planTz,
    (planner?.week?.days ?? []).flatMap((d: any) => (d.best?.visits ?? []).map((v: any) => ({ name: v.name, date: d.date, start: v.start ?? null })))) : null),
    [asideSet, tripDays, planTz, planner?.week]);
  const reviewCards = useMemo(() => (OPTION3_UI && shownDay ? reviewStops(shownDay, asideSet, reviewMarkOn) : []), [shownDay, asideSet, reviewMarkOn]);
  const shownReview = shownDay?.date ? reviews.byDate.get(shownDay.date) ?? null : null;
  const shownPending = shownDay?.date ? reviews.pendingOn.get(shownDay.date) ?? null : null;
  const reviewMarks = useMemo(() => dayStatuses(reviewCards, shownReview?.items, shownPending), [reviewCards, shownReview, shownPending]);
  const reviewBarNow = useMemo(() => (OPTION3_UI && shownDay?.date ? reviewBar({ date: shownDay.date, today: clock.date, clockOver: todayOver, review: shownReview, counts: reviewSummary(reviewMarks) }) : null),
    [shownDay?.date, clock.date, todayOver, shownReview, reviewMarks]);
  // rows of a place reviewed as missed carry a "Missed" pill (every visit of the place that day)
  const missedIds = useMemo(() => new Set(reviewCards.filter(c => reviewMarks[c.stopId]?.status === 'missed').flatMap(c => c.stopIds)), [reviewCards, reviewMarks]);
  const openReview = useCallback((date: string) => navigation.navigate('DayReview', { tripId, date }), [navigation, tripId]);
  const asideCtx = useMemo<AsideCtx>(() => ({ today: clock.date, min: clock.min, lengthOf: asideLen, nailed: asideNailed }), [clock.date, clock.min, asideLen, asideNailed]);
  const asideCtxRef = useRef(asideCtx);
  asideCtxRef.current = asideCtx;
  const acceptAll = useCallback(async () => {
    setAccepting(true);
    const at = Date.now();
    let moved = false;
    try {
      setAcceptStep({ step: 0, at });
      const pv = await applyWeek(tripId, false);
      if (pv.result?.nothing) throw new Error("T has no plan left to accept for this trip.");
      if (pv.result) setGhostPreview(pv.result);
      setAcceptStep({ step: 1, text: pv.result?.stops_changed != null ? `Moving ${pv.result.stops_changed} stops` : undefined, at });
      let j: { preview_only: boolean; result: any };
      try { j = await applyWeek(tripId, true); }
      catch (e: any) {
        // no answer in time (weak signal): the server may have applied it (bug hunt 2, R6). Ask the server what happened
        // before saying anything: applied -> carry on as accepted; not applied -> "Not applied"; can't tell -> say so.
        if (!/no answer from t/i.test(String(e?.message ?? e))) throw e;
        setAcceptStep({ step: 1, text: 'No answer in time: it may have applied. Checking…', at });
        let did: boolean | null = null;
        for (let i = 0; i < 3 && did !== true; i++) {
          await new Promise(res => setTimeout(res, 4000));
          const r = await weekAppliedSince(tripId, at);
          if (r !== null) did = r;
        }
        if (did === null) {
          loadTrip(tripId);
          throw Object.assign(new Error('No answer from T in time, and no signal to check. It may have applied: the trip reloads when there is signal.'), { unsure: true });
        }
        if (!did) throw new Error('No answer from T in time, and the trip did not change on the server. Try again.');
        j = { preview_only: false, result: pv.result };   // applied: the preview's own counts stand for it
      }
      if (j.preview_only) throw new Error('This trip is preview only.');
      if (j.result?.nothing) throw new Error("T has no plan left to accept for this trip.");
      moved = true;
      setAcceptStep({ step: 2, at });
      // The new times on screen as soon as the trip's itinerary is read again (loadTrip goes on with the slower parts,
      // weather and the offline copy, after that); at most 30 s, then the screen carries on as it is.
      const before = useTripStore.getState().currentTripData;
      await Promise.race([
        loadTrip(tripId),
        new Promise<void>(res => {
          const t0 = Date.now();
          const tick = () => { const d = useTripStore.getState().currentTripData; if ((d && d !== before && d.trip?.id === tripId) || Date.now() - t0 > 30000) res(); else setTimeout(tick, 250); };
          tick();
        }),
      ]);
      setGhost(false);
      const n = j.result?.stops_changed ?? 0;
      setAcceptStep({ step: 3, text: `Done · ${n} stop${n === 1 ? '' : 's'} changed`, at });
      Alert.alert('Plan accepted', acceptedText(j.result, OPTION3_UI, asideCtxRef.current));
    } catch (e: any) {
      const words = String(e?.message ?? e);
      setAcceptStep(a => ({ step: a?.step ?? 0, error: words, at }));
      if (moved) loadTrip(tripId);   // applied on the server: show it even if the reload above failed
      Alert.alert(e?.unsure ? 'Not sure it applied' : 'Not applied', words);
    }
    setAccepting(false);
  }, [tripId]);

  const goToDay = useCallback((index: number) => {
    setShowStops(false);
    setActiveDay(index);
    setCurrentDay(index);
    tabScrollRef.current?.scrollTo({ x: Math.max(0, (index + (IS_TEST_APP ? 1 : 0)) * 72 - 100), animated: true });
  }, []);
  const stopsOn = IS_TEST_APP && showStops;

  // Live trip (Phil, 10 Nov 2026): the trip opens on today's day (in the trip's time zone), and
  // jumps to it again when a new day starts while the page stays open. Once Phil picks another
  // day himself it stays there until the date changes.
  const tripTz: string | undefined = currentTripData?.trip?.timezone ?? undefined;
  const todayDate = tripToday(tripTz);
  const todayIndex = tripDays.findIndex((d: any) => d.date === todayDate);
  const jumpedFor = useRef<string | null>(null);
  useFocusEffect(useCallback(() => {
    if (todayIndex < 0) return;
    const key = `${tripId}:${todayDate}`;
    if (jumpedFor.current === key) return;
    jumpedFor.current = key;
    const t = setTimeout(() => goToDay(todayIndex), 50);  // after the tab bar has laid out
    return () => clearTimeout(t);
  }, [tripId, todayDate, todayIndex, goToDay]));

  // Wanted, not today (TEST app, Phil 5 Dec 2026): rated stops an Accept took off their day, listed faded at the bottom of
  // today's page (before the trip: its first day; after it: nowhere). Each with the day T left it off when this phone saw
  // it there, and its best day in T's plans (the Stops page's own rule: forecast days only).
  const wantedOn = OPTION3_UI ? wantedDayId(tripDays, clock.date) : null;
  const wanted = useWanted(tripId, currentTripData, clock.date, OPTION3_UI, clock.min);
  const wantedRows = useMemo(() => {
    if (!wantedOn || !wanted.length) return [];
    return wanted.map(w => {
      const k = placeNameKey(w.stop.name);
      const ids = [w.stop.id, ...tripDays.flatMap((d: any) => d.stops ?? []).filter((x: any) => placeNameKey(x.name) === k).map((x: any) => x.id)];
      const top = bestDayRead(planner?.week ?? null, ids, clock.date, new Date()).top;
      const pct = top ? Math.round((top.visit.p_good ?? 0) * 100) : null;
      const line = wantedLine(w.leftDate, top && pct != null ? { date: top.date, pct } : null);
      // the stop page opens on its best day at T's time there (F7, 7 Dec 2026: it opened on no day, no T card strip)
      const open = openVisit({ stopId: w.stop.id, name: w.stop.name }, top ? { date: top.date, time: top.visit.start ? clock12(top.visit.start, planTz) : null } : null,
        tripDays, { date: clock.date, min: clock.min }, (currentTripData as any)?.aside ?? [], w.stop.id);
      return { ...w, ...line, pct, open };
    });
  }, [wantedOn, wanted, tripDays, planner, clock.date, currentTripData, planTz]);
  const wantedHere = !stopsOn && !!shownDay?.id && shownDay.id === wantedOn && wantedRows.length > 0;

  // Option 3: a stop page's days row opens this page on that day (route param date).
  useEffect(() => {
    if (!jumpDate) return;
    const i = tripDays.findIndex((d: any) => d.date === jumpDate);
    if (i >= 0) { goToDay(i); navigation.setParams({ date: undefined }); }
  }, [jumpDate, currentTripData, goToDay]);
  const [menu, setMenu] = useState(false);
  const [markFor, setMarkFor] = useState<MarkTarget | null>(null);
  // A re-plan also refreshes every stop's weather on the server (Phil, 29 Nov 2026: a stop said "Updated 11h ago" after
  // a re-plan): when T's plan lands, read the trip again (stops and their weather) now and once more a minute later.
  useEffect(() => {
    let t: ReturnType<typeof setTimeout> | null = null;
    const off = onPlanLanded(() => {
      if (useTripStore.getState().currentTripId !== tripId) return;
      loadTrip(tripId);
      if (t) clearTimeout(t);
      t = setTimeout(() => { if (useTripStore.getState().currentTripId === tripId) loadTrip(tripId); }, 60_000);
    });
    return () => { off(); if (t) clearTimeout(t); };
  }, [tripId]);
  // What the cameras see now, today only (round 10, R3-2): said beside the forecast where their majority reads against it.
  const camToday = OPTION3_UI && !!shownDay?.date && shownDay.date === clock.date && !pastDay;
  // T's own camera vote (parity Q-11: t_cameras_now = t_truth, cameras + airport); the trip's cameras within 50 km only when
  // T's vote cannot be read at all, and the line then says so
  const tVote = useTCamerasNow(camToday ? tripId : null);
  const tripCams = useTripCamerasNow(camToday && tVote.failed ? tripId : null);
  const camNow = !camToday ? null : tVote.failed
    ? camerasNow(tripCams, Date.now(), CAM_NOW_MIN, 'Cameras near the trip now') : tVoteNow(tVote.vote, Date.now());
  const dayDrives = useDayDrives(OPTION3_UI ? tripId : null, shownDay?.date, shownStops.map((x: any) => x.id));
  const { count: placeCount } = useTripPlaces(OPTION3_UI ? tripId : null, currentTripData);
  const tiles = useMemo(() => weekTiles(planner?.week ?? null, tripDays, id => planner?.tiers.get(id) ?? null, todayDate, planTz, todayOver, clock.min,
    { nailed: planner?.nailed ?? null, nowMs: Date.now() }),
    [planner?.week, planner?.tiers, planner?.nailed, currentTripData, todayDate, planTz, todayOver, clock.min]);
  // Every day from today on already matches T's plan (Phil, 28 Nov 2026: "If I used the latest of Ts plan, don't let me
  // click 'use ts plan' if it's just the same thing again"): no stop in or out, no time moved, on any day ahead.
  // The Re-plan bar's "T planned ..." is T's newest plan of the trip, not the open day's (Phil, 28 Nov 2026: after an
  // evening re-plan only the later days change, and the bar still showed today's 1:49 PM plan).
  const newestRun = useMemo(() => {
    let best = planner?.run ?? null;
    for (const d of planner?.week?.days ?? []) if (d.run && (!best || d.run.created_at > best.created_at)) best = d.run;
    return best;
  }, [planner?.run, planner?.week]);
  // The open day's number and its week tile are ONE number (parity Q-03, 2 Dec 2026): plannerWords planTen on T's plan by
  // the opened day's rules (visits still ahead, each place once, nailed left out, your card's number where T's visit is
  // your row), in dayScore and weekTiles alike, so a tile never changes when it is tapped.
  const scoreShown = score;
  const tilesShown = tiles;
  const weekSame = useMemo(() => {
    const ahead = [...tiles.values()].filter(t => !t.past && t.planned);
    // a place left out whose row is under way counts on the tile but Accept cannot change it (round 15, N7-4)
    return ahead.length > 0 && ahead.every(t => t.changes - (t.fixed ?? 0) <= 0 && !t.moves);
  }, [tiles]);
  // The last trip day T planned on a real forecast (the rest are typical light): "forecast to Mon".
  // Round 12 (T16: "forecast to Thu" was a guess for a reader): "forecast reaches Thu", or "forecast covers every day left"
  // when it reaches the trip's last day.
  // Only days still ahead count (sweep 2, A-1: on the last evening, today alone read "covers every day left").
  const forecastTo = useMemo(() => {
    if (tripOver) return null;
    const ds = (planner?.week?.days ?? []).filter(d => (todayOver ? d.date > todayDate : d.date >= todayDate) && d.run && !isLightOnly(d.run)).map(d => d.date).sort();
    if (!ds.length) return null;
    const last = ds[ds.length - 1];
    const lastTrip = tripDays.map((d: any) => d.date).filter(Boolean).sort().pop();
    return lastTrip && last >= lastTrip ? 'covers every day left' : `reaches ${format(parseISO(last), 'EEE')}`;
  }, [planner?.week, todayDate, tripDays, todayOver, tripOver]);
  // The Re-plan the review's Save started, as the Re-plan bar sees it (the shared stores: today's part, then the later
  // days' draft): the reviewed bar says "T is re-planning ..." until both are over, never "T re-planned" while the later
  // days are still being planned (batch 7 Dec 2026).
  const reviewPlanning = usePlanningStatus(OPTION3_UI ? tripId : null);
  // a streak on the range (Phil, 17 Dec 2026, #49): today only, on the day card and the stops still ahead; display only
  const streakAll = useStreak(OPTION3_UI ? tripId : null);
  const reviewNow = useReplanNow(OPTION3_UI ? tripId : null);
  // Under "<Weekday> reviewed": T's re-plan from the marks, then where a missed place went ("... is back on Tue").
  const reviewLine = useMemo(() => {
    if (reviewBarNow?.kind !== 'reviewed' || !shownDay?.date) return null;
    // "T re-planned Mon–Thu" goes by the plan of the last later day, not T's newest plan of the trip: a Save made while
    // today still has stops re-plans today first, and that plan (ready in ~20 s) read "T re-planned Mon–Thu" a minute
    // before the later days were planned (emulator, 6 Dec 2026).
    const lastLater = (planner?.week?.days ?? []).filter((d: any) => d.date > shownDay.date && d.run).sort((x: any, y: any) => x.date.localeCompare(y.date)).pop();
    const rpAt = shownReview?.replan?.at ? Date.parse(shownReview.replan.at) : NaN;
    // only the Save's own Re-plan (a later tap of the Re-plan bar does not turn an old review's line back to "re-planning")
    const recent = Number.isFinite(rpAt) && Date.now() - rpAt < 15 * 60_000;
    const ps = reviewPlanning.kind === 'running' ? reviewPlanning.status : null;
    const psActive = !!ps && (ps.status === 'queued' || ps.status === 'running');
    const last = lastPlanningStatus(tripId);
    const failed = !!last && last.status === 'error' && Number.isFinite(rpAt) && Date.parse(last.updated_at ?? last.made ?? '') >= rpAt - 5000;
    const line = replanLine({ replan: shownReview?.replan ?? null, newestPlanAt: lastLater?.run?.created_at ?? null, nowMs: Date.now(),
      range: laterDays(tripDays.map((d: any) => d.date), shownDay.date),
      planning: recent ? { running: reviewNow.phase === 'running' || reviewPlanning.kind === 'running', forecast: reviewPlanning.kind === 'running' && !!reviewPlanning.forecast,
        done: psActive ? ps!.night : undefined, total: psActive ? ps!.nights : undefined, failed } : null });
    if (!line || !line.startsWith('T re-planned')) return line;
    const back = backOnLine(reviewCards.filter(c => reviewMarks[c.stopId]?.status === 'missed').map(c => c.name),
      (planner?.week?.days ?? []).map((d: any) => ({ date: d.date, names: (d.best?.visits ?? []).map((v: any) => v.name) })), shownDay.date);
    return back ? `${line} · ${back}` : line;
  }, [reviewBarNow, shownDay?.date, shownReview, tripDays, reviewCards, reviewMarks, planner?.week, clock.min, reviewPlanning, reviewNow.phase, tripId]);
  const places3 = useMemo(() => {
    const names = new Set<string>();
    for (const d of tripDays) for (const st of d.stops ?? []) if (planner?.tiers.has(st.id) && !st.time_locked) names.add(st.name);
    return [...names].sort();
  }, [currentTripData, planner]);

  const cycleDayStatus = useCallback(async (dayId: string, checked: boolean, review: boolean) => {
    // Cycle: off → green → yellow → off
    let newChecked = false;
    let newReview = false;
    if (!checked && !review) {
      newChecked = true; // → green
    } else if (checked && !review) {
      newReview = true; // → yellow
    }
    // else yellow → off (both false)

    useTripStore.setState((state) => {
      if (!state.currentTripData) return state;
      return {
        currentTripData: {
          ...state.currentTripData,
          days: state.currentTripData.days.map((d: any) =>
            d.id === dayId ? { ...d, checked: newChecked, review: newReview } : d
          ),
        },
      };
    });
    // Saved after the screen changes; if the save fails, put the old status back.
    const { error } = await supabase.from('days').update({ checked: newChecked, review: newReview }).eq('id', dayId);
    if (error) {
      useTripStore.setState((state) => state.currentTripData ? {
        currentTripData: {
          ...state.currentTripData,
          days: state.currentTripData.days.map((d: any) => (d.id === dayId ? { ...d, checked, review } : d)),
        },
      } : state);
      Alert.alert('Not saved', "Couldn't change the day's status. Check your connection and try again.");
    }
  }, []);

  const recalcDriveTimes = useCallback(async () => {
    Alert.alert(
      'Recalculate Schedule',
      'Update drive times from Google Maps, then re-time each stop to match. Flights and other fixed stops keep their times.',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Recalculate',
          onPress: async () => {
            setRecalculating(true);
            try {
              const drive = await calculateDriveTimesForTrip(tripId);
              const times = await recalculateTimeLabels(tripId);
              Alert.alert(
                'Done',
                `Updated ${drive.updated} drive times and ${times.stopsUpdated} stop times across ${times.daysProcessed} days.`
              );
              loadTrip(tripId); // Refresh data
            } catch (e) {
              Alert.alert('Error', 'Failed to recalculate schedule.');
            } finally {
              setRecalculating(false);
            }
          }
        }
      ]
    );
  }, [tripId]);

  // Pull weather for the whole trip (week-view action).
  const updateTripWeather = useCallback(async () => {
    Alert.alert(
      'Update Trip Weather',
      'Pull the latest forecast for every stop. Days over ~16 days out get a near-date preview.',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Update All',
          onPress: async () => {
            setWeatherUpdating(true);
            setWeatherProgress({ done: 0, total: 0 });
            try {
              const res = await pullWeatherForTrip(tripId, (done, total) =>
                setWeatherProgress({ done, total })
              );
              const d = useTripStore.getState().currentTripData?.days[activeDay];
              if (d) await loadTrip(tripId); // re-fold fresh weather into trip data

              // Pulling and SAVING are different things, and the difference is
              // invisible until the app is closed — the screen shows fresh data
              // either way, then replays the old copy on reopen. So the alert
              // reports the write, not just the pull.
              const st = await getCacheStatus();
              const saved = st?.ok
                ? `Offline copy saved (${st.wroteDays}/${st.totalDays} days, ${st.kb} kB).`
                : st
                  ? `OFFLINE COPY NOT SAVED — ${st.wroteDays}/${st.totalDays} days wrote, `
                    + `wanted ${st.kb} kB.\n${st.storageKb != null ? `AsyncStorage ${st.storageKb} kB` : ''}${st.fileKb != null ? `, files ${st.fileKb} kB` : ''}`
                    + `${st.biggest ? `, biggest ${st.biggest}` : ''}.`
                    + `\n${st.error ?? 'no error reported'}`
                  : 'Offline copy: no result recorded.';
              const spend = PLANNER_ON ? await fetchClaudeSpend().catch(() => null) : null;
              Alert.alert(
                'Weather Updated',
                `Pulled ${res.ok} of ${res.days} days${res.failed ? ` (${res.failed} failed)` : ''}.`
                + `\n\n${saved}`
                + (spend ? `\n\n${spendLine(spend)}` : '')
              );
            } catch (e) {
              Alert.alert('Error', 'Failed to update trip weather.');
            } finally {
              setWeatherUpdating(false);
              setWeatherProgress(null);
            }
          },
        },
      ]
    );
  }, [tripId, activeDay]);

  // Delete the day on screen. Checks the server first: a day whose stops
  // still carry photos is refused, because deleting the stops would delete
  // the photos with them.
  const confirmDeleteDay = useCallback(async () => {
    // Never another trip's day, whatever is in memory.
    const held = useTripStore.getState().currentTripData;
    const all = held && held.trip?.id === tripId ? held.days ?? [] : [];
    const d = all[activeDay];
    if (!d) return;
    let chk;
    try {
      chk = await checkDayForDelete(d.id);
    } catch {
      Alert.alert('Offline', 'Deleting a day needs a connection. Try again when you are online.');
      return;
    }
    if (chk.photos > 0) {
      Alert.alert(
        'Can’t delete this day yet',
        `Day ${d.day_number} has ${chk.photos} photo${chk.photos === 1 ? '' : 's'} on its stops. `
        + 'Move those stops to another day first.'
      );
      return;
    }
    const extras = [
      chk.sunPairs ? `${chk.sunPairs} sun/moon pin link${chk.sunPairs === 1 ? '' : 's'}` : null,
      chk.exposures ? `${chk.exposures} exposure${chk.exposures === 1 ? '' : 's'} will be kept but unlinked` : null,
    ].filter(Boolean).join(', ');
    Alert.alert(
      `Delete Day ${d.day_number}?`,
      `“${d.title}”\n\nRemoves the day and its ${chk.stops} stop${chk.stops === 1 ? '' : 's'} with their weather`
      + (extras ? ` (also ${extras})` : '')
      + '. Later days move up one number. This can’t be undone.',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Delete',
          style: 'destructive',
          onPress: async () => {
            setDeletingDay(true);
            try {
              await deleteDay(d.id, tripId);
              const next = Math.max(0, Math.min(activeDay, all.length - 2));
              setActiveDay(next);
              setCurrentDay(next);
              await loadTrip(tripId);
            } catch (e: any) {
              Alert.alert('Not deleted', String(e?.message ?? e));
            } finally {
              setDeletingDay(false);
            }
          },
        },
      ]
    );
  }, [activeDay, tripId]);

  // Weather now travels inside the trip data (folded in at load, cached with
  // it), so read it straight off the active day's stops — synchronous and
  // offline-safe, with no separate fetch to race or blank out.
  useEffect(() => {
    const d = tripDays[activeDay];
    const m: Record<string, WeatherRow> = {};
    if (d) for (const s of (d.stops || [])) if (s.weather) m[s.id] = s.weather as WeatherRow;
    setDayWeather(m);
  }, [activeDay, currentTripData]);

  if (!currentTripData) {
    // A trip never opened with signal has no saved copy: once its read fails, say so (offline sweep 2, Dec 2026: an
    // endless spinner with no words).
    if (loadFailedFor === tripId) {
      return (
        <SafeAreaView style={styles.loading} edges={['top', 'bottom']}>
          <View style={styles.noCopy}>
            <Ionicons name="cloud-offline-outline" size={32} color={colors.textSecondary} />
            <Text style={styles.noCopyText} accessibilityLabel="Trip not saved on this phone">
              No signal, and this trip hasn't been opened with signal yet. Open it once with signal to keep it on the phone.
            </Text>
            <TouchableOpacity style={styles.noCopyBtn} onPress={() => { loadedAt.current = Date.now(); loadTrip(tripId); }}
              accessibilityRole="button" accessibilityLabel="Try again">
              <Text style={styles.noCopyBtnText}>Try again</Text>
            </TouchableOpacity>
            <TouchableOpacity onPress={() => navigation.goBack()} accessibilityRole="button" accessibilityLabel="Back to trips">
              <Text style={styles.noCopyBack}>Back</Text>
            </TouchableOpacity>
          </View>
        </SafeAreaView>
      );
    }
    return (
      <View style={styles.loading}>
        <ActivityIndicator color={colors.accent} size="large" />
      </View>
    );
  }

  const { trip } = currentTripData;
  const days = tripDays;
  const day = days[activeDay];
  const stops = day?.stops || [];
  // Today only: where "now" (trip time) falls among the rows, and which rows are over.
  const nowRows: any[] = ghostRows ? ghostRows.map(r => r.item) : stops;
  const nowAt = OPTION3_UI && !stopsOn && !!day?.date && day.date === clock.date ? nowPlace(nowRows, clock.min, labelMinutes) : null;
  // "Done for today" under today's last stop, while today is not over and not shown as T's plan to accept (the Accept
  // bar open). Not `!ghostRows`: on this look the timeline is always T's day merged with yours, so ghostRows is set on
  // every day T has a plan for, and the link never showed (emulator, 6 Dec 2026).
  const doneLink = OPTION3_UI && !stopsOn && !ghost && !!day?.date && day.date === clock.date && !pastDay && reviewCards.length > 0;
  // Rows that overlap in time (T1), and each row's drive from the row above it in clock order (T15).
  // On the merged timeline only rows of the same list (yours, or T's) are checked against each other (NEW-1, round 5).
  const rowKinds = ghostRows ? ghostRows.map(r => ({ kind: r.tag.kind, mineTime: r.tag.change?.was ?? null })) : null;
  const overlaps = overlapsByList(nowRows, rowKinds, labelMinutes);
  const storedStops: any[] = currentTripData.days?.[activeDay]?.stops ?? [];
  const storedSame = storedStops.length === stops.length && storedStops.every((x: any, i: number) => x.id === stops[i]?.id);
  const storedPrev = new Map<string, any>(storedSame ? storedStops.map((x: any, i: number) => [x.id, storedStops[i - 1] ?? null]) : []);
  // A drive line runs from the row above on the same shown list, never to or from a faded row (round 9, the rule of the
  // overlap marks: dayOrder drivePrev / shownList).
  const prevOf = drivePrev(nowRows.length, rowKinds);
  const driveOf = (i: number) => prevOf[i] >= 0 ? driveBetween(nowRows[prevOf[i]], nowRows[i], storedPrev.get(nowRows[i]?.id) ?? null, dayDrives, labelMinutes, OPTION3_UI) : null;
  // The day's cards as shown (time and the CHANCE each shows): the day weather's Morning / Afternoon words read off them,
  // the same count against the same number (round 10, T10; DayWeatherOverview skyParts).
  const skyCards: SkyCard[] = (!planner?.run || isLightOnly(planner.run) || pastDay) ? [] : nowRows.flatMap((r: any, i: number) => {
    if (!r?.shot_type || r.shot_type === 'logistics' || !planner.tiers.get(r.id) || rowKinds?.[i]?.kind === 'skipped' || nowAt?.passed[i]) return [];
    if (planner.nailed?.has(r.id) || planner.cloudOk?.has(r.id)) return [];
    const h = stopHint(r.id, planner, r.name, r.time_label);
    const at = tripMs(day?.date, labelMinutes(r.time_label), planTz);
    return h && !h.done && !h.dark && at != null ? [{ at, pct: Math.round(h.p * 100) }] : [];
  });
  // The forecast for this hour (the day's sky slot nearest now) against the cameras: the day weather says what they see.
  const skyNowPct = (() => {
    if (!camNow || !planner?.sky?.slots?.length) return null;
    let best: { out: number } | null = null, gap = 31 * 60_000;
    for (const x of planner.sky.slots) { const d = Math.abs(Date.parse(x.t) - Date.now()); if (d < gap) { gap = d; best = x; } }
    return best ? best.out : null;
  })();
  const camLine = camNow && camerasDisagree(camNow, skyNowPct) ? camNowText(camNow) : null;
  // How many visits of a place the trip has (a mark follows the place to all of them: the hold bubble says so, A-8).
  const visitsOf = (name: string | null | undefined): number => {
    const k = String(name ?? '').trim().toLowerCase();
    return k ? tripDays.reduce((n: number, d: any) => n + (d.stops ?? []).filter((x: any) => String(x.name ?? '').trim().toLowerCase() === k).length, 0) : 1;
  };
  // Press and hold (T12): a stop's mark only once its time has come (trip time); before that the bubble says so.
  const notYet = (item: any): string | null => {
    if (!day?.date || pastDay || day.date < clock.date) return null;
    const m = labelMinutes(item.time_label);
    if (day.date === clock.date && (m == null || m <= clock.min)) return null;
    return `${day.date === clock.date ? 'today' : format(parseISO(day.date), 'EEE d MMM')}${item.time_label ? ` at ${item.time_label}` : ''}`;
  };

  return (
    // Bottom edge too (T18): the timeline no longer runs under the phone's own Back / Home buttons.
    <SafeAreaView style={styles.container} edges={['top', 'bottom']}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => navigation.goBack()} style={styles.backBtn}>
          <Ionicons name="chevron-back" size={22} color={colors.textPrimary} />
        </TouchableOpacity>
        <View style={styles.headerCenter}>
          <Text style={styles.tripTitle}>{trip.title}</Text>
          <Text style={styles.tripDates}>
            {trip.start_date ? format(parseISO(trip.start_date), trip.end_date && String(trip.start_date).slice(0, 4) !== String(trip.end_date).slice(0, 4) ? 'MMM d, yyyy' : 'MMM d') : ''} —{' '}
            {trip.end_date ? format(parseISO(trip.end_date), 'MMM d, yyyy') : ''}
          </Text>
        </View>
        {isSyncing && <ActivityIndicator color={colors.accentDim} size="small" />}
        {/* The weather button is gone on the new look (Phil, 29 Nov 2026: "Remove it, Re-plan does everything"): a Re-plan
            pulls T's forecast and every stop's weather together. */}
        {!OPTION3_UI && (
        <TouchableOpacity onPress={updateTripWeather} disabled={weatherUpdating} style={styles.headerBtn}>
          {weatherUpdating
            ? (weatherProgress && weatherProgress.total > 0
                ? <Text style={styles.wxProgress}>{weatherProgress.done}/{weatherProgress.total}</Text>
                : <ActivityIndicator color={colors.textSecondary} size="small" />)
            : <Ionicons name="partly-sunny-outline" size={20} color={colors.textSecondary} />}
        </TouchableOpacity>
        )}
        <TouchableOpacity onPress={recalcDriveTimes} disabled={recalculating}>
          <Ionicons name="time-outline" size={20} color={recalculating ? colors.textTertiary : colors.textSecondary} />
        </TouchableOpacity>
        {PLANNER_ON && (
          <TouchableOpacity onPress={() => navigation.navigate('Feeds', { tripId })} style={styles.plannerBtn}
            accessibilityLabel="Open the live feeds">
            <Ionicons name="videocam-outline" size={18} color={colors.textPrimary} />
          </TouchableOpacity>
        )}
        {OPTION3_UI && tPlans && (
          <TouchableOpacity onPress={() => navigation.navigate('WeatherGrid', { tripId })} style={styles.plannerBtn}
            accessibilityLabel="Weather grid">
            <Ionicons name="partly-sunny-outline" size={18} color={colors.textPrimary} />
          </TouchableOpacity>
        )}
        {PLANNER_ON && !OPTION3_UI && (
          <TouchableOpacity onPress={() => navigation.navigate('Planner', { tripId })} style={styles.plannerBtn}
            accessibilityLabel="Open the Planner">
            <Ionicons name="sparkles-outline" size={18} color={colors.textPrimary} />
            {/* No new-plan dot (Phil, 29 Nov 2026: "Why is this showing me a notification"): T re-plans on its own 5x a day. */}
            {briefNew && !OPTION3_UI ? <View style={styles.plannerDot} /> : null}
          </TouchableOpacity>
        )}
        {OPTION3_UI && (
          <TouchableOpacity onPress={() => setMenu(true)} style={styles.plannerBtn} accessibilityLabel="Trip menu">
            <Ionicons name="ellipsis-horizontal" size={18} color={colors.textPrimary} />
            {/* No new-plan dot (Phil, 29 Nov 2026: "Why is this showing me a notification"): T re-plans on its own 5x a day. */}
            {briefNew && !OPTION3_UI ? <View style={styles.plannerDot} /> : null}
          </TouchableOpacity>
        )}
      </View>
      {OPTION3_UI ? (
        <TripMenu visible={menu} onClose={() => setMenu(false)} tripId={tripId} tripTitle={trip.title} tripTz={trip.timezone}
          // the day open on this page (F9, 7 Dec 2026: it opened on the next day ahead)
          onOpenPlanner={() => navigation.navigate('Planner', { tripId, ...(shownDay?.date ? { date: shownDay.date } : {}) })} />
      ) : null}

      {OPTION3_UI ? <ReplanFromNowBar tripId={tripId} tripTitle={trip.title} run={newestRun} tz={planTz} forecastTo={forecastTo} nowLabel={clock.label !== clockAt(new Date()) ? clock.label : null} over={tripOver} />
        : PLANNER_ON ? <PlanningStrip tripId={tripId} onView={() => navigation.navigate('Planner', { tripId, tab: 'plans', date: day?.date })} /> : null}

      <View style={styles.tabBarWrapper}>
        <ScrollView
          ref={tabScrollRef}
          horizontal
          showsHorizontalScrollIndicator={false}
          bounces={false}
          overScrollMode="never"
          contentContainerStyle={styles.tabBarContent}
        >
          {OPTION3_UI ? (
            <WeekStrip days={days} tiles={tilesShown} activeIndex={activeDay} allOn={stopsOn} allCount={placeCount} todayIndex={todayIndex}
              onDay={goToDay} onAll={() => { setShowStops(true); setGhost(false); setPop(null); }}
              onLongDay={(d: any) => cycleDayStatus(d.id, d.checked, d.review)} />
          ) : null}
          {OPTION3_UI ? null : IS_TEST_APP ? (
            <StopsTab tripId={tripId} tripData={currentTripData} active={stopsOn} styles={styles}
              onPress={() => { setShowStops(true); setGhost(false); setPop(null); }} />
          ) : null}
          {OPTION3_UI ? null : days.map((d: any, index: number) => {
            const isActive = !stopsOn && index === activeDay;
            const isToday = index === todayIndex;
            return (
              <TouchableOpacity
                key={d.id}
                style={[styles.tab, isToday && styles.tabToday, isActive && styles.tabActive, isActive && isToday && styles.tabTodayActive]}
                onPress={() => goToDay(index)}
                onLongPress={() => cycleDayStatus(d.id, d.checked, d.review)}
              >
                <Text style={[styles.tabDayNum, isActive && styles.tabDayNumActive]}>
                  {`Day ${d.day_number}`}
                </Text>
                <Text style={[styles.tabDate, isActive && styles.tabDateActive]}>
                  {d.date ? format(parseISO(d.date), 'MMM d') : ''}
                </Text>
                {isToday ? <Text style={styles.tabTodayText}>TODAY</Text> : null}
                {d.checked && <View style={styles.checkedDot} />}
                {d.review && <View style={styles.reviewDot} />}
              </TouchableOpacity>
            );
          })}
        </ScrollView>
      </View>

      {stopsOn ? (
        <StopsView tripId={tripId} tripData={currentTripData} bottomPad={0}
          bestOf={OPTION3_UI ? (p => bestDayLine(planner, p.stopIds, todayDate)) : undefined}
          onOpen={p => {
            // F2 (7 Dec 2026): the place's next visit not yet over, on its best day ahead when it has one (the card's
            // "Best: Thu"), with that day on the page; it used to open the first visit in trip order, usually over
            const top = bestDayRead(planner?.week ?? null, p.stopIds, todayDate, new Date()).top;
            const o = openVisit({ stopId: p.stopId, name: p.name }, top ? { date: top.date, time: top.visit.start ? clock12(top.visit.start, planTz) : null } : null,
              tripDays, { date: clock.date, min: clock.min }, (currentTripData as any)?.aside ?? []);
            if (o) navigation.navigate('StopDetail', { stopId: o.stopId, dayId: o.dayId, ...(o.viewDate ? { viewDate: o.viewDate } : {}), ...(o.tTime ? { tTime: o.tTime } : {}) });
            else navigation.navigate('StopDetail', { stopId: p.stopId, dayId: p.dayId || null });
          }} />
      ) : null}

      {!stopsOn && day && (
        <View style={styles.dayHeader}>
          <View style={styles.dayHeaderLeft}>
            {OPTION3_UI && day.date ? (
              // The day's own stops under its date (T2, 1 Dec 2026: stored titles named stops no longer on the day,
              // "Taggart Lake · Taggart Lake sunrise" over Cunningham, Teton Point, Snake River, Jenny Lake). The stored
              // title is left as it is (delete-day still names it).
              <>
                <Text style={styles.dayTitle}>{format(parseISO(day.date), 'EEEE d MMMM')}</Text>
                {dayStopsLine(stops) ? <Text style={styles.daySub} numberOfLines={4}>{dayStopsLine(stops)}</Text> : null}
              </>
            ) : (
              <>
                <Text style={styles.dayTitle}>{day.title}</Text>
                {day.subtitle && <Text style={styles.daySub}>{day.subtitle}</Text>}
              </>
            )}
          </View>
          <TouchableOpacity
            style={styles.deleteDayBtn}
            onPress={confirmDeleteDay}
            disabled={deletingDay}
            accessibilityLabel={`Delete day ${day.day_number}`}
          >
            {deletingDay
              ? <ActivityIndicator color={colors.textTertiary} size="small" />
              : <Ionicons name="trash-outline" size={16} color={colors.textTertiary} />}
          </TouchableOpacity>
          <TouchableOpacity
            style={styles.mapBtn}
            onPress={() => navigation.navigate('Day', { tripId, dayIndex: activeDay })}
          >
            <Ionicons name="map-outline" size={15} color={colors.textPrimary} />
            <Text style={styles.mapBtnText}>MAP</Text>
          </TouchableOpacity>
        </View>
      )}

      {/* Real app: the day weather stays above the stops. TEST app (Phil, 1 Nov 2026: "crowded, I
          can't see the timeline"): it and the T card scroll away with the timeline instead. */}
      {PLANNER_ON || stopsOn ? null : <DayWeatherOverview rows={Object.values(dayWeather)} dayDate={day?.date} />}

      {/* TEST (mockup E5): the timeline shows each drive, so no totals row. */}
      {PLANNER_ON || stopsOn ? null : <DaySummary stops={stops} />}

      {stopsOn ? null : <FlatList
        data={ghostRows ? ghostRows.map(r => r.item) : stops}
        keyExtractor={(item: any) => item.id}
        showsVerticalScrollIndicator={false}
        // Tell T's sheet opens from the day card in this list's header: without this, a tap on its Send or quick
        // buttons while the keyboard is up only closes the keyboard (emulator test, 11 Nov 2026).
        keyboardShouldPersistTaps="handled"
        ListHeaderComponent={OPTION3_UI ? (
          <View style={styles.listHead}>
            {day?.date ? (
              <DayBar tripId={tripId} date={day.date} planner={planner} score={scoreShown} past={pastDay} places={places3}
                details={score?.reasons ?? []} days={days} weekSame={weekSame} earlier={earlier} newestAt={newestRun?.created_at ?? null} onUse={() => { setPop(null); setGhost(true); }}
                dayReview={reviewBarNow} reviewLine={reviewLine} onReview={() => openReview(day.date)}
                streak={streakAll && day.date === clock.date && !pastDay ? streakAll : null}
                onNotDone={() => { saveDayReview(tripId, day.date, { done: false }).catch(() => {}); }}
                weather={<TDayWeather stops={stops} weather={dayWeather} sky={planner?.sky ?? null} tz={planTz} cards={skyCards} camLine={camLine} />} />
            ) : null}
          </View>
        ) : PLANNER_ON ? (
          <View style={styles.listHead}>
            <DayWeatherOverview rows={Object.values(dayWeather)} dayDate={day?.date} />
            {day?.date ? (
              <DayScoreCard tripId={tripId} date={day.date} planner={planner} score={score}
                past={pastDay} onShowChanges={() => { setPop(null); setGhost(true); }} />
            ) : null}
          </View>
        ) : undefined}
        contentContainerStyle={[styles.stopList, ghostRows && (ghost || !OPTION3_UI) ? { paddingBottom: ghostDetails ? 260 : 130 } : null]}
        ListFooterComponent={(nowAt && nowAt.index < 0 && nowRows.length) || wantedHere || doneLink ? (
          <View>
            {nowAt && nowAt.index < 0 && nowRows.length ? <NowLine label={clock.label} /> : null}
            {/* End-of-day review: today can be called done before its last stop ends (a tap asks once, then opens the review) */}
            {doneLink && day?.date ? (
              doneAsk ? (
                <View style={styles.doneRow}>
                  <Text style={styles.doneAsk}>Done shooting today?</Text>
                  <TouchableOpacity hitSlop={{ top: 10, bottom: 10, left: 8, right: 8 }} accessibilityRole="button" accessibilityLabel="Yes, done for today"
                    onPress={() => { setDoneAsk(false); saveDayReview(tripId, day.date, { done: true }).catch(() => {}); openReview(day.date); }}>
                    <Text style={styles.doneYes}>Yes, done</Text>
                  </TouchableOpacity>
                  <TouchableOpacity hitSlop={{ top: 10, bottom: 10, left: 8, right: 8 }} accessibilityRole="button" accessibilityLabel="Not yet" onPress={() => setDoneAsk(false)}>
                    <Text style={styles.doneNo}>Not yet</Text>
                  </TouchableOpacity>
                </View>
              ) : (
                <TouchableOpacity style={styles.doneRow} hitSlop={{ top: 10, bottom: 10 }} accessibilityRole="button" accessibilityLabel="Done for today" onPress={() => setDoneAsk(true)}>
                  <Text style={styles.doneYes}>Done for today</Text>
                </TouchableOpacity>
              )
            ) : null}
            {wantedHere ? (
              <View>
                <WantedHead />
                {wantedRows.map(w => (
                  <WantedRow key={w.stop.id} item={w.stop} tier={w.tier || null} lead={w.lead} best={w.best} bestPct={w.pct}
                    onPress={() => navigation.navigate('StopDetail', w.open?.viewDate ? { stopId: w.open.stopId, dayId: w.open.dayId, viewDate: w.open.viewDate, ...(w.open.tTime ? { tTime: w.open.tTime } : {}) }
                      : { stopId: w.stop.id, dayId: null })} />
                ))}
              </View>
            ) : null}
          </View>
        ) : undefined}
        renderItem={({ item, index }: { item: any; index: number }) => PLANNER_ON ? (
          <View>
          {nowAt && nowAt.index === index ? <NowLine label={clock.label} /> : null}
          {/* one look for 'over' (sweep 2, A-7): a finished earlier day fades like today's passed rows */}
          <View style={pastDay || nowAt?.passed[index] ? styles.passedRow : null}>
          <TimelineRow item={item} index={index} isLast={index === (ghostRows ?? stops).length - 1} weather={dayWeather[item.id]} dayDate={day?.date} tz={planTz}
            dayRows={dayWeather} posOf={posOf}
            // the cameras now, on today's card that is under way or starts within the hour (R3-2)
            camNow={camNow && !nowAt?.passed[index] && (labelMinutes(item.time_label) ?? 1e9) <= clock.min + 60 ? camNow : null}
            planner={planner} ghost={ghostRows ? ghostRows[index]?.tag : null}
            // any photo stop, at once: waiting for T's plan to load made an early hold open the stop page (emulator, 29 Nov 2026)
            // a T-added card marks the row its tap opens, the visit Phil acted on (F5: it marked Sunday's row)
            onHold={OPTION3_UI ? (x, y) => setMarkFor({ stopId: (ghostRows?.[index]?.tag.kind === 'added' ? ghostRows[index].tag.open?.stopId : null) ?? item.id, name: item.name, x, y, notYet: notYet(item), visits: visitsOf(item.name),
              at: pastVisitAt(day?.date, labelMinutes(item.time_label), planTz, clock.date),   // a row of a day already over: dated by its visit
              status: planner?.nailed?.has(item.id) ? 'nailed' : planner?.got?.has(item.id) ? 'got' : null }) : undefined}
            // a finished day, or a row whose time is over, is history: no overlap advice (rule 6; emulator run 7, 1 Dec 2026)
            drive={OPTION3_UI ? driveOf(index) : undefined} overlap={pastDay || nowAt?.passed[index] ? null : overlaps.get(index) ?? null}
            past={pastDay} over={!!nowAt?.passed[index]} missed={missedIds.has(item.id)}
            streak={streakAll && day?.date === clock.date && !pastDay && !nowAt?.passed[index] ? streakAll : null}
            underWay={!!nowAt && !nowAt.passed[index] && (labelMinutes(item.time_label) ?? 1e9) <= clock.min}
            change={changes.find(c => c.stop_id === item.id && c.kind !== 'added') ?? null}
            onChip={pastDay ? undefined : () => setPop(p => (p === item.id ? null : item.id))}
            popover={!ghostRows && pop === item.id && score ? (
              <View style={styles.popover}>
                <Text style={styles.popText}>
                  {(() => { const c = changes.find(x => x.stop_id === item.id); return c && planner && day?.date ? `${moveReasons([c], planner, day.date)[0]}. ` : ''; })()}
                  {/* no good-shots number here (parity Q-15): the day's one number is the day bar's */}
                  Part of T's plan: {realChanges.length} change{realChanges.length === 1 ? '' : 's'} on this day.
                </Text>
                <View style={styles.popBtns}>
                  <TouchableOpacity style={styles.popGo} onPress={() => { setPop(null); setGhost(true); }} accessibilityRole="button">
                    <Text style={styles.popGoText}>Show in timeline</Text>
                  </TouchableOpacity>
                  <TouchableOpacity style={styles.popNo} onPress={() => setPop(null)} accessibilityRole="button">
                    <Text style={styles.popNoText}>Not now</Text>
                  </TouchableOpacity>
                </View>
              </View>
            ) : null}
            onPress={() => {
              // A dashed "T adds this (from Thu)" card (Phil, 7 Dec 2026: Mon's 8:45 AM Glacier View opened Sunday's 7:45 AM
              // row, "This visit is over", Sunday's chart): T's visit names the place's first row, so open your row on the
              // day it comes from (dayChanges fromStop) and show THIS day on its T card, T's visit at T's time.
              // Every T card (added, moved, and an added one whose stop is set aside: F8, it did nothing) opens the row the
              // one rule picks (services/openVisit), with this day and T's time shown on the whole stop page.
              const g = ghostRows?.[index]?.tag;
              if (g?.open) {
                const o = g.open;
                navigation.navigate('StopDetail', { stopId: o.stopId, dayId: o.dayId, ...(o.viewDate ? { viewDate: o.viewDate } : {}), ...(o.tTime ? { tTime: o.tTime } : {}) });
                return;
              }
              const d = ghostRows ? tripDays.find((x: any) => (x.stops ?? []).some((s: any) => s.id === item.id)) : day;
              if (d) navigation.navigate('StopDetail', { stopId: item.id, dayId: d.id });
            }} />
          </View>
          </View>
        ) : (
          <View>
            {index > 0 && (
              <View style={styles.connector}>
                <View style={styles.connectorLine} />
                {item.drive_override_minutes ? (
                  <View style={styles.driveBadge}>
                    <Ionicons name="car-outline" size={10} color={colors.textTertiary} />
                    <Text style={styles.driveText}>{minutesToHoursMin(item.drive_override_minutes)}</Text>
                  </View>
                ) : null}
              </View>
            )}
            <TouchableOpacity
              style={styles.stopRow}
              onPress={() => navigation.navigate('StopDetail', { stopId: item.id, dayId: day.id })}
              activeOpacity={0.7}
            >
              <View style={styles.stopTimeCol}>
                <Text style={styles.stopTime}>{item.time_label || ''}</Text>
                {item.duration_minutes && item.time_label ? (
                  <Text style={styles.stopEndTime}>{addMinutesToTimeLabel(item.time_label, item.duration_minutes)}</Text>
                ) : null}
              </View>
              <Text style={styles.stopEmoji}>{item.emoji || '📷'}</Text>
              <View style={styles.stopMeta}>
                <Text style={styles.stopName} numberOfLines={1}>{item.name}</Text>
                {item.duration_minutes ? (
                  <Text style={styles.stopDur}>{minutesToHoursMin(item.duration_minutes)}</Text>
                ) : null}
                {(() => {
                  const w = dayWeather[item.id];
                  // Guard w BEFORE scoring — readScore reads w.is_dark and
                  // would crash on a stop that has no weather row yet (w undefined).
                  if (!w || w.temperature_c == null) return null;
                  // Only rated shoot stops get a weather row. readScore returns
                  // null for logistics / non-shoot stops, so those show nothing.
                  const sc = readScore(item.shot_type, w);
                  if (!sc) return null;
                  // Rating first, then conditions: rain %, rain amount, wind/gusts.
                  // All-monochrome (Ionicons), no temperature, kept compact.
                  const pop = w.precip_probability_pct;
                  const rainAmt = (w.rain_mm ?? 0) + (w.showers_mm ?? 0);
                  const windMph = w.wind_speed_kmh != null ? Math.round(w.wind_speed_kmh / 1.609) : null;
                  const gustMph = w.wind_gusts_kmh != null ? Math.round(w.wind_gusts_kmh / 1.609) : null;
                  // Contested flag: the centres disagree about whether this is
                  // SHOOTABLE, which is the thing worth warning about — not about
                  // a raw number. Read from the render contract rather than
                  // reaching into raw, so the rule stays in one place.
                  // The old raw.comparison verdict read SPLIT on 68 of 72 stops,
                  // so this triangle was lit on nearly every stop and said nothing.
                  const isContested = w.display?.agreement?.level === 'CONTESTED';
                  return (
                    <View style={styles.stopWx}>
                      {isContested ? (
                        <Ionicons name="warning" size={12} color="#e0a82e" />
                      ) : null}
                      <View style={styles.stopWxStars}>
                        {[0, 1, 2, 3].map(i => (
                          <Ionicons
                            key={i}
                            name={i < sc.stars ? 'star' : 'star-outline'}
                            size={9}
                            color={i < sc.stars ? colors.textSecondary : colors.textTertiary}
                          />
                        ))}
                      </View>
                      {pop != null ? (
                        <View style={styles.stopWxItem}>
                          <Ionicons name="water-outline" size={11} color={colors.textTertiary} />
                          <Text style={styles.stopWxDetail} numberOfLines={1}>{Math.round(pop)}%{rainAmt > 0 ? `/${rainAmt.toFixed(1)}mm` : ''}</Text>
                        </View>
                      ) : null}
                      {windMph != null || gustMph != null ? (
                        <View style={styles.stopWxItem}>
                          <Ionicons name="navigate-outline" size={11} color={colors.textTertiary} />
                          <Text style={styles.stopWxDetail} numberOfLines={1}>{windMph != null ? windMph : '–'}{gustMph != null ? `/${gustMph}` : ''} mph</Text>
                        </View>
                      ) : null}
                    </View>
                  );
                })()}
              </View>
              <View style={styles.stopRight}>
                {item.alltrails_url && (
                  <Ionicons name="trail-sign-outline" size={12} color={colors.accentDim} />
                )}
                {item.signal_status === 'none' && (
                  <Ionicons name="wifi-outline" size={12} color={colors.signalNone} />
                )}
                <Ionicons name="chevron-forward" size={14} color={colors.textTertiary} />
              </View>
            </TouchableOpacity>
          </View>
        )}
      />}

      {PLANNER_ON && ghostRows && !stopsOn && (ghost || !OPTION3_UI) ? (
        <View style={[styles.ghostBar, { paddingBottom: spacing.lg + insets.bottom }]}>
          {/* One line of what accepting does; the lists behind Details (the timeline stays visible). */}
          <TouchableOpacity onPress={() => (previewErr && !ghostPreview ? setPreviewTry(n => n + 1) : setGhostDetails(v => !v))} style={styles.ghostSummary} accessibilityRole="button"
            accessibilityState={{ expanded: ghostDetails }}>
            {!ghostPreview && previewErr ? (
              <Text style={[styles.ghostNote, { color: '#e74c3c' }]} numberOfLines={2}>Could not load what changes: {previewErr}. Tap to try again</Text>
            ) : ghostPreview ? (
              <Text style={styles.ghostNote} numberOfLines={2}>
                {/* Accept's own total first, then what it is made of (round 13, N5-3: "4 moved or added · 4 new times" before
                    an Accept that changed 14 stops; Phil, 28 Nov 2026: moves, then new times, then set asides) */}
                {acceptLine(ghostPreview, OPTION3_UI, asideCtx)}
                {ghostPreview.clashes?.length ? ` · ${ghostPreview.clashes.length} tight` : ''}
              </Text>
            ) : <ActivityIndicator size="small" color={colors.textTertiary} />}
            {!ghostPreview && previewErr ? null : <Text style={styles.ghostDetailsLink}>{ghostDetails ? 'Hide' : 'Details'} {ghostDetails ? '▾' : '▸'}</Text>}
          </TouchableOpacity>
          {/* T's own plan runs past sunset on a day Accept would apply: said here too, as on the day bar (round 13, R3-4) */}
          {acceptDark ? <Text style={[styles.ghostNote, { color: '#e0b34a' }]} numberOfLines={3} accessibilityLabel={acceptDark}>⚠ {acceptDark}</Text> : null}
          {ghostDetails ? (
            <View style={{ gap: 4 }}>
              {(score?.reasons.length ? score.reasons : [changesLine(changes)]).map(r => <Text key={r} style={styles.ghostNote}>· {r}</Text>)}
              {ghostPreview ? (() => {
                // Accepting this day also takes stops from the days T moved them off (they lose them).
                const here = (ghostPreview.days ?? []).find((d: any) => d.date === day?.date);
                const from = [...new Set<string>((here?.stops ?? []).map((x: any) => x.moved_from).filter(Boolean))]
                  .map(dt => tripDays.find((d: any) => d.date === dt)?.date).filter(Boolean).map((dt: string) => format(parseISO(dt), 'EEE'));
                return from.length ? <Text style={styles.ghostNote}>Takes stops from {from.join(', ')}</Text> : null;
              })() : null}
              {/* What Accept takes off a day stays rated (Wanted, not today, Phil 5 Dec 2026): never "Sets aside" in the TEST
                  app; the main app keeps its words */}
              {ghostPreview?.set_aside?.length ? (OPTION3_UI ? (() => {
                const { wanted, extra } = asideSplit(ghostPreview, asideCtx);
                return (
                  <>
                    {wantedLines(wanted).map((l, i) => <Text key={`wanted-${i}`} style={styles.ghostNote} accessibilityLabel={l}>{l}</Text>)}
                    {extra.length ? <Text style={styles.ghostNote}>Extra visits off (the place stays on another day): {extra.map((x: any) => x.name).join(', ')}</Text> : null}
                  </>
                );
              })() : (
                <Text style={styles.ghostNote}>Sets aside: {ghostPreview.set_aside.map((x: any) => x.name).join(', ')}</Text>
              )) : null}
              {(() => {
                // the same reasons as the day bar (X3), for the week being accepted
                // a place on T's plan for this day is not "left out" (NEW-4)
                // and places under way or still ahead today are not left out of the week (NEWER-4, the day bar's rule)
                const au = auditLines(weekMissing, day?.date ?? '', [...(planner?.best?.visits ?? []).map((v: any) => v.name),
                  ...busyToday(tripDays, planner?.week?.byDate.get(clock.date)?.best?.visits as any, clock.date, clock.min, Date.now(), labelMinutes)], tripDays);
                return (
                  <>
                    {au.big.length ? (
                      <Text style={[styles.ghostNote, { color: '#e0b34a' }]} accessibilityLabel={`Not planned anywhere: ${au.big.map(x => x.place).join(', ')}`}>
                        Not planned anywhere: {tierWords(au.big)}
                      </Text>
                    ) : null}
                    {au.gear.length ? <Text style={styles.ghostNote}>Needs the rental gear{au.gearBack ? ` (back ${au.gearBack})` : ''}: {tierWords(au.gear)}</Text> : null}
                    {au.lower.length ? (
                      <Text style={styles.ghostNote} accessibilityLabel={`Left out for bigger shots: ${tierWords(au.lower)}`}>
                        Left out for bigger shots: {tierWords(au.lower)}
                      </Text>
                    ) : null}
                    {au.unknown.length ? <Text style={styles.ghostNote}>Not in T's week: {tierWords(au.unknown)}</Text> : null}
                  </>
                );
              })()}
              {ghostPreview?.clashes?.length ? (
                <Text style={styles.ghostNote}>Tight: {ghostPreview.clashes.map((x: any) => `${x.name} into ${x.next_name} (${x.late_min} min)`).join('; ')}</Text>
              ) : null}
            </View>
          ) : null}
          {acceptStep ? <AcceptBar a={acceptStep} /> : null}
          <View style={styles.ghostBtns}>
            {canApply(tripId, currentTripData?.trip) ? (
              <TouchableOpacity style={styles.ghostAccept} onPress={acceptAll} disabled={accepting || (!ghostPreview && !previewErr) || !!ghostPreview?.nothing} accessibilityRole="button"
                accessibilityLabel="Accept T's plan for the rest of the trip: the rest of today and every later day. Past days don't change.">
                {accepting ? <ActivityIndicator color={colors.textInverse} /> : (
                  <Text style={styles.ghostAcceptText} numberOfLines={1}>Accept T's plan from now on</Text>
                )}
              </TouchableOpacity>
            ) : (
              <View style={[styles.ghostAccept, styles.ghostPreviewOnly]}>
                <Text style={styles.ghostPreviewText}>Preview only on real trips</Text>
              </View>
            )}
            <TouchableOpacity style={styles.ghostNo} onPress={() => setGhost(false)} accessibilityRole="button">
              <Text style={styles.ghostNoText}>Not now</Text>
            </TouchableOpacity>
          </View>
        </View>
      ) : PLANNER_ON && acceptStep && !accepting ? (
        <View style={[styles.ghostBar, { paddingBottom: spacing.lg + insets.bottom }]}>
          <AcceptBar a={acceptStep} />
        </View>
      ) : null}
      {OPTION3_UI ? <MarkShotLayer tripId={tripId} tripTitle={trip.title} target={markFor} onClose={() => setMarkFor(null)} /> : null}
    </SafeAreaView>
  );
}

// The day's photo stops in clock order, short and once each: "Cunningham Cabin · Teton Point Turnout · Jenny Lake".
function dayStopsLine(stops: any[]): string {
  const names: string[] = [];
  for (const st of stops) {
    if (!st.shot_type || st.shot_type === 'logistics') continue;
    const n = shortStop(st.name);
    if (n && !names.includes(n)) names.push(n);
  }
  return names.join(' · ');
}

// Option 3, ALL tile: a place's best day still ahead in T's plans with its chance, e.g. "Best: Sat · 72%" (services/bestDay,
// the one best-day rule every screen uses: never a day or a visit that is over, never a day planned on typical light; the
// number is that visit's CHANCE, the one its card shows). Every day ahead on typical light: "No forecast yet" (look-around
// #6 / #7, 5 Dec 2026: "Best: Sat · Good bet" hid the number the page had).
function bestDayLine(planner: any, stopIds: string[], today: string): string | null {
  if (p3Status(planner, stopIds)) return null;
  const { top, typicalOnly } = bestDayRead(planner?.week ?? null, stopIds, today, new Date());
  if (!top) return typicalOnly ? 'No forecast yet' : null;
  return `Best: ${format(parseISO(top.date), 'EEE')} · ${chancePct(top.visit.p_good)}`;
}
const p3Status = (planner: any, stopIds: string[]) => stopIds.some(id => planner?.nailed?.has(id));

function AcceptBar({ a }: { a: AcceptStep }) {
  return (
    <View style={{ gap: 4 }}>
      <ProgressBar label="Accept T's plan" steps={ACCEPT_STEPS} step={a.step} within={a.step === 3 ? 1 : null} text={a.text} compact />
      {a.error ? <Text style={styles.acceptError} numberOfLines={3}>{a.error}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, overflow: 'hidden' },
  loading: { flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: colors.background },
  noCopy: { alignItems: 'center', paddingHorizontal: spacing.xl, gap: spacing.md },
  noCopyText: { ...typography.bodyLarge, color: colors.textPrimary, textAlign: 'center' },
  noCopyBtn: { borderWidth: 1, borderColor: colors.textPrimary, borderRadius: radius.md, paddingHorizontal: spacing.lg, paddingVertical: spacing.sm },
  noCopyBtnText: { ...typography.bodyLarge, color: colors.textPrimary, fontWeight: '600' },
  noCopyBack: { ...typography.bodyMedium, color: colors.textSecondary, padding: spacing.sm },
  header: {
    flexDirection: 'row', alignItems: 'center',
    paddingHorizontal: spacing.lg, paddingVertical: spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.border, gap: spacing.sm,
  },
  backBtn: { padding: spacing.xs },
  headerCenter: { flex: 1 },
  tripTitle: { fontSize: 16, fontWeight: '600', color: colors.textPrimary },
  tripDates: { ...typography.labelMedium, color: colors.textTertiary, marginTop: 2 },
  tabBarWrapper: { borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.border, overflow: 'hidden' },
  tabBarContent: { paddingHorizontal: spacing.md },
  tab: {
    paddingHorizontal: spacing.md, paddingVertical: spacing.md,
    alignItems: 'center', minWidth: 68,
    borderBottomWidth: 2, borderBottomColor: 'transparent', position: 'relative',
  },
  tabActive: { borderBottomColor: colors.accent },
  tabDayNum: { fontSize: 9, fontWeight: '700', letterSpacing: 1, textTransform: 'uppercase', color: colors.textTertiary },
  tabDayNumActive: { color: colors.textSecondary },
  tabDate: { fontSize: 12, fontWeight: '600', color: colors.textTertiary, marginTop: 2 },
  tabDateActive: { color: colors.textPrimary },
  // Today's day on a live trip: green underline and a TODAY mark (Phil, 10 Nov 2026).
  tabToday: { borderBottomColor: colors.signalOk },
  tabTodayActive: { borderBottomColor: colors.signalOk, borderBottomWidth: 3 },
  tabTodayText: { fontSize: 8, fontWeight: '800', letterSpacing: 1, color: colors.signalOk, marginTop: 2 },
  checkedDot: { position: 'absolute', top: 8, right: 8, width: 5, height: 5, borderRadius: 3, backgroundColor: colors.signalOk },
  reviewDot: { position: 'absolute', top: 8, left: 8, width: 5, height: 5, borderRadius: 3, backgroundColor: '#d4a017' },
  dayHeader: {
    flexDirection: 'row', alignItems: 'center',
    paddingHorizontal: spacing.xl, paddingTop: spacing.lg, paddingBottom: spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.border,
  },
  dayHeaderLeft: { flex: 1 },
  dayTitle: { fontSize: 20, fontWeight: '600', color: colors.textPrimary },
  daySub: { ...typography.bodySmall, marginTop: 3 },
  mapBtn: {
    flexDirection: 'row', alignItems: 'center', gap: 4,
    paddingHorizontal: spacing.md, paddingVertical: spacing.sm,
    borderWidth: StyleSheet.hairlineWidth, borderColor: colors.border, borderRadius: radius.sm,
  },
  mapBtnText: { ...typography.labelMedium, color: colors.textPrimary },
  deleteDayBtn: { padding: spacing.sm, marginRight: spacing.sm },
  stopList: { paddingHorizontal: spacing.xl, paddingTop: spacing.sm, paddingBottom: 100 },
  passedRow: { opacity: 0.6 },
  doneRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 18, minHeight: 44, marginTop: spacing.xs },
  doneAsk: { fontSize: 12, color: colors.textSecondary },
  doneYes: { fontSize: 12, fontWeight: '700', color: colors.signalOk },
  doneNo: { fontSize: 12, fontWeight: '600', color: colors.textSecondary },
  connector: { height: 28, flexDirection: 'row', alignItems: 'center', paddingLeft: 84, position: 'relative' },
  connectorLine: { position: 'absolute', left: 91, top: 0, bottom: 0, width: StyleSheet.hairlineWidth, backgroundColor: colors.border },
  driveBadge: {
    flexDirection: 'row', alignItems: 'center', gap: 4,
    backgroundColor: colors.surface, paddingHorizontal: spacing.sm, paddingVertical: 3, borderRadius: radius.sm,
  },
  driveText: { fontSize: 10, color: colors.textTertiary },
  stopRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: spacing.md, gap: spacing.sm },
  stopTimeCol: { width: 68, flexShrink: 0 },
  stopTime: { fontSize: 12, fontWeight: '500', color: colors.textSecondary },
  stopEndTime: { fontSize: 10, color: colors.textTertiary, marginTop: 1 },
  stopEmoji: { fontSize: 18, width: 26 },
  stopMeta: { flex: 1 },
  stopName: { fontSize: 14, fontWeight: '500', color: colors.textPrimary },
  stopDur: { fontSize: 11, color: colors.textTertiary, marginTop: 2 },
  stopWx: { flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 4 },
  stopWxTemp: { fontSize: 11, color: colors.textSecondary, fontWeight: '500' },
  stopWxStars: { flexDirection: 'row', gap: 1 },
  stopWxItem: { flexDirection: 'row', alignItems: 'center', gap: 2, flexShrink: 0 },
  stopWxDetail: { fontSize: 11, color: colors.textSecondary },
  headerBtn: { minWidth: 28, alignItems: 'center', justifyContent: 'center' },
  plannerBtn: {
    width: 36, height: 36, borderRadius: 18, alignItems: 'center', justifyContent: 'center',
    borderWidth: 1, borderColor: colors.border, marginLeft: spacing.xs,
  },
  plannerDot: { position: 'absolute', top: 2, right: 2, width: 9, height: 9, borderRadius: 5, backgroundColor: colors.signalOk, borderWidth: 1, borderColor: colors.background },
  wxProgress: { fontSize: 12, fontWeight: '600', color: colors.textSecondary },
  stopRight: { flexDirection: 'row', alignItems: 'center', gap: spacing.xs },
  popover: {
    marginTop: 6, padding: spacing.sm, gap: spacing.sm, borderRadius: radius.md, backgroundColor: '#161616',
    borderWidth: 1, borderColor: colors.signalOk,
  },
  popText: { fontSize: 12, color: colors.textPrimary, lineHeight: 17 },
  popBtns: { flexDirection: 'row', gap: spacing.sm },
  popGo: { flex: 1, minHeight: 36, borderRadius: radius.sm, backgroundColor: colors.signalOk, alignItems: 'center', justifyContent: 'center' },
  popGoText: { fontSize: 13, fontWeight: '700', color: colors.background },
  popNo: { minHeight: 36, paddingHorizontal: spacing.md, borderRadius: radius.sm, borderWidth: 1, borderColor: colors.border, alignItems: 'center', justifyContent: 'center' },
  popNoText: { fontSize: 13, color: colors.textSecondary },
  ghostBar: {
    position: 'absolute', left: 0, right: 0, bottom: 0, paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.lg, gap: 6,
    backgroundColor: '#0d0d0d', borderTopWidth: 1, borderTopColor: colors.signalOk,
  },
  ghostBtns: { flexDirection: 'row', gap: spacing.sm },
  ghostSummary: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm, minHeight: 28 },
  ghostDetailsLink: { marginLeft: 'auto', fontSize: 12, fontWeight: '700', color: colors.signalOk },
  listHead: { marginHorizontal: -spacing.xl, marginBottom: spacing.xs },
  ghostAccept: { flex: 1, minHeight: 48, borderRadius: radius.sm, backgroundColor: colors.signalOk, alignItems: 'center', justifyContent: 'center', paddingHorizontal: spacing.sm },
  ghostAcceptText: { fontSize: 14, fontWeight: '800', color: colors.background },
  ghostPreviewOnly: { backgroundColor: 'transparent', borderWidth: 1, borderColor: colors.border },
  ghostPreviewText: { fontSize: 13, color: colors.textSecondary },
  ghostNo: { minHeight: 48, paddingHorizontal: spacing.lg, borderRadius: radius.sm, borderWidth: 1, borderColor: colors.border, alignItems: 'center', justifyContent: 'center' },
  ghostNoText: { fontSize: 14, color: colors.textPrimary },
  ghostNote: { fontSize: 11, color: colors.textSecondary },
  acceptError: { fontSize: 12, color: '#e74c3c' },
});
