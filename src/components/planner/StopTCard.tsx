import React, { useEffect, useMemo, useRef, useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, ScrollView } from 'react-native';
import { format, parseISO } from 'date-fns';
import { colors, spacing, radius } from '../../theme';
import {
  LIGHT_CHOICES, Light, clockAt, ShotStatus, StopSettings, StopShot, TIER_CHOICES, clock12, dayChanges,
  labelMinutes, markShot, minutesLabel, saveStopSettings, tStaysTo, tzMinutes,
} from '../../services/planner';
import { skipWhy } from '../../services/plannerDay';
import { useTripClock } from '../../services/tripClock';
import { VERDICT_TEXT, Verdict, isLightOnly, peaksOutIn, verdictOf } from '../../services/plannerWords';
import { mineLeftOut, mineVisit, movedTo, samePlace } from '../../services/plannerWeek';
import { placeOnDay } from '../../services/bestDay';
import { TCurve, TypicalSlot, bestWindow, daylit, fetchTypicalCurve, useSkyCurves } from '../../services/tCurve';
import { aheadOk, bestPct, chanceCmp, judgeStay, lateEndLine, markWords, numberRepeats, rowChance, tMoveWhy, takenBy, visitOver } from '../../services/stopPagePure';
import { pastVisitAt, tripMs } from '../../services/cardWeather';
import { CamNow, camNowText, camerasDisagree } from '../../services/cameraAge';
import { forgetReplanSoon, replanSoon as queueReplan, useReplanSoon } from '../../services/replanSoon';
import { useReplanNow } from '../../services/replanNowStore';
import { useTripStore } from '../../store/tripStore';
import { DayPlanner, forgetTiers, stopHint, useDayPlanner } from './DayPlannerHints';
import { MiniCurve, TDayChart } from './TChart';
import { shotLabel } from '../sun/sunStyle';
import { useStopSettings } from '../../services/stopSettingsStore';

// The stop page's T card, planner look round 2 (Phil, 28 Nov 2026: OK'd https://claude.ai/artifact/5o13SQdCPoAyhJzDwwez9P
// after calling the first option 3 build ugly, too big, settings never folded, a flat chart). Walk-through fixes,
// 1 Dec 2026 (S3 S4 S5 S6 S9 S15 T13 X1 X2): the card leads with the ONE number the trip page's card shows for this
// stop at its time (CHANCE = the chance the peaks are out, plannerWords oneChance, read through the same stopHint),
// a fine-in-cloud stop shows that number with a "Fine in cloud" badge and no verdict word, a long stay is judged over
// the whole stay, a visit that is over says so and shows Phil's mark with no advice, the chart plots the same number
// (the day's sky), and the day strip starts today and marks the day of the stop you opened (green box; Phil, 5 Dec 2026).

const AMBER = '#e0b34a';
const VCOLOR: Record<Verdict, string> = { good: colors.signalOk, even: colors.textPrimary, long: AMBER, skip: '#8a8a8a' };
const SHORT: Record<Verdict, string> = { good: 'Good bet', even: 'Toss-up', long: 'Long shot', skip: 'Skip' };
// T writes "back" for backlit on some plans ("toss-up · back" on Swan Lake's page)
const lightWord = (x: string | null | undefined) => (!x ? null : x === 'back' ? 'backlit' : x);
const shortDay = (d: string) => format(parseISO(d), 'EEE');

export default function StopTCard({ stopId, planner: rowPlanner, tripId, tripDate: rowDate, days, timeLabel: rowTime, tz: tripTz, name,
  duration: rowDuration, camNow, viewDate, tTime, viewPlanner, onShowDay }: {
  stopId: string; planner: DayPlanner | null; tripId: string | null; tripDate: string | null; days: any[];
  timeLabel: string | null; tz?: string; name?: string | null; duration?: number | null;
  // what the nearest cameras see now (round 10, R3-2): said under today's number when their majority reads against it
  camNow?: CamNow | null;
  // the day to show first when it is not the row's own (a dashed "T adds this" card on another day, 7 Dec 2026) and T's
  // time on that card
  viewDate?: string | null; tTime?: string | null;
  // the page's own read of viewDate's plan (7 Dec 2026: one read for the whole page), and the page's day switch: a tap on
  // a day card shows that day on the WHOLE stop page, not only on this card (F1)
  viewPlanner?: DayPlanner | null; onShowDay?: (date: string) => void;
}) {
  // The day shown on the card (Phil, 7 Dec 2026: a tap on a day card threw him back to the trip page; he wanted that day's
  // chart here). The row's own day by default; a tap on a day card shows that day: its chart, T's visit that day, its
  // number. Another day than the row's reads that day's own T plan (the trip page's numbers for it); no "your" time there.
  const [sel, setSel] = useState<string | null>(viewDate ?? rowDate);
  useEffect(() => { setSel(viewDate ?? rowDate); }, [viewDate, rowDate]);
  const ownDay = sel === rowDate;
  const [selPl, setSelPl] = useState<{ date: string; p: DayPlanner | null } | null>(null);
  const usesView = !ownDay && viewPlanner !== undefined && sel === viewDate;
  const planner: DayPlanner | null = ownDay ? rowPlanner : usesView ? viewPlanner ?? null : selPl && selPl.date === sel ? selPl.p : null;
  const tripDate = sel;
  const timeLabel = ownDay ? rowTime : null;
  const duration = ownDay ? rowDuration : null;
  const tz: string | undefined = tripTz ?? rowPlanner?.run?.params?.tz ?? planner?.run?.params?.tz;   // the trip's own zone first (parity Q-17)
  const week = rowPlanner?.week ?? planner?.week ?? null;
  const run = planner?.run ?? null;
  const rowRun = rowPlanner?.run ?? null;
  const clock = useTripClock(tz);
  const today = clock.date;   // the trip's date, not the phone's
  // The day strip starts today (S15: it opened on three days that were over and cut today's tile), plus this page's own
  // day when that is earlier, so a page for a past visit still shows its day.
  const stripDays = useMemo(() => days.filter((d: any) => d.date && (d.date >= today || d.date === rowDate || d.date === sel)), [days, today, rowDate, sel]);
  const stripDates = useMemo(() => stripDays.map((d: any) => d.date as string), [stripDays]);
  // each date's sky from the T plan shown for it (this page's day: the plan on screen; the strip's other days: the week's
  // plan of that day), so the chart and the cards' CHANCE come from one build, weighed alike (parity Q-09 / Q-10). Read
  // once for the strip: a tap on a day card shows the same curve its card draws.
  const beforeOf = (d: string) => (d === rowDate ? rowRun?.created_at : week?.byDate.get(d)?.run?.created_at) ?? null;
  const curves = useSkyCurves(tripId, stripDates, rowRun?.id ?? null, beforeOf);   // read again when T's plan changes
  const lightOnly = isLightOnly(run);
  const got = tripDate ? curves.get(tripDate) : undefined;
  // a day T planned on typical light has no forecast behind it: no sky, whatever a build may hold
  const curve: TCurve | undefined = lightOnly ? null : got === false ? undefined : got;
  // Past the forecast: T's own light-only curve for this stop, drawn dotted (typical light; parity Q-07).
  const [typical, setTypical] = useState<TypicalSlot[] | null>(null);
  useEffect(() => {
    setTypical(null);
    if (!tripDate || curve !== null) return;
    let alive = true;
    fetchTypicalCurve(stopId, tripDate).then(c => { if (alive) setTypical(c.length ? c : null); }).catch(() => {});
    return () => { alive = false; };
  }, [stopId, tripDate, curve === null]);
  // Phil's mark for this place (shown on a visit that is over); kept in step with the settings below.
  // the server's answer, else the phone's copy with no signal (offline bug, Dec 2026: the card read "Not rated")
  const { setting, shots, known: settingKnown, offline: settingOffline, setSetting } = useStopSettings(stopId, tripId);

  const slots = curve?.slots ?? null;
  const at = (t: string) => tzMinutes(t, tz);
  const youMin = labelMinutes(timeLabel);
  const endMin = youMin != null ? youMin + Math.max(0, duration ?? 0) : null;
  // the row's own visit (the strip's words and the settings' mark speak of it whatever day is shown). Opened from a card
  // that T moves on this day (7 Dec 2026, F3: Mon's Moulton, your 8:30 AM, T's 11:30 AM): over / under way by T's time,
  // the time the trip page's card shows (it read "This visit is over" at 12:35 PM while the trip page had it under way).
  const rowYou = labelMinutes(rowTime);
  const byT = viewDate === rowDate && !!tTime && labelMinutes(tTime) != null;
  const judgeMin = byT ? labelMinutes(tTime) : rowYou;
  // T's own stay at that time (Moulton 11:30 AM - 3:45 PM), else your row's length
  const tStay = byT ? (rowPlanner?.best?.visits ?? []).find(v => v.start && v.end && samePlace(week, v.stop_id, stopId)
    && Math.abs((tzMinutes(v.start, tz) ?? -999) - judgeMin!) < 10) : null;
  const judgeEnd = judgeMin == null ? null : tStay ? tzMinutes(tStay.end!, tz) ?? judgeMin : judgeMin + Math.max(0, rowDuration ?? 0);
  const rowOver = visitOver(rowDate, judgeMin, judgeEnd, today, clock.min);
  // another day than the row's has no visit of yours: over only when the whole day is
  const over = ownDay ? rowOver : !!tripDate && tripDate < today;
  // T's visit of the place on another shown day (the one at the dashed card's time when opened from it)
  const tOnSel = useMemo(() => {
    if (ownDay) return null;
    const vs = (planner?.best?.visits ?? []).filter(v => samePlace(week, v.stop_id, stopId) && v.p_good != null && v.start);
    const want = tripDate === viewDate ? labelMinutes(tTime) : null;
    if (want == null || vs.length < 2) return vs[0] ?? null;
    return vs.reduce((a, b) => Math.abs((tzMinutes(b.start!, tz) ?? 0) - want) < Math.abs((tzMinutes(a.start!, tz) ?? 0) - want) ? b : a);
  }, [ownDay, planner, week, stopId, tripDate, viewDate, tTime, tz]);
  // The one number: the same stopHint the trip page's card reads (same plan, same visit, same time). On another day: T's
  // visit there at T's time (the dashed card's own number).
  const hint = stopHint(stopId, planner, name, ownDay ? timeLabel : tOnSel?.start ? clock12(tOnSel.start, tz) : tripDate === viewDate ? tTime ?? null : null);
  const cloudOk = !!planner?.cloudOk?.has(stopId);
  // one reading of the stay for this card and the weather card's headline (stopPagePure judgeStay): 45 min or more is
  // judged over the whole stay
  // One daylight rule for the day's best window, the stay's best moment, the chart's BEST mark and the reasons that lean on
  // them (round 8, NEWER-2: "5:00 PM - 5:30 PM · best of the day" with sunset at 4:46 PM on the same page).
  const lit = useMemo(() => {
    const st: any = days.flatMap((d: any) => d.stops ?? []).find((x: any) => x.id === stopId);
    return daylit(st?.lat, st?.lng);
  }, [days, stopId]);
  // a stay under way today is read from now on (its best moment can't be one already behind you)
  const stayCut = !!tripDate && tripDate === today && youMin != null && clock.min > youMin;
  const stayOk = aheadOk(lit, stayCut ? clock.min : null, at);
  const stay = judgeStay(slots, s => at(s.t), s => s.pct, youMin, duration, stayOk ? (s => stayOk(s.t)) : null);
  // a stay that runs past sunset says so, as the trip page's card does (sweep 2 #7, B-16: Jenny Lake 10:45 AM - 5:15 PM,
  // sunset 4:47 PM, no word on its page)
  const lateEnd = useMemo(() => {
    if (!ownDay) return null;
    const st: any = days.flatMap((d: any) => d.stops ?? []).find((x: any) => x.id === stopId);
    return lateEndLine(tripMs(tripDate, youMin, tz), tripMs(tripDate, endMin, tz), st?.lat, st?.lng, over,
      ms => clockAt(new Date(ms), tz));
  }, [days, stopId, tripDate, youMin, endMin, tz, over, ownDay]);
  // A photo stop (rated, or a shot row on the trip): the only kind T gives a chance.
  const photo = !!planner?.tiers?.get(stopId) || days.flatMap((d: any) => d.stops ?? []).some((x: any) => x.id === stopId && x.shot_type && x.shot_type !== 'logistics');
  // exactly the card's number when T has a visit of the place at this row's time. When it has none within 20 min (a row
  // added or moved after T planned, or T's visit at another time of day: stopHint offTime), the row's own time is read off
  // this page's day curve, the same sky the card's number comes from (look-around #4 / #5); "No chance for this stop at
  // this time." only when there is no curve either.
  const own = (!hint || hint.offTime) && !over && photo && slots
    ? rowChance(slots, s => at(s.t), s => s.pct, youMin, duration, lit ? (s => lit(s.t)) : null) : null;
  const p: number | null = own ? own.p : hint && !hint.done ? hint.p : null;
  const dark = own ? own.dark : hint?.dark ?? null;
  // a day T planned on typical light shows no number, as on the trip page ("No forecast yet · typical light")
  const typicalDay = lightOnly || (!run && curve === null);
  const light = own ? null : lightWord(hint?.light);   // the light word belongs to T's visit, not to a curve reading
  // Phil's mark for the place: his settings row, else the plan's own reading of the marks (round 14 used both)
  const mark = setting?.shot_status ?? (planner?.nailed?.has(stopId) ? 'nailed' : planner?.got?.has(stopId) ? 'got' : null);
  // round 14 (N5-6: nailed Glacier View's page read "Long shot · 30% CHANCE" and "Thursday 3 Dec: Long shot, best day"):
  // a nailed place is done for the trip: "Nailed", no chance word, no number and no best day
  const nailedHere = mark === 'nailed' || !!planner?.nailed?.has(stopId);
  // sweep 2 (#2 / #8): one set of words for the mark, as the day page: "Not marked" for a past visit Phil never marked
  // (not "Over" / "Not shot yet"), and a mark names the day of the visit that earned it ("Nailed Sat", "Nailed Sat 28 Nov";
  // Glacier View's Thursday page said "Nailed it" for a Saturday nail)
  const markOn = planner?.markedOn?.get(stopId) ?? null;
  const mw = markWords(mark, markOn, rowDate);
  const nailedLine = mw.line.startsWith('Nailed ') ? mw.line : 'Nailed';
  const vd: Verdict | null = p != null && !dark && !cloudOk && !typicalDay && !nailedHere ? verdictOf(p) : null;

  // today: only what is still ahead (bug hunt 2, R4); another day: its whole daylight, as before
  const isToday = !!tripDate && tripDate === today;
  const litAhead = aheadOk(lit, isToday ? clock.min : null, at);
  const win = slots ? bestWindow(slots, litAhead) : null;
  const winText = win && slots ? `${clock12(slots[win[0]].t, tz)} – ${minutesLabel((at(slots[win[1]].t) ?? 0) + 15)}` : null;
  const winFrom = win && slots ? at(slots[win[0]].t) : null, winTo = win && slots ? (at(slots[win[1]].t) ?? 0) + 15 : null;
  // another day shown where T has no visit of the place: that day's best daylight chance, the number its day card shows
  const dayBest = !ownDay && !!planner && p == null && slots && slots.length ? bestPct(slots, litAhead) : -1;
  const dayBestVd: Verdict | null = dayBest >= 0 && !cloudOk ? verdictOf(dayBest / 100) : null;
  // Is THIS row one T's plan leaves out (the trip page's faded row)? Then the page says what the faded row and the chip say
  // (round 15, N7-5: Thu's 9:45 AM Snake River read "T goes 7:30 AM" here, "→ Wed" on the chip): plannerDay skipWhy.
  const why = useMemo(() => {
    const d: any = days.find((x: any) => x.date === tripDate);
    if (!d || !planner?.best || !tripDate) return null;
    const ch = dayChanges(d.stops ?? [], days, planner.mine, planner.best, tz, id => planner.tiers.get(id) ?? null,
      tripDate === today ? clock.min : null, today).find(c => c.stop_id === stopId);
    return ch?.kind === 'skipped' ? skipWhy(planner, stopId, tripDate, today, name) : null;
  }, [days, tripDate, planner, tz, today, Math.floor(clock.min / 5), stopId, name]);
  const bestV0 = planner?.best?.visits.find(v => samePlace(week, v.stop_id, stopId) && v.p_good != null) ?? null;
  // left out and taken to another day: no "T goes" at another visit of this day
  const bestV = !ownDay ? tOnSel : why && why.kind !== 'kept' ? null : why?.kind === 'kept' ? why.visit : bestV0;
  // When T itself plans this stop: this day at another time than yours, else the day T does it, else that T leaves it out.
  const tMin = bestV?.start ? tzMinutes(bestV.start, tz) : null;
  const tDiffers = tMin != null && (youMin == null || Math.abs(tMin - youMin) >= 10);
  // where T does it instead: the day the trip page's faded card and Details name (plannerWeekPure movedTo)
  const other = !ownDay ? null : why ? (why.kind === 'moved' ? why.to : null) : !bestV && tripDate ? movedTo(week, stopId, tripDate, today) : null;
  // T's own visit at T's time: the same stopHint the trip page's T row reads at that time, so "T goes 4:30 PM · 47%" is the
  // card's own number (emulator run 3, 1 Dec 2026: Cunningham Wed, your 8:40 AM 27% here, T's 4:30 PM row 47%, and the
  // page showed T's time with a word but not the number).
  const tHint = bestV?.start ? stopHint(stopId, planner, name, clock12(bestV.start, tz)) : null;
  const tP: number | null = tHint && !tHint.done ? tHint.p : bestV?.p_good ?? null;
  const bestVd = tP != null ? verdictOf(tP) : null;
  const tPct = tP != null && !typicalDay ? `${Math.round(tP * 100)}%` : null;
  // S6: when T goes at a time outside the day's best window, a few words why, only from what the plan shows.
  // T's plan for the day as a route in trip minutes (where T is, waits or drives at any time): the true reasons below
  // (round 12, R3-3 / S6: say what T's plan does at your time, never a made-up reason)
  const route = useMemo(() => (planner?.best?.visits ?? []).filter(v => !samePlace(week, v.stop_id, stopId) && v.start)
    .map(v => ({ name: v.name, arrive: v.arrive ? tzMinutes(v.arrive, tz) : null, from: tzMinutes(v.start!, tz), to: v.end ? tzMinutes(v.end, tz) : null,
      drive: v.drive_min ?? null })), [planner?.best, week, stopId, tz]);
  const tLower = tP != null && p != null && Math.round(100 * tP) < Math.round(100 * p) - 2;
  const tWhy = (() => {
    if (!tDiffers || tMin == null || !ownDay) return null;   // another day: no time of yours to explain against
    if (!tLower && (winFrom == null || winTo == null || (tMin >= winFrom - 10 && tMin <= winTo + 10))) return null;
    if (cloudOk) return 'fine in cloud, so any hour works';
    return tMoveWhy({ visits: route.filter(v => v.to != null), winFrom, winTo, youFrom: youMin, youTo: endMin, youLabel: timeLabel, tP, youP: p });
  })();
  // T does the stop on another day: the two chances plainly and what T's plan does at your time (the same words as Details)
  const mb = other && tripDate ? mineLeftOut(week, stopId, tripDate) : null;
  const otherWhy = other && !over ? [
    // one rule with Details (round 15, N6-1): compared with this visit, the one T leaves out, named by its time when your
    // list has the place more than once that day
    !isLightOnly(other.run) && other.visit.p_good != null && p != null
      ? chanceCmp(other.visit.p_good, p, mb && mb.count > 1 ? timeLabel : null) : null,
    // a reason only when T's plan is at another stop during your time (round 13: a wait or a free slot is no reason)
    timeLabel ? takenBy(route, youMin, endMin, timeLabel) : null,
  ].filter(Boolean).join(' · ') : '';
  const tLine: React.ReactNode = !week || !tripDate || over ? null
    : why?.kind === 'kept' && bestV?.start ? <>T keeps the <Text style={st.yoursB}>{clock12(bestV.start, tz)}</Text> visit instead{tPct ? ` · ${tPct}` : ''}</>
    : bestV?.start ? (tDiffers ? <>T goes <Text style={st.yoursB}>{clock12(bestV.start, tz)}</Text>{tPct ? ` · ${tPct}` : ''}{bestVd && !cloudOk && !typicalDay ? <Text style={{ color: VCOLOR[bestVd], fontWeight: '700' }}> · {VERDICT_TEXT[bestVd]}</Text> : null}{tWhy ? ` · ${tWhy}` : ''}</> : null)
    : other ? <>T does it <Text style={st.yoursB}>{shortDay(other.date)}{other.visit.start ? ` ${clock12(other.visit.start, other.run?.params?.tz ?? tz)}` : ''}</Text> instead{otherWhy ? ` · ${otherWhy}` : ''}</>
    : planner?.nailed?.has(stopId) ? <>Nailed: T leaves it out</>
    : planner?.best ? <>Not in T's plan this day</> : null;
  const pressAt = useRef<{ x: number; y: number } | null>(null);
  const pill: { text: string; color: string; solid?: boolean } | null =
    over ? { text: mw.pill, color: mark === 'nailed' ? colors.signalOk : mark === 'got' ? AMBER : '#8a8a8a', solid: mark === 'nailed' }
    : nailedHere ? { text: mw.pill, color: colors.signalOk, solid: true }
    : cloudOk && p != null && !typicalDay ? { text: 'Fine in cloud', color: colors.textPrimary }
    : dark ? { text: dark === 'before sunrise' ? 'Before sunrise' : 'After sunset', color: '#8a8a8a' }
    : vd ? { text: VERDICT_TEXT[vd], color: VCOLOR[vd], solid: vd === 'good' } : null;
  // "At your 6:25 AM – 10:30 AM: best around 8:00 AM, inside your stay" (S9) / "At your 7:15 AM: before sunrise"
  // a stop under way today says so beside the same number its trip card shows (NEW-4, round 5)
  // (by T's time when the page was opened for T's moved visit: no "Under way · At your 8:30 AM" before T's 11:30 AM, F3)
  const underWay = !over && !!tripDate && tripDate === today && youMin != null && judgeMin === youMin && clock.min >= youMin && clock.min < (endMin ?? youMin + 1);
  const range = stay.long ? `${timeLabel} – ${minutesLabel(endMin!)}` : timeLabel;
  const youText0 = youMin == null ? null : over ? null
    : dark ? `At your ${range}: ${dark}`
    : stay.long ? (stay.best ? `At your ${range}: best around ${minutesLabel(stay.best.min)}, inside your stay`
      : stayCut ? `At your ${range}: no daylight left in your stay` : `At your ${range}: judged over the whole stay`)
    : `At your ${timeLabel}${light ? ` · ${light}` : ''}`;
  const youText = youText0 && underWay ? `Under way · ${youText0}` : youText0;
  // T's plan holds this visit and stays longer than your end (round 15, N7-1): said under your times, as on the trip page
  const staysTo = !over && !why && youMin != null ? tStaysTo({ id: stopId, name, time_label: timeLabel, duration_minutes: duration }, planner?.best, tz) : null;

  return (
    <View style={st.card}>
      {!ownDay && !usesView && sel && tripId ? <PlannerFor key={sel} tripId={tripId} date={sel} days={days} onPlanner={(date, p) => setSelPl({ date, p })} /> : null}
      <View style={st.hd}>
        <Text style={st.lbl}>T · {tripDate ? format(parseISO(tripDate), 'EEE d MMM').toUpperCase() : 'THIS STOP'}</Text>
        {pill ? <Text style={[st.pill, pill.solid ? st.pillOk : { color: pill.color, borderColor: pill.color }]}>{pill.text}</Text> : null}
      </View>
      {!tripDate ? <Text style={st.yours}>This stop isn't on a dated day.</Text> : (
        <>
          <View style={st.best}>
            {over ? (
              <>
                <Text style={st.overT}>This visit is over</Text>
                <Text style={st.q} accessibilityLabel={mw.line}>{mw.line}</Text>
              </>
            ) : nailedHere ? <Text style={st.q} accessibilityLabel={`${nailedLine}: done for this trip`}>{nailedLine}: done for this trip</Text>
              : typicalDay ? <Text style={st.q} accessibilityLabel="No forecast yet">No forecast yet · typical light</Text>
              : p != null ? (
                <View style={st.numRow} accessibilityLabel={`${Math.round(p * 100)} percent chance${cloudOk ? ', fine in cloud' : vd ? `, ${VERDICT_TEXT[vd]}` : ''}`}>
                  <Text style={[st.num, vd ? { color: VCOLOR[vd] } : null]}>{Math.round(p * 100)}%</Text>
                  <Text style={st.numK}>CHANCE</Text>
                </View>
              ) : dayBest >= 0 ? (
                <View style={st.numRow} accessibilityLabel={`${dayBest} percent chance at best ${isToday ? 'for the rest of today' : 'that day'}${cloudOk ? ', fine in cloud' : dayBestVd ? `, ${VERDICT_TEXT[dayBestVd]}` : ''}`}>
                  <Text style={[st.num, dayBestVd ? { color: VCOLOR[dayBestVd] } : null]}>{dayBest}%</Text>
                  <Text style={st.numK}>{isToday ? 'BEST LEFT TODAY' : 'BEST THAT DAY'}</Text>
                </View>
              ) : !planner ? <Text style={st.q}>Loading T's chances…</Text>
              : !photo
                ? <Text style={st.q}>Not a photo stop: T gives it no chance.</Text>
                : <Text style={st.q}>No chance for this stop at this time.</Text>}
          </View>
          {youText ? <Text style={st.yours} numberOfLines={2}>{youText}</Text> : null}
          {lateEnd ? <Text style={[st.yours, { color: AMBER, fontWeight: '600' }]} accessibilityLabel={lateEnd}>{lateEnd}</Text> : null}
          {staysTo ? <Text style={st.yours} accessibilityLabel={`T stays to ${staysTo}`}>T stays to {staysTo}</Text> : null}
          {!over && tripDate === today && youMin != null && youMin <= clock.min + 60 && p != null && !typicalDay && camerasDisagree(camNow, Math.round(p * 100))
            ? <Text style={[st.yours, { color: AMBER, fontWeight: '600' }]} accessibilityLabel={camNowText(camNow!)}>{camNowText(camNow!)}</Text> : null}
          {!over && !nailedHere && winText && curve ? (
            <Text style={st.yours} numberOfLines={2} accessibilityLabel={`Best time ${winText}`}>
              <Text style={st.yoursB}>{winText}</Text>
              {/* the count and the number (look-around #10): "· best of the day, peaks out in 5 of 6 forecasts · 64%" */}
              {` · ${isToday ? 'best left today' : 'best of the day'}, ${peaksOutIn(slots![win![0]].good, slots![win![0]].of, slots![win![0]].pct)} · ${Math.round(slots![win![0]].pct)}%`}
            </Text>
          ) : null}
          {tLine ? <Text style={st.yours} numberOfLines={4} accessibilityLabel="When T plans this stop">{tLine}</Text> : null}
          <View style={st.chart}>
            <TDayChart lit={lit} done={nailedHere} tMin={tDiffers && !over ? tMin : null} goodAt={70} slots={slots} typical={typical ? typical.map(s => ({ t: s.slot_at, pct: Math.round(s.p_good * 100) })) : null}
              tz={tz} nowMin={tripDate === today ? clock.min : null} nowLabel={clock.label.replace(' AM', '').replace(' PM', '')} youMin={youMin} youLabel={youMin != null ? minutesLabel(youMin).replace(' AM', '').replace(' PM', '') : null} />
          </View>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={st.days} accessibilityLabel="T's verdict for this stop on each day">
            {stripDays.map((d: any) => {
              const past = d.date < today;
              const td = week?.byDate.get(d.date);
              // the day's highest shown chance for the place, T's visit or your own row (services/bestDay placeOnDay, the
              // same reading that picks the "best" tile)
              const ahead = placeOnDay(week, stopId, d.date, today, new Date())[0]?.visit ?? null;
              // Today, this page's own visit is over and nothing of the place is ahead: it was earlier, no verdict (round 10,
              // R3-12: Taggart's Tue tile read "Good bet" at 3:21 PM, its 6:30 AM stay over, while Cunningham's read "T had it
              // at 7:15 AM"). One wording for both: "Earlier".
              const mineEarlier = !ahead && d.date === today && d.date === rowDate && rowOver;
              const v = ahead ?? (d.date === rowDate && !mineEarlier ? mineVisit(week, stopId, d.date) : null);
              const cg = curves.get(d.date);
              const c = cg === false ? undefined : cg;
              const typ = c === null || (td ? isLightOnly(td.run) : false);
              // The tile's word is the day's own reading of the place (the same visit placeOnDay ranks and the best-day pick
              // uses), never this page's visit on its own day (X2, round 8: Cunningham "Wed 2 · best / Long shot" read the
              // 8:40 AM visit at 23% while the Stops page's "Best: Wed · Toss-up" read the 4:30 PM visit at 50%).
              const k = v && !past && !typ && !cloudOk && !nailedHere ? verdictOf(v.p_good) : null;
              // Today, T's visit of the place is already over (NEWER-1, round 8: Cunningham's page said "Tuesday 1 Dec: not
              // in T's plan" while T's plan for Tue had it at 7:15 AM, done): say it was earlier, not that T left it out.
              const tEarlier = !v && !past && d.date === today
                ? td?.best?.visits.find(x => samePlace(week, x.stop_id, stopId) && x.start && ((x as any).done || Date.parse(x.start) <= Date.now())) ?? null : null;
              // the green box marks the day shown above (the day of the stop you opened until a card is tapped; Phil, 5 and
              // 7 Dec 2026), not a "best day": the strip shows every day's number, so no day is singled out as best; "· T"
              // says the days T goes there
              const here = d.date === sel;
              // sweep 2 (#2, B-15): a day or visit that is over reads the mark's word, as the pill and the day page ("Not
              // marked", "Nailed", "Go back"), not "Over" / "Earlier"; a day T leaves it out reads "Not planned", never a bare dash
              // today's card reads only the hours still ahead (bug hunt 2, R4: every TODAY card read the 7:15 AM 63% at 11:28 AM
              // while the rest of the day was 26% or less); with no daylight left today the card reads as a day that is over
              const cg0 = curves.get(d.date);
              const todayLeft = d.date === today && cg0 && cg0.slots.length ? bestPct(cg0.slots, aheadOk(lit, clock.min, at)) : null;
              // T's own visit of the place that day (T's plan only, not your own rows), still ahead: the white "T 3 PM"
              // tag (Phil, 5 Dec 2026, option A of the T-marker mockups: "Make t more obvious"). A T visit still ahead keeps
              // today's card on it even when no daylight slot is left to read (it runs past the last one).
              const tAhead = !past && !tEarlier && !mineEarlier && !nailedHere ? (td?.best?.visits ?? []).find(x => samePlace(week, x.stop_id, stopId) && x.start && !x.booked && !(x as any).done
                && Date.parse((x as any).end ?? x.start) > Date.now()) ?? null : null;
              const done = past || !!tEarlier || mineEarlier || (todayLeft === -1 && !tAhead);
              // Phil, 5 Dec 2026 ("I would really just wanna see the odds in those days"): every day still ahead shows its
              // odds, one reading on every card: the day's best peaks-out chance in daylight (the same sky the chart draws;
              // T's visit's own chance only when that day has no curve), never "Not planned"; a day T goes there says "· T".
              const dayPct = todayLeft != null ? todayLeft : c && c.slots.length ? bestPct(c.slots, lit) : -1;
              const oddsV = dayPct < 0 && todayLeft === -1 && tAhead ? tAhead : v;   // no slot left: T's visit's own chance
              const odds = dayPct >= 0 ? dayPct : oddsV && oddsV.p_good != null ? Math.round(oddsV.p_good * 100) : null;
              const ko = !done && !typ && !nailedHere && odds != null ? verdictOf(odds / 100) : null;
              const word = nailedHere ? (markOn && markOn !== d.date ? `Nailed ${format(parseISO(markOn), 'EEE')}` : 'Nailed') : done ? mw.tile : typ ? 'Typical' : odds != null ? `${odds}%` : 'No forecast';
              const tVisit = !done ? tAhead : null;
              const tGoes = !!tVisit;
              // T's own chance at T's time on the tag (Phil, 7 Dec 2026, option A of https://claude.ai/artifact/XD9eUVt12TT4W9G3LNauMc):
              // the big number is the day's best hour, so "T 8:30 AM" over a green 70% read as T's visit being a good bet
              // while the line above said 42%. The day shown above uses the line's own number (tP); other days T's visit.
              const tVisitP = !tGoes || typ ? null : d.date === sel && bestV && bestV.start === tVisit!.start && tP != null ? tP : tVisit!.p_good ?? null;
              const tVisitPct = tVisitP != null ? Math.round(tVisitP * 100) : null;
              const tTagText = tGoes ? (tVisitPct != null ? `T ${clock12(tVisit!.start, tz).replace(/ [AP]M$/, '')} · ${tVisitPct}%` : `T ${clock12(tVisit!.start, tz)}`) : '';
              return (
                <TouchableOpacity key={d.id} style={[st.dy, here && st.dyPick]} activeOpacity={0.8}
                  onPressIn={e => { pressAt.current = { x: e.nativeEvent.pageX, y: e.nativeEvent.pageY }; }}
                  onPress={e => {
                    // a swipe that ended on a card is not a tap (emulator run 186: a page swipe opened Sunday)
                    const pp = pressAt.current;
                    if (pp && (Math.abs(e.nativeEvent.pageX - pp.x) > 10 || Math.abs(e.nativeEvent.pageY - pp.y) > 10)) return;
                    // shows that day here (Phil, 7 Dec 2026: it used to go back to the trip page), on the whole page
                    if (onShowDay) onShowDay(d.date); else setSel(d.date);
                  }}
                  accessibilityRole="button" accessibilityLabel={`${format(parseISO(d.date), 'EEEE d MMM')}: ${nailedHere ? (markOn && markOn !== d.date ? `nailed ${format(parseISO(markOn), 'EEEE')}` : 'nailed') : past ? `over, ${mw.tile.toLowerCase()}` : tEarlier ? `T had it at ${clock12(tEarlier.start, tz)}, already over, ${mw.tile.toLowerCase()}` : mineEarlier ? `your ${rowTime ?? 'visit'}, already over, ${mw.tile.toLowerCase()}` : done ? `no daylight left, ${mw.tile.toLowerCase()}` : typ ? 'typical light' : odds != null ? `${odds} percent chance${ko ? `, ${VERDICT_TEXT[ko]}` : ''}${tGoes ? `, T goes at ${clock12(tVisit!.start, tz)}${tVisitPct != null ? ` at ${tVisitPct} percent` : ''}` : ", not in T's plan"}` : "no forecast"}${d.date === rowDate ? ', the day you opened' : ''}${here && d.date !== rowDate ? ', shown above' : ''}. Show that day`}>
                  <Text style={[st.dyA, here && { color: colors.textPrimary }]}>{format(parseISO(d.date), 'EEE d')}</Text>
                  {tGoes ? <Text style={st.tTag} numberOfLines={1} adjustsFontSizeToFit minimumFontScale={0.8} accessibilityLabel={`T goes at ${clock12(tVisit!.start, tz)}${tVisitPct != null ? `, ${tVisitPct} percent at T's time` : ''}`}>{tTagText}</Text> : <View style={st.tTagGap} />}
                  <Text style={[st.dyV, ko && st.dyPct, { color: ko ? VCOLOR[ko] : '#666666' }]} numberOfLines={1} adjustsFontSizeToFit>{word}</Text>
                  <MiniCurve values={c ? c.slots.map(x => x.pct) : null} width={64} height={16} dim={past || !ko || ko === 'skip'} />
                </TouchableOpacity>
              );
            })}
          </ScrollView>
        </>
      )}
      <SettingsFold stopId={stopId} tripId={tripId} setting={setting} shots={shots} onSetting={setSetting} known={settingKnown} offline={settingOffline}
        markAt={pastVisitAt(rowDate, judgeMin, tz, today)}
        markText={mark ? mw.line.replace(/^You marked (it|this visit): /, '') : rowOver ? 'Not marked' : null} />
    </View>
  );
}

// Reads one other day's T plan for the card (the trip page's useDayPlanner for that day), keyed by the date so a new day
// never shows the last day's plan while it loads.
function PlannerFor({ tripId, date, days, onPlanner }: { tripId: string; date: string; days: any[]; onPlanner: (date: string, p: DayPlanner | null) => void }) {
  const p = useDayPlanner(tripId, date, days);
  useEffect(() => { onPlanner(date, p); }, [p, date]);
  return null;
}

// One summary line that opens into segmented rows. Every change is saved as Phil's own setting and T re-plans by itself
// 4 s after the last tap (one request for several taps).
function SettingsFold({ stopId, tripId, setting, shots, onSetting: setSetting, markText, markAt, known, offline }: {
  stopId: string; tripId: string | null; setting: StopSettings | null; shots: StopShot[]; onSetting: (s: StopSettings | null) => void;
  // known: the server or the phone said something about this stop (else nothing is shown, never "Not rated");
  // offline: what is shown is the phone's copy (no signal), so changes can't be saved now
  known?: boolean; offline?: boolean;
  // when a mark tapped here was earned: the visit's start on a day already over (cardWeather pastVisitAt), else null = now
  markAt?: string | null;
  // the mark as the card above says it ("Nailed Sat 28 Nov", "Not marked" on a visit that is over); null = the plain words
  markText?: string | null;
}) {
  const [open, setOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [changed, setChanged] = useState(false);
  const { currentTripData } = useTripStore();
  const nowRun = useReplanNow(tripId);
  // the 4 s wait lives outside this screen (services/replanSoon; bug hunt 2, R3): leaving the page within 4 s of a change
  // still sends the re-plan, and the stop section's own changes share the same one request
  const waiting = useReplanSoon(tripId);
  const doneRef = useRef(() => setChanged(false));
  useEffect(() => () => forgetReplanSoon(doneRef.current), []);
  const replanSoon = () => {
    if (!tripId) return;
    setChanged(true);
    queueReplan(tripId, currentTripData?.trip?.title, doneRef.current);
  };
  const run = async (fn: () => Promise<StopSettings | null>) => {
    setSaving(true); setError(null);
    try { const s = await fn(); forgetTiers(); if (s) setSetting(s); replanSoon(); }
    catch (e: any) { setError(/network|fetch/i.test(String(e?.message)) ? 'No connection. Try again when you have signal.' : String(e?.message ?? e)); }
    setSaving(false);
  };
  const save = (patch: Parameters<typeof saveStopSettings>[1]) => run(() => saveStopSettings(stopId, patch));
  const status = setting?.shot_status ?? null;
  const tier = setting?.tier ?? null;
  const lights = setting?.light_wanted ?? [];
  const star = shots.find(x => x.vantage_id === setting?.star_vantage_id) ?? null;
  // repeated names numbered so each shot can be told apart (round 12, R4-3)
  const shotNames = numberRepeats(shots.map(x => `${x.code ? `${x.code} ` : ''}${shotLabel(x.name)}`))  // code first (Phil, 11 Dec 2026);
  const lightWords = LIGHT_CHOICES.filter(c => lights.includes(c.key)).map(c => c.text);
  // nothing known yet (no signal and no saved copy): no tier word and no mark at all, never "Not rated" / "Not shot yet"
  const summary = !setting && !known ? '' : [tier ?? 'Not rated', lightWords.length ? lightWords.join(', ') : null, star ? `★ ${shotNames[shots.indexOf(star)]}` : null].filter(Boolean).join(' · ');
  const statusText = !setting && !known ? (markText ?? '') : markText ?? (status === 'nailed' ? 'Nailed it' : status === 'got' ? 'Go back for better' : 'Not shot yet');
  const offText = offline ? (setting ? 'No signal · saved settings' : 'No signal · settings not saved on this phone yet') : null;
  const toggleLight = (l: Light) => {
    const next = lights.includes(l) ? lights.filter(x => x !== l) : [...lights, l];
    save({ light_wanted: LIGHT_CHOICES.map(c => c.key).filter(k => next.includes(k)) });
  };
  const chooseShot = (s: ShotStatus) => {
    if (s === status) return;
    run(async () => { await markShot(stopId, s, markAt ?? null); return setting ? { ...setting, shot_status: s } : null; });
  };
  if (!open) {
    return (
      <TouchableOpacity style={st.set} onPress={() => setOpen(true)} activeOpacity={0.8} accessibilityRole="button"
        accessibilityLabel={`Stop settings: ${[summary, statusText, offText].filter(Boolean).join('. ') || 'not loaded'}. Open the settings`}>
        <View style={{ flex: 1, minWidth: 0 }}>
          <Text style={st.sum} numberOfLines={1}>{setting ? summary : 'Settings'}</Text>
          <Text style={st.sumSub}>{changed || waiting || nowRun.phase === 'running' ? 'Saved · T is re-planning' : [statusText, offText].filter(Boolean).join(' · ')}</Text>
        </View>
        <Text style={st.chev}>⌄</Text>
      </TouchableOpacity>
    );
  }
  return (
    <View style={st.setx}>
      <Row k="SHOT">
        <Seg items={[{ k: null as ShotStatus, t: 'Not yet' }, { k: 'got' as ShotStatus, t: 'Go back' }, { k: 'nailed' as ShotStatus, t: 'Nailed' }]}
          on={x => x === status} label={x => (x === 'got' ? 'Go back for better' : x === 'nailed' ? 'Nailed it' : 'Missed it')}
          onPress={chooseShot} disabled={saving} />
      </Row>
      <Row k="TIER">
        <Seg items={TIER_CHOICES.map(t => ({ k: t, t }))} on={x => x === tier} label={x => `Tier ${x}`}
          onPress={x => save({ tier: tier === x ? null : x })} disabled={saving} />
      </Row>
      <Row k="LIGHT">
        <View style={st.tg}>
          {LIGHT_CHOICES.map(l => <Tog key={l.key} t={l.text} on={lights.includes(l.key)} onPress={() => toggleLight(l.key)} disabled={saving} />)}
          <Tog t="Fog is good" on={!!setting?.fog_wanted} onPress={() => save({ fog_wanted: !setting?.fog_wanted })} disabled={saving} />
          <Tog t="Fine under cloud" on={setting?.needs_peaks === false} onPress={() => save({ needs_peaks: setting?.needs_peaks === false })} disabled={saving} />
        </View>
      </Row>
      {shots.length ? (
        <Row k="★ SHOT">
          <View style={st.tg}>
            {shots.map((x, i) => (
              <Tog key={x.vantage_id} t={`${x.vantage_id === setting?.star_vantage_id ? '★ ' : ''}${shotNames[i]}`} on={x.vantage_id === setting?.star_vantage_id}
                onPress={() => x.vantage_id !== setting?.star_vantage_id && save({ star_vantage_id: x.vantage_id })} disabled={saving} />
            ))}
          </View>
        </Row>
      ) : null}
      {offline ? <Text style={st.sumSub} accessibilityLabel="No signal: these are the settings saved on this phone. Changes need signal.">No signal: these are the settings saved on this phone. Changes need signal.</Text> : null}
      {error ? <Text style={st.err}>{error}</Text> : null}
      <TouchableOpacity style={st.close} onPress={() => setOpen(false)} accessibilityRole="button" accessibilityLabel="Close the stop settings">
        <Text style={[st.sumSub, { flex: 1 }]}>{changed || nowRun.phase === 'running' ? 'Saved · T is re-planning with it.' : 'T re-plans on its own a few seconds after a change.'}</Text>
        <Text style={st.chev}>⌃</Text>
      </TouchableOpacity>
    </View>
  );
}

function Row({ k, children }: { k: string; children: React.ReactNode }) {
  return <View style={st.srow}><Text style={st.k}>{k}</Text>{children}</View>;
}
function Seg<T>({ items, on, label, onPress, disabled }: {
  items: { k: T; t: string }[]; on: (k: T) => boolean; label: (k: T) => string; onPress: (k: T) => void; disabled?: boolean;
}) {
  return (
    <View style={st.seg}>
      {items.map((x, i) => (
        <TouchableOpacity key={String(x.k ?? 'none')} style={[st.segI, i === items.length - 1 && { borderRightWidth: 0 }, on(x.k) && st.segOn]}
          onPress={() => onPress(x.k)} disabled={disabled} accessibilityRole="button" accessibilityState={{ selected: on(x.k) }} accessibilityLabel={label(x.k)}>
          <Text style={[st.segT, on(x.k) && st.segTOn]} numberOfLines={1}>{x.t}</Text>
        </TouchableOpacity>
      ))}
    </View>
  );
}
function Tog({ t, on, onPress, disabled }: { t: string; on: boolean; onPress: () => void; disabled?: boolean }) {
  return (
    <TouchableOpacity style={[st.tog, on && st.togOn]} onPress={onPress} disabled={disabled} accessibilityRole="button" accessibilityState={{ selected: on }} accessibilityLabel={t}>
      <Text style={[st.togT, on && st.togTOn]} numberOfLines={1}>{t}</Text>
    </TouchableOpacity>
  );
}

const st = StyleSheet.create({
  card: { marginHorizontal: spacing.xl, marginBottom: spacing.lg, borderRadius: 16, backgroundColor: colors.surface, borderWidth: 1, borderColor: '#262626', overflow: 'hidden' },
  hd: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingHorizontal: 12, paddingTop: 11 },
  lbl: { fontSize: 10, letterSpacing: 1.3, color: '#8a8a8a', fontWeight: '800' },
  pill: { fontSize: 11, fontWeight: '800', borderRadius: 99, paddingHorizontal: 9, paddingVertical: 3, borderWidth: 1, overflow: 'hidden' },
  pillOk: { color: '#0c1a11', backgroundColor: colors.signalOk, borderColor: colors.signalOk },
  best: { paddingHorizontal: 12, paddingTop: 6 },
  w: { fontSize: 22, fontWeight: '700', color: colors.textPrimary },
  q: { fontSize: 12, color: '#8a8a8a', marginTop: 1 },
  numRow: { flexDirection: 'row', alignItems: 'baseline', gap: 6 },
  num: { fontSize: 26, fontWeight: '800', color: colors.textPrimary },
  numK: { fontSize: 11, fontWeight: '800', letterSpacing: 1.2, color: '#8a8a8a' },
  overT: { fontSize: 16, fontWeight: '700', color: '#dddddd' },
  yours: { paddingHorizontal: 12, paddingTop: 3, fontSize: 11.5, color: '#8a8a8a' },
  yoursB: { color: '#dddddd', fontWeight: '600' },
  chart: { paddingHorizontal: 6, paddingTop: 6 },
  days: { gap: 6, paddingHorizontal: 12, paddingTop: 10 },
  dy: { width: 80, borderRadius: 10, borderWidth: 1, borderColor: '#262626', paddingHorizontal: 6, paddingTop: 6, paddingBottom: 5, backgroundColor: '#171717' },
  dyPick: { borderColor: colors.signalOk, backgroundColor: '#0f1913' },
  dyA: { fontSize: 10, color: '#8a8a8a', fontWeight: '700' },
  dyV: { fontSize: 11, fontWeight: '800', marginTop: 1, marginBottom: 4 },
  dyPct: { fontSize: 15, marginTop: 0, marginBottom: 2 },
  tTag: { alignSelf: 'flex-start', backgroundColor: '#ffffff', color: '#000000', fontSize: 10, fontWeight: '800', borderRadius: 4, paddingHorizontal: 4, paddingVertical: 1, marginTop: 2, overflow: 'hidden' },
  tTagGap: { height: 15, marginTop: 2 },
  set: { marginTop: 12, borderTopWidth: 1, borderTopColor: '#262626', paddingHorizontal: 12, paddingTop: 10, paddingBottom: 12, flexDirection: 'row', alignItems: 'center', gap: 8 },
  sum: { fontSize: 12, color: '#dddddd', lineHeight: 18 },
  sumSub: { fontSize: 12, color: '#8a8a8a', lineHeight: 18 },
  chev: { color: '#8a8a8a', fontSize: 16 },
  setx: { marginTop: 12, borderTopWidth: 1, borderTopColor: '#262626', paddingHorizontal: 12, paddingTop: 10, paddingBottom: 12, gap: 9 },
  srow: { flexDirection: 'row', gap: 8, alignItems: 'center' },
  k: { width: 46, fontSize: 10, color: '#8a8a8a', fontWeight: '800', letterSpacing: 0.8 },
  seg: { flex: 1, flexDirection: 'row', borderWidth: 1, borderColor: '#333333', borderRadius: 9, overflow: 'hidden' },
  segI: { flex: 1, minHeight: 32, alignItems: 'center', justifyContent: 'center', borderRightWidth: 1, borderRightColor: '#2a2a2a' },
  segOn: { backgroundColor: colors.textPrimary },
  segT: { fontSize: 11, color: '#bbbbbb' },
  segTOn: { color: '#000000', fontWeight: '800' },
  tg: { flex: 1, flexDirection: 'row', flexWrap: 'wrap', gap: 5 },
  tog: { borderWidth: 1, borderColor: '#333333', borderRadius: 99, paddingHorizontal: 9, paddingVertical: 5, minHeight: 30, justifyContent: 'center' },
  togOn: { borderColor: colors.textPrimary },
  togT: { fontSize: 11, color: '#bbbbbb' },
  togTOn: { color: colors.textPrimary, fontWeight: '700' },
  err: { fontSize: 12, color: '#e74c3c' },
  close: { flexDirection: 'row', alignItems: 'center', gap: 8, minHeight: 36 },
});
