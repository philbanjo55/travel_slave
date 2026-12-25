import React, { useEffect, useMemo, useState } from 'react';
import {
  View, Text, StyleSheet, ScrollView, TouchableOpacity,
  Image, Linking, Alert, ActivityIndicator, useWindowDimensions,
} from 'react-native';
import { SafeAreaView, useSafeAreaInsets } from 'react-native-safe-area-context';
import { useNavigation, useRoute } from '@react-navigation/native';
import MapView, { Marker, Polyline, PROVIDER_GOOGLE } from 'react-native-maps';
import { Ionicons } from '@expo/vector-icons';
import { getPhotoUri } from '../services/photoCache';
import { usePhotoUpload } from '../hooks/usePhotoUpload';
import { useTripStore } from '../store/tripStore';
import StopTCard from '../components/planner/StopTCard';
import { clock12, labelMinutes, minutesLabel, skyAt, skyWords, tzMinutes } from '../services/planner';
import { daylit, judgeStay, staySkyLine, visitOver, weatherFromT } from '../services/stopPagePure';
import { driveBetween, overlapsOf, useDayDrives, useTripClock } from '../services/tripClock';
import { driveWords } from '../services/dayOrder';
import StopWeatherCard from '../components/StopWeatherCard';
import StopWeatherCompact from '../components/StopWeatherCompact';
import MissingScreen from '../components/MissingScreen';
import FullScreenPhotoViewer from '../components/FullScreenPhotoViewer';
import SpotFoundChip from '../components/SpotFoundChip';
import TrailCard from '../components/TrailCard';
import ProgressBar from '../components/ProgressBar';
import { trailFor, useTrailInfo } from '../services/trailInfo';
import SunPlannerSection from '../components/sun/SunPlannerSection';
import { pingNearView } from '../components/sun/nearView';
import StopLocationEditor from '../components/StopLocationEditor';
import StopDurationEditor from '../components/StopDurationEditor';
import StopPlannerSection from '../components/planner/StopPlannerSection';
import StopCameraHero, { useNearbyFrames, useVisitFrames } from '../components/planner/StopCameraHero';
import { pageWeatherStop, tripMs } from '../services/cardWeather';
import { CAM_NOW_MIN, camerasNow } from '../services/cameraAge';
import { stopHint, useDayPlanner } from '../components/planner/DayPlannerHints';
import { OPTION3_UI, PLANNER_ON } from '../utils/variant';
import { offDaySunDate } from '../services/wantedPure';
import { colors, typography, spacing, radius } from '../theme';
import { format, parseISO } from 'date-fns';
import { minutesToHoursMin, addMinutesToTimeLabel } from '../utils/helpers';
import { photoGroupPhotos, photoGroupStops, splitStopPhotos } from '../utils/photoGroups';
import { cleanNote, clockOrder, previousByClock } from '../services/stopNote';
import { STOP_LEFT_W, stopColW, useWide } from '../utils/wide';

const width = stopColW();   // the window's width; the details column's on a laptop




function PhotoItem({ photo }: { photo: any }) {
  const [uri, setUri] = React.useState<string>('');

  React.useEffect(() => {
    let cancelled = false;
    getPhotoUri(photo).then(resolved => {
      if (!cancelled && resolved) {
        setUri(resolved);
      }
    }).catch(() => {});
    return () => { cancelled = true; };
  }, [photo.id]);

  if (!uri) return null;
  return <Image source={{ uri }} style={styles.photo} resizeMode="contain" />;
}

// The first reference photo, small, top right of the stop. Tap opens the
// full-screen viewer, which swipes through all of them.
function PhotoThumb({ photo, count, onPress }: { photo: any; count: number; onPress: () => void }) {
  const [uri, setUri] = React.useState<string>('');

  React.useEffect(() => {
    let cancelled = false;
    getPhotoUri(photo).then(resolved => {
      if (!cancelled && resolved) setUri(resolved);
    }).catch(() => {});
    return () => { cancelled = true; };
  }, [photo.id]);

  return (
    <TouchableOpacity
      style={styles.thumb}
      onPress={onPress}
      activeOpacity={0.85}
      accessibilityLabel={`Open reference photos (1 of ${count})`}
    >
      {uri ? (
        <Image source={{ uri }} style={StyleSheet.absoluteFill} resizeMode="cover" />
      ) : (
        <ActivityIndicator size="small" color={colors.textTertiary} />
      )}
      {count > 1 && (
        <View style={styles.thumbBadge}>
          <Text style={styles.thumbBadgeText}>1/{count}</Text>
        </View>
      )}
    </TouchableOpacity>
  );
}

// Several photos picked at once: how many are up, of all of them (counted by the upload hook as each one finishes).
function UploadBar({ n }: { n: { done: number; total: number } }) {
  return (
    <View style={{ marginTop: spacing.sm, marginBottom: spacing.md }}>
      <ProgressBar label="Photo upload" text={n.done < n.total ? `Uploading ${n.done + 1} of ${n.total} photos` : `${n.total} of ${n.total} photos up`}
        count={null} fraction={n.done / n.total} />
    </View>
  );
}

export default function StopDetailScreen() {
  const navigation = useNavigation<any>();
  const route = useRoute<any>();
  const insets = useSafeAreaInsets();   // the page draws under Android's Home / Back buttons: keep its end above them
  const wide = useWide();   // laptop (web) only: two columns, the details left and Sun & Moon right; never on the phone
  const winW = useWindowDimensions().width;
  const { stopId, dayId } = route.params;
  // opened for one of T's visits (services/openVisit, 7 Dec 2026): the day it is on (viewDate) and T's time there (tTime)
  const viewDate: string | undefined = route.params?.viewDate;
  const tTime: string | undefined = route.params?.tTime;
  const { currentTripData } = useTripStore();
  const trails = useTrailInfo();   // hike / ski routes linked to stops (Phil, 26 Nov 2026)
  const [fieldPhotoIndex, setFieldPhotoIndex] = useState(0);
  const [viewerPhoto, setViewerPhoto] = useState<any | null>(null);
  const [viewerKind, setViewerKind] = useState<'reference' | 'field'>('reference');
  const [expanded, setExpanded] = useState<string | null>(null);
  const [editingLocation, setEditingLocation] = useState(false);
  const [editingDuration, setEditingDuration] = useState(false);
  // TEST: the stop's info note shows its first lines; the rest behind More (Phil, 13 Nov 2026: "look at all walls
  // through the app"). Its notes run long (parking, the CAMERAS TO CHECK block).
  const [infoOpen, setInfoOpen] = useState(false);

  const allDays: any[] = currentTripData?.days ?? [];
  const day = allDays.find((d: any) => d.id === dayId);
  // A stop on no day (TEST app, "Wanted, not today", Phil 5 Dec 2026: a rated stop an Accept took off its day) opens
  // from the trip's aside list, on its own (no day, no stop before it).
  const offDay = !day ? (currentTripData as any)?.aside?.find((s: any) => s.id === stopId) ?? null : null;
  // A place with no row of yours ahead, opened for T's visit on viewDate (7 Dec 2026, F1: Mon's dashed Cunningham Cabin
  // opened Sunday's 4:30 PM row, over): the place on its own, from its last row, with no row's day or time.
  const placeOnly = !day && !offDay ? allDays.flatMap((d: any) => d.stops ?? []).find((s: any) => s.id === stopId) ?? null : null;
  const noRow = offDay ?? placeOnly;
  const stops = day?.stops || (noRow ? [noRow] : []);
  const stopIndex = stops.findIndex((s: any) => s.id === stopId);
  const stop = stops[stopIndex];

  const tripId0: string | null = currentTripData?.trip?.id ?? null;
  const tripTz: string | undefined = currentTripData?.trip?.timezone ?? undefined;
  const clock = useTripClock(tripTz);
  // The day the page shows (7 Dec 2026, F1, Phil: "the whole page follows the day"): the row's own day, else the day of
  // the T visit it was opened for (viewDate, at T's time tTime), else (a stop on no day) the trip's today; a tap on a day
  // card of the T card shows that day. The row's own day with no time = exactly the page as it was.
  const defDate: string | null = viewDate ?? day?.date ?? (noRow ? offDaySunDate(allDays, clock.date) : null);
  const [shown, setShown] = useState<{ date: string | null; time: string | null }>({ date: defDate, time: tTime ?? null });
  useEffect(() => { setShown({ date: defDate, time: tTime ?? null }); }, [defDate, tTime]);
  const showDay = (d: string) => setShown(x => (x.date === d ? x : { date: d, time: null }));
  // another day than the row's (or no row at all): the page reads that day's plan, sky, sun, cameras and route
  const away = !!shown.date && shown.date !== (day?.date ?? null);

  // TEST app only (mockup S3e): the nearest camera's picture on top with the
  // forecast over it, the planner's chance for this stop, the weather folded.
  const rowPlanner = useDayPlanner(PLANNER_ON ? tripId0 : null, day?.date, allDays);
  const viewPlanner = useDayPlanner(PLANNER_ON && away ? tripId0 : null, away ? shown.date : null, allDays);
  const planner = away ? viewPlanner : rowPlanner;

  // The weather headline reads the stay as the T card does (stopPagePure judgeStay, S9 round 5): a stay of 45 min or
  // more at its best moment ("4 of 6 say peaks hidden at 9:00 AM, best of your stay"), a shorter one at its start.
  const skyTz = tripTz ?? planner?.run?.params?.tz;   // the trip's own zone (parity Q-17)
  // T's visit of this place on the day shown (another day: the one at T's time when opened from its card)
  const key = (n: unknown) => String(n ?? '').trim().toLowerCase();
  // (your own day opened from T's moved card: T's visit at T's time there, for its length, F3)
  const tVisit = useMemo(() => {
    if (!stop || (!away && !shown.time)) return null;
    const vs = (planner?.best?.visits ?? []).filter(v => v.start && (v.stop_id === stop.id || key(v.name) === key(stop.name)));
    const want = labelMinutes(shown.time);
    if (!vs.length) return null;
    const gap = (v: any) => (want == null ? 0 : Math.abs((tzMinutes(v.start!, skyTz) ?? 0) - want));
    const v = vs.reduce((a, b) => (gap(b) < gap(a) ? b : a));
    return away || gap(v) < 10 ? v : null;
  }, [away, stop?.id, stop?.name, planner?.best, shown.time, skyTz]);
  // The time and length the page reads: your row's (or T's time for your row when opened from T's moved card, F3); on
  // another day T's visit there; none when T does not go there that day.
  const atTime: string | null = !away ? (shown.time ?? stop?.time_label ?? null) : shown.time ?? (tVisit?.start ? clock12(tVisit.start, skyTz) : null);
  const tLen = tVisit?.start && tVisit?.end ? Math.round((Date.parse(tVisit.end) - Date.parse(tVisit.start)) / 60000) : null;
  const atDur: number | null = (away || shown.time) && tLen && tLen > 0 ? tLen : stop?.duration_minutes ?? null;
  // (the daylight rule of the T card, round 8 NEWER-2: a long stay's best moment is never after sunset)
  const stayLit = daylit(stop?.lat, stop?.lng);
  const stayRead = judgeStay(planner?.sky?.slots, s => tzMinutes(s.t, skyTz), s => s.out, labelMinutes(atTime), atDur,
    stayLit ? (s => stayLit(s.t)) : null);
  // a stay wholly before sunrise / after sunset says so in the weather line too (the card's own words, oneChance)
  const stopHintNow = stop && atTime ? stopHint(stop.id, planner, stop.name, atTime) : null;
  // the words are read at the moment of the chance shown beside them (round 12, NEW-3; the trip card does the same)
  const stopSky = skyAt(planner?.sky, atTime, atDur, skyTz,
    stopHintNow && !stopHintNow.done && !stopHintNow.dark ? Math.round(stopHintNow.p * 100) : null);
  // Another day: the numbers row is the forecast of your row of the place that day, else of that day's stop nearest to
  // it (stops on a trip day have their own forecast; this place has none for that day), named in the card's foot.
  const shownDay: any = away ? allDays.find((d: any) => d.date === shown.date) ?? null : day;
  // (24 Dec 2026: the reading for the time the page shows first, by the trip card's own rule; cardWeather pageWeatherStop)
  const wxPick = useMemo(() => (away ? pageWeatherStop<any>(shownDay?.stops ?? [], stop, tripMs(shown.date, labelMinutes(atTime), skyTz)) : null),
    [away, shownDay, stop, shown.date, atTime, skyTz]);
  const wxStop: any = away ? wxPick?.stop ?? null : stop;
  // a borrowed reading that is not for the page's time says its own time beside the temperature
  const wxOwnTime: string | null = away && wxPick && !wxPick.timed ? wxPick.stop.time_label ?? null : null;
  // The weather card keeps to plain facts on a trip T plans (S1). Decided before T's plan has loaded too (round 9, run
  // 10: the first seconds of Jenny Lake's page showed "EXCELLENT · Dry, calm, clear — go · 9 of 10 shootable" because
  // the card took "no plan yet" for "T does not plan this trip"); a trip T has no plan for at all shows the stars once
  // that is known.
  const wxFromT = weatherFromT(PLANNER_ON, planner);

  const stopDark = stopHintNow?.dark ?? null;
  // Is this visit over (trip time)? A visit that is over is history: no overlap or late-arrival line (sweep 2 #3). Judged
  // at the time the page reads (T's on another day; a day shown with no T visit is over only once the day is).
  const startMin = labelMinutes(atTime);
  const endMin = startMin != null ? startMin + Math.max(0, Number(atDur ?? 0)) : null;
  const stopOver = startMin == null && away ? !!shown.date && shown.date < clock.date : visitOver(shown.date, startMin, endMin, clock.date, clock.min);
  // T's drive minutes between the day's stops (the trip page's own matrix), for the leg from the stop before by the clock
  const dayDrives = useDayDrives(OPTION3_UI ? currentTripData?.trip?.id ?? null : null, day?.date, stops.map((x: any) => x.id));
  // the stop before this one by the clock (walk-through S8: list order after Accepts is not time order); on another day
  // the stop before it in T's plan of that day, and that plan's route as the day's route (7 Dec 2026, F1)
  const tRoute: any[] = useMemo(() => {
    if (!away || !tVisit) return [];
    const byId = new Map<string, any>([...allDays.flatMap((d: any) => d.stops ?? []), ...((currentTripData as any)?.aside ?? [])].map((x: any) => [x.id, x]));
    return [...(planner?.best?.visits ?? [])].filter(v => v.start).sort((a, b) => String(a.start).localeCompare(String(b.start)))
      .map(v => (v === tVisit ? stop : byId.get(v.stop_id))).filter(Boolean);
  }, [away, tVisit, planner?.best, allDays, currentTripData, stop]);
  const prevStop: any = !stop ? null : away ? (tRoute.length ? tRoute[tRoute.indexOf(stop) - 1] ?? null : null) : previousByClock<any>(stops, stop.id);
  const { cams: camsNow, reload: reloadCams } = useNearbyFrames(PLANNER_ON && stop?.lat != null && stop?.lng != null
    ? { lat: stop.lat, lng: stop.lng } : null);
  // Sweep 2 (#14, B-13): a visit that is over shows the cameras' pictures from its own day near its time, else today's
  // pictures labelled with their day (never today's live picture as if it were that day's sky). The day shown's visit
  // (7 Dec 2026, F1): a day still ahead shows the live view, never a past row's pictures.
  const visitStartMs = stopOver ? tripMs(shown.date, startMin, skyTz) : null;
  const visitEndMs = stopOver ? tripMs(shown.date, endMin, skyTz) : null;
  const pastAsk = PLANNER_ON && stopOver && stop?.lat != null && stop?.lng != null && !!shown.date && visitStartMs != null && visitEndMs != null;
  const visitCams = useVisitFrames(pastAsk ? { lat: stop.lat, lng: stop.lng } : null,
    pastAsk ? { date: shown.date!, startMs: visitStartMs!, endMs: visitEndMs!, tz: skyTz ?? null } : null);
  const pastOnDay = pastAsk && !!visitCams && visitCams.length > 0;
  // while the visit's pictures load the space stays (null = loading); with none from that day, today's
  const cams = pastAsk ? (visitCams == null ? null : pastOnDay ? visitCams : camsNow) : camsNow;
  // While cameras load the picture's space is kept; with none near, the full
  // weather card takes the top instead.
  const hero = PLANNER_ON && (cams == null || cams.length > 0);

  // Linked repeat visits (Bøur, Drangarnir, ...) share one photo pool. Every hook runs before
  // the early return below: a stop that leaves its day while open (reload, move, a practice
  // trip rolling its days) otherwise renders one hook fewer and crashes the screen.
  const groupStops = photoGroupStops(currentTripData, stop);
  // Delete / Make first only reach this stop and its own photo group: the by-name photos a stop on no day borrows from
  // the place's day visits (photoGroupStops' fallback) are shown, never changed from here (checkers, 5 Dec 2026).
  const ownIds = groupStops.filter((s: any) => s.id === stop?.id || (stop?.photo_group && s.photo_group === stop.photo_group)).map((s: any) => s.id);
  const { pickAndUpload, takePhoto, deletePhoto, makeFirst, uploading, uploadProgress, uploadCount, error, failedCount, retryFailed } = usePhotoUpload(stop?.id ?? '', ownIds.length ? ownIds : [stop?.id ?? '']);

  if (!stop) return <MissingScreen loading={!currentTripData} what="stop" />;
  const trail = trailFor(trails, [stop.id], stop.name);
  // Sweep 2 #3 (B-5): the trip page said "20 min drive, but the stops overlap by 1h" and the stop page nothing. For a visit
  // still ahead, the same words from the same functions (dayOrder driveBetween + driveWords: the leg from the stop before by
  // the clock); with no drive minutes yet, the trip page's overlap note ("Overlaps Oxbow Bend", dayOrder overlapsOf).
  // What the page is showing when it is not your row as it stands (7 Dec 2026, F1 / F3): "T goes Mon 8:45 AM · your row
  // is Thu 1:45 PM", "T goes 11:30 AM · your row is 8:30 AM", "Showing Wed · T doesn't go there that day".
  const ddd = (d: string) => format(parseISO(d), 'EEE');
  const rowWords = day?.date ? `your row is ${away ? `${ddd(day.date)} ` : ''}${stop.time_label ?? ''}`.trim()
    : offDay ? 'not on a day of yours' : 'no row of yours ahead';
  const tWords = away && shown.date ? (atTime ? `T goes ${ddd(shown.date)} ${atTime}` : `Showing ${ddd(shown.date)} · T doesn't go there that day`) : null;
  const movedHere = !away && !!shown.time && labelMinutes(shown.time) != null && labelMinutes(stop.time_label) != null
    && Math.abs(labelMinutes(shown.time)! - labelMinutes(stop.time_label)!) >= 10;
  const viewLine = tWords ? (offDay && !atTime ? null : `${tWords} · ${rowWords}`) : movedHere ? `T goes ${shown.time} · ${rowWords}` : null;
  const legLine = (() => {
    if (stopOver || !PLANNER_ON || away) return null;
    if (prevStop) {
      const storedPrev = stopIndex > 0 ? stops[stopIndex - 1] : null;
      const leg = driveBetween(prevStop, stop, storedPrev, dayDrives, labelMinutes, OPTION3_UI);
      if (leg.min != null) {
        const dw = driveWords(leg.min, leg.gap);
        if (dw.late) return `From ${prevStop.name}: ${dw.text}`;
      }
    }
    const i = stops.findIndex((x: any) => x.id === stop.id);
    const names = overlapsOf(stops, labelMinutes).get(i) ?? [];
    return names.length ? `Overlaps ${names.join(', ')}` : null;
  })();

  const allPhotos = photoGroupPhotos(groupStops);
  const { ref: refPhotos, field: fieldPhotos } = splitStopPhotos(allPhotos);   // also what the 3D view's photo card shows

  const handlePhotoLongPress = (photoId: string, type: string, after?: () => void) => {
    const ph = allPhotos.find((p: any) => p.id === photoId);
    if (ph?.borrowed) {
      Alert.alert('From your real trip', 'This photo can only be removed on the real trip.');
      return;
    }
    // a photo shown from another visit of the place (a stop on no day borrows them by name): removed there, not here
    if (ph?.stop_id && ownIds.length && !ownIds.includes(ph.stop_id)) {
      Alert.alert('From another visit', 'This photo belongs to another visit of this place. Remove it on that visit.');
      return;
    }
    Alert.alert('Delete Photo', `Remove this ${type} photo?`, [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Delete', style: 'destructive', onPress: () => { deletePhoto(photoId); after?.(); } },
    ]);
  };

  // The viewer always gets the live list, so a reorder or delete shows at once.
  const openViewer = (photo: any, kind: 'reference' | 'field') => {
    setViewerKind(kind);
    setViewerPhoto(photo);
  };
  const closeViewer = () => setViewerPhoto(null);

  // Navigate from PREVIOUS stop to THIS stop (chained directions)
  const openNavigation = () => {
    if (!stop.lat || !stop.lng) return;

    // Use google.navigation intent — works offline with downloaded maps
    const url = `google.navigation:q=${stop.lat},${stop.lng}&mode=d`;

    Linking.openURL(url).catch(() => {
      Linking.openURL(`geo:${stop.lat},${stop.lng}?q=${stop.lat},${stop.lng}(${encodeURIComponent(stop.name)})`).catch(() => {
        Alert.alert('Maps not available', 'Could not open Google Maps.');
      });
    });
  };

  // Show route from previous stop to this stop (for planning)
  const openRouteFromPrev = () => {
    if (!stop.lat || !stop.lng || !prevStop?.lat || !prevStop?.lng) return;
    const url = `https://www.google.com/maps/dir/?api=1&origin=${prevStop.lat},${prevStop.lng}&destination=${stop.lat},${stop.lng}&travelmode=driving`;
    Linking.openURL(url);
  };

  // Full day route in Google Maps (another day: T's route that day, F1)
  const routeStops: any[] = away ? tRoute : stops;
  const openFullDayRoute = () => {
    const pts = (away ? routeStops : clockOrder<any>(stops)).filter((s: any) => s.lat && s.lng);
    if (pts.length < 2) return;
    // geo: doesn't support waypoints, so use web URL (requires internet)
    const origin = `${pts[0].lat},${pts[0].lng}`;
    const dest = `${pts[pts.length-1].lat},${pts[pts.length-1].lng}`;
    const waypoints = pts.slice(1, -1).map((s: any) => `${s.lat},${s.lng}`).join('|');
    const url = `https://www.google.com/maps/dir/?api=1&origin=${origin}&destination=${dest}&waypoints=${waypoints}&travelmode=driving`;
    Linking.openURL(url);
  };

  const openAllTrails = () => {
    if (stop.alltrails_url) Linking.openURL(stop.alltrails_url);
  };

  const SIGNAL_CONFIG: Record<string, any> = {
    ok:      { color: colors.signalOk,      label: 'Phone signal'      },
    warning: { color: colors.signalWarning, label: 'Weak phone signal' },
    none:    { color: colors.signalNone,    label: 'No phone signal'   },
  };
  const signal = stop.signal_status ? SIGNAL_CONFIG[stop.signal_status] : null;

  // Sun & Moon: in the page's flow on the phone, the right column on a laptop (taller views there)
  const sunBlock = (
    <SunPlannerSection tripId={currentTripData?.trip?.id} stopId={stop.id} timeLabel={atTime} stopName={stop.name} stopPhotos={[...refPhotos, ...fieldPhotos]}
      offDayDate={offDay ? offDaySunDate(currentTripData?.days ?? [], clock.date) : null} viewDate={away ? shown.date : null}
      stopCoords={stop.lat != null && stop.lng != null ? { lat: stop.lat, lng: stop.lng }
        : (() => { const o = stops.find((x: any) => x.lat != null && x.lng != null); return o ? { lat: o.lat, lng: o.lng } : null; })()}
      viewH={wide ? Math.max(208, Math.min(460, Math.round((Math.min(winW, WIDE_MAX) - STOP_LEFT_W) * 0.5))) : undefined}
    />
  );

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => navigation.goBack()} style={styles.backBtn}>
          <Ionicons name="chevron-back" size={22} color={colors.textPrimary} />
        </TouchableOpacity>
        {/* A stop on no day ("Wanted, not today"): its old time and length mean nothing now and there is no day to time it
            on, so no times and no editor; T puts it on a later day. */}
        {offDay && !(away && atTime) ? (
          <View style={styles.timeRow}>
            <Text style={styles.timeLabel} accessibilityLabel="Wanted, not today">Wanted, not today</Text>
          </View>
        ) : away && shown.date ? (
          // another day shown (7 Dec 2026, F1): that day and T's time there, not your row's (its time is in the line below;
          // the time editor belongs to your row, on its own day)
          <View style={styles.timeRow}>
            <Text style={styles.timeLabel} accessibilityLabel={`${format(parseISO(shown.date), 'EEEE')}${atTime ? ` ${atTime}` : ''}`}>{`${ddd(shown.date)}${atTime ? ` ${atTime}` : ''}`}</Text>
            {atTime && atDur ? <Text style={styles.timeEndLabel}>— {addMinutesToTimeLabel(atTime, atDur)}</Text> : null}
          </View>
        ) : (
          <>
            {/* Tap the time to change how long this stop takes. */}
            <TouchableOpacity style={styles.timeRow} onPress={() => setEditingDuration(true)} accessibilityLabel="Change time at this stop">
              <Text style={styles.timeLabel}>{stop.time_label || ''}</Text>
              {stop.duration_minutes && stop.time_label ? (
                <Text style={styles.timeEndLabel}>— {addMinutesToTimeLabel(stop.time_label, stop.duration_minutes)}</Text>
              ) : null}
            </TouchableOpacity>
            <TouchableOpacity style={styles.durBadge} onPress={() => setEditingDuration(true)} hitSlop={8}>
              <Text style={styles.durText}>{stop.duration_minutes ? minutesToHoursMin(stop.duration_minutes).toUpperCase() : 'SET TIME'}</Text>
              <Ionicons name="pencil" size={10} color={colors.textTertiary} />
            </TouchableOpacity>
          </>
        )}
      </View>
      {legLine ? <Text style={styles.legLine} numberOfLines={2} accessibilityLabel={legLine}>{legLine}</Text> : null}
      {/* opened from a dashed "T adds this" card on another day: the times above are your row's, on its own day */}
      {viewLine ? <Text style={styles.viewLine} numberOfLines={1} accessibilityLabel={viewLine}>{viewLine}</Text> : null}

      <ScrollView showsVerticalScrollIndicator={false} directionalLockEnabled disableScrollViewPanResponder
        onScroll={pingNearView} scrollEventThrottle={100}
        contentContainerStyle={{ paddingBottom: insets.bottom + 16 }}>
        <WideCols on={wide} right={sunBlock}>
        {hero ? <StopCameraHero cams={cams} weather={OPTION3_UI ? null : stop.weather ?? null} timeLabel={atTime} onClosed={reloadCams} dayDate={shown.date ?? day?.date} compact={OPTION3_UI} tripId={currentTripData?.trip?.id ?? null}
          past={stopOver ? { tz: skyTz ?? null, onDay: pastOnDay } : null} /> : null}
        {/* Option 3 (Phil, 29 Nov 2026): the weather is a small card that is always there, More opens the full one. */}
        {/* a stop on no day has no time and only its old day's weather: no weather card (its best day is on the trip page) */}
        {/* another day (F1): that day's forecast at T's time (the numbers from your row of it that day, else the nearest stop's) */}
        {OPTION3_UI && (!offDay || away) && wxStop ? <StopWeatherCompact key={`${wxStop.id}|${shown.date}`} stopId={wxStop.id} shotType={stop.shot_type} dayDate={shown.date ?? day?.date} weather={wxStop.weather ?? null} timeLabel={atTime} numbersAt={wxOwnTime}
          numbersFrom={wxStop.id !== stop.id && key(wxStop.name) !== key(stop.name) ? `${wxStop.name}'s forecast${wxStop.time_label ? `, ${wxStop.time_label}` : ''}` : null}
          skyText={stayRead.long && stayRead.best && !stopDark ? skyWords(stayRead.best.slot) : stopSky ? skyWords(stopSky.start, stopHintNow && !stopHintNow.done ? Math.round(stopHintNow.p * 100) : null) : stopDark ? stopDark : null}
          skyLine={stayRead.long && stayRead.best && !stopDark ? staySkyLine(skyWords(stayRead.best.slot), minutesLabel(stayRead.best.min), stayRead.best.slot.out) : null} fromT={wxFromT} sky={planner?.sky ?? null} tz={currentTripData?.trip?.timezone ?? planner?.run?.params?.tz ?? undefined}
          sunAt={stop.lat != null && stop.lng != null ? { lat: stop.lat, lng: stop.lng } : null} /> : null}
        {PLANNER_ON && !OPTION3_UI && !hero ? (
          <StopWeatherCard stopId={stop.id} shotType={stop.shot_type} dayDate={day?.date} weather={stop.weather ?? null} />
        ) : null}

        {/* Stop name, with the reference photos top right */}
        <View style={styles.nameRow}>
          <View style={styles.nameSection}>
            <Text style={styles.stopEmoji}>{stop.emoji || '📷'}</Text>
            <Text style={styles.stopName}>{stop.name}</Text>
            {signal && (
              <View style={[styles.signalBadge, { borderColor: signal.color }]}>
                <Text style={[styles.signalText, { color: signal.color }]}>{signal.label}</Text>
              </View>
            )}
            {prevStop?.name && (
              <Text style={styles.fromLabel}>From {prevStop.name}</Text>
            )}
          </View>
          <View style={styles.thumbCol}>
            {refPhotos.length > 0 && (
              <PhotoThumb
                photo={refPhotos[0]}
                count={refPhotos.length}
                onPress={() => openViewer(refPhotos[0], 'reference')}
              />
            )}
            <TouchableOpacity
              style={styles.addThumbBtn}
              onPress={() => pickAndUpload('reference')}
              disabled={uploading}
              accessibilityLabel="Add reference photos"
            >
              {uploading ? (
                <>
                  <ActivityIndicator size="small" color={colors.accent} />
                  <Text style={styles.addThumbText}>{uploadProgress || '…'}</Text>
                </>
              ) : (
                <>
                  <Ionicons name="add" size={14} color={colors.accent} />
                  <Text style={styles.addThumbText}>Add photo</Text>
                </>
              )}
            </TouchableOpacity>
          </View>
        </View>
        {uploadCount && uploadCount.type === 'reference' ? <UploadBar n={uploadCount} /> : null}
        {error && (
          <Text style={[styles.uploadError, { marginBottom: failedCount && !uploading ? spacing.xs : spacing.md }]}>{error}</Text>
        )}
        {/* the photos of the last pick that failed, sent again on their own (bug hunt 2, R7) */}
        {error && failedCount > 0 && !uploading ? (
          <TouchableOpacity onPress={() => { retryFailed(); }} style={{ alignSelf: 'center', marginBottom: spacing.md, paddingVertical: 6, paddingHorizontal: 12 }}
            accessibilityRole="button" accessibilityLabel={`Retry the ${failedCount === 1 ? 'photo' : `${failedCount} photos`} that failed`}>
            <Text style={{ fontSize: 12, fontWeight: '600', color: colors.textPrimary }}>{failedCount === 1 ? 'Retry the photo that failed' : `Retry the ${failedCount} that failed`}</Text>
          </TouchableOpacity>
        ) : null}
        {trail ? <TrailCard trail={trail} stayMin={stop.duration_minutes ?? null} /> : null}
        <SpotFoundChip stopId={stop.id} stopName={stop.name} />

        {/* Planner chance + settings (TEST app only until the solver is signed off) */}
        {PLANNER_ON && OPTION3_UI ? (
          <StopTCard stopId={stop.id} planner={planner} tripId={currentTripData?.trip?.id ?? null} tripDate={day?.date ?? null}
            days={currentTripData?.days ?? []} timeLabel={stop.time_label ?? null} tz={currentTripData?.trip?.timezone ?? undefined}
            name={stop.name} duration={stop.duration_minutes ?? null} viewDate={shown.date} tTime={shown.time ?? (away ? atTime : null)}
            viewPlanner={away ? viewPlanner : undefined} onShowDay={showDay} camNow={camerasNow(cams, Date.now(), CAM_NOW_MIN, cams?.length ? `Nearest ${cams.length} camera${cams.length === 1 ? '' : 's'} now` : undefined)} />
        ) : null}
        {PLANNER_ON && !OPTION3_UI && (
          <StopPlannerSection stopId={stop.id} planner={planner} tripId={currentTripData?.trip?.id ?? null} tripDate={day?.date ?? null}
            days={currentTripData?.days ?? []} timeLabel={stop.time_label ?? null} duration={stop.duration_minutes ?? null}
            tz={currentTripData?.trip?.timezone ?? undefined} />
        )}

        {/* Weather — pinned near the top of the location. TEST: folded under the
            camera picture, which already shows the headline numbers. */}
        {!PLANNER_ON ? (
          <StopWeatherCard stopId={stop.id} shotType={stop.shot_type} dayDate={day?.date} weather={stop.weather ?? null} />
        ) : hero && !OPTION3_UI ? (
          <StopWeatherCard stopId={stop.id} shotType={stop.shot_type} dayDate={day?.date} weather={stop.weather ?? null} foldable hideHeadline />
        ) : null}

        {/* Sun & Moon — or a small "add vantage" button when the stop has none (on a laptop it is the right column) */}
        {wide ? null : sunBlock}

        {/* Info (TEST: under the map instead) */}
        {!PLANNER_ON && stop.info && cleanNote(stop.info) ? (
          <View style={styles.infoCard}>
            <Text style={styles.infoText}>{cleanNote(stop.info)}</Text>
          </View>
        ) : null}

        {/* Actions */}
        <View style={styles.actions}>
          {stop.lat && stop.lng && (
            <TouchableOpacity style={styles.actionBtn} onPress={openNavigation}>
              <Ionicons name="navigate-outline" size={18} color={colors.textPrimary} />
              <Text style={styles.actionText}>
                Navigate here
              </Text>
            </TouchableOpacity>
          )}

          {prevStop?.lat && prevStop?.lng && stop.lat && stop.lng && (
            <TouchableOpacity style={styles.actionBtn} onPress={openRouteFromPrev}>
              <Ionicons name="git-commit-outline" size={18} color={colors.textPrimary} />
              <Text style={[styles.actionText, { flexShrink: 1 }]}>
                Route from {prevStop.name?.replace(/^[^\w]*/, '')}
              </Text>
            </TouchableOpacity>
          )}

          {routeStops.filter((s: any) => s.lat && s.lng).length > 2 && (
            <TouchableOpacity style={styles.actionBtn} onPress={openFullDayRoute}>
              <Ionicons name="map-outline" size={18} color={colors.textPrimary} />
              <Text style={styles.actionText}>{away && shown.date ? `T's route ${ddd(shown.date)}` : 'Full day route'}</Text>
            </TouchableOpacity>
          )}

          <TouchableOpacity style={styles.actionBtn} onPress={() => setEditingLocation(true)}>
            <Ionicons name="pin-outline" size={18} color={colors.textPrimary} />
            <Text style={styles.actionText}>{stop.lat && stop.lng ? 'Change location' : 'Set location'}</Text>
          </TouchableOpacity>

          {stop.alltrails_url && (
            <TouchableOpacity style={styles.actionBtn} onPress={openAllTrails}>
              <Ionicons name="trail-sign-outline" size={18} color={colors.textPrimary} />
              <Text style={styles.actionText}>AllTrails</Text>
            </TouchableOpacity>
          )}
        </View>

        {/* Map — shows route from prev stop */}
        {stop.lat && stop.lng && (
          <View style={styles.mapContainer}>
            <MapView
              provider={PROVIDER_GOOGLE}
              style={StyleSheet.absoluteFill}
              initialRegion={{
                latitude: prevStop?.lat ? (stop.lat + prevStop.lat) / 2 : stop.lat,
                longitude: prevStop?.lng ? (stop.lng + prevStop.lng) / 2 : stop.lng,
                latitudeDelta: prevStop?.lat ? Math.abs(stop.lat - prevStop.lat) * 2.5 + 0.02 : 0.02,
                longitudeDelta: prevStop?.lng ? Math.abs(stop.lng - prevStop.lng) * 2.5 + 0.02 : 0.02,
              }}
              customMapStyle={darkMapStyle}
            >
              {prevStop?.lat && prevStop?.lng && (
                <>
                  <Marker
                    coordinate={{ latitude: prevStop.lat, longitude: prevStop.lng }}
                    title={prevStop.name}
                    pinColor="#888888"
                  />
                  <Polyline
                    coordinates={[
                      { latitude: prevStop.lat, longitude: prevStop.lng },
                      { latitude: stop.lat, longitude: stop.lng },
                    ]}
                    strokeColor="rgba(255,255,255,0.4)"
                    strokeWidth={2}
                    lineDashPattern={[6, 4]}
                  />
                </>
              )}
              <Marker
                coordinate={{ latitude: stop.lat, longitude: stop.lng }}
                title={stop.name}
                pinColor="#ffffff"
              />
            </MapView>
          </View>
        )}

        {PLANNER_ON && stop.info && cleanNote(stop.info) && (() => {
          // the note without its old tag line ("[B] · MOVABLE · …": walk-through S12); the database note is unchanged
          const note = cleanNote(stop.info);
          const long = note.length > 280 || note.split('\n').length > 6;
          return (
            <View style={styles.infoCard}>
              <Text style={styles.infoText} numberOfLines={long && !infoOpen ? 6 : undefined}>{note}</Text>
              {long ? (
                <TouchableOpacity onPress={() => setInfoOpen(o => !o)} hitSlop={{ top: 8, bottom: 8 }} accessibilityRole="button"
                  accessibilityLabel={infoOpen ? 'Show less of the note' : 'Show the whole note'}>
                  <Text style={styles.infoMore}>{infoOpen ? 'Less' : 'More ›'}</Text>
                </TouchableOpacity>
              ) : null}
            </View>
          );
        })()}

        {/* Log */}
        {stop.log && (
          <TouchableOpacity
            style={styles.expandSection}
            onPress={() => setExpanded(expanded === 'log' ? null : 'log')}
          >
            <View style={styles.expandHeader}>
              <Text style={styles.expandLabel}>FIELD NOTES</Text>
              <Ionicons
                name={expanded === 'log' ? 'chevron-up' : 'chevron-down'}
                size={14}
                color={colors.textTertiary}
              />
            </View>
            {expanded === 'log' && (
              <Text style={styles.expandContent}>{stop.log}</Text>
            )}
          </TouchableOpacity>
        )}

        {/* Hist */}
        {stop.hist && (
          <TouchableOpacity
            style={styles.expandSection}
            onPress={() => setExpanded(expanded === 'hist' ? null : 'hist')}
          >
            <View style={styles.expandHeader}>
              <Text style={styles.expandLabel}>HISTORY</Text>
              <Ionicons
                name={expanded === 'hist' ? 'chevron-up' : 'chevron-down'}
                size={14}
                color={colors.textTertiary}
              />
            </View>
            {expanded === 'hist' && (
              <Text style={styles.expandContent}>{stop.hist}</Text>
            )}
          </TouchableOpacity>
        )}

        {/* Field Photos — taken on location */}
        <View style={styles.fieldPhotoSection}>
          <Text style={styles.fieldPhotoTitle}>FIELD PHOTOS</Text>
          {fieldPhotos.length > 0 && (
            <>
              <ScrollView
                horizontal
                pagingEnabled
                showsHorizontalScrollIndicator={false}
                bounces={false}
                overScrollMode="never"
                onMomentumScrollEnd={(e) => {
                  setFieldPhotoIndex(Math.round(e.nativeEvent.contentOffset.x / width));
                }}
              >
                {fieldPhotos.map((photo: any) => (
                  <TouchableOpacity
                    key={photo.id}
                    onPress={() => openViewer(photo, 'field')}
                    onLongPress={() => handlePhotoLongPress(photo.id, 'field')}
                    activeOpacity={0.9}
                  >
                    <PhotoItem photo={photo} />
                  </TouchableOpacity>
                ))}
              </ScrollView>
              {fieldPhotos.length > 1 && (
                <View style={styles.photoDots}>
                  {fieldPhotos.map((_: any, i: number) => (
                    <View key={i} style={[styles.dot, i === fieldPhotoIndex && styles.dotActive]} />
                  ))}
                </View>
              )}
            </>
          )}
          <View style={styles.fieldPhotoBtns}>
            <TouchableOpacity
              style={[styles.addPhotoBtn, { flex: 1 }]}
              onPress={() => takePhoto('field')}
              disabled={uploading}
            >
              <Ionicons name="camera-outline" size={16} color={colors.accent} />
              <Text style={styles.addPhotoText}>Take Photo</Text>
            </TouchableOpacity>
            <TouchableOpacity
              style={[styles.addPhotoBtn, { flex: 1 }]}
              onPress={() => pickAndUpload('field')}
              disabled={uploading}
            >
              <Ionicons name="images-outline" size={16} color={colors.accent} />
              <Text style={styles.addPhotoText}>From Roll</Text>
            </TouchableOpacity>
          </View>
          {uploadCount && uploadCount.type === 'field' ? <UploadBar n={uploadCount} /> : null}
        </View>

        <View style={{ height: 80 }} />
        </WideCols>
      </ScrollView>
      {offDay ? null : <StopDurationEditor visible={editingDuration} onClose={() => setEditingDuration(false)} stop={stop} dayStops={stops} />}
      <StopLocationEditor
        visible={editingLocation}
        onClose={() => setEditingLocation(false)}
        stop={stop}
        fallback={(() => { const o = stops.find((x: any) => x.lat && x.lng); return o ? { lat: o.lat, lng: o.lng } : null; })()}
      />
      <FullScreenPhotoViewer
        photo={viewerPhoto}
        photos={viewerKind === 'field' ? fieldPhotos : refPhotos}
        visible={!!viewerPhoto}
        onClose={closeViewer}
        spotStop={{ id: stop.id, name: stop.name, tripId: currentTripData?.trip?.id ?? null, lat: stop.lat ?? null, lng: stop.lng ?? null }}
        onDelete={(p) => handlePhotoLongPress(p.id, viewerKind, closeViewer)}
        onMakeFirst={viewerKind === 'reference' && !refPhotos.some((r: any) => r.borrowed) ? async (p) => {
          const ok = await makeFirst(p.id, refPhotos.map((r: any) => r.id));
          if (!ok) Alert.alert('Not saved', 'Could not change the photo order. Check your connection and try again.');
          return ok;
        } : undefined}
      />
    </SafeAreaView>
  );
}

// Laptop (web) only: the page's parts in a left column, Sun & Moon beside them. On the phone (and in a narrow browser
// window) the parts are handed back as they are, so the page is one column exactly as before.
const WIDE_MAX = 1500;   // the two columns together, centred in a wider window
function WideCols({ on, right, children }: { on: boolean; right: React.ReactNode; children: React.ReactNode }) {
  if (!on) return <>{children}</>;
  return (
    <View style={styles.wideRow}>
      <View style={styles.wideLeft}>{children}</View>
      <View style={styles.wideRight}>{right}</View>
    </View>
  );
}

const darkMapStyle = [
  { elementType: 'geometry', stylers: [{ color: '#111111' }] },
  { elementType: 'labels.text.fill', stylers: [{ color: '#888888' }] },
  { elementType: 'labels.text.stroke', stylers: [{ color: '#000000' }] },
  { featureType: 'road', elementType: 'geometry', stylers: [{ color: '#222222' }] },
  { featureType: 'road.highway', elementType: 'geometry', stylers: [{ color: '#333333' }] },
  { featureType: 'water', elementType: 'geometry', stylers: [{ color: '#0a1628' }] },
  { featureType: 'poi', stylers: [{ visibility: 'off' }] },
];

const styles = StyleSheet.create({
  wideRow: { flexDirection: 'row', alignItems: 'flex-start', width: '100%', maxWidth: WIDE_MAX, alignSelf: 'center' },
  wideLeft: { width: STOP_LEFT_W, flexGrow: 0, flexShrink: 0 },
  wideRight: { flex: 1, minWidth: 0, borderLeftWidth: StyleSheet.hairlineWidth, borderLeftColor: colors.border },
  wxMore: { paddingHorizontal: spacing.xl, paddingVertical: spacing.sm },
  wxMoreText: { fontSize: 12, fontWeight: '700', color: colors.signalOk },
  container: { flex: 1, backgroundColor: colors.background },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.md,
    gap: spacing.sm,
  },
  backBtn: { padding: spacing.xs },
  timeRow: { flex: 1, flexDirection: 'row', alignItems: 'center' },
  timeLabel: { fontSize: 13, fontWeight: '500', color: colors.textSecondary },
  timeEndLabel: { fontSize: 13, color: colors.textTertiary, marginLeft: 4 },
  durBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: colors.border,
    borderRadius: radius.sm,
    paddingHorizontal: spacing.sm,
    paddingVertical: 3,
  },
  durText: { ...typography.labelMedium, color: colors.textTertiary },
  // the trip page's amber drive words (sweep 2 #3)
  viewLine: { fontSize: 12, fontWeight: '600', color: colors.signalOk, paddingHorizontal: spacing.xl, marginTop: -spacing.xs, marginBottom: spacing.sm },
  legLine: { fontSize: 12, fontWeight: '600', color: '#e0b34a', paddingHorizontal: spacing.xl, marginTop: -spacing.xs, marginBottom: spacing.sm },

  nameRow: { flexDirection: 'row', alignItems: 'flex-start', paddingHorizontal: spacing.xl, paddingBottom: spacing.lg, gap: 14 },
  nameSection: { flex: 1, minWidth: 0, gap: spacing.sm },
  thumbCol: { width: 96, gap: 6 },
  thumb: {
    width: 96, height: 96, borderRadius: 10, overflow: 'hidden',
    borderWidth: StyleSheet.hairlineWidth, borderColor: colors.border, backgroundColor: colors.surfaceElevated,
    alignItems: 'center', justifyContent: 'center',
  },
  thumbBadge: {
    position: 'absolute', right: 5, bottom: 5, paddingHorizontal: 5, paddingVertical: 1,
    borderRadius: 4, backgroundColor: 'rgba(0,0,0,0.75)',
  },
  thumbBadgeText: { fontSize: 9, fontWeight: '700', color: '#ffffff' },
  addThumbBtn: {
    minHeight: 32, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 4,
    borderWidth: 1, borderColor: colors.border, borderStyle: 'dashed', borderRadius: 8,
  },
  addThumbText: { fontSize: 11, fontWeight: '600', color: colors.accent },
  stopEmoji: { fontSize: 28 },
  stopName: { fontSize: 22, fontWeight: '600', color: colors.textPrimary, lineHeight: 28 },
  signalBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    borderWidth: 1,
    borderRadius: radius.sm,
    paddingHorizontal: spacing.sm,
    paddingVertical: 3,
    alignSelf: 'flex-start',
  },
  signalText: { ...typography.labelMedium, fontSize: 9 },
  fromLabel: { fontSize: 11, color: colors.textTertiary, fontStyle: 'italic' },

  photo: { width, height: 260, backgroundColor: '#111' },
  photoDots: { flexDirection: 'row', justifyContent: 'center', gap: spacing.xs, marginTop: spacing.sm },
  dot: { width: 5, height: 5, borderRadius: 3, backgroundColor: colors.border },
  addPhotoBtn: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: spacing.sm,
    marginHorizontal: spacing.xl, marginTop: spacing.sm, paddingVertical: spacing.sm,
    borderWidth: 1, borderColor: colors.border, borderRadius: radius.sm, borderStyle: 'dashed',
  },
  addPhotoText: { fontSize: 12, fontWeight: '500', color: colors.accent },
  uploadError: { fontSize: 11, color: '#e74c3c', textAlign: 'center', marginTop: spacing.xs, marginHorizontal: spacing.xl },
  fieldPhotoSection: {
    marginTop: spacing.xl, borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: colors.border, paddingTop: spacing.lg,
  },
  fieldPhotoTitle: {
    ...typography.labelMedium, paddingHorizontal: spacing.xl, marginBottom: spacing.md,
  },
  fieldPhotoBtns: {
    flexDirection: 'row', gap: spacing.sm,
    marginHorizontal: spacing.xl, marginTop: spacing.sm,
  },
  dotActive: { backgroundColor: colors.accent },

  infoCard: {
    marginHorizontal: spacing.xl,
    padding: spacing.lg,
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    marginBottom: spacing.lg,
    borderLeftWidth: 2,
    borderLeftColor: colors.border,
  },
  infoText: { ...typography.bodyLarge, lineHeight: 22 },
  infoMore: { marginTop: spacing.sm, fontSize: 13, fontWeight: '700', color: colors.signalOk },

  actions: {
    paddingHorizontal: spacing.xl,
    gap: spacing.sm,
    marginBottom: spacing.lg,
  },
  actionBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    paddingVertical: spacing.md,
    paddingHorizontal: spacing.lg,
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: colors.border,
  },
  actionText: { fontSize: 14, fontWeight: '500', color: colors.textPrimary },

  mapContainer: {
    marginHorizontal: spacing.xl,
    borderRadius: radius.md,
    overflow: 'hidden',
    height: 220,
    marginBottom: spacing.lg,
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: colors.border,
  },

  expandSection: {
    marginHorizontal: spacing.xl,
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    padding: spacing.lg,
    marginBottom: spacing.sm,
  },
  expandHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  expandLabel: { ...typography.labelMedium },
  expandContent: { ...typography.bodyMedium, marginTop: spacing.md, lineHeight: 20 },
});
