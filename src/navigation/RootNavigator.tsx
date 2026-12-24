import React, { useEffect } from 'react';
import { Platform } from 'react-native';
import { NavigationContainer, DarkTheme, createNavigationContainerRef } from '@react-navigation/native';
import * as Notifications from 'expo-notifications';
import { PLANNER_ON } from '../utils/variant';
import { refreshNightly, setupPlannerNotifications } from '../services/plannerNotify';
import { resumeReplanNow } from '../services/replanNowStore';
import { createStackNavigator } from '@react-navigation/stack';
import TripsScreen from '../screens/TripsScreen';
import TripScreen from '../screens/TripScreen';
import DayScreen from '../screens/DayScreen';
import StopDetailScreen from '../screens/StopDetailScreen';
import ReciprocityScreen from '../screens/ReciprocityScreen';
import FocusSpreadScreen from '../screens/FocusSpreadScreen';
import ExposuresScreen from '../screens/ExposuresScreen';
import ExposureDetailScreen from '../screens/ExposureDetailScreen';
import ExposureImportScreen from '../screens/ExposureImportScreen';
import DayCompareScreen from '../screens/DayCompareScreen';
import PlannerScreen from '../screens/PlannerScreen';
import TrainingScreen from '../screens/TrainingScreen';
import FeedsScreen from '../screens/FeedsScreen';
import WeatherGridScreen from '../screens/WeatherGridScreen';
import DayReviewScreen from '../screens/DayReviewScreen';
import PhotoSpotScreen from '../screens/PhotoSpotScreen';
import { resumePhotoSpots } from '../services/photoSpot';
import { colors } from '../theme';
import { WideScreen } from './WideScreen';

export type RootStackParamList = {
  Trips: undefined;
  Trip: { tripId: string };
  Day: { tripId: string; dayIndex: number };
  // viewDate / tTime (TEST app, 7 Dec 2026): a stop page opened for one of T's visits (services/openVisit) shows that day
  // and T's time there on the whole page, not the row's own day; dayId null = a stop on no day (or a place with no row ahead)
  StopDetail: { stopId: string; dayId: string | null; viewDate?: string; tTime?: string };
  Reciprocity: undefined;
  FocusSpread: undefined;
  Exposures: undefined;
  ExposureDetail: { id: string };
  ExposureImport: undefined;
  DayCompare: { dayTitle: string; dayNumber: number; stops: any[]; weather: Record<string, any> };
  // Solver Planner, TEST app only (see utils/variant).
  Planner: { tripId: string; tab?: 'overview' | 'plans' | 'subjects' | 'map' | 'setup'; date?: string };
  // Live training trips (trips.training_of), TEST app only.
  Training: undefined;
  // Every live feed for a trip (cameras, airport, last updated), TEST app only.
  Feeds: { tripId: string };
  // Every rated place's peaks-out chance for the next 3 days, from T's sources (read only), TEST app only.
  WeatherGrid: { tripId: string };
  DayReview: { tripId: string; date: string };
  // Find my spot: where a stop photo was taken from (both apps).
  PhotoSpot: { jobId: string; stopName?: string | null };
};

const Stack = createStackNavigator<RootStackParamList>();

const navigationTheme = {
  ...DarkTheme,
  dark: true,
  colors: {
    ...DarkTheme.colors,
    primary: colors.accent,
    background: colors.background,
    card: colors.surface,
    text: colors.textPrimary,
    border: colors.border,
    notification: colors.accent,
  },
};

const navigationRef = createNavigationContainerRef<RootStackParamList>();

// TEST app: tapping the nightly brief opens that trip's Planner (through the
// trip page, which loads the trip).
function usePlannerNotificationTaps() {
  const last = Notifications.useLastNotificationResponse();
  useEffect(() => { resumePhotoSpots().catch(() => {}); }, []);
  useEffect(() => { if (PLANNER_ON) { setupPlannerNotifications(); refreshNightly().catch(() => {}); resumeReplanNow().catch(() => {}); } }, []);
  useEffect(() => {
    const data: any = last?.notification.request.content.data;
    if (data?.kind === 'photo_spot' && data.jobId) {   // Find spot finished while the app was in the background
      const open = () => { if (!navigationRef.isReady()) { setTimeout(open, 300); return; } navigationRef.navigate('PhotoSpot', { jobId: data.jobId }); };
      open();
      return;
    }
    if (!PLANNER_ON || data?.kind !== 'planner_brief' || !data.tripId) return;
    // F10 (7 Dec 2026): back to a Trip page already open instead of stacking another Trip + Planner on top (React
    // Navigation 7 pushes by default), and the response is cleared once handled so it is never replayed.
    const go = () => {
      if (!navigationRef.isReady()) { setTimeout(go, 300); return; }
      navigationRef.navigate('Trip', { tripId: data.tripId }, { pop: true });
      navigationRef.navigate('Planner', { tripId: data.tripId, tab: 'overview' }, { pop: true });
      try { Notifications.clearLastNotificationResponse(); } catch { /* older module: nothing to clear */ }
    };
    go();
  }, [last?.notification.request.identifier, last?.actionIdentifier]);
}

export default function RootNavigator() {
  usePlannerNotificationTaps();
  return (
    <NavigationContainer theme={navigationTheme} ref={navigationRef}>
      <Stack.Navigator
        // laptop (web) only: a centred column in a wide browser window; the phone gets no wrapper at all
        // (the library calls this as a plain function, so it must hand back an element, not use hooks itself)
        screenLayout={Platform.OS === 'web' ? (p => <WideScreen route={p.route}>{p.children}</WideScreen>) : undefined}
        screenOptions={{
          headerShown: false,
          cardStyle: { backgroundColor: colors.background },
          gestureEnabled: true,
          cardStyleInterpolator: ({ current, layouts }) => ({
            cardStyle: {
              transform: [{
                translateX: current.progress.interpolate({
                  inputRange: [0, 1],
                  outputRange: [layouts.screen.width, 0],
                }),
              }],
            },
          }),
        }}
      >
        <Stack.Screen name="Trips" component={TripsScreen} />
        <Stack.Screen name="Trip" component={TripScreen} options={{ gestureEnabled: false }} />
        <Stack.Screen name="Day" component={DayScreen} />
        <Stack.Screen name="StopDetail" component={StopDetailScreen} options={{ gestureEnabled: false }} />
        <Stack.Screen name="Reciprocity" component={ReciprocityScreen} />
        <Stack.Screen name="FocusSpread" component={FocusSpreadScreen} />
        <Stack.Screen name="Exposures" component={ExposuresScreen} />
        <Stack.Screen name="ExposureDetail" component={ExposureDetailScreen} />
        <Stack.Screen name="ExposureImport" component={ExposureImportScreen} />
        <Stack.Screen name="DayCompare" component={DayCompareScreen} />
        {/* No swipe-back: it grabbed sideways swipes on the camera strip and moved the whole screen. */}
        <Stack.Screen name="Planner" component={PlannerScreen} options={{ gestureEnabled: false }} />
        <Stack.Screen name="Training" component={TrainingScreen} />
        <Stack.Screen name="Feeds" component={FeedsScreen} />
        {/* No swipe-back: the hours scroll sideways. */}
        <Stack.Screen name="WeatherGrid" component={WeatherGridScreen} options={{ gestureEnabled: false }} />
        <Stack.Screen name="DayReview" component={DayReviewScreen} />
        <Stack.Screen name="PhotoSpot" component={PhotoSpotScreen} />
      </Stack.Navigator>
    </NavigationContainer>
  );
}
