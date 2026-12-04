import React, { useEffect, useState } from 'react';
import {
  View, Text, StyleSheet, FlatList,
  TouchableOpacity, ActivityIndicator, StatusBar, Alert,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useNavigation } from '@react-navigation/native';
import { Ionicons } from '@expo/vector-icons';
import { useTripStore } from '../store/tripStore';
import { supabase } from '../services/supabase';
import { colors, typography, spacing, radius } from '../theme';
import { format, parseISO, differenceInDays } from 'date-fns';
import * as Updates from 'expo-updates';
import { migratePhotosToStorage } from '../services/migratePhotos';
import { logLaunch, checkAndFetch, restartNow } from '../services/updateInfo';
import { PLANNER_ON } from '../utils/variant';
import { isTrainingRunning } from './TrainingScreen';

// Test robot trip (emulator only, never Phil's).
const ROBOT_TRIP_ID = '7e57bed0-0000-4000-8000-000000000004';

export default function TripsScreen() {
  const navigation = useNavigation<any>();
  const { trips, loadTrips, isOffline } = useTripStore();
  const [migrating, setMigrating] = useState(false);
  const [lastUpdate, setLastUpdate] = useState<string | null>(null);
  const [showArchived, setShowArchived] = useState(false);
  const [loading, setLoading] = useState(true);

  // TEST app: which code is running, and fetch a new instant update now.
  const [updState, setUpdState] = useState<'idle' | 'checking' | 'none' | 'ready' | 'error'>('idle');
  const [updError, setUpdError] = useState('');
  const checkUpdate = async () => {
    setUpdState('checking');
    const r = await checkAndFetch();
    setUpdState(r.kind);
    if (r.kind === 'error') setUpdError(r.message);
  };
  useEffect(() => { logLaunch(); }, []);

  useEffect(() => {
    try {
      const updateDate = Updates.createdAt;
      if (updateDate) {
        setLastUpdate(format(new Date(updateDate), 'MMM d h:mm a'));
      }
    } catch {}
  }, []);

  const reload = () => { setLoading(true); loadTrips().finally(() => setLoading(false)); };
  useEffect(() => { reload(); }, []);

  // Training trips (live-weather copies, trips.training_of) stay off the
  // list; both apps show them on their own screen (the 🧪 row).
  const mainTrips = trips.filter((t: any) => !t.training_of);
  const activeTrips = mainTrips.filter((t: any) => !t.archived);
  const archivedTrips = mainTrips.filter((t: any) => t.archived);
  const trainingTrips = PLANNER_ON ? trips.filter((t: any) => t.training_of) : [];
  // The emulator's test robot trip is a practice copy too, but it is not one
  // of Phil's: leave it out of the counts on this row.
  const counted = trainingTrips.filter((t: any) => t.id !== ROBOT_TRIP_ID);
  const trainingRunning = counted.filter((t: any) => isTrainingRunning(t));

  const archiveTrip = async (item: any, archive: boolean) => {
    try {
      const { error } = await supabase.from('trips').update({ archived: archive }).eq('id', item.id);
      if (error) throw error;
      await loadTrips();
    } catch (e) {
      Alert.alert('Error', 'Could not update trip.');
    }
  };

  const handleLongPress = (item: any) => {
    Alert.alert(
      item.title,
      'Trip options',
      [
        {
          text: item.archived ? '📂 Unarchive Trip' : '📁 Archive Trip',
          onPress: () => archiveTrip(item, !item.archived),
        },
        {
          text: '📷 Migrate Photos to Storage',
          onPress: async () => {
            setMigrating(true);
            try {
              const result = await migratePhotosToStorage();
              Alert.alert('Done!', `Migrated ${result.migrated} photos. Reload the app to see them.`);
            } catch (e) {
              Alert.alert('Error', 'Could not migrate photos. Check your connection.');
            } finally {
              setMigrating(false);
            }
          }
        },
        { text: 'Cancel', style: 'cancel' }
      ]
    );
  };

  const renderTrip = ({ item }: { item: any }) => {
    // A trip that crosses the new year names both years (T19: "DEC 29 — JAN 4, 2027" under "... 2026").
    const crosses = !!item.start_date && !!item.end_date && String(item.start_date).slice(0, 4) !== String(item.end_date).slice(0, 4);
    const start = item.start_date ? format(parseISO(item.start_date), crosses ? 'MMM d, yyyy' : 'MMM d') : '';
    const end = item.end_date ? format(parseISO(item.end_date), 'MMM d, yyyy') : '';
    const days = item.start_date && item.end_date
      ? differenceInDays(parseISO(item.end_date), parseISO(item.start_date)) + 1 // both ends count: Dec 29 to Jan 4 is 7 days
      : null;

    return (
      <TouchableOpacity
        style={styles.tripCard}
        onPress={() => navigation.navigate('Trip', { tripId: item.id })}
        onLongPress={() => handleLongPress(item)}
        activeOpacity={0.8}
      >
        <View style={styles.tripCardInner}>
          <View style={styles.tripLeft}>
            <Text style={styles.tripDates}>{start} — {end}</Text>
            <Text style={styles.tripTitle}>{item.title}</Text>
            {item.subtitle ? <Text style={styles.tripSub}>{item.subtitle}</Text> : null}
            {days ? <Text style={styles.tripMeta}>{days} days</Text> : null}
            {trainingRunning.some((t: any) => t.training_of === item.id) ? (
              <Text style={styles.trainingNote}>🧪 Training on live weather now</Text>
            ) : null}
          </View>
          <Text style={{ color: '#444', fontSize: 18 }}>›</Text>
        </View>
        <View style={styles.tripDivider} />
      </TouchableOpacity>
    );
  };

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <StatusBar barStyle="light-content" />

      <View style={styles.header}>
        <Text style={styles.brand}>PHILM+FRAME ✦</Text>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
          {migrating && <ActivityIndicator size="small" color={colors.accentDim} />}
          {isOffline && <Text style={styles.offline}>OFFLINE</Text>}
          <TouchableOpacity
            onPress={() => navigation.navigate('Reciprocity')}
            style={{ padding: spacing.xs }}
          >
            <Ionicons name="calculator-outline" size={20} color={colors.textSecondary} />
          </TouchableOpacity>
          <TouchableOpacity
            onPress={() => navigation.navigate('FocusSpread')}
            style={{ padding: spacing.xs }}
          >
            <Ionicons name="aperture-outline" size={20} color={colors.textSecondary} />
          </TouchableOpacity>
          <TouchableOpacity
            onPress={() => navigation.navigate('Exposures')}
            style={{ padding: spacing.xs }}
          >
            <Ionicons name="film-outline" size={20} color={colors.textSecondary} />
          </TouchableOpacity>
        </View>
      </View>

      <Text style={styles.sectionLabel}>TRIPS</Text>
      {lastUpdate && (
        <Text style={styles.lastUpdate}>SYNCED {lastUpdate}</Text>
      )}
      {PLANNER_ON && (
        <TouchableOpacity
          accessibilityRole="button"
          accessibilityLabel={updState === 'ready' ? 'Restart to use the new update' : 'Check for an app update now'}
          onPress={() => (updState === 'ready' ? restartNow() : checkUpdate())}
          disabled={updState === 'checking'}
          style={{ paddingHorizontal: spacing.xl, paddingBottom: spacing.md, marginTop: -spacing.sm }}
        >
          <Text style={[styles.lastUpdate, { paddingHorizontal: 0, marginTop: 0, paddingBottom: 0 }]}>
            {Updates.isEmbeddedLaunch || !Updates.updateId ? 'App code: built in. ' : `App code: ${Updates.updateId.slice(0, 8)}. `}
            {Updates.isEmergencyLaunch ? 'An update failed to start, back on the built-in code. ' : ''}
            {updState === 'idle' ? 'Check for update' : ''}
            {updState === 'checking' ? 'Checking...' : ''}
            {updState === 'none' ? 'Up to date. Check again' : ''}
            {updState === 'ready' ? 'New update downloaded. Tap to restart' : ''}
            {updState === 'error' ? `Check failed: ${updError.slice(0, 120)}. Try again` : ''}
          </Text>
        </TouchableOpacity>
      )}

      {activeTrips.length === 0 && !showArchived && loading ? (
        <View style={styles.loading}>
          <ActivityIndicator color={colors.accent} />
        </View>
      ) : activeTrips.length === 0 && !showArchived && trainingTrips.length === 0 ? (
        // Nothing active: say why and keep a way to the archived trips, instead
        // of spinning for ever.
        <View style={styles.loading}>
          <Text style={styles.emptyText}>
            {mainTrips.length === 0 && isOffline
              ? "Couldn't load your trips. Check your connection."
              : mainTrips.length === 0 ? 'No trips yet.' : 'No active trips.'}
          </Text>
          <TouchableOpacity style={styles.emptyBtn} onPress={reload}>
            <Text style={styles.archivedBtnText}>Try again</Text>
          </TouchableOpacity>
          {archivedTrips.length > 0 && (
            <TouchableOpacity style={styles.emptyBtn} onPress={() => setShowArchived(true)}>
              <Text style={styles.archivedBtnText}>{`Show Archived (${archivedTrips.length})`}</Text>
            </TouchableOpacity>
          )}
        </View>
      ) : (
        <FlatList
          data={showArchived ? [...activeTrips, ...archivedTrips] : activeTrips}
          keyExtractor={item => item.id}
          renderItem={renderTrip}
          showsVerticalScrollIndicator={false}
          contentContainerStyle={styles.list}
          ListHeaderComponent={
            trainingTrips.length > 0 ? (
              <TouchableOpacity style={styles.trainingRow} onPress={() => navigation.navigate('Training')} activeOpacity={0.8}>
                <Text style={styles.trainingEmoji}>🧪</Text>
                <View style={{ flex: 1 }}>
                  <Text style={styles.trainingTitle}>Training trips</Text>
                  <Text style={styles.trainingSub}>
                    {trainingRunning.length ? `${trainingRunning.length} running on live weather` : 'None running'}
                    {counted.length > trainingRunning.length ? ` · ${counted.length - trainingRunning.length} finished` : ''}
                  </Text>
                </View>
                <Ionicons name="chevron-forward" size={16} color={colors.textSecondary} />
              </TouchableOpacity>
            ) : undefined
          }
          ListFooterComponent={
            archivedTrips.length > 0 ? (
              <TouchableOpacity
                style={styles.archivedBtn}
                onPress={() => setShowArchived(!showArchived)}
              >
                <Ionicons
                  name={showArchived ? 'chevron-up' : 'chevron-down'}
                  size={13}
                  color={colors.textTertiary}
                />
                <Text style={styles.archivedBtnText}>
                  {showArchived ? 'Hide Archived' : `Show Archived (${archivedTrips.length})`}
                </Text>
              </TouchableOpacity>
            ) : undefined
          }
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: spacing.xl,
    paddingTop: spacing.xl,
    paddingBottom: spacing.md,
  },
  brand: { fontSize: 13, fontWeight: '700', letterSpacing: 2.5, color: colors.textPrimary },
  offline: {
    fontSize: 9, fontWeight: '700', letterSpacing: 1, color: colors.textTertiary,
    borderWidth: 1, borderColor: colors.textTertiary,
    paddingHorizontal: spacing.sm, paddingVertical: 2, borderRadius: radius.sm,
  },
  sectionLabel: { ...typography.labelLarge, paddingHorizontal: spacing.xl, paddingBottom: spacing.lg },
  list: { paddingHorizontal: spacing.xl },
  loading: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  tripCard: { marginBottom: spacing.md },
  tripCardInner: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: spacing.lg },
  tripLeft: { flex: 1 },
  tripDates: { ...typography.labelMedium, marginBottom: spacing.xs },
  tripTitle: { fontFamily: 'Georgia', fontSize: 24, color: colors.textPrimary, fontWeight: '400', marginBottom: 4 },
  tripSub: { ...typography.bodyMedium, marginBottom: 4 },
  tripMeta: { ...typography.labelMedium, color: colors.textTertiary },
  tripDivider: { height: 1, backgroundColor: colors.border },
  lastUpdate: { ...typography.labelMedium, color: colors.textTertiary, paddingHorizontal: spacing.xl, marginTop: -spacing.sm, paddingBottom: spacing.md },
  archivedBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xs,
    paddingVertical: spacing.xl,
    justifyContent: 'center',
  },
  emptyText: { ...typography.labelLarge, color: colors.textSecondary, textAlign: 'center', paddingHorizontal: spacing.xl },
  emptyBtn: { marginTop: spacing.lg, paddingVertical: spacing.sm, paddingHorizontal: spacing.lg },
  archivedBtnText: { ...typography.labelMedium, color: colors.textTertiary },
  trainingNote: { ...typography.labelMedium, color: colors.textSecondary, marginTop: 2 },
  trainingRow: {
    flexDirection: 'row', alignItems: 'center', gap: spacing.md, padding: spacing.md, marginBottom: spacing.md,
    backgroundColor: colors.surface, borderRadius: radius.md, borderWidth: StyleSheet.hairlineWidth, borderColor: colors.border,
  },
  trainingEmoji: { fontSize: 18 },
  trainingTitle: { fontSize: 14, fontWeight: '600', color: colors.textPrimary },
  trainingSub: { ...typography.labelMedium, color: colors.textSecondary, marginTop: 2 },
});
