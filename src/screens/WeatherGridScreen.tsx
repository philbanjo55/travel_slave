import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  View, Text, StyleSheet, ScrollView, TouchableOpacity, RefreshControl, ActivityIndicator, Modal, BackHandler, useWindowDimensions,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useNavigation, useRoute } from '@react-navigation/native';
import { Ionicons } from '@expo/vector-icons';
import { colors, spacing } from '../theme';
import { useTripClock } from '../services/tripClock';
import { VERDICT_COLOR } from '../services/plannerWords';
import {
  buildGrid, partValue, hourValue, hourLight, bestPart, bestHour, partPast, hourPast, shade, chanceWord, chanceVerdict,
  sourcesText, sourcesOn, storyOn, fewerSources, rangeText, forecastText, tripClockText, noDaysText, LIGHT_WORDS, PART_NAMES, PART_SHORT,
  GridModel, GridRow, GridDay, Part, SetKey,
} from '../services/weatherGrid';
import { fetchGrid, savedGrid, SavedGrid, GridFail } from '../services/weatherGridData';
import { useTripStore } from '../store/tripStore';
import { openVisit } from '../services/openVisit';
import { useScoreCheck } from '../services/scoreCheck';
import {
  MARK_COLOR, MARK_GLYPH, MARK_WORD, bandResult, bandText, cellMark, hoursOf, recordFoot, sheetFoot, sheetLines, showRecord,
} from '../services/scoreCheckPure';

// Weather grid (TEST app, read only; Phil picked the drill-down mockup, 2 Dec 2026): every rated place's chance the
// peaks are out for today and the next 2 days, morning / midday / afternoon (thirds of the daylight); tap a day or a
// cell for that day by the hour, sunrise to sunset; tap an hour for what each story of T's sources says. Numbers and
// stories: services/weatherGrid. Nothing here changes a plan (no Tell T in this version).

const NAME_W = 140;      // the day view's fixed names column (R1-8: 104 split names mid-word)
const DAY_W_MAX = 84;    // one day in the 3-day grid (three cells); narrower on a small phone with 3 days (R1-9)
const DAY_W_MIN = 70;
const NAMES_MIN = 120;   // the 3-day grid keeps at least this much for the names
const ROW_H = 40;
const GAP = 2;
const CLOUD_C = '#9fb7c9';

const tierStyle = (t: string | null) => (t === 'GOD' ? { borderColor: colors.signalOk, color: colors.signalOk } : null);
const pct = (v: number | null) => (v == null ? '–' : String(v));
const cellText = (v: number | null) => (v == null ? 'no number' : `${v}%`);

export default function WeatherGridScreen() {
  const navigation = useNavigation<any>();
  const { tripId } = (useRoute().params ?? {}) as { tripId: string };
  const insets = useSafeAreaInsets();
  const { width } = useWindowDimensions();

  const [saved, setSaved] = useState<SavedGrid | null>(null);
  const [fail, setFail] = useState<GridFail | null>(null);   // why the last ask got no answer (no signal / server error)
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [key, setKey] = useState<SetKey>('all');
  const [view, setView] = useState<{ date: string; part: Part | null } | null>(null);
  const [sheet, setSheet] = useState<{ rowId: string; date: string; hi: number } | null>(null);
  // score check (7 Dec 2026): a past third's hours, T's number before each vs what the cameras saw
  const [scoreRev, setScoreRev] = useState(0);
  const score = useScoreCheck(tripId, scoreRev);
  const [scoreSheet, setScoreSheet] = useState<{ date: string; part: Part } | null>(null);

  const g: GridModel | null = useMemo(() => buildGrid(saved?.reply), [saved]);
  const tz = g?.tz ?? null;
  const clock = useTripClock(tz);
  // the trip's days, for a stop name tap (openStop below): read here, before the early return
  const trip = useTripStore((st: any) => (st.currentTripData?.trip?.id === tripId ? st.currentTripData : null));
  const nowMs = useMemo(() => Date.now(), [clock.min, clock.date]);   // past hours fade (absolute time, so no zone mix-up)
  const today = clock.date;

  const load = useCallback(async (pull = false) => {
    if (pull) { setRefreshing(true); setScoreRev(x => x + 1); }
    try {
      const x = await fetchGrid(tripId);
      setSaved(x); setFail(null);
    } catch (e) {
      const s = await savedGrid(tripId);
      setSaved(prev => prev ?? s);
      setFail((e as any)?.kind ?? 'error');
    } finally { setLoading(false); setRefreshing(false); }
  }, [tripId]);

  useEffect(() => {
    let live = true;
    savedGrid(tripId).then(s => { if (live && s) setSaved(prev => prev ?? s); }).catch(() => {});
    load();
    return () => { live = false; };
  }, [tripId, load]);

  // a story that is no longer there (new forecast) falls back to All
  useEffect(() => { if (g && key !== 'all' && !g.stories.some(s => s.key === key)) setKey('all'); }, [g, key]);
  // a day that is no longer shown closes the day view
  useEffect(() => { if (g && view && !g.days.some(d => d.date === view.date && d.forecast && d.date >= today)) setView(null); }, [g, view, today]);

  // Android back: the day view goes back to the 3 days first
  useEffect(() => {
    const sub = BackHandler.addEventListener('hardwareBackPress', () => {
      if (sheet) { setSheet(null); return true; }
      if (scoreSheet) { setScoreSheet(null); return true; }
      if (view) { setView(null); return true; }
      return false;
    });
    return () => sub.remove();
  }, [view, sheet, scoreSheet]);

  const refresh = <RefreshControl refreshing={refreshing} onRefresh={() => load(true)} tintColor={colors.textSecondary} colors={[colors.textSecondary]} />;

  // the day open in the day view (its own source count and forecast time)
  const vd0 = g && view ? g.days.find(d => d.date === view.date && d.forecast && d.date >= today) ?? null : null;
  const header = (
    <View style={styles.top}>
      <TouchableOpacity onPress={() => navigation.goBack()} style={styles.backBtn} accessibilityLabel="Back">
        <Ionicons name="chevron-back" size={22} color={colors.textPrimary} />
      </TouchableOpacity>
      <Text style={styles.title}>Weather</Text>
      {g && sourcesOn(g, vd0) > 0 ? <Text style={styles.src}>{sourcesText(g, key, vd0)}</Text> : null}
    </View>
  );
  // R1-14: no signal and a server error are different things
  const failText = (has: boolean) => fail === 'offline'
    ? (has ? `Saved ${tripClockText(saved?.at, tz)}, no signal` : 'No signal and nothing saved yet. Pull to try again.')
    : fail === 'none' ? 'T has no weather for this trip yet.'
    : fail ? (has ? `Could not load new numbers (server error). Saved ${tripClockText(saved?.at, tz)}` : 'Could not load the weather (server error). Pull to try again.')
    : '';

  if (!g) {
    return (
      <View style={[styles.screen, { paddingTop: insets.top }]}>
        {header}
        <ScrollView contentContainerStyle={styles.empty} refreshControl={refresh}>
          {loading ? <ActivityIndicator color={colors.textSecondary} />
            : <Text style={styles.mid}>{failText(false) || 'No weather yet. Pull to try again.'}</Text>}
        </ScrollView>
      </View>
    );
  }

  // R1-10: days before today (an older saved copy) are not shown at all
  const shownDays = g.days.filter(d => !today || d.date >= today);
  const fdays = shownDays.filter(d => d.forecast);
  const fewer = fewerSources(g, shownDays);

  // R1-6: the stories as full-width rows (whole names), with All first
  const intro = (dayOpen: GridDay | null) => {
    const N = sourcesOn(g, dayOpen);
    const fc = forecastText(dayOpen ? [dayOpen] : shownDays, tz);
    return (
      <View style={styles.pad}>
        <Text style={styles.when}>{dayOpen ? dayOpen.full : rangeText(shownDays)}{fc ? ` · ${fc}` : ''}</Text>
        {fail ? <Text style={styles.offline}>{failText(true)}</Text> : null}
        {!dayOpen && fewer.length ? <Text style={styles.when}>{fewer.join(' · ')}</Text> : null}
        {!dayOpen && score && showRecord(score) ? (
          <View style={styles.rec} accessible
            accessibilityLabel={`T's record this round. ${score.record.bands.map(b => `${bandText(b)}: ${bandResult(b)}`).join('. ')}. ${recordFoot(score)}`}>
            <Text style={styles.recH}>T'S RECORD · THIS ROUND</Text>
            {score.record.bands.map(b => (
              <View key={b.lo} style={styles.recR}>
                <Text style={styles.recL}>{bandText(b)}</Text>
                <Text style={styles.recV}>{bandResult(b)}</Text>
              </View>
            ))}
            <Text style={styles.recF}>{recordFoot(score)}</Text>
          </View>
        ) : null}
        {N > 0 ? (
          <View style={styles.sets}>
            <TouchableOpacity onPress={() => setKey('all')} style={[styles.setRow, key === 'all' && styles.setOn]}
              accessibilityLabel={`All ${N} sources`} accessibilityState={{ selected: key === 'all' }}>
              <Text style={styles.setN}>All {N}</Text>
              <Text style={styles.setName}>average of every source</Text>
            </TouchableOpacity>
            {g.stories.map(s => {
              const k = dayOpen ? storyOn(g, s.key, dayOpen) : s.n;
              if (dayOpen && !k) return null;   // review 2, N2-1: a story with no source that day is not offered ("0 of 4")
              return (
                <TouchableOpacity key={s.key} onPress={() => setKey(s.key)} style={[styles.setRow, key === s.key && styles.setOn]}
                  accessibilityLabel={`Story: ${k} of ${N}, ${s.name}`} accessibilityState={{ selected: key === s.key }}>
                  <Text style={styles.setN}>{k} of {N}</Text>
                  <Text style={styles.setName} numberOfLines={2}>{s.name}</Text>
                </TouchableOpacity>
              );
            })}
          </View>
        ) : null}
      </View>
    );
  };

  // A tap on a stop's name opens its stop page (Phil, 7 Dec 2026: "click in and go to that stop on the left bar"), through
  // the one rule every screen uses (services/openVisit): on a day's hours, your row of the place on that day, else its
  // next row not yet over with that day shown; on the 3-day grid, its next row not yet over.
  const openStop = (r: GridRow) => {
    const days = (trip?.days ?? []) as any[];
    const o = openVisit({ stopId: r.id, name: r.name }, view?.date ? { date: view.date } : null, days,
      { date: clock.date, min: clock.min }, (trip as any)?.aside ?? []);
    navigation.navigate('StopDetail', o
      ? { stopId: o.stopId, dayId: o.dayId, ...(o.viewDate ? { viewDate: o.viewDate } : {}) }
      : { stopId: r.id, dayId: null });
  };
  const nameCell = (r: GridRow, style?: any) => (
    <TouchableOpacity key={r.id} style={[styles.nm, style]} onPress={() => openStop(r)} activeOpacity={0.6}
      accessibilityRole="button" accessibilityLabel={`${r.name}. Open its stop page`}>
      <View style={styles.nmRow}>
        {/* review 2, N2-7: fine-in-cloud is a small cloud mark under the tier letter, so the name keeps two lines and the
            row its height */}
        {r.tier || r.cloudOk ? (
          <View style={styles.marks}>
            {r.tier ? <View style={[styles.tier, tierStyle(r.tier)]}><Text style={[styles.tierText, tierStyle(r.tier)]}>{r.tier}</Text></View> : null}
            {r.cloudOk ? <Ionicons name="cloud-outline" size={12} color={CLOUD_C} accessible accessibilityLabel="Fine in cloud" /> : null}
          </View>
        ) : null}
        <Text style={styles.nmText} numberOfLines={2}>{r.name}</Text>
      </View>
    </TouchableOpacity>
  );

  const noFc = shownDays.filter(d => !d.forecast);
  const noFcLine = noFc.length ? (
    <Text style={styles.legendText}>{noFc.map(d => d.dow).join(', ')}: No forecast yet</Text>
  ) : null;

  // ---- the 3-day grid ------------------------------------------------------------------------------------------------
  const DAY_W = Math.max(DAY_W_MIN, Math.min(DAY_W_MAX,
    Math.floor((width - 2 * spacing.md - NAMES_MIN - 5 * shownDays.length) / Math.max(1, shownDays.length))));
  const grid = () => (
    <ScrollView contentContainerStyle={{ paddingBottom: insets.bottom + spacing.xl }} refreshControl={refresh}>
      {intro(null)}
      {!shownDays.length ? <Text style={[styles.pad, styles.mid]}>{noDaysText(g, today)}</Text> : null}
      <View style={[styles.pad, styles.gh]}>
        <View style={{ flex: 1 }} />
        {shownDays.map(d => d.forecast ? (
          <TouchableOpacity key={d.date} style={[styles.dayb, { width: DAY_W }]} onPress={() => setView({ date: d.date, part: null })}
            accessibilityLabel={`Open ${d.full} by the hour`}>
            <Text style={styles.daybText}>{d.dow.toUpperCase()} {d.full.split(' ')[1]}<Text style={{ color: colors.signalOk }}> ›</Text></Text>
            <View style={styles.daybParts}>{PART_SHORT.map(p => <Text key={p} style={styles.daybPart}>{p}</Text>)}</View>
          </TouchableOpacity>
        ) : (
          <View key={d.date} style={[styles.dayb, styles.daybOff, { width: DAY_W }]} accessibilityLabel="No forecast yet">
            <Text style={[styles.daybText, { color: colors.textSecondary }]}>{d.dow.toUpperCase()} {d.full.split(' ')[1]}</Text>
            <Text style={styles.daybPart}>No forecast</Text>
          </View>
        ))}
      </View>
      {g.rows.map(r => {
        const b = bestPart(g, r, key, nowMs, shownDays);
        return (
          <View key={r.id} style={[styles.pad, styles.gr]}>
            {nameCell(r, { flex: 1 })}
            {shownDays.map(d => (
              <View key={d.date} style={[styles.tri, { width: DAY_W }]}>
                {d.forecast ? ([0, 1, 2] as Part[]).map(p => {
                  const v = partValue(g, d, p, key, nowMs);
                  const best = !!b && b.date === d.date && b.part === p;
                  const past = partPast(d, p, nowMs);
                  // score check: a third that is over gets a mark from the cameras (its hours, graded by the server)
                  const mk = past ? cellMark(hoursOf(score, d.date, d.parts[p].map(k => d.hours[k].h))) : null;
                  const label = `${r.name} ${d.dow} ${PART_NAMES[p]}: ${cellText(v)}${best ? ', best' : ''}`;
                  if (!mk) return (
                    <TouchableOpacity key={p} onPress={() => setView({ date: d.date, part: p })}
                      style={[styles.cell, { backgroundColor: shade(v) }, best && styles.cellBest, past && styles.past]}
                      accessibilityLabel={label}>
                      <Text style={[styles.cellText, best && styles.cellTextBest]}>{pct(v)}</Text>
                    </TouchableOpacity>
                  );
                  return (
                    <View key={p} style={styles.cellWrap}>
                      <TouchableOpacity onPress={() => setScoreSheet({ date: d.date, part: p })}
                        style={[styles.cell, styles.cellIn, { backgroundColor: shade(v) }, best && styles.cellBest, styles.past]}
                        accessibilityLabel={`${label}; checked: ${MARK_WORD[mk]}`}>
                        <Text style={[styles.cellText, best && styles.cellTextBest]}>{pct(v)}</Text>
                      </TouchableOpacity>
                      <View pointerEvents="none" style={[styles.mk, { backgroundColor: MARK_COLOR[mk] }]} accessible={false}>
                        <Text style={styles.mkText}>{MARK_GLYPH[mk]}</Text>
                      </View>
                    </View>
                  );
                }) : (
                  <View style={[styles.cell, styles.cellNone]} accessible={false}><Text style={styles.cellText}>–</Text></View>
                )}
              </View>
            ))}
          </View>
        );
      })}
      {/* review 2, N2-8: no key while no day has a number to tap */}
      {fdays.length ? (
        <View style={[styles.pad, styles.legend]}>
          <View style={styles.legendBox} /><Text style={styles.legendText}>best slot still ahead · tap for hours</Text>
        </View>
      ) : null}
      <View style={styles.pad}>{noFcLine}</View>
    </ScrollView>
  );

  // ---- one day by the hour ------------------------------------------------------------------------------------------
  const dayView = (d: GridDay, part: Part | null) => {
    const n = d.hours.length;
    const avail = width - NAME_W - spacing.md;
    const cw = Math.max(28, Math.min(46, Math.floor((avail - (n - 1) * GAP) / Math.max(1, n))));
    const partW = (p: Part) => d.parts[p].length * cw + Math.max(0, d.parts[p].length - 1) * GAP;
    const sunUp = d.sun ?? (d.rise != null && d.set != null ? { rise: d.rise, set: d.set } : null);
    return (
      <ScrollView contentContainerStyle={{ paddingBottom: insets.bottom + spacing.xl }} refreshControl={refresh}>
        {/* review 2, N2-5: the stories are picked on the grid; the day view opens straight on its hours */}
        {fail ? <Text style={[styles.pad, styles.offline]}>{failText(true)}</Text> : null}
        <View style={[styles.pad, styles.dhead]}>
          <TouchableOpacity onPress={() => setView(null)} style={styles.backPill} accessibilityLabel="Back to 3 days">
            <Text style={styles.backPillText}>‹ {shownDays.length === 1 ? 'Grid' : `${shownDays.length} days`}</Text>
          </TouchableOpacity>
          <Text style={styles.dtitle}>{d.full}</Text>
          <View style={styles.dn}>
            {fdays.map(x => (
              <TouchableOpacity key={x.date} onPress={() => setView({ date: x.date, part: null })}
                style={[styles.pill, styles.pillSm, x.date === d.date && styles.pillOn]} accessibilityLabel={`Show ${x.full}`}>
                <Text style={[styles.pillText, x.date === d.date && styles.pillTextOn]}>{x.dow}</Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>
        {sunUp ? (
          <Text style={[styles.pad, styles.sun]}>
            Sunrise {tripClockText(new Date(sunUp.rise).toISOString(), tz, false)} · sunset {tripClockText(new Date(sunUp.set).toISOString(), tz, false)}
          </Text>
        ) : null}
        <View style={styles.dayRow}>
          {/* names stay put; the hours scroll sideways when they do not fit */}
          <View style={{ width: NAME_W }}>
            <View style={{ height: 16 }} /><View style={{ height: 16 }} />
            {g.rows.map(r => nameCell(r, { height: ROW_H, paddingLeft: spacing.md, paddingRight: 6, borderTopWidth: 1, borderTopColor: '#161616' }))}
          </View>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ paddingRight: spacing.md }}>
            <View>
              <View style={[styles.partbar]}>
                {([0, 1, 2] as Part[]).map(p => d.parts[p].length ? (
                  <View key={p} style={[styles.partSeg, { width: partW(p) }, part === p && styles.partOn]}>
                    <Text style={[styles.partText, part === p && styles.partTextOn]} numberOfLines={1}>{PART_SHORT[p]}</Text>
                  </View>
                ) : null)}
              </View>
              <View style={styles.hrsHead}>
                {d.hours.map(h => (
                  <Text key={h.start} style={[styles.hrLabel, { width: cw }, hourPast(h, nowMs) && styles.past]}>{h.rise ? 'rise' : h.short}</Text>
                ))}
              </View>
              {g.rows.map(r => {
                const bi = bestHour(g, r, d, key, nowMs);
                return (
                  <View key={r.id} style={styles.hrsRow}>
                    {d.hours.map((h, k) => {
                      const v = hourValue(g, d, k, key);
                      const inPart = part != null && h.part === part;
                      return (
                        <TouchableOpacity key={h.start} onPress={() => setSheet({ rowId: r.id, date: d.date, hi: k })}
                          style={[styles.cell, styles.hrCell, { width: cw, backgroundColor: shade(v) }, k === bi && styles.cellBest,
                                  hourPast(h, nowMs) && styles.past]}
                          accessibilityLabel={`${r.name} ${h.label}: ${cellText(v)}${k === bi ? ', best' : ''}`}>
                          <Text style={[styles.cellText, (inPart || k === bi) && styles.cellTextOn, k === bi && styles.cellTextBest]}>{pct(v)}</Text>
                        </TouchableOpacity>
                      );
                    })}
                  </View>
                );
              })}
            </View>
          </ScrollView>
        </View>
        <View style={[styles.pad, styles.legend]}>
          <View style={styles.legendBox} /><Text style={styles.legendText}>best hour still ahead</Text>
        </View>
      </ScrollView>
    );
  };

  const vd = vd0;

  // ---- score check: one past third, hour by hour (T's number before each hour vs what the cameras saw) ---------------
  const scoreView = () => {
    if (!scoreSheet) return null;
    const d = g.days.find(x => x.date === scoreSheet.date);
    if (!d) return null;
    const hrs = hoursOf(score, d.date, d.parts[scoreSheet.part].map(k => d.hours[k].h));
    const lines = sheetLines(hrs);
    const foot = sheetFoot(hrs, score?.far_name ?? 'far side');
    return (
      <View style={[styles.sheet, { paddingBottom: spacing.lg + insets.bottom }]}>
        <Text style={styles.scTitle}>{`${d.dow.toUpperCase()} ${d.full.split(' ')[1] ?? ''} · ${PART_NAMES[scoreSheet.part].toUpperCase()}`}</Text>
        <View style={styles.scRows}>
          {lines.length ? lines.map((l, i) => (
            <View key={l.time} style={[styles.scRow, i > 0 && styles.scRowLine]} accessible accessibilityLabel={l.label}>
              <Text style={styles.scTime}>{l.time}</Text>
              <Text style={styles.scSaid}>{l.said}</Text>
              <Text style={[styles.scSeen, { color: MARK_COLOR[l.mark] }]}>{l.seen}</Text>
            </View>
          )) : <Text style={styles.mid}>No hours checked yet.</Text>}
        </View>
        {foot.map(f => <Text key={f} style={styles.scFoot}>{f}</Text>)}
        <TouchableOpacity onPress={() => setScoreSheet(null)} style={[styles.closeBtn, { marginTop: 12 }]} accessibilityLabel="Close">
          <Text style={styles.closeText}>Close</Text>
        </TouchableOpacity>
      </View>
    );
  };

  // ---- one hour, read only --------------------------------------------------------------------------------------------
  const sheetView = () => {
    if (!sheet) return null;
    const r = g.rows.find(x => x.id === sheet.rowId);
    const d = shownDays.find(x => x.date === sheet.date);
    const h = d?.hours[sheet.hi];
    if (!r || !d || !h) return null;
    const v = hourValue(g, d, sheet.hi, key);
    const lw = LIGHT_WORDS[hourLight(g, r, d, sheet.hi, key)] ?? '';
    const vc = chanceVerdict(v);
    const col = vc ? VERDICT_COLOR[vc] : colors.textSecondary;
    return (
      <View style={[styles.sheet, { paddingBottom: spacing.lg + insets.bottom }]}>
        <Text style={styles.sheetTitle}>{r.name}</Text>
        <Text style={styles.sheetWhen}>
          {d.full} · {h.rise ? 'at sunrise' : h.label}{lw ? ` · ${lw}` : ''}{r.cloudOk ? ' · fine in cloud' : ''}
        </Text>
        <View style={styles.big}>
          <Text style={[styles.bigNum, { color: col }]}>{v == null ? '–' : `${v}%`}</Text>
          <Text style={[styles.bigWord, { color: col }]}>{chanceWord(v)}</Text>
          <Text style={styles.bigSrc}>{key === 'all' ? `all ${d.of} sources` : sourcesText(g, key, d)}</Text>
        </View>
        {g.stories.length ? (
          <View style={styles.cmp}>
            {g.stories.filter(s => storyOn(g, s.key, d) > 0).map(s => {
              const y = hourValue(g, d, sheet.hi, s.key);
              const yc = chanceVerdict(y);
              const k = storyOn(g, s.key, d);
              return (
                <View key={s.key} style={styles.cmpRow} accessibilityLabel={`${k} of ${d.of} say ${cellText(y)}: ${s.name}`}>
                  <Text style={[styles.cmpNum, { color: yc ? VERDICT_COLOR[yc] : colors.textSecondary }]}>{y == null ? '–' : `${y}%`}</Text>
                  <View style={{ flex: 1, minWidth: 0 }}>
                    <Text style={styles.cmpSay}>{k} of {d.of} say</Text>
                    <Text style={styles.cmpName} numberOfLines={2}>{s.name}</Text>
                  </View>
                </View>
              );
            })}
          </View>
        ) : null}
        <TouchableOpacity onPress={() => setSheet(null)} style={styles.closeBtn} accessibilityLabel="Close">
          <Text style={styles.closeText}>Close</Text>
        </TouchableOpacity>
      </View>
    );
  };

  return (
    <View style={[styles.screen, { paddingTop: insets.top }]}>
      {header}
      {!g.rows.length ? (
        <ScrollView contentContainerStyle={styles.empty} refreshControl={refresh}>
          {intro(null)}<Text style={styles.mid}>No rated places on this trip.</Text>
        </ScrollView>
      ) : vd ? dayView(vd, view!.part) : grid()}
      <Modal visible={!!sheet || !!scoreSheet} transparent animationType="fade" onRequestClose={() => { setSheet(null); setScoreSheet(null); }}>
        <TouchableOpacity style={styles.scrim} activeOpacity={1} onPress={() => { setSheet(null); setScoreSheet(null); }} accessible={false} />
        {sheet ? sheetView() : scoreView()}
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background },
  pad: { paddingHorizontal: spacing.md },
  empty: { padding: spacing.xl, alignItems: 'center', gap: spacing.md },
  mid: { color: colors.textSecondary, fontSize: 13 },
  top: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: spacing.sm, paddingVertical: spacing.sm, gap: spacing.xs },
  backBtn: { padding: spacing.xs },
  title: { fontFamily: 'Georgia', fontSize: 21, color: colors.textPrimary, flex: 1 },
  src: { fontSize: 11, color: colors.textSecondary, paddingRight: spacing.sm },
  when: { color: colors.textSecondary, fontSize: 11.5, marginBottom: 4 },
  offline: { color: '#d9a441', fontSize: 11.5, marginBottom: 4 },
  sets: { gap: 4, marginTop: 6, marginBottom: 8 },
  setRow: { flexDirection: 'row', alignItems: 'center', gap: 10, borderWidth: 1, borderColor: '#262626', backgroundColor: colors.surface,
            borderRadius: 9, paddingVertical: 6, paddingHorizontal: 10 },
  setOn: { borderColor: colors.signalOk, backgroundColor: '#0f1712' },
  setN: { width: 52, fontSize: 12, fontWeight: '700', color: colors.textPrimary },
  setName: { flex: 1, minWidth: 0, fontSize: 12, color: colors.textSecondary },
  pill: { borderWidth: 1, borderColor: '#262626', borderRadius: 14, paddingVertical: 3, paddingHorizontal: 11, justifyContent: 'center' },
  pillSm: { paddingHorizontal: 9 },
  pillOn: { backgroundColor: '#fff', borderColor: '#fff' },
  pillText: { color: colors.textSecondary, fontSize: 12 },
  pillTextOn: { color: '#000', fontWeight: '600' },
  gh: { flexDirection: 'row', alignItems: 'center', gap: 5, marginTop: 4, marginBottom: 2 },
  dayb: { borderWidth: 1, borderColor: '#262626', backgroundColor: colors.surface, borderRadius: 8, paddingTop: 4, paddingBottom: 3, alignItems: 'center' },
  daybOff: { backgroundColor: 'transparent' },
  daybText: { fontSize: 10, fontWeight: '800', letterSpacing: 0.8, color: colors.textPrimary },
  daybParts: { flexDirection: 'row', justifyContent: 'space-around', alignSelf: 'stretch', marginTop: 2 },
  daybPart: { fontSize: 8.5, fontWeight: '500', color: '#555' },
  gr: { flexDirection: 'row', alignItems: 'center', gap: 5, paddingVertical: 4, borderTopWidth: 1, borderTopColor: '#161616' },
  nm: { justifyContent: 'center', minWidth: 0 },
  nmText: { flex: 1, fontSize: 12, fontWeight: '600', color: colors.textPrimary, lineHeight: 15 },
  nmRow: { flexDirection: 'row', alignItems: 'flex-start', gap: 4 },
  marks: { alignItems: 'center', gap: 2 },
  tier: { borderWidth: 1, borderColor: '#444', borderRadius: 5, paddingHorizontal: 3, marginTop: 2 },
  tierText: { fontSize: 8.5, fontWeight: '800', color: '#ccc', letterSpacing: 0.3, borderWidth: 0 },
  tri: { flexDirection: 'row', gap: GAP },
  cell: { flex: 1, height: 30, borderWidth: 1, borderColor: 'transparent', borderRadius: 5, alignItems: 'center', justifyContent: 'center' },
  cellNone: { backgroundColor: '#141414' },
  cellBest: { borderColor: '#fff' },
  cellText: { fontFamily: 'Georgia', fontSize: 11.5, color: 'rgba(255,255,255,0.55)' },
  cellTextOn: { color: '#fff' },
  cellTextBest: { color: '#fff', fontSize: 13 },
  past: { opacity: 0.35 },
  // score check
  cellWrap: { flex: 1 },
  cellIn: { flex: 0, alignSelf: 'stretch' },
  mk: { position: 'absolute', top: -4, right: -3, width: 14, height: 14, borderRadius: 7, alignItems: 'center', justifyContent: 'center' },
  mkText: { fontSize: 9, lineHeight: 12, fontWeight: '700', color: '#000' },
  rec: { borderWidth: 1, borderColor: '#2f4a3a', backgroundColor: '#0f1a14', borderRadius: 12, paddingVertical: 9, paddingHorizontal: 12, marginTop: 4, marginBottom: 6 },
  recH: { fontSize: 10, fontWeight: '700', letterSpacing: 1.2, color: colors.signalOk, marginBottom: 4 },
  recR: { flexDirection: 'row', justifyContent: 'space-between', paddingVertical: 2 },
  recL: { fontSize: 12.5, color: '#dddddd' },
  recV: { fontSize: 12.5, color: '#aaaaaa' },
  recF: { fontSize: 11, color: '#777777', marginTop: 5 },
  scTitle: { fontSize: 11, fontWeight: '700', letterSpacing: 1, color: colors.textSecondary, marginBottom: 6 },
  scRows: { marginBottom: 6 },
  scRow: { flexDirection: 'row', alignItems: 'center', gap: 6, paddingVertical: 7 },
  scRowLine: { borderTopWidth: 1, borderTopColor: '#222222' },
  scTime: { width: 52, fontSize: 12.5, color: colors.textSecondary },
  scSaid: { flex: 1, fontSize: 12.5, color: colors.textPrimary },
  scSeen: { flex: 1.3, fontSize: 12.5 },
  scFoot: { fontSize: 11, color: '#777777', marginTop: 4 },
  legend: { flexDirection: 'row', alignItems: 'center', gap: 6, marginTop: spacing.md },
  legendBox: { width: 12, height: 12, borderWidth: 1, borderColor: '#fff', borderRadius: 3 },
  legendText: { fontSize: 11, color: colors.textSecondary, marginTop: 4 },
  dhead: { flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 2, marginBottom: 4 },
  backPill: { borderWidth: 1, borderColor: '#262626', backgroundColor: colors.surface, borderRadius: 14, paddingVertical: 4, paddingHorizontal: 12 },
  backPillText: { color: colors.textPrimary, fontSize: 12 },
  dtitle: { fontFamily: 'Georgia', fontSize: 18, color: colors.textPrimary },
  dn: { marginLeft: 'auto', flexDirection: 'row', gap: 4 },
  sun: { fontSize: 11.5, color: colors.textSecondary, marginBottom: 8 },
  dayRow: { flexDirection: 'row' },
  partbar: { flexDirection: 'row', gap: GAP, height: 16 },
  partSeg: { borderBottomWidth: 2, borderBottomColor: '#2a2a2a', alignItems: 'center' },
  partOn: { borderBottomColor: colors.signalOk },
  partText: { fontSize: 8.5, fontWeight: '800', letterSpacing: 0.8, color: colors.textSecondary },
  partTextOn: { color: colors.signalOk },
  hrsHead: { flexDirection: 'row', gap: GAP, height: 16, alignItems: 'center' },
  hrLabel: { fontSize: 9, color: '#555', textAlign: 'center', fontWeight: '700' },
  hrsRow: { flexDirection: 'row', gap: GAP, height: ROW_H, alignItems: 'center', borderTopWidth: 1, borderTopColor: '#161616' },
  hrCell: { flex: 0, height: 28 },
  scrim: { position: 'absolute', top: 0, left: 0, right: 0, bottom: 0, backgroundColor: 'rgba(0,0,0,0.55)' },
  sheet: { position: 'absolute', left: 0, right: 0, bottom: 0, backgroundColor: '#151515', borderTopWidth: 1, borderTopColor: '#2a2a2a',
           borderTopLeftRadius: 18, borderTopRightRadius: 18, paddingTop: spacing.lg, paddingHorizontal: 18 },
  sheetTitle: { fontFamily: 'Georgia', fontSize: 20, color: colors.textPrimary, marginBottom: 2 },
  sheetWhen: { color: colors.textSecondary, fontSize: 13, marginBottom: 12 },
  big: { flexDirection: 'row', alignItems: 'baseline', gap: 10, marginBottom: 10, flexWrap: 'wrap' },
  bigNum: { fontFamily: 'Georgia', fontSize: 38, lineHeight: 42 },
  bigWord: { fontSize: 13, fontWeight: '600' },
  bigSrc: { fontSize: 13, color: colors.textSecondary },
  cmp: { gap: 6, marginBottom: 14 },
  cmpRow: { flexDirection: 'row', alignItems: 'center', gap: 12, backgroundColor: '#1c1c1c', borderRadius: 9, paddingVertical: 7, paddingHorizontal: 10 },
  cmpNum: { fontFamily: 'Georgia', fontSize: 17, width: 46 },
  cmpSay: { fontSize: 10.5, color: colors.textSecondary },
  cmpName: { fontSize: 12, color: colors.textPrimary },
  closeBtn: { borderWidth: 1, borderColor: '#262626', borderRadius: 12, paddingVertical: 12, alignItems: 'center' },
  closeText: { color: colors.textSecondary, fontSize: 14.5, fontWeight: '600' },
});
