import React, { useCallback, useEffect, useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect, useNavigation, useRoute } from '@react-navigation/native';
import { Ionicons } from '@expo/vector-icons';
import { useTripStore, useTripData } from '../store/tripStore';
import { colors, spacing, typography } from '../theme';
import OverviewTab from './planner/OverviewTab';
import PlansTab from './planner/PlansTab';
import SubjectsTab from './planner/SubjectsTab';
import MapTab from './planner/MapTab';
import SetupTab from './planner/SetupTab';
import NightlyToggle from '../components/planner/NightlyToggle';
import PlanningStrip from '../components/planner/PlanningStrip';
import { ack, usePlanningStatus } from '../services/planningStatus';
import { useTripDayState } from '../services/tripDayState';

export { dayBadge } from '../components/planner/dayBadge';

export type PlannerTab = 'overview' | 'plans' | 'subjects' | 'map' | 'setup';
const TABS: { key: PlannerTab; text: string; icon: keyof typeof Ionicons.glyphMap }[] = [
  { key: 'overview', text: 'Overview', icon: 'sunny-outline' },
  { key: 'plans', text: 'Plans', icon: 'list-outline' },
  { key: 'subjects', text: 'Subjects', icon: 'star-outline' },
  { key: 'map', text: 'Map', icon: 'map-outline' },
  { key: 'setup', text: 'Setup', icon: 'options-outline' },
];

// TEST app only: the solver Planner for one trip, in five tabs. Plans and
// Map share the chosen day. Params: tripId, tab?, date?.
export default function PlannerScreen() {
  const navigation = useNavigation<any>();
  const params = useRoute<any>().params ?? {};
  const tripId: string = params.tripId;
  // Only this trip's data; if another trip is in memory (opened from a brief), load this one.
  const currentTripData = useTripData(tripId);
  useFocusEffect(useCallback(() => {
    if (tripId && useTripStore.getState().currentTripId !== tripId) useTripStore.getState().loadTrip(tripId);
  }, [tripId]));
  const days: any[] = currentTripData?.days ?? [];
  const [tab, setTab] = useState<PlannerTab>(params.tab ?? 'overview');
  const [date, setDate] = useState<string | null>(params.date ?? null);

  // Default day: the next trip day still ahead where the trip is (walk-through X4: at 8:45 PM it opened on Monday,
  // a day already over), else the last day.
  const clock = useTripDayState(days, currentTripData?.trip?.timezone);
  useEffect(() => {
    if (date || !days.length) return;
    const dated = days.filter((d: any) => d.date);
    const next = clock.ahead ?? dated[dated.length - 1];
    if (next) setDate(next.date);
  }, [days.length]);
  useEffect(() => { if (params.tab) setTab(params.tab); if (params.date) setDate(params.date); }, [params.tab, params.date]);

  const goPlans = (d: string) => { setDate(d); setTab('plans'); };
  // B1: opening Plans counts as seeing "New plans ready".
  const planning = usePlanningStatus(tripId);
  useEffect(() => { if (tab === 'plans' && planning.kind === 'ready') ack(tripId, planning.status.made); }, [tab, planning.kind]);
  const tz: string | undefined = currentTripData?.trip?.timezone ?? undefined;

  return (
    <SafeAreaView style={styles.container} edges={['top', 'bottom']}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => navigation.goBack()} style={styles.iconBtn} accessibilityLabel="Back to the trip">
          <Ionicons name="chevron-back" size={22} color={colors.textPrimary} />
        </TouchableOpacity>
        <View style={{ flex: 1 }}>
          <Text style={styles.title}>{TABS.find(t => t.key === tab)?.text === 'Overview' ? 'Planner' : TABS.find(t => t.key === tab)?.text}</Text>
          <Text style={styles.subtitle}>{currentTripData?.trip?.title ?? ''} · TEST</Text>
        </View>
      </View>

      <PlanningStrip tripId={tripId} onView={() => setTab('plans')} />

      <View style={{ flex: 1 }}>
        {tab === 'overview' ? <OverviewTab tripId={tripId} days={days} goPlans={goPlans} goTab={setTab}
            extra={<NightlyToggle tripId={tripId} tripTitle={currentTripData?.trip?.title ?? 'Trip'} tripTz={currentTripData?.trip?.timezone} />} />
          : tab === 'plans' ? <PlansTab tripId={tripId} days={days} date={date} setDate={setDate} goMap={() => setTab('map')} />
          : tab === 'subjects' ? <SubjectsTab tripId={tripId} days={days} tz={tz} goPlans={goPlans} />
          : tab === 'map' ? <MapTab tripId={tripId} days={days} date={date} setDate={setDate} goPlans={goPlans} />
          : <SetupTab tripId={tripId} days={days} />}
      </View>

      <View style={styles.tabBar} accessibilityRole="tablist">
        {TABS.map(t => {
          const on = t.key === tab;
          return (
            <TouchableOpacity key={t.key} style={styles.tabBtn} onPress={() => setTab(t.key)}
              accessibilityRole="tab" accessibilityState={{ selected: on }}>
              <Ionicons name={on ? (t.icon.replace('-outline', '') as any) : t.icon} size={20} color={on ? colors.textPrimary : colors.textTertiary} />
              <Text style={[styles.tabText, on && styles.tabTextOn]}>{t.text}</Text>
            </TouchableOpacity>
          );
        })}
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  header: {
    flexDirection: 'row', alignItems: 'center', gap: spacing.sm, paddingHorizontal: spacing.lg, paddingVertical: spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.border,
  },
  iconBtn: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center', marginLeft: -spacing.sm },
  title: { ...typography.displayMedium, fontSize: 20 },
  subtitle: { fontSize: 12, color: colors.textSecondary, marginTop: 2 },
  tabBar: {
    flexDirection: 'row', borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border,
    backgroundColor: colors.background, paddingTop: 6, paddingBottom: 4,
  },
  tabBtn: { flex: 1, minHeight: 48, alignItems: 'center', justifyContent: 'center', gap: 2 },
  tabText: { fontSize: 10, color: colors.textTertiary },
  tabTextOn: { color: colors.textPrimary, fontWeight: '700' },
});
