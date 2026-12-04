import React, { useEffect, useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, ScrollView } from 'react-native';
import { format, parseISO } from 'date-fns';
import { colors, spacing, radius } from '../../theme';
import { DayPlanView, MultiPlanView } from '../../components/planner/PlanView';
import { useTierOf } from '../../components/planner/DayPlannerHints';
import { PlanRun } from '../../services/planner';
import { usePlanningStatus } from '../../services/planningStatus';
import { tripWeek } from '../../services/plannerWeek';
import { DAY_TAG_TEXT, TAG_COLOR, dayLabel, dayScores, dayTag, outOf10 } from '../../services/oldPlanner';
import { useStripScroll } from './useStripScroll';
import { useTripDayState } from '../../services/tripDayState';
import { useTripStore } from '../../store/tripStore';

// Any trip day, or three days together. The chosen day is shared with Map.
export default function PlansTab({ tripId, days, date, setDate, goMap }: {
  tripId: string; days: any[]; date: string | null; setDate: (d: string) => void; goMap: () => void;
}) {
  const [span, setSpan] = useState<1 | 3>(1);
  const dated = days.filter((d: any) => d.date);
  const cur = date ?? dated[0]?.date ?? null;
  const i = dated.findIndex((d: any) => d.date === cur);
  const three = i >= 0 ? dated.slice(i, i + 3).map((d: any) => d.date) : [];

  // Each day's number out of 10 on T's plan (as the trip page), under its date; reloaded when T finishes.
  const tierOf = useTierOf(tripId);
  const planning = usePlanningStatus(tripId);
  const tz = useTripStore(st => st.currentTripData?.trip?.timezone);
  const clock = useTripDayState(days, tz);
  const strip = useStripScroll(cur);
  const [best, setBest] = useState<Map<string, { ten: number | null; run: PlanRun }>>(new Map());
  // Changes once the tiers have loaded.
  const tierKey = dated.flatMap((d: any) => d.stops ?? []).map((x: any) => tierOf(x.id) ?? '-').join(',');
  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const week = await tripWeek(tripId, days);
        const out = new Map<string, { ten: number | null; run: PlanRun }>();
        for (const d of dated) { const td = week.byDate.get(d.date); if (td?.run) out.set(d.date, { ten: dayScores(td.best, td.mine, tierOf).ten, run: td.run }); }
        if (alive) setBest(out);
      } catch { /* chips without numbers */ }
    })();
    return () => { alive = false; };
  }, [tripId, dated.length, planning.kind, tierKey]);

  return (
    <ScrollView contentContainerStyle={styles.body}>
      <View style={styles.spanRow}>
        {([1, 3] as const).map(n => (
          <TouchableOpacity key={n} onPress={() => setSpan(n)} style={[styles.spanBtn, span === n && styles.spanOn]}>
            <Text style={[styles.spanText, span === n && styles.spanTextOn]}>{n === 1 ? '1 day' : '3 days'}</Text>
          </TouchableOpacity>
        ))}
        <TouchableOpacity onPress={goMap} style={styles.mapLink} accessibilityLabel="Show this plan on the map">
          <Text style={styles.link}>On map ›</Text>
        </TouchableOpacity>
      </View>

      <ScrollView ref={strip.ref} horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.days}>
        {dated.map((d: any) => {
          const on = span === 1 ? d.date === cur : three.includes(d.date);
          const over = clock.over(d.date);
          const b = best.get(d.date);
          const tag = dayTag(over, b?.run);
          return (
            <TouchableOpacity key={d.id} onPress={() => setDate(d.date)} onLayout={strip.at(d.date)} style={[styles.day, on && styles.dayOn]}
              accessibilityLabel={`${format(parseISO(d.date), 'EEE d MMM')}${tag ? `, ${DAY_TAG_TEXT[tag].toLowerCase()}` : ''}`}>
              <Text style={[styles.dayNum, on && styles.dayTextOn]}>{format(parseISO(d.date), 'EEE')}</Text>
              <Text style={[styles.dayDate, on && styles.dayTextOn]}>{format(parseISO(d.date), 'd MMM')}</Text>
              {!over && b?.ten != null ? <Text style={[styles.dayPct, on && styles.dayTextOn]}>{outOf10(b.ten)}</Text> : null}
              {tag ? <Text style={[styles.dayBadge, { color: on ? colors.textInverse : TAG_COLOR[tag] }]} numberOfLines={1}>{tag === 'typical' ? 'TYPICAL' : DAY_TAG_TEXT[tag]}</Text> : null}
            </TouchableOpacity>
          );
        })}
      </ScrollView>

      {/* the plan below names its day (C-5: "T's morning re-plan (cameras), made 8:56 AM" said no day) */}
      {cur && (span === 1 || three.length > 1) ? (
        <Text style={styles.dayHead} accessibilityRole="header">{span === 1 ? dayLabel(cur) : `${dayLabel(three[0])} to ${dayLabel(three[three.length - 1])}`}</Text>
      ) : null}
      {!cur ? <Text style={styles.hint}>This trip has no dated days.</Text>
        : span === 1 ? <DayPlanView tripId={tripId} tripDate={cur} />
        : three.length > 1 ? <MultiPlanView tripId={tripId} tripDates={three} />
        : <Text style={styles.hint}>Pick a day with at least one trip day after it.</Text>}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  body: { padding: spacing.lg, paddingBottom: spacing.xxxl, gap: spacing.md },
  spanRow: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  spanBtn: { minHeight: 34, paddingHorizontal: 14, justifyContent: 'center', borderRadius: radius.full, borderWidth: 1, borderColor: colors.border },
  spanOn: { backgroundColor: colors.accent, borderColor: colors.accent },
  spanText: { fontSize: 13, color: colors.textPrimary },
  spanTextOn: { color: colors.textInverse, fontWeight: '700' },
  mapLink: { marginLeft: 'auto', minHeight: 34, justifyContent: 'center', paddingHorizontal: spacing.sm },
  link: { fontSize: 13, color: colors.accent, fontWeight: '600' },
  days: { gap: 6 },
  day: { width: 64, paddingVertical: 8, alignItems: 'center', gap: 2, borderRadius: radius.sm, borderWidth: 1, borderColor: colors.border },
  dayOn: { backgroundColor: colors.accent, borderColor: colors.accent },
  dayNum: { fontSize: 12, fontWeight: '700', color: colors.textPrimary },
  dayDate: { fontSize: 11, color: colors.textSecondary },
  dayTextOn: { color: colors.textInverse },
  dayBadge: { fontSize: 8, fontWeight: '800', letterSpacing: 0.6 },
  dayPct: { fontSize: 12, fontWeight: '700', color: colors.signalOk },
  hint: { fontSize: 12, color: colors.textTertiary },
  dayHead: { fontSize: 15, fontWeight: '700', color: colors.textPrimary },
});
