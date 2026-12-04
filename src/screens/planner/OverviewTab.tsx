import React, { useCallback, useEffect, useRef, useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, ScrollView, ActivityIndicator, RefreshControl } from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { Ionicons } from '@expo/vector-icons';
import { colors, spacing, radius, typography } from '../../theme';
import {
  Brief, CameraFrame, ClaudeSpend, PlanRun, TripSetting, clockAt, fetchBrief, fetchClaudeSpend, frameSummary,
  fetchTripFrames, fetchTripSettings, planDay, spendLine, usesT, waitForT,
} from '../../services/planner';
import { startReplan } from '../../services/planningStatus';
import { ScoreBar } from '../../components/planner/ScoreBar';
import { FrameModal, FrameTile, showFor, useLive, useNow } from '../../components/planner/CameraView';
import { FeedStatus, useFeedStatus } from '../../components/planner/StopCameraHero';
import { nightAt, pictureClock, tileReading } from '../../services/cameraAge';
import { markBriefSeen } from '../../services/plannerSeen';
import { cachedTrip, storeFrames } from '../../services/cameraCache';
import { tripWeek } from '../../services/plannerWeek';
import { VERDICT_TEXT, isBig, verdictOf } from '../../services/plannerWords';
import { DAY_TAG_TEXT, TAG_COLOR, dayLabel, dayScores, dayTag, outOf10 } from '../../services/oldPlanner';
import { useTripDayState } from '../../services/tripDayState';
import { RankGroup, rankGroups, tallyText, tripPlaces } from '../../services/stopsPage';
import { useTripStore } from '../../store/tripStore';

// Walk-through X4 / X5 (1 Dec 2026): days in trip time, a day that is over is history, the day number out of 10 as
// on the trip page, and big subjects counted as PLACES (repeat visits joined, as the Stops page).
type DayRow = { id: string; date: string; day_number: number; run?: PlanRun; ten?: number | null; tenMine?: number | null; word?: string | null; top?: string[] };

// One status per camera (round 13, N5-4): the same live picture, feeds answer and words (showFor) as Feeds and the stop
// page, so "6 h 36 min old" here never sits beside "live picture 6 min old" there.
function LiveCamTile({ item, feed, paused, onPress }: { item: CameraFrame; feed?: FeedStatus; paused: boolean; onPress: () => void }) {
  const live = useLive(item.camera, true, 60_000, paused);
  const now = useNow();
  const show = showFor(item, live, now, { sourceIso: feed?.sourceIso ?? null, stuck: feed?.status === 'frozen',
    night: nightAt(item.camera.lat, item.camera.lng, now) ?? (feed ? feed.status === 'night' : null) });
  const uri = !show.useSaved && live && !live.failed ? live.uri : item.frame?.url ?? live?.uri ?? null;
  // round 14, N6-7: the reading is of the saved picture; under a live picture it names that picture's time
  const f = item.frame;
  const liveOnShow = !!uri && uri !== f?.url;
  const savedAt = f ? f.taken_at ?? f.captured_at : null;
  const savedClock = pictureClock(savedAt, item.camera.tz, now);   // with its day when not today there (C-10)
  const read = f ? `${frameSummary(f)}${f.phil_label ? ' · you ✓' : ''}` : null;
  // a stuck camera's reading names its picture's time (round 15, N7-6)
  const stuck = show.badge === 'stuck';
  return <FrameTile item={item} onPress={onPress} status={show.short} uri={uri} reading={tileReading(read, savedClock, liveOnShow, stuck)} />;
}

export default function OverviewTab({ tripId, days, goPlans, goTab, extra }: {
  tripId: string; days: any[]; goPlans: (date: string) => void; goTab: (t: 'setup' | 'subjects') => void;
  extra?: React.ReactNode;
}) {
  const [rows, setRows] = useState<DayRow[]>([]);
  const [cams, setCams] = useState<CameraFrame[] | null>(null);
  const feed = useFeedStatus(tripId);
  const [open, setOpen] = useState<CameraFrame | null>(null);
  const [spend, setSpend] = useState<ClaudeSpend | null>(null);
  const [settings, setSettings] = useState<TripSetting[]>([]);
  const [brief, setBrief] = useState<Brief | null>(null);
  const [loading, setLoading] = useState(true);
  const [planning, setPlanning] = useState<{ done: number; total: number } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const tz: string | undefined = useTripStore(st => st.currentTripData?.trip?.timezone) ?? undefined;
  const clock = useTripDayState(days, tz);
  const aheadRef = useRef<any>(null);
  aheadRef.current = clock.ahead;

  // Cameras near the trip: the pictures saved on the phone first, then the
  // server's newest (saved for next time).
  const loadCams = useCallback(() => {
    let fresh = false;
    cachedTrip(tripId).then(c => { if (!fresh && c) setCams(prev => prev ?? c); });
    fetchTripFrames(tripId).then(r => storeFrames(r, tripId)).then(r => { fresh = true; setCams(r); })
      .catch(() => setCams(prev => prev ?? []));
  }, [tripId]);

  const load = useCallback(async () => {
    setError(null);
    loadCams();
    try {
      const st = await fetchTripSettings(tripId);
      setSettings(st);
      const tiers = new Map(st.map(x => [x.stop_id, x.tier]));
      const tierOf = (id: string) => tiers.get(id) ?? null;
      // The same week of plans (and the same one chance per visit) as the trip page.
      const week = await tripWeek(tripId, days, true);
      setRows(days.map((d: any) => {
        const td = week.byDate.get(d.date);
        if (!td?.run) return { id: d.id, date: d.date, day_number: d.day_number };
        const sc = dayScores(td.best, td.mine, tierOf);
        const top = (td.best?.visits ?? []).filter(v => isBig(tierOf(v.stop_id)) && verdictOf(v.p_good) === 'good' && !v.dark).map(v => v.name);
        return { id: d.id, date: d.date, day_number: d.day_number, run: td.run, ten: sc.ten, tenMine: sc.tenMine, word: sc.word,
                 top: [...new Set(top)].slice(0, 3) };
      }));
      // The brief is for the next day still ahead where the trip is (never a day that is over).
      const nextDay = aheadRef.current;
      if (nextDay?.date) {
        const b = await fetchBrief(tripId, nextDay.date, id => tiers.get(id) ?? null, days).catch(() => null);
        setBrief(b);
        if (b) markBriefSeen(tripId, b.runAt);
      } else setBrief(null);
    } catch (e: any) { setError(String(e?.message ?? e)); }
    setLoading(false);
    fetchClaudeSpend().then(setSpend).catch(() => {});
  }, [tripId, days.length, loadCams, clock.ahead?.date]);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  const [usesTPlanner, setUsesT] = useState(false);
  const mounted = useRef(true);
  useEffect(() => () => { mounted.current = false; }, []);
  useEffect(() => { usesT(tripId).then(setUsesT).catch(() => {}); }, [tripId]);

  // Plans every trip day that has none yet (light only before the forecast). Trips T plans:
  // one new T week draft covers every day from tomorrow.
  const planMissing = async () => {
    const todo = rows.filter(r => !r.run && !clock.over(r.date));
    if (usesTPlanner) {
      setPlanning({ done: 0, total: 1 });
      try { const since = await startReplan(tripId); if (todo.length) await waitForT(tripId, todo[todo.length - 1].date, since, () => mounted.current); } catch { /* shown on reload */ }
      if (!mounted.current) return;
      setPlanning(null);
      load();
      return;
    }
    setPlanning({ done: 0, total: todo.length });
    for (let i = 0; i < todo.length; i++) {
      try { await planDay(tripId, todo[i].date); } catch { /* keep going */ }
      setPlanning({ done: i + 1, total: todo.length });
    }
    setPlanning(null);
    load();
  };

  const next = clock.ahead ? rows.find(r => r.date === clock.ahead.date) ?? null : null;
  const missing = rows.filter(r => !r.run && !clock.over(r.date)).length;
  const guesses = settings.filter(s => s.source === 'suggested').length;
  // Places, not visits: the Stops page's own grouping and words ("2 to shoot · 1 nailed").
  const groups: RankGroup[] = rankGroups(tripPlaces({ days }, new Map(settings.map(x => [x.stop_id, x])), () => null, { date: clock.today, min: clock.min }));
  const big = (t: string) => groups.find(g => g.tier === t) ?? { tier: t, places: [], todo: 0, unmarked: 0, redo: 0, nailed: 0 };
  const god = big('GOD'), sTier = big('S');
  const isToday = next?.date === clock.today;

  return (
    <ScrollView contentContainerStyle={styles.body}
      refreshControl={<RefreshControl refreshing={false} onRefresh={load} tintColor={colors.textSecondary} />}>
      {loading ? <ActivityIndicator color={colors.accent} style={{ marginTop: spacing.xxl }} /> : null}
      {error ? <Text style={styles.error}>{error}</Text> : null}

      {next ? (
        <TouchableOpacity style={styles.brief} activeOpacity={0.85} onPress={() => goPlans(next.date)}>
          <Text style={styles.label}>
            {brief ? 'LATEST BRIEF · ' : 'NEXT TRIP DAY · '}{isToday ? 'TODAY · ' : ''}{dayLabel(next.date).toUpperCase()}
          </Text>
          {brief ? (
            <>
              {/* Today in progress: no "Leave 7:01 AM" once the day has begun */}
              <Text style={styles.briefLine}>{brief.headline}{brief.leave && !isToday ? ` ${brief.leave}` : ''}</Text>
              {brief.changes.map(c => <Text key={c} style={styles.briefSub}>{c}</Text>)}
              {!brief.changes.length ? <Text style={styles.briefSub}>No big changes since the last plan.</Text> : null}
            </>
          ) : next.run ? null : <Text style={styles.briefSub}>Not planned yet. Tap to plan it.</Text>}
          {next.run ? (
            <View style={styles.briefScore}>
              <Text style={styles.briefPct}>{outOf10(next.ten)}</Text>
              <Text style={styles.briefSub}>{[next.word, next.tenMine != null && next.tenMine !== next.ten ? `your own list ${outOf10(next.tenMine)}` : null].filter(Boolean).join(' · ')}</Text>
            </View>
          ) : null}
          <View style={styles.briefFoot}>
            {(() => { const t = dayTag(false, next.run); return t ? <Text style={[styles.badge, { color: TAG_COLOR[t] }]}>{DAY_TAG_TEXT[t]}</Text> : <View />; })()}
            <Text style={styles.link}>Open the day's plan ›</Text>
          </View>
        </TouchableOpacity>
      ) : rows.length ? <Text style={styles.hint}>The trip is over.</Text> : null}

      <View style={styles.sectionHead}>
        {/* "out of 10" only over numbers (sweep 2, C-6: on the last evening every row was over and none had one) */}
        <Text style={styles.label}>{rows.some(r => !clock.over(r.date) && r.run) ? 'ALL DAYS · OUT OF 10' : 'ALL DAYS'}</Text>
        {missing > 0 && !planning ? (
          <TouchableOpacity onPress={planMissing} style={styles.smallBtn}>
            <Text style={styles.smallBtnText}>Plan {missing} days</Text>
          </TouchableOpacity>
        ) : null}
        {planning ? <Text style={styles.progress}>Planning {planning.done}/{planning.total}…</Text> : null}
      </View>
      {rows.map(r => {
        const over = clock.over(r.date);
        const tag = dayTag(over, r.run);
        return (
          <TouchableOpacity key={r.id} style={styles.dayRow} activeOpacity={0.8} onPress={() => goPlans(r.date)}>
            <View style={{ width: 76 }}>
              <Text style={styles.dayDate}>{dayLabel(r.date)}</Text>
            </View>
            <View style={{ flex: 1 }}>
              {/* a day that is over: the OVER badge alone says it (C-6: "Day over" and "OVER" on one row) */}
              {over ? null : r.run ? (
                <>
                  <View style={styles.dayScoreRow}>
                    <Text style={styles.dayScore}>{outOf10(r.ten)}{r.tenMine != null && outOf10(r.tenMine) !== outOf10(r.ten) ? <Text style={styles.dayMine}>{`  your own list ${outOf10(r.tenMine)}`}</Text> : null}</Text>
                    <View style={{ flex: 1 }}><ScoreBar mine={r.tenMine != null ? r.tenMine * 10 : null} best={r.ten != null ? r.ten * 10 : null} height={4} /></View>
                  </View>
                  <Text style={styles.dayTop} numberOfLines={1}>
                    {r.top?.length ? `${VERDICT_TEXT.good}${r.top.length === 1 ? '' : 's'}: ${r.top.join(' · ')}` : r.word ?? ''}
                  </Text>
                </>
              ) : <Text style={styles.dayTop}>Not planned</Text>}
            </View>
            {tag ? <Text style={[styles.badge, { color: TAG_COLOR[tag] }]}>{DAY_TAG_TEXT[tag]}</Text> : null}
            <Ionicons name="chevron-forward" size={16} color={colors.textTertiary} />
          </TouchableOpacity>
        );
      })}

      <Text style={[styles.label, { marginTop: spacing.xl }]}>YOUR BIG SUBJECTS</Text>
      <TouchableOpacity style={styles.subjRow} onPress={() => goTab('subjects')} activeOpacity={0.85}>
        {[god, sTier].map(g => (
          <View key={g.tier} style={styles.subjCard}>
            <Text style={styles.subjTier}>{g.tier} <Text style={styles.subjCount}>{g.places.length} {g.places.length === 1 ? 'place' : 'places'}</Text></Text>
            <Text style={styles.subjLine}>{tallyText(g) || 'none rated'}</Text>
          </View>
        ))}
      </TouchableOpacity>
      {guesses > 0 ? (
        <TouchableOpacity style={styles.nudge} onPress={() => goTab('setup')} activeOpacity={0.85}>
          <Text style={styles.nudgeText}>{guesses} stops still use T's guesses</Text>
          <Text style={styles.link}>Tier and light · 2 minutes to confirm ›</Text>
        </TouchableOpacity>
      ) : null}

      <Text style={[styles.label, { marginTop: spacing.xl }]}>CAMERAS NOW</Text>
      {/* only where a tap lets you say it: a camera in daylight with a saved picture (sweep 2, C-13: it showed at night) */}
      {cams?.some(c => c.frame && nightAt(c.camera.lat, c.camera.lng, Date.now()) === false) ? <Text style={styles.hint}>Tap one and say what you see.</Text> : null}
      {cams == null ? <ActivityIndicator color={colors.textTertiary} style={{ marginVertical: spacing.md }} />
        : cams.length === 0 ? <Text style={styles.hint}>No cameras near this trip's stops yet.</Text> : (
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.md, paddingVertical: spacing.sm }}>
          {cams.map(c => <LiveCamTile key={c.camera.code} item={c} feed={feed?.get(c.camera.code)} paused={!!open} onPress={() => setOpen(c)} />)}
        </ScrollView>
      )}
      {spend ? <Text style={styles.hint}>{spendLine(spend)}</Text> : null}
      {extra}
      <FrameModal item={open} fromStop onClose={() => { setOpen(null); loadCams(); }} />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  body: { padding: spacing.lg, paddingBottom: spacing.xxxl, gap: spacing.sm },
  error: { color: '#e74c3c', fontSize: 12 },
  label: { ...typography.labelMedium, color: colors.textSecondary },
  brief: {
    backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.accent, borderRadius: radius.md,
    padding: spacing.lg, gap: 6, marginBottom: spacing.md,
  },
  briefLine: { fontFamily: 'Georgia', fontSize: 18, lineHeight: 24, color: colors.textPrimary },
  briefSub: { fontSize: 13, color: colors.textSecondary },
  briefFoot: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginTop: 4 },
  link: { fontSize: 12, color: colors.accent, fontWeight: '600' },
  badge: { fontSize: 9, fontWeight: '800', letterSpacing: 0.8 },
  sectionHead: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm, minHeight: 36 },
  smallBtn: {
    marginLeft: 'auto', minHeight: 32, paddingHorizontal: 12, justifyContent: 'center',
    borderRadius: radius.full, borderWidth: 1, borderColor: colors.border,
  },
  smallBtnText: { fontSize: 12, color: colors.accent, fontWeight: '600' },
  progress: { marginLeft: 'auto', fontSize: 12, color: colors.textSecondary },
  dayRow: {
    flexDirection: 'row', alignItems: 'center', gap: spacing.sm, minHeight: 56, paddingVertical: spacing.sm,
    borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.borderSubtle,
  },
  dayNum: { ...typography.labelMedium, color: colors.textSecondary },
  dayDate: { fontSize: 13, fontWeight: '600', color: colors.textPrimary },
  dayScore: { fontSize: 15, color: colors.textPrimary, minWidth: 80 },
  dayMine: { fontSize: 11, color: colors.textSecondary },
  dayScoreRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  briefScore: { gap: 4, marginTop: 2 },
  briefPct: { fontFamily: 'Georgia', fontSize: 22, color: colors.textPrimary },
  dayTop: { fontSize: 11, color: colors.textTertiary, marginTop: 2 },
  subjRow: { flexDirection: 'row', gap: spacing.sm },
  subjCard: { flex: 1, backgroundColor: colors.surface, borderRadius: radius.md, padding: spacing.md, gap: 4 },
  subjTier: { fontSize: 16, fontWeight: '800', color: colors.textPrimary },
  subjCount: { fontSize: 13, fontWeight: '400', color: colors.textSecondary },
  subjLine: { fontSize: 12, color: colors.textSecondary },
  nudge: { backgroundColor: colors.surface, borderRadius: radius.md, padding: spacing.md, gap: 2, borderWidth: StyleSheet.hairlineWidth, borderColor: colors.border },
  nudgeText: { fontSize: 14, fontWeight: '600', color: colors.textPrimary },
  hint: { fontSize: 12, color: colors.textTertiary },
});
