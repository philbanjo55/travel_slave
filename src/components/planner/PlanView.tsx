import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { View, Text, StyleSheet, TouchableOpacity, ScrollView, ActivityIndicator, Modal, Alert } from 'react-native';
import { useNavigation } from '@react-navigation/native';
import { Ionicons } from '@expo/vector-icons';
import { colors, spacing, radius, typography } from '../../theme';
import {
  Plan, PlanRun, PlanVisit, applyPreview, fetchDayRuns, fetchDayRunsFor, fetchMultiRuns, fetchPlans, hhmm, ago, latestByDay,
  planDay, planDays, planTitle, runTripDates, LIGHT_WORDS, usesT, latestT, waitForT, fetchTDays,
  canApply, applyPlan, clock12, dateAt, joinRepeats, daySky, knownDaySky, runHasSky, DaySky, tzMinutes,
} from '../../services/planner';
import { daylit, stayBestAt } from '../../services/stopPagePure';
import { onPlanLanded, startReplanNow, failReplanNow, useReplanNow } from '../../services/replanNowStore';
import { VERDICT_COLOR, VERDICT_TEXT, countText, forecastCount, isLightOnly, lateReplan, oneChance, placesOf, planKindPlain, verdictOf } from '../../services/plannerWords';
import { dayLabel, dayScores, moveWhyPlain, outOf10 } from '../../services/oldPlanner';
import { useTripDayState } from '../../services/tripDayState';
import { forgetWeek } from '../../services/plannerWeek';
import { startReplan, ack, usePlanningStatus } from '../../services/planningStatus';
import ProgressBar from '../ProgressBar';
import { ONE_PASS_UI, OnePassStart, waitOnePass } from '../../services/onePass';
import { OnePassButton } from './OnePassButton';
import { useTripStore } from '../../store/tripStore';
import { useTierOf, forgetTiers, ReplanProgress } from './DayPlannerHints';
import { errText } from '../../utils/errText';
import { AsideCtx, asideSplit, lengthsFrom, nailedFrom, wantedLines } from '../../services/wantedPure';
import { useTripSettings } from '../../services/stopsPage';
import { useTripClock } from '../../services/tripClock';
import { OPTION3_UI } from '../../utils/variant';
import { openVisit } from '../../services/openVisit';

const MODE_TEXT: Record<string, string> = {
  forecast: 'Forecast for this day',
  tforecast: "T's plan from the forecast for this day",
  tlight: "T's week draft: no forecast yet, typical weather",
  light: 'Light only: real sun, typical (mostly cloudy) weather',
  preview: "Preview: this week's forecast played as this day",
};

// Opens a plan's visit as the trip page's cards do (services/openVisit, 7 Dec 2026, F6: Monday's Glacier View, Cunningham
// and Teton Point opened Sunday's and Saturday's rows, over): your row of the place on the plan's day, else your row not
// yet over, else the place on no day, with the plan's day and the visit's time shown on the whole stop page.
function useOpenStop() {
  const navigation = useNavigation<any>();
  const { currentTripData } = useTripStore();
  return (v: { stop_id: string; name?: string | null; start?: string | null }, date: string | null | undefined, tz?: string) => {
    const ttz = currentTripData?.trip?.timezone ?? tz;
    const nowIso = new Date().toISOString();
    const o = openVisit({ stopId: v.stop_id, name: v.name }, { date: date ?? null, time: v.start ? clock12(v.start, ttz) : null },
      currentTripData?.days ?? [], { date: dateAt(ttz), min: tzMinutes(nowIso, ttz) ?? 0 }, (currentTripData as any)?.aside ?? [], v.stop_id);
    if (o) navigation.navigate('StopDetail', { stopId: o.stopId, dayId: o.dayId, ...(o.viewDate ? { viewDate: o.viewDate } : {}), ...(o.tTime ? { tTime: o.tTime } : {}) });
  };
}

// Today's date where the trip is, kept in a ref for callbacks.
function useTripTodayRef() {
  const { currentTripData } = useTripStore();
  const c = useTripDayState(currentTripData?.days ?? [], currentTripData?.trip?.timezone);
  const r = useRef(c.today);
  r.current = c.today;
  return r;
}

// The trip's days as the app holds them (stop positions for the one chance's dark rule, parity Q-02).
const heldDays = (tripId: string): any[] => {
  const d = useTripStore.getState().currentTripData;
  return d?.trip?.id === tripId ? d.days ?? [] : [];
};

// One trip day: Light only / This day, or this week's weather as that day.
export function DayPlanView({ tripId, tripDate }: { tripId: string; tripDate: string }) {
  const [preview, setPreview] = useState(false);
  const clockRef = useTripTodayRef();
  const [run, setRun] = useState<PlanRun | null>(null);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [busy, setBusy] = useState<string | null>('Loading…');
  const [error, setError] = useState<string | null>(null);
  const [t, setT] = useState<boolean | null>(null);
  const mounted = useRef(true);
  useEffect(() => () => { mounted.current = false; }, []);

  // Trips T plans: its newest plan for the day; Plan again rebuilds T's week draft.
  const loadT = useCallback(async (replan = false) => {
    setError(null); setBusy('Loading…');
    try {
      let r: PlanRun | null = null;
      if (replan) {
        const since = await startReplan(tripId);
        setBusy('T is planning the trip again (2–4 min). You can leave this screen.');
        r = await waitForT(tripId, tripDate, since, () => mounted.current);
        if (!mounted.current) return;
        if (!r) throw new Error("T is still planning, or doesn't re-plan this day. Check back in a few minutes.");
      } else r = await latestT(tripId, tripDate);
      if (replan) ack(tripId);
      setRun(r); setPlans(r ? await fetchPlans(r.id, { tripId, run: r, days: heldDays(tripId) }) : []);
      if (!r) setError("T hasn't planned this day yet. Tap Plan again.");
    } catch (e: any) { setError(errText(e)); }
    setBusy(null);
  }, [tripId, tripDate]);

  // One-pass Re-plan (flag ONE_PASS_UI): today's plan comes with the re-plan, a later day's with the rest of the trip.
  const loadOnePass = useCallback(async (s: OnePassStart) => {
    setError(null); setBusy('T is re-planning. You can leave this screen.');
    try {
      const r = await waitOnePass(tripId, tripDate, clockRef.current, s, () => mounted.current);
      if (!mounted.current) return;
      ack(tripId);
      if (r) { setRun(r); setPlans(await fetchPlans(r.id, { tripId, run: r, days: heldDays(tripId) })); }
      else setError("T is still planning, or doesn't re-plan this day. Check back in a few minutes.");
    } catch (e: any) { setError(errText(e)); }
    setBusy(null);
  }, [tripId, tripDate]);

  const load = useCallback(async (pv: boolean, replan = false) => {
    if (t) return loadT(replan);
    setError(null); setBusy('Loading…');
    try {
      let runId: string | null = null;
      if (!replan) {
        const latest = latestByDay(await fetchDayRunsFor(tripId, [tripDate])).get(tripDate) ?? {};
        runId = (pv ? latest.preview : (latest.forecast ?? latest.light))?.id ?? null;
      }
      if (!runId) {
        setBusy(replan ? 'Planning again with your latest changes…' : pv ? "Planning with this week's weather…" : 'Planning this day…');
        runId = await planDay(tripId, tripDate, pv, replan);
      }
      const r = (await fetchDayRuns(tripId, 40)).find(x => x.id === runId) ?? null;
      setRun(r); setPlans(await fetchPlans(runId, { tripId, run: r, days: heldDays(tripId) }));
    } catch (e: any) { setError(errText(e)); }
    setBusy(null);
  }, [tripId, tripDate, t, loadT]);

  useEffect(() => { usesT(tripId).then(setT).catch(() => setT(false)); }, [tripId]);
  useEffect(() => { if (t !== null) load(preview); }, [preview, tripDate, t]);

  // Re-plan now (Phil, 5 Nov 2026): today only, on trips T plans. Fresh camera pictures, then the
  // rest of today re-planned from where the plan says you are; the plan above stays until it is in.
  // The request lives in a shared store (replanNowStore): it carries on if Phil leaves, and the trip
  // page's day card shows the same one.
  const { currentTripData } = useTripStore();
  // Today where the trip is, not on the phone's calendar.
  const clock = useTripDayState(currentTripData?.days ?? [], currentTripData?.trip?.timezone);
  const isToday = tripDate === clock.today;
  const nowView = useReplanNow(t && isToday ? tripId : null);
  const doNow = () => startReplanNow(tripId, currentTripData?.trip?.title).catch((e: any) => failReplanNow(tripId, errText(e)));
  useEffect(() => onPlanLanded(() => { if (t && isToday && mounted.current) loadT(); }), [t, isToday, loadT]);
  const nowNote = nowView.phase === 'done' ? nowView.message : null;

  const runDay = run?.stats?.days?.[0];
  const kind = (t ? 't' : '') + (runDay?.light_only ? 'light' : runDay && runDay.date !== runDay.trip_date ? 'preview' : 'forecast');
  return (
    <View style={{ gap: spacing.sm }}>
      <View style={styles.modeRow}>
        {(t ? [false] : [false, true]).map(pv => (
          <TouchableOpacity key={String(pv)} onPress={() => setPreview(pv)} style={[styles.modeBtn, preview === pv && styles.modeOn]}>
            <Text style={[styles.modeText, preview === pv && styles.modeTextOn]}>
              {!pv ? 'This day' : "This week's weather"}
            </Text>
          </TouchableOpacity>
        ))}
        {ONE_PASS_UI && t ? <OnePassButton tripId={tripId} variant="pill" disabled={!!busy} onStarted={loadOnePass} /> : (
        <TouchableOpacity onPress={() => load(preview, true)} style={styles.replan} disabled={!!busy} accessibilityLabel="Plan again">
          <Ionicons name="refresh" size={16} color={colors.textSecondary} />
          <Text style={styles.replanText}>Plan again</Text>
        </TouchableOpacity>
        )}
      </View>
      {t && isToday && !ONE_PASS_UI ? (
        <TouchableOpacity onPress={doNow} style={[styles.replan, styles.nowBtn]} disabled={!!busy || nowView.phase === 'running'} accessibilityLabel="Re-plan now">
          {nowView.phase === 'running' ? <ActivityIndicator size="small" color={colors.textPrimary} /> : <Ionicons name="camera-outline" size={16} color={colors.textPrimary} />}
          <Text style={[styles.replanText, { color: colors.textPrimary }]}>
            {nowView.phase === 'running' ? 'Re-planning with fresh camera pictures… (about 1 min)' : 'Re-plan now with the cameras'}
          </Text>
        </TouchableOpacity>
      ) : null}
      {t && isToday && nowView.phase === 'running' ? <ReplanProgress tripId={tripId} /> : null}
      {busy ? <Busy text={busy} tripId={tripId} /> : error ? <Text style={styles.error}>{error}</Text> : (
        <>
          {nowNote ? <Text style={styles.warn}>{nowNote}</Text> : null}
          {nowView.phase === 'error' ? <Text style={styles.error}>{nowView.message}</Text> : null}
          {(() => { const l = lateReplan(run, plans); return l && run ? (
            <Text style={styles.warn}>This morning's re-plan came at {clock12(run.created_at, run.params?.tz)}, after the first stop ({clock12(l, run.params?.tz)}).</Text>
          ) : null; })()}
          <Text style={styles.hint}>
            {t && run ? `${planKindPlain(run)}, made ${clock12(run.created_at, run.params?.tz)} (${ago(run.created_at)})` : `${MODE_TEXT[kind]}${run ? ` · planned ${ago(run.created_at)}` : ''}`}
            {runDay?.start_hotel && runDay?.end_hotel && runDay.start_hotel !== runDay.end_hotel
              ? `\nMove day: ${runDay.start_hotel} → ${runDay.end_hotel}` : ''}
          </Text>
          <PlanBody tripId={tripId} run={run} plans={plans} />
        </>
      )}
    </View>
  );
}

// Up to three trip days planned together.
export function MultiPlanView({ tripId, tripDates }: { tripId: string; tripDates: string[] }) {
  const clockRef = useTripTodayRef();
  const [run, setRun] = useState<PlanRun | null>(null);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [busy, setBusy] = useState<string | null>('Loading…');
  const [error, setError] = useState<string | null>(null);
  const key = tripDates.join(',');
  const [t, setT] = useState<boolean | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const mounted = useRef(true);
  useEffect(() => () => { mounted.current = false; }, []);

  const loadT = useCallback(async (replan = false) => {
    setError(null); setBusy('Loading…'); setNote(null);
    try {
      if (replan) {
        const since = await startReplan(tripId);
        setBusy('T is planning the trip again (2–4 min). You can leave this screen.');
        await waitForT(tripId, tripDates[tripDates.length - 1], since, () => mounted.current);
        if (!mounted.current) return;
      }
      const j = await fetchTDays(tripId, tripDates, heldDays(tripId));
      setRun(j.run); setPlans(j.plans);
      if (j.missing.length) setNote(`T has no plan yet for ${j.missing.map(d => dayLabel(d)).join(', ')}.`);
    } catch (e: any) { setError(errText(e)); }
    setBusy(null);
  }, [tripId, key]);

  const loadOnePass = useCallback(async (s: OnePassStart) => {
    setError(null); setBusy('T is re-planning. You can leave this screen.'); setNote(null);
    try {
      await waitOnePass(tripId, tripDates[tripDates.length - 1], clockRef.current, s, () => mounted.current);
      if (!mounted.current) return;
      ack(tripId);
      const j = await fetchTDays(tripId, tripDates, heldDays(tripId));
      setRun(j.run); setPlans(j.plans);
      if (j.missing.length) setNote(`T has no plan yet for ${j.missing.map(d => dayLabel(d)).join(', ')}.`);
    } catch (e: any) { setError(errText(e)); }
    setBusy(null);
  }, [tripId, key]);

  const load = useCallback(async (replan = false) => {
    if (t) return loadT(replan);
    setError(null); setBusy('Loading…');
    try {
      let r = replan ? undefined : (await fetchMultiRuns(tripId)).find(x => runTripDates(x).join(',') === key);
      if (!r) {
        setBusy(`Planning ${tripDates.length} days together… (about 10 seconds)`);
        const id = await planDays(tripId, tripDates);
        r = (await fetchMultiRuns(tripId, 10)).find(x => x.id === id);
      }
      setRun(r ?? null); setPlans(r ? await fetchPlans(r.id) : []);
    } catch (e: any) { setError(errText(e)); }
    setBusy(null);
  }, [tripId, key, t, loadT]);

  useEffect(() => { usesT(tripId).then(setT).catch(() => setT(false)); }, [tripId]);
  useEffect(() => { if (t !== null) load(); }, [key, t]);

  return (
    <View style={{ gap: spacing.sm }}>
      <View style={styles.modeRow}>
        <Text style={[styles.hint, { flex: 1, paddingHorizontal: spacing.sm }]}>
          {t ? "T's plan for each day (forecast, else week draft)."
             : 'Each subject counts once, on its best day.'}
        </Text>
        {ONE_PASS_UI && t ? <OnePassButton tripId={tripId} variant="pill" disabled={!!busy} onStarted={loadOnePass} /> : (
        <TouchableOpacity onPress={() => load(true)} style={styles.replan} disabled={!!busy} accessibilityLabel="Plan again">
          <Ionicons name="refresh" size={16} color={colors.textSecondary} />
          <Text style={styles.replanText}>Plan again</Text>
        </TouchableOpacity>
        )}
      </View>
      {busy ? <Busy text={busy} tripId={tripId} /> : error ? <Text style={styles.error}>{error}</Text> : (
        <>
          {run ? <Text style={styles.hint}>Planned {ago(run.created_at)}{note ? `\n${note}` : ''}</Text> : note ? <Text style={styles.hint}>{note}</Text> : null}
          <PlanBody tripId={tripId} run={run} plans={plans} byDay />
        </>
      )}
    </View>
  );
}

// Plan chips, summary and visits; "Use this plan…" opens the apply preview.
export function PlanBody({ tripId, run, plans, byDay, initialRank, onRank }: {
  tripId: string; run: PlanRun | null; plans: Plan[]; byDay?: boolean; initialRank?: number; onRank?: (rank: number) => void;
}) {
  const openStop = useOpenStop();
  const tierOf = useTierOf(tripId);
  const mine = plans.find(p => p.rank === 0), bestPlan = plans.find(p => p.rank === 1);
  // One scale everywhere (walk-through X4, 1 Dec 2026): the day number out of 10, as the trip page.
  const ten = (p: Plan | undefined) => dayScores(p, undefined, tierOf).ten;
  // A day that is over is history (brief rule 6): no advice, no "Use this plan…", no chance words.
  const { currentTripData } = useTripStore();
  const clock = useTripDayState(currentTripData?.days ?? [], currentTripData?.trip?.timezone);
  const planDates = [...new Set(plans.flatMap(p => p.visits.map(v => v.trip_date ?? v.date)).filter(Boolean))] as string[];
  const anyOver = planDates.some(d => clock.over(d));
  // The trip page's ONE number on every visit here too (round 8, X4 / NEWER-9): the day's sky from T's sources and the
  // stops' positions (plannerWords oneChance, idempotent), and a long stay's best moment by the stop page's own rule
  // (stopPagePure stayBestAt: in daylight, from the sky), never T's light-weighted peak time.
  const dayKey = planDates.join(',');
  const [skies, setSkies] = useState<Map<string, DaySky | null>>(new Map());
  useEffect(() => {
    let alive = true;
    const place = placesOf(currentTripData?.days ?? []);
    // each day's own sky, the one its loader used (planner chanceFor, parity Q-02); a day no loader read yet: a single
    // forecast day reads its sky, a multi-day plan of the old planner has none
    const one = planDates.length === 1 && runHasSky(run);
    const skyOf = (d: string): Promise<DaySky | null> => {
      const k = knownDaySky(tripId, d);
      return k !== undefined ? Promise.resolve(k) : one ? daySky(tripId, d, run!.created_at).catch(() => null) : Promise.resolve(null);
    };
    Promise.all(planDates.map(d => skyOf(d).then(x => [d, x] as const))).then(rs => {
      if (!alive) return;
      const m = new Map<string, DaySky | null>(rs);
      for (const d of planDates) oneChance(plans.map(p => ({ visits: p.visits.filter(v => (v.trip_date ?? v.date) === d) })), { sky: m.get(d) ?? null, place });
      setSkies(m);
    });
    return () => { alive = false; };
  }, [tripId, plans, dayKey, run?.id]);
  const bestAtOf = (v: PlanVisit): string | null => {
    const sky = skies.get(v.trip_date ?? v.date);
    const st: any = (currentTripData?.days ?? []).flatMap((d: any) => d.stops ?? []).find((x: any) => x.id === v.stop_id);
    const a = Date.parse(v.start ?? ''), b = Date.parse(v.end ?? '');
    const at = stayBestAt(sky?.slots, a, Number.isFinite(b) ? b : a + Number(st?.duration_minutes ?? 0) * 60_000, daylit(st?.lat, st?.lng));
    return at && Math.abs(Date.parse(at) - a) >= 15 * 60_000 ? at : null;
  };
  // the place is already on Phil's list that day (another entry of it): T did not move it here (R3-7)
  const placeOnList = (v: PlanVisit) => {
    const d = (currentTripData?.days ?? []).find((x: any) => x.date === (v.trip_date ?? v.date));
    const nm = String(v.name ?? '').trim().toLowerCase();
    return !!d && (d.stops ?? []).some((x: any) => x.id === v.stop_id || String(x.name ?? '').trim().toLowerCase() === nm);
  };
  const [sel, setSel] = useState(initialRank ?? 1);
  const [apply, setApply] = useState<any | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { setSel(plans.some(p => p.rank === (initialRank ?? 1)) ? (initialRank ?? 1) : plans[0]?.rank ?? 1); }, [plans]);
  const choose = (r: number) => { setSel(r); onRank?.(r); };
  const tz: string | undefined = run?.params?.tz;
  const plan = plans.find(p => p.rank === sel);
  const partOver = !!plan && plan.visits.some(v => (v as any).done || (!!v.start && Date.parse(v.start) <= Date.now()));

  const openApply = async () => {
    if (!run || !plan) return;
    setBusy(true); setError(null);
    try { setApply((await applyPreview(run.id, plan.rank)).result); } catch (e: any) { setError(errText(e)); }
    setBusy(false);
  };

  let lastDay: string | null = null;
  return (
    <View style={{ gap: spacing.sm }}>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chips}>
        {plans.map(p => (
          <TouchableOpacity key={p.rank} onPress={() => choose(p.rank)} style={[styles.chip, sel === p.rank && styles.chipOn]}>
            <Text style={[styles.chipText, sel === p.rank && styles.chipTextOn]}>
              {planTitle(p)}{anyOver ? null : <> <Text style={sel === p.rank ? styles.chipPctOn : styles.chipPct}>{outOf10(ten(p))}</Text></>}
            </Text>
          </TouchableOpacity>
        ))}
      </ScrollView>
      {plan ? (
        <>
          <Text style={styles.summary}>
            {/* a day that is over has no number (R3-7: a finished Monday read "Day: 0/10") */}
            {anyOver ? <Text style={styles.bold}>Day over</Text> : <>Day: <Text style={styles.bold}>{outOf10(ten(plan))}</Text></>}
            {plan.drive_minutes != null ? `  ·  ${plan.drive_minutes} min driving` : ''}
            {plan.long_leg_minutes ? ` (${plan.long_leg_minutes} min over an hour)` : ''}
          </Text>
          {!anyOver && mine && bestPlan && plan.rank !== 0 && outOf10(ten(mine)) !== outOf10(ten(plan)) ? (
            <Text style={styles.hint}>Your own list {outOf10(ten(mine))} → {planTitle(plan).toLowerCase()} {outOf10(ten(plan))}</Text>
          ) : null}
          {(plan.rank === 0 ? plan.visits : joinRepeats(plan.visits)).map((v, i) => {
            const d = v.trip_date ?? v.date;
            const head = byDay && d !== lastDay ? (lastDay = d) : null;
            return (
              <View key={`${v.stop_id}-${i}`}>
                {head ? <Text style={[styles.label, { marginTop: spacing.md }]}>{dayLabel(head).toUpperCase()}</Text> : null}
                <VisitRow v={v} tz={tz} mine={plan.rank === 0} run={run} dayFirst={i === 0 || !!head} over={clock.over(d)} bestAt={bestAtOf(v)} onDay={placeOnList(v)} onPress={() => openStop(v, d, tz)} />
              </View>
            );
          })}
          {anyOver ? <Text style={styles.hint}>{planDates.length > 1 ? 'Some of these days are over: nothing to apply.' : 'This day is over.'}</Text> : null}
          {/* part of the plan is over already (R3-7: "Use this plan…" under a plan whose 7:15 AM stop was Done): nothing
              to apply from here; the trip page's Re-plan from now on plans the rest */}
          {!anyOver && partOver ? <Text style={styles.hint}>Part of this plan is over: Re-plan from now on on the trip page.</Text> : null}
          {plan.rank !== 0 && !anyOver && !partOver ? (
            <TouchableOpacity style={styles.applyBtn} onPress={openApply} disabled={busy}>
              {busy ? <ActivityIndicator color={colors.textInverse} /> : <Text style={styles.applyText}>Use this plan…</Text>}
            </TouchableOpacity>
          ) : null}
          {error ? <Text style={styles.error}>{error}</Text> : null}
          {!anyOver ? (
            <Text style={styles.hint}>
              {isLightOnly(run) ? 'No forecast yet: chances are for typical weather, real sun.'
                : 'Good bet: 70% or better · Toss-up: 40 to 69% · Long shot: 10 to 39% · Skip: under 10%'}
            </Text>
          ) : null}
        </>
      ) : <Text style={styles.hint}>No plan.</Text>}
      <ApplySheet apply={apply} onClose={() => setApply(null)} tripId={tripId} run={run} plan={plan} mine={mine} />
    </View>
  );
}

// What applying a plan would change, its score against your day, and (test trips) Accept all.
export function ApplySheet({ apply, onClose, tripId, run, plan, mine, onAccepted }: {
  apply: any | null; onClose: () => void; tripId?: string; run?: PlanRun | null; plan?: Plan; mine?: Plan;
  onAccepted?: (result: any) => void;
}) {
  const insets = useSafeAreaInsets();   // the sheet's buttons stay above Android's Home / Back buttons
  const { currentTripData, loadTrip } = useTripStore();
  const [busy, setBusy] = useState(false);
  // the trip's clock for the "Wanted, not today" words (TEST app): a visit already over keeps no place
  const aclock = useTripClock(currentTripData?.trip?.timezone ?? null);
  const tdays = currentTripData?.days;
  const lengthOf = useMemo(() => lengthsFrom(tdays ?? []), [tdays]);
  const { settings: aset } = useTripSettings(OPTION3_UI ? (currentTripData?.trip?.id ?? null) : null);
  const anailed = useMemo(() => nailedFrom(currentTripData, aset), [currentTripData, aset]);
  const asideCtx: AsideCtx = { today: aclock.date, min: aclock.min, lengthOf, nailed: anailed };
  const tierOf = useTierOf(tripId);
  const mineS = mine ? dayScores(mine, undefined, tierOf).ten : null, planS = plan ? dayScores(plan, undefined, tierOf).ten : null;
  const pOf = (p: Plan | undefined, name: string) => p?.visits.find(v => v.name === name)?.p_good;
  const wasLabel = (date: string, name: string) => {
    const d = currentTripData?.days.find((x: any) => x.date === date);
    return (d?.stops ?? []).find((x: any) => x.name === name)?.time_label ?? null;
  };
  // Accepting a single day pulls stops off other days (Phil, 3 Nov 2026): accept happens for the
  // rest of the trip at once, from the day card on the trip page. This sheet only previews.
  const writable = false;
  const testTrip = !!tripId && canApply(tripId, currentTripData?.trip);
  const accept = async () => {
    if (!run || !plan || !tripId) return;
    setBusy(true);
    try {
      const j = await applyPlan(run.id, plan.rank);
      if (j.preview_only) throw new Error('This trip is preview only.');
      await loadTrip(tripId);
      forgetTiers();
      forgetWeek(tripId);
      onClose();
      onAccepted?.(j.result);
      Alert.alert('Plan accepted', acceptedText(j.result, OPTION3_UI, asideCtx));
    } catch (e: any) { Alert.alert('Not applied', errText(e)); }
    setBusy(false);
  };
  return (
    <Modal visible={!!apply} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.sheetBg}>
        <View style={[styles.sheet, { paddingBottom: spacing.xxl + insets.bottom }]}>
          <View style={styles.sheetHead}>
            <Text style={styles.sheetTitle}>What would change</Text>
            <TouchableOpacity onPress={onClose} style={styles.iconBtn} accessibilityLabel="Close">
              <Ionicons name="close" size={22} color={colors.textPrimary} />
            </TouchableOpacity>
          </View>
          {plan && planS != null ? (
            <View style={{ gap: 4 }}>
              <Text style={styles.sheetPct}>{outOf10(planS)}</Text>
              <Text style={styles.hint}>
                The day out of 10{mineS != null ? `: your own list ${outOf10(mineS)} → ${planTitle(plan)} ${outOf10(planS)}` : ''}
              </Text>
            </View>
          ) : null}
          <Text style={styles.hint}>
            {testTrip ? "Preview only. To accept, use T's day on the trip page (rest of the trip at once)."
              : 'Preview only on real trips.'}
            {apply?.stops_changed != null ? ` ${apply.stops_changed} stops would change.` : ''}
          </Text>
          <ScrollView style={{ maxHeight: 420 }}>
            {(apply?.days ?? []).map((d: any) => (
              <View key={d.date} style={{ marginTop: spacing.md }}>
                <Text style={styles.label}>{dayLabel(d.date).toUpperCase()}</Text>
                {d.stops.map((s: any) => {
                  const was = s.retimed && !s.moved_from ? wasLabel(d.date, s.name) : null;
                  const a = pOf(mine, s.name), b = pOf(plan, s.name);
                  return (
                    <View key={`${d.date}-${s.position}`} style={styles.applyRow}>
                      <Text style={[styles.applyTime, (s.retimed || s.moved_from) && styles.applyTimeNew]}>{s.time_label ?? ''}</Text>
                      <View style={{ flex: 1 }}>
                        <Text style={[styles.applyName, s.planned && styles.bold]} numberOfLines={1}>{s.name}</Text>
                        {was || (a != null && b != null && verdictOf(a) !== verdictOf(b)) || (a == null && b != null) ? (
                          <Text style={styles.applySub}>
                            {was ? `was ${was}` : ''}{was && b != null ? ' · ' : ''}
                            {a != null && b != null && verdictOf(a) !== verdictOf(b) ? `${VERDICT_TEXT[verdictOf(a)]} → ${VERDICT_TEXT[verdictOf(b)]}`
                              : b != null ? `${VERDICT_TEXT[verdictOf(b)]} (${countText({ p_good: b }, run).replace(/ forecasts$/, '')})` : ''}
                          </Text>
                        ) : null}
                      </View>
                      <Text style={styles.applyTag}>
                        {s.moved_from ? `from ${dayLabel(s.moved_from)}` : s.kind === 'new' ? 'added' : s.retimed ? 'new time' : ''}
                      </Text>
                    </View>
                  );
                })}
              </View>
            ))}
            {apply?.set_aside?.length ? (
              <Text style={[styles.hint, { marginTop: spacing.md }]}>
                {OPTION3_UI ? (() => { const { wanted, extra } = asideSplit(apply, asideCtx); return [...wantedLines(wanted),
                  ...(extra.length ? [`Extra visits off (the place stays on another day): ${extra.map((x: any) => x.name).join(', ')}`] : [])].join('\n'); })()
                  : `Set aside (another visit of the same place): ${apply.set_aside.map((x: any) => x.name).join(', ')}`}
              </Text>
            ) : null}
            {apply?.clashes?.length ? (
              <Text style={[styles.hint, { marginTop: spacing.sm, color: colors.signalWarning }]}>
                Tight: {apply.clashes.map((x: any) => `${x.name} runs ${x.late_min} min into ${x.next_name}`).join('; ')}
              </Text>
            ) : null}
          </ScrollView>
          {writable ? (
            <TouchableOpacity style={styles.applyBtn} onPress={accept} disabled={busy} accessibilityRole="button">
              {busy ? <ActivityIndicator color={colors.textInverse} />
                : <Text style={styles.applyText}>Accept all{mineS != null && planS != null ? ` · ${outOf10(mineS)} → ${outOf10(planS)}` : ''}</Text>}
            </TouchableOpacity>
          ) : null}
        </View>
      </View>
    </Modal>
  );
}

// "Day 2 updated · 4 stops moved" from solver_apply_plan's result.
// wanted = the TEST app's words (Wanted, not today, Phil 5 Dec 2026: what Accept took off a day stays rated; counted in
// places; ctx = the trip's clock, so a visit already over keeps no place); the main app keeps "Set aside: ...".
export function acceptedText(r: any, wanted = false, ctx: AsideCtx | null = null): string {
  const days = (r?.days ?? []).map((d: any) => `Day ${d.day_number}`).join(', ');
  const n = r?.stops_changed ?? 0;
  const head = `${days || 'Trip'} updated · ${n} stop${n === 1 ? '' : 's'} changed`;
  let aside: string;
  if (wanted) {
    const split = asideSplit(r, ctx);
    aside = (split.wanted.length ? `\nTo Wanted, not today: ${split.wanted.map((x: any) => x.name).join(', ')}` : '')
      + (split.extra.length ? `\nExtra visits off: ${split.extra.map((x: any) => x.name).join(', ')}` : '');
  } else {
    const names = (r?.set_aside ?? []).map((x: any) => x.name);
    aside = names.length ? `\nSet aside: ${names.join(', ')}` : '';
  }
  return head + aside
    + (r?.clashes?.length ? `\nCheck: ${r.clashes.length} tight connection${r.clashes.length === 1 ? '' : 's'}` : '');
}

export function VisitRow({ v, tz, mine, onPress, index, run, dayFirst, over, bestAt, onDay }: { v: PlanVisit; tz?: string; mine: boolean; onPress: () => void; index?: number; run?: PlanRun | null; dayFirst?: boolean; over?: boolean; bestAt?: string | null; onDay?: boolean }) {
  if (over) {
    // A day that is over: what was there, nothing to act on.
    return (
      <TouchableOpacity style={styles.visit} onPress={onPress} activeOpacity={0.8}>
        <Text style={[styles.visitTime, styles.muted]}>{clock12(v.start, tz).replace(' AM', 'a').replace(' PM', 'p')}</Text>
        <View style={{ flex: 1, gap: 4 }}>
          <Text style={[styles.visitName, styles.muted]} numberOfLines={2}>{v.name}</Text>
          <Text style={styles.visitMeta}>Day over</Text>
        </View>
      </TouchableOpacity>
    );
  }
  const vd = v.p_good != null ? verdictOf(v.p_good) : null;
  const light = v.light ? LIGHT_WORDS[v.light] ?? v.light : null;
  const muted = mine && !v.rated;
  return (
    <TouchableOpacity style={styles.visit} onPress={onPress} activeOpacity={0.8}>
      <Text style={[styles.visitTime, muted && styles.muted]}>{index != null ? `${index} · ` : ''}{clock12(v.start, tz).replace(' AM', 'a').replace(' PM', 'p')}</Text>
      <View style={{ flex: 1, gap: 4 }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}>
          <Text style={[styles.visitName, muted && styles.muted]} numberOfLines={2}>{v.name}</Text>
          {v.booked ? <Text style={styles.booked}>BOOKED</Text> : null}
        </View>
        {v.done ? (
          <Text style={styles.visitMeta}>Done</Text>
        ) : v.dark ? (
          <Text style={styles.visitMeta}>{v.dark === 'after sunset' ? 'After sunset' : 'Before sunrise'}</Text>
        ) : vd ? (
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
            <Text style={[styles.verdict, { color: VERDICT_COLOR[vd], borderColor: VERDICT_COLOR[vd] }]}>{VERDICT_TEXT[vd]}</Text>
            <Text style={styles.visitMeta} numberOfLines={1}>
              {countText(v, run)}{light ? ` · ${light}` : ''}{bestAt ? ` · best at ${clock12(bestAt, tz)}` : ''}
            </Text>
          </View>
        ) : null}
        {/* T's own reason in plain words: no finished day named, no forecast count beside the chance (X4) */}
        {(() => { const w = moveWhyPlain((v as any).move_why, dateAt(tz), onDay); return w ? <Text style={styles.visitSub}>{w}</Text> : null; })()}
        {!mine && dayFirst && v.start ? (
          // The day's first stop: no "wait" (a note like "sleep in till 9" made the planner arrive early and wait 169 min,
          // 12 Nov 2026); say when to leave instead: the start less the drive.
          <Text style={styles.visitSub}>
            {v.drive_min ? `${v.drive_min} min drive · ` : ''}leave {clock12(new Date(new Date(v.start).getTime() - (v.drive_min ?? 0) * 60000).toISOString(), tz)}
          </Text>
        ) : !mine && (v.wait_min || v.drive_min) ? (
          <Text style={styles.visitSub}>
            {v.drive_min ? `${v.drive_min} min drive` : ''}{v.drive_min && v.wait_min ? ' · ' : ''}{v.wait_min ? `${v.wait_min} min wait` : ''}
          </Text>
        ) : null}
        {/* (The "Better at <time>" chip was taken off, walk-through rule 5, 1 Dec 2026: it compared T's raw good-shot share
            at another time with the shown chance, two different numbers for one stop.) */}
      </View>
    </TouchableOpacity>
  );
}

// While T's week draft runs (the same store and days-done numbers as the planning strip on top), the wait shows them
// as a bar; any other wait (loading, the one-request day plans) has no amount to show and keeps the spinner.
function Busy({ text, tripId }: { text: string; tripId?: string }) {
  const v = usePlanningStatus(tripId);
  const s = v.kind === 'running' ? v.status : null;
  const running = !!s && (s.status === 'queued' || s.status === 'running') && s.nights > 0;
  if (v.kind !== 'running' || text === 'Loading…') {
    return <View style={styles.center}><ActivityIndicator color={colors.accent} /><Text style={styles.hint}>{text}</Text></View>;
  }
  return (
    <View style={[styles.center, { alignItems: 'stretch', paddingHorizontal: spacing.lg }]}>
      <Text style={[styles.hint, { textAlign: 'center' }]}>{text}</Text>
      <ProgressBar label="T planning" text={running ? `${s!.night} of ${s!.nights} days` : 'Starting'} count={null}
        fraction={running ? s!.night / s!.nights : null} />
    </View>
  );
}

const styles = StyleSheet.create({
  iconBtn: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  modeRow: { flexDirection: 'row', alignItems: 'center', backgroundColor: colors.surface, borderRadius: radius.sm, padding: 3 },
  modeBtn: { flex: 1, minHeight: 36, alignItems: 'center', justifyContent: 'center', borderRadius: radius.sm - 2 },
  modeOn: { backgroundColor: colors.accent },
  modeText: { fontSize: 13, color: colors.textSecondary },
  modeTextOn: { color: colors.textInverse, fontWeight: '700' },
  replan: { flexDirection: 'row', gap: 4, paddingHorizontal: 10, minHeight: 36, alignItems: 'center', justifyContent: 'center',
            borderRadius: radius.full, borderWidth: StyleSheet.hairlineWidth, borderColor: colors.border },
  replanText: { fontSize: 12, fontWeight: '600', color: colors.textSecondary },
  nowBtn: { backgroundColor: colors.surface, borderRadius: radius.sm },
  center: { alignItems: 'center', justifyContent: 'center', gap: spacing.md, paddingVertical: spacing.xxl },
  hint: { fontSize: 12, color: colors.textTertiary, lineHeight: 17 },
  error: { fontSize: 13, color: '#e74c3c' },
  warn: { fontSize: 12, color: colors.textPrimary, borderLeftWidth: 2, borderLeftColor: colors.textPrimary, paddingLeft: 8 },
  chips: { gap: 6, paddingVertical: spacing.xs },
  chip: { minHeight: 34, paddingHorizontal: 14, justifyContent: 'center', borderRadius: radius.full, borderWidth: 1, borderColor: colors.border },
  chipOn: { backgroundColor: colors.accent, borderColor: colors.accent },
  chipText: { fontSize: 13, color: colors.textPrimary },
  chipTextOn: { color: colors.textInverse, fontWeight: '700' },
  chipPct: { color: colors.signalOk, fontWeight: '700' },
  chipPctOn: { color: colors.textInverse, fontWeight: '800' },
  sheetPct: { fontFamily: 'Georgia', fontSize: 26, color: colors.textPrimary },
  applySub: { fontSize: 11, color: colors.textTertiary },
  applyTimeNew: { color: colors.signalOk, fontWeight: '700' },
  summary: { fontSize: 13, color: colors.textSecondary, marginBottom: spacing.xs },
  bold: { fontWeight: '700', color: colors.textPrimary },
  visit: {
    flexDirection: 'row', gap: spacing.md, paddingVertical: spacing.md,
    borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.borderSubtle,
  },
  visitTime: { width: 52, fontSize: 14, fontWeight: '700', color: colors.textPrimary },
  visitName: { fontSize: 15, fontWeight: '600', color: colors.textPrimary, flexShrink: 1 },
  muted: { color: colors.textTertiary, fontWeight: '400' },
  booked: { fontSize: 9, fontWeight: '800', color: colors.textInverse, backgroundColor: colors.accent, paddingHorizontal: 5, paddingVertical: 2, borderRadius: 3 },
  verdict: { fontSize: 11, fontWeight: '800', borderWidth: 1, borderRadius: radius.full, paddingHorizontal: 7, paddingVertical: 1, overflow: 'hidden' },
  visitMeta: { fontSize: 12, color: colors.textSecondary, flexShrink: 1 },
  visitSub: { fontSize: 11, color: colors.textTertiary },
  hintChip: {
    alignSelf: 'flex-start', fontSize: 12, fontWeight: '700', color: colors.signalOk,
    borderWidth: 1, borderColor: colors.signalOk, borderRadius: radius.full, paddingHorizontal: 10, paddingVertical: 5,
  },
  applyBtn: { marginTop: spacing.lg, minHeight: 48, borderRadius: radius.sm, backgroundColor: colors.accent, alignItems: 'center', justifyContent: 'center' },
  applyText: { fontSize: 15, fontWeight: '700', color: colors.textInverse },
  label: { ...typography.labelMedium, color: colors.textSecondary },
  sheetBg: { flex: 1, backgroundColor: 'rgba(0,0,0,0.7)', justifyContent: 'flex-end' },
  sheet: { backgroundColor: colors.surface, borderTopLeftRadius: radius.lg, borderTopRightRadius: radius.lg, padding: spacing.lg, paddingBottom: spacing.xxl, gap: spacing.sm },
  sheetHead: { flexDirection: 'row', alignItems: 'center' },
  sheetTitle: { flex: 1, ...typography.headlineLarge },
  applyRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm, minHeight: 30 },
  applyTime: { width: 70, fontSize: 12, color: colors.textSecondary },
  applyName: { flex: 1, fontSize: 13, color: colors.textPrimary },
  applyTag: { fontSize: 11, color: colors.signalOk },
});
