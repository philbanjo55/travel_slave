import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Alert, Image, KeyboardAvoidingView, Platform, ScrollView, StyleSheet, Text, TextInput, TouchableOpacity, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useIsFocused, useNavigation, useRoute } from '@react-navigation/native';
import { Ionicons } from '@expo/vector-icons';
import { colors, radius, spacing } from '../theme';
import { useTripData } from '../store/tripStore';
import { usePhotoUpload } from '../hooks/usePhotoUpload';
import { getPhotoUri } from '../services/photoCache';
import { photoGroupStops, splitStopPhotos, stopPagePhotos } from '../utils/photoGroups';
import { labelMinutes } from '../services/planner';
import { isLightOnly } from '../services/plannerWords';
import { stopHint } from '../services/stopHint';
import { clockOrder, useTripClock } from '../services/tripClock';
import { tripIsOver } from '../services/oldPlanner';
import { useTripSettings } from '../services/stopsPage';
import { useTPlans } from '../services/weatherGridData';
import { replanFromNow } from '../services/replanFromNow';
import { errText } from '../utils/errText';
import { useDayPlanner } from '../components/planner/DayPlannerHints';
import MissingScreen from '../components/MissingScreen';
import { markInReview, marksWaiting, noteReviewReplan, saveDayReview, takeReviewRefusal, useDayReviews, useDaySeen } from '../services/dayReview';
import {
  ReviewCard, ReviewStatus, SEEN_TEXT, SeenWord, dayStatuses, dayTitle, elsewhereHint, markedLine, metaParts, oddsLine, reviewMarkDates,
  reviewSendsMark, reviewStops, reviewSummary, saveLabel, seenWord,
} from '../services/dayReviewPure';
import { tripMs } from '../services/cardWeather';
import { useScoreCheck } from '../services/scoreCheck';
import { MARK_COLOR, MARK_GLYPH, Mark, reviewLine } from '../services/scoreCheckPure';

// End-of-day review (TEST app; Phil, 6 Dec 2026: "when a final stop is done or I mark the day done, I go thru and review
// and mark etc."; mockup "End-of-Day Review"). Every rated place of one trip day on one screen: what T said, what the
// cameras saw, Nailed it / Go back / Missed it, a photo and a note. A mark saves the moment it is tapped (the app's one
// markShot); Save stamps the day reviewed and asks T to re-plan from the marks. Rules and words: services/dayReviewPure.

const AMBER = '#e0b34a';
const SEEN_COLOR: Record<SeenWord, string> = { out: colors.signalOk, hidden: AMBER, tops: AMBER };
// score check (7 Dec 2026): the line's box by its mark
const VERD_BOX: Record<Mark, any> = {
  ok: { backgroundColor: '#0f1a14', borderColor: '#2f4a3a' },
  x: { backgroundColor: '#1a1311', borderColor: '#3a2520' },
  part: { backgroundColor: '#1a170e', borderColor: '#3d3520' },
};
const BUTTONS: { status: ReviewStatus; text: string; on: any }[] = [
  { status: 'nailed', text: 'Nailed it', on: { backgroundColor: '#12301f', borderColor: colors.signalOk } },
  { status: 'got', text: 'Go back', on: { backgroundColor: '#33290f', borderColor: AMBER } },
  { status: 'missed', text: 'Missed it', on: { backgroundColor: '#2a1616', borderColor: '#a05555' } },
];

// The place's picture: Phil's newest field photo of it, else its first photo, else "+ photo". A tap adds one (the stop
// page's own camera / roll flow, saved to the place's first visit of the day).
function Thumb({ tripData, card }: { tripData: any; card: ReviewCard }) {
  const stop = useMemo(() => (tripData?.days ?? []).flatMap((d: any) => d?.stops ?? []).find((s: any) => s?.id === card.stopId) ?? null, [tripData, card.stopId]);
  const ownIds = useMemo(() => photoGroupStops(tripData, stop)
    .filter((s: any) => s.id === card.stopId || (stop?.photo_group && s.photo_group === stop.photo_group)).map((s: any) => s.id), [tripData, stop, card.stopId]);
  const { pickAndUpload, takePhoto, uploading, error, failedCount, retryFailed } = usePhotoUpload(card.stopId, ownIds.length ? ownIds : [card.stopId]);
  const photo = useMemo(() => {
    const { ref, field } = splitStopPhotos(stopPagePhotos(tripData, card.stopId));
    return field[field.length - 1] ?? ref[0] ?? null;
  }, [tripData, card.stopId]);
  const [uri, setUri] = useState('');
  useEffect(() => {
    let alive = true;
    setUri('');
    if (photo) getPhotoUri(photo).then(u => { if (alive && u) setUri(u); }).catch(() => {});
    return () => { alive = false; };
  }, [photo?.id]);
  useEffect(() => {
    if (!error) return;
    // the ones that failed can be sent again on their own (bug hunt 2, R7)
    Alert.alert(/^\d+ of \d+ uploaded/.test(error) ? 'Not all photos added' : 'Photo not added', error, failedCount ? [{ text: 'Later', style: 'cancel' }, { text: 'Retry', onPress: () => { retryFailed(); } }] : undefined);
  }, [error]);
  const add = () => {
    if (uploading) return;
    Alert.alert(card.name, 'Add a photo from today', [
      { text: 'Take photo', onPress: () => { takePhoto('field'); } },
      { text: 'From roll', onPress: () => { pickAndUpload('field'); } },
      { text: 'Cancel', style: 'cancel' },
    ]);
  };
  return (
    <TouchableOpacity style={[styles.thumb, !uri && styles.thumbAdd]} onPress={add} activeOpacity={0.8}
      accessibilityRole="button" accessibilityLabel={`Add a photo, ${card.name}`}>
      {uri ? <Image source={{ uri }} style={StyleSheet.absoluteFill} resizeMode="cover" /> : null}
      {uploading ? <Text style={styles.thumbText}>…</Text> : !uri ? <Text style={styles.thumbText}>+ photo</Text> : null}
    </TouchableOpacity>
  );
}

function Card({ tripData, card, status, pct, seen, score, note, onMark, onNote, onNoteEnd }: {
  tripData: any; card: ReviewCard; status: ReviewStatus | null; pct: number | null; seen: SeenWord | null;
  score: { mark: Mark; text: string; label: string } | null; note: string;
  onMark: (s: ReviewStatus) => void; onNote: (t: string) => void; onNoteEnd: () => void;
}) {
  // with a score line (T's number from before the visit's hour vs the cameras), the meta line keeps the time only:
  // one "T said" per card
  const pctShown = score ? null : pct;
  const seenShown = score ? null : seen;
  const meta = metaParts(card, pctShown);
  // the place's mark earned on another day: a small hint, not this day's mark (bug hunt 2, R2)
  const hint = elsewhereHint(card.elsewhere);
  return (
    <View style={styles.card}>
      <View style={styles.cardTop}>
        <Thumb tripData={tripData} card={card} />
        <View style={styles.cardBody}>
          <View style={styles.nameRow}>
            <Text style={styles.name} numberOfLines={2}>{card.name}</Text>
            {card.tier ? <Text style={styles.tier} accessibilityLabel={`Rated ${card.tier}`}>{card.tier}</Text> : null}
          </View>
          <Text style={styles.meta} accessibilityLabel={[...meta, seenShown ? SEEN_TEXT[seenShown] : null].filter(Boolean).join(', ')}>
            {meta.join(' · ')}
            {seenShown ? <Text>{meta.length ? ' · ' : ''}<Text style={{ color: SEEN_COLOR[seenShown] }}>{SEEN_TEXT[seenShown]}</Text></Text> : null}
          </Text>
          {hint ? <Text style={styles.hint} accessibilityLabel={`Marked on another day: ${hint}`}>{hint}</Text> : null}
        </View>
      </View>
      {score ? (
        <View style={[styles.verd, VERD_BOX[score.mark]]} accessible accessibilityLabel={score.label}>
          <Text style={[styles.verdMark, { color: MARK_COLOR[score.mark] }]}>{MARK_GLYPH[score.mark]}</Text>
          <Text style={styles.verdText}>{score.text}</Text>
        </View>
      ) : null}
      <View style={styles.seg}>
        {BUTTONS.map(b => {
          const on = status === b.status;
          return (
            <TouchableOpacity key={b.status} style={[styles.segBtn, on && b.on]} activeOpacity={0.8} onPress={() => { if (!on) onMark(b.status); }}
              accessibilityRole="button" accessibilityLabel={b.text} accessibilityState={{ selected: on }}>
              <Text style={[styles.segText, on && styles.segTextOn]}>{b.text}</Text>
            </TouchableOpacity>
          );
        })}
      </View>
      <TextInput style={styles.note} value={note} onChangeText={onNote} onEndEditing={onNoteEnd}
        placeholder="Add a note…" placeholderTextColor="#777777" maxLength={500} returnKeyType="done" blurOnSubmit
        accessibilityLabel="Add a note" />
    </View>
  );
}

export default function DayReviewScreen() {
  const navigation = useNavigation<any>();
  const { tripId, date } = (useRoute().params ?? {}) as { tripId: string; date: string };
  const insets = useSafeAreaInsets();
  const focused = useIsFocused();
  const tripData = useTripData(tripId);
  const tz: string | undefined = tripData?.trip?.timezone ?? undefined;
  const clock = useTripClock(tz);   // the time where the trip is
  const tripDays = useMemo(() => (tripData?.days ?? []).map((d: any) => ({ ...d, stops: clockOrder(d.stops ?? [], labelMinutes) })), [tripData]);
  const day = useMemo(() => tripDays.find((d: any) => d.date === date) ?? null, [tripDays, date]);
  const planner = useDayPlanner(tripId, date, tripDays);
  const { settings } = useTripSettings(tripId);
  const reviews = useDayReviews(tripId, focused);
  const seenHours = useDaySeen(tripId, date);
  const score = useScoreCheck(tripId);
  const tPlans = useTPlans(tripId);

  const review = reviews.byDate.get(date) ?? null;
  // which day earned each place's mark (T's visits count): a card shows only this day's mark (bug hunt 2, R2)
  const markOn = useMemo(() => reviewMarkDates(settings, tripDays, tz,
    (planner?.week?.days ?? []).flatMap((d: any) => (d.best?.visits ?? []).map((v: any) => ({ name: v.name, date: d.date, start: v.start ?? null })))),
    [settings, tripDays, tz, planner?.week]);
  const cards = useMemo(() => reviewStops(day, settings, markOn), [day, settings, markOn]);
  const pending = reviews.pendingOn.get(date) ?? null;
  const statuses = useMemo(() => dayStatuses(cards, review?.items, pending), [cards, review, pending]);
  const counts = useMemo(() => reviewSummary(statuses), [statuses]);
  // "T said": the number the day page's card shows for this row (the same stopHint); none on a typical-light day
  const typical = !!planner?.run && isLightOnly(planner.run);
  const rows = useMemo(() => cards.map(card => {
    const hint = typical ? null : stopHint(card.stopId, planner, card.name, card.timeLabel);
    return {
      card,
      pct: hint && !hint.offTime && !hint.dark ? Math.round(hint.p * 100) : null,
      seen: seenWord(seenHours, card.startMin, card.minutes),
      score: reviewLine(score, date, card.startMin),
    };
  }), [cards, planner, typical, seenHours, score, date]);
  const odds = useMemo(() => oddsLine(rows), [rows]);

  // Notes: typed here, saved when the field is left and again with Later / Save.
  const [notes, setNotes] = useState<Record<string, string>>({});
  const notesRef = useRef(notes);
  notesRef.current = notes;
  const noteOf = (card: ReviewCard) => notes[card.stopId] ?? statuses[card.stopId]?.note ?? '';
  const changedNotes = useCallback(() => {
    const out: Record<string, { note: string }> = {};
    for (const [id, text] of Object.entries(notesRef.current)) if (text.trim() !== (statuses[id]?.note ?? '')) out[id] = { note: text.trim() };
    return out;
  }, [statuses]);
  const saveNotes = useCallback(() => {
    const items = changedNotes();
    if (Object.keys(items).length) saveDayReview(tripId, date, { items }).catch(() => {});
  }, [changedNotes, tripId, date]);

  const [said, setSaid] = useState<string | null>(null);
  useEffect(() => { const r = takeReviewRefusal(tripId); if (r) setSaid(errText(new Error(r))); }, [reviews, tripId]);

  const save = useMemo(() => saveLabel({ date, today: clock.date, dates: tripDays.map((d: any) => d.date), tPlans,
    tripOver: tripIsOver(tripDays, clock.date, clock.min) }), [date, clock.date, clock.min, tripDays, tPlans]);
  const [busy, setBusy] = useState(false);
  // Leaving any way (Later, the back arrow, the phone's Back) keeps what was typed.
  const left = useRef(false);
  useEffect(() => navigation.addListener('beforeRemove', () => { if (!left.current) saveNotes(); }), [navigation, saveNotes]);
  const onSave = async () => {
    if (busy) return;
    setBusy(true);
    left.current = true;
    try {
      // (with no signal the save stays on the phone: the screen waits a few seconds at most)
      await Promise.race([
        saveDayReview(tripId, date, { done: true, reviewed: true, items: changedNotes() }),
        new Promise(resolve => setTimeout(resolve, 8000)),
      ]);
      if (save.replan) {
        const at = new Date().toISOString();
        // T plans from the marks on the server: with marks still waiting for signal there is nothing new to plan from
        if (marksWaiting(tripId)) await noteReviewReplan(tripId, date, at, 'waiting');
        else {
          await noteReviewReplan(tripId, date, at);
          replanFromNow(tripId, tripData?.trip?.title).catch(e => { noteReviewReplan(tripId, date, at, errText(e)).catch(() => {}); });
        }
      }
    } finally { setBusy(false); }
    navigation.goBack();
  };
  const onLater = () => navigation.goBack();

  if (!tripData || !day) return <MissingScreen loading={!tripData} what="day" />;

  return (
    <KeyboardAvoidingView style={[styles.screen, { paddingTop: insets.top }]} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <View style={styles.header}>
        <TouchableOpacity onPress={onLater} hitSlop={{ top: 12, bottom: 12, left: 12, right: 12 }} accessibilityRole="button" accessibilityLabel="Back">
          <Ionicons name="chevron-back" size={24} color={colors.textPrimary} />
        </TouchableOpacity>
        <View>
          <Text style={styles.title} accessibilityRole="header">{dayTitle(date)}</Text>
          <Text style={styles.sub}>REVIEW YOUR DAY</Text>
        </View>
      </View>
      <ScrollView contentContainerStyle={styles.list} keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
        <View style={styles.top}>
          <Text style={styles.count} accessibilityLabel={markedLine(counts)}>{markedLine(counts)}</Text>
          {odds ? <Text style={styles.odds} numberOfLines={2}>{odds}</Text> : null}
        </View>
        {reviews.waiting && marksWaiting(tripId) ? <Text style={styles.wait}>Saved on this phone · sends with signal</Text> : null}
        {said ? <Text style={styles.wait}>{said}</Text> : null}
        {rows.length ? rows.map(({ card, pct, seen, score: sc }) => (
          <Card key={card.key} tripData={tripData} card={card} status={(statuses[card.stopId]?.status ?? null) as ReviewStatus | null} pct={pct} seen={seen}
            score={sc}
            note={noteOf(card)}
            onMark={s => {
              setSaid(null);
              // the mark is dated by the visit (its start on this day, trip time), not by when it is sent (bug hunt 2, R2)
              const ms = tripMs(date, card.startMin, tz ?? null);
              markInReview(tripId, date, card.stopId, s, reviewSendsMark(card, s, pending), ms != null ? new Date(ms).toISOString() : null).catch(() => {});
            }}
            onNote={t => setNotes(n => ({ ...n, [card.stopId]: t }))} onNoteEnd={saveNotes} />
        )) : <Text style={styles.empty}>No rated stops on this day.</Text>}
      </ScrollView>
      <View style={[styles.foot, { paddingBottom: insets.bottom + spacing.sm }]}>
        <TouchableOpacity style={[styles.btn, styles.btnQuiet]} onPress={onLater} activeOpacity={0.85} accessibilityRole="button" accessibilityLabel="Later">
          <Text style={styles.btnQuietText}>Later</Text>
        </TouchableOpacity>
        <TouchableOpacity style={[styles.btn, styles.btnMain, busy && styles.btnBusy]} onPress={onSave} disabled={busy || !rows.length} activeOpacity={0.85}
          accessibilityRole="button" accessibilityLabel={save.text}>
          <Text style={styles.btnMainText}>{busy ? 'Saving…' : save.text}</Text>
        </TouchableOpacity>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background },
  header: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm, paddingHorizontal: spacing.md, paddingTop: spacing.xs, paddingBottom: spacing.sm, borderBottomWidth: 1, borderBottomColor: '#1c1c1c' },
  title: { fontSize: 16, fontWeight: '600', color: colors.textPrimary },
  sub: { fontSize: 10, letterSpacing: 1.2, color: colors.textSecondary },
  list: { paddingHorizontal: spacing.md, paddingBottom: spacing.xl },
  top: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'baseline', gap: spacing.sm, marginTop: 10 },
  count: { fontSize: 16, fontWeight: '500', color: colors.textPrimary },
  odds: { flex: 1, textAlign: 'right', fontSize: 11, color: colors.textSecondary },
  wait: { fontSize: 11, color: colors.textSecondary, marginTop: 6 },
  empty: { fontSize: 13, color: colors.textSecondary, marginTop: spacing.lg },
  card: { backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border, borderRadius: 12, padding: 10, marginTop: 10 },
  cardTop: { flexDirection: 'row', gap: 10, alignItems: 'flex-start' },
  cardBody: { flex: 1 },
  thumb: { width: 54, height: 54, borderRadius: 8, overflow: 'hidden', backgroundColor: '#0b0b0b', alignItems: 'center', justifyContent: 'center' },
  thumbAdd: { borderWidth: 1, borderStyle: 'dashed', borderColor: '#444444' },
  thumbText: { fontSize: 10, color: '#777777', textAlign: 'center' },
  nameRow: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  name: { flexShrink: 1, fontSize: 14, fontWeight: '500', color: colors.textPrimary },
  // the day card's tier tag (DayTimeline tier3)
  tier: { fontSize: 9, fontWeight: '800', borderWidth: 1, borderColor: '#444444', borderRadius: 5, paddingHorizontal: 4, color: '#cccccc' },
  meta: { fontSize: 11, color: '#aaaaaa', marginTop: 2, lineHeight: 16 },
  hint: { fontSize: 11, color: '#888888', marginTop: 1 },
  verd: { flexDirection: 'row', alignItems: 'center', gap: 8, borderWidth: 1, borderRadius: 9, paddingVertical: 6, paddingHorizontal: 9, marginTop: 9 },
  verdMark: { fontSize: 13, fontWeight: '700' },
  verdText: { flex: 1, fontSize: 12.5, color: colors.textPrimary },
  seg: { flexDirection: 'row', gap: 6, marginTop: 9 },
  segBtn: { flex: 1, minHeight: 40, alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: '#333333', borderRadius: 9, paddingHorizontal: 2 },
  segText: { fontSize: 12, color: '#bbbbbb' },
  segTextOn: { color: colors.textPrimary, fontWeight: '600' },
  note: { borderWidth: 1, borderColor: colors.border, borderRadius: 8, paddingHorizontal: 8, paddingVertical: 6, marginTop: 8, fontSize: 12, color: '#dddddd', minHeight: 34 },
  foot: { flexDirection: 'row', gap: 8, paddingHorizontal: spacing.md, paddingTop: spacing.sm, borderTopWidth: 1, borderTopColor: '#1c1c1c', backgroundColor: colors.background },
  btn: { flex: 1, minHeight: 44, alignItems: 'center', justifyContent: 'center', borderRadius: radius.sm, paddingHorizontal: 6 },
  btnQuiet: { flex: 0.6, borderWidth: 1, borderColor: '#333333' },
  btnQuietText: { fontSize: 13, fontWeight: '500', color: '#dddddd' },
  btnMain: { backgroundColor: colors.textPrimary },
  btnMainText: { fontSize: 13, fontWeight: '600', color: colors.textInverse },
  btnBusy: { opacity: 0.6 },
});
