import React from 'react';
import type { OpenVisit } from '../../services/openVisit';
import { View, Text, StyleSheet, TouchableOpacity } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { colors, spacing, radius } from '../../theme';
import { WeatherRow, conditionIcon, conditionsText, readScore, kmhToMph, visibilityText, cToF, forecastTag } from '../../services/weather';
import { minutesToHoursMin, addMinutesToTimeLabel } from '../../utils/helpers';
import { ChanceLine, DayPlanner, stopHint } from './DayPlannerHints';
import { DayChange, dateAt, skyAt, skyWords } from '../../services/planner';
import { goneNumbers } from '../../services/plannerDay';
import { VERDICT_TEXT, darkRowText, verdictOf, isLightOnly } from '../../services/plannerWords';
import { sunPosition, parseTimeLabel, SUN_UP_GEO } from '../../utils/sunEngine';
import { OPTION3_UI } from '../../utils/variant';
import { MarkPill } from './MarkShot';
import { driveWords, shortStop } from '../../services/dayOrder';
import { Pos, noTempText, tripMs, weatherAt } from '../../services/cardWeather';
import { tempCOf, windKmhOf } from '../../services/stopPagePure';
import { CamNow, camNowText, camerasDisagree } from '../../services/cameraAge';
import { StreakLine } from './StreakWarning';
import type { StreakShown } from '../../services/streakPure';

const AMBER = '#e0b34a';
const markOnText = (mark: 'nailed' | 'got', on: string) => (mark === 'nailed' ? `Nailed ${wdOf(on)}` : `Go back for better (${wdOf(on)})`);
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const wdOf = (iso: string) => { const [y, m, d] = iso.split('-').map(Number); return WD[new Date(Date.UTC(y, m - 1, d)).getUTCDay()]; };
// A stop's name, short: "Shane Cabins + Gros Ventre River" -> "Shane Cabins", "Teton Park Road (Signal Mountain end)" -> "Teton Park Road".
// (the rule lives in services/dayOrder so pure modules and the hold bubble use the same one)
export { shortStop };

// A rated stop whose stay is all in the dark (sun below the horizon at the stop, worked out from the stop's own position
// and date, never a fixed hour): T gives it no chance, so the card says why instead of a blank line (Phil, 28 Nov 2026).
function localMs(date: string, minutes: number, tz: string): number | null {
  try {
    const [y, m, d] = date.split('-').map(Number);
    const guess = Date.UTC(y, m - 1, d, Math.floor(minutes / 60), minutes % 60);
    const parts = new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
      .formatToParts(new Date(guess)).reduce((o: any, x) => (o[x.type] = x.value, o), {});
    const shown = Date.UTC(+parts.year, +parts.month - 1, +parts.day, +parts.hour % 24, +parts.minute);
    return guess - (shown - guess);
  } catch { return null; }
}
// A row that starts with the sun up and ends with it down (Phil's own times; T never plans past dark): App walk-through
// T17, 1 Dec 2026 (Oxbow 5:27-6:37 PM, Emily's Pond to 5:50 PM, Jenny Lake to 5:15 PM; sunset about 4:46 PM).
export function endsAfterSunset(item: any, date: string | null | undefined, tz: string | null | undefined): boolean {
  const min = parseTimeLabel(item?.time_label);
  const dur = Number(item?.duration_minutes ?? 0);
  if (min == null || !(dur > 0) || !date || !tz || item?.lat == null || item?.lng == null) return false;
  const a = localMs(date, min, tz), b = localMs(date, min + dur, tz);
  if (a == null || b == null) return false;
  const lat = Number(item.lat), lng = Number(item.lng);
  return sunPosition(a, lat, lng).geo >= SUN_UP_GEO && sunPosition(b, lat, lng).geo < SUN_UP_GEO && sunPosition(b, lat, lng).az > 180;
}
// "Before sunrise" / "After sunset" when the row's whole stay is in the dark (plannerWords darkRowText), else null.
export function darkRow(item: any, date: string | null | undefined, tz: string | null | undefined): 'Before sunrise' | 'After sunset' | null {
  const min = parseTimeLabel(item?.time_label);
  if (min == null || !date || !tz || item?.lat == null || item?.lng == null) return null;
  return darkRowText(localMs(date, min, tz), item);
}

// Ghost mode (redesign C4): the day in T's best plan's order and times. moved / added stops
// get a dashed green card and the new time; skipped ones stay, dimmed (applying keeps them).
// say (option 3, the merged timeline): the card's own line instead of the ghost words ("T adds this", "T moved it to Mon").
// open (7 Dec 2026): the stop page a T card opens (services/openVisit): which row, and the day / T's time it shows
export type GhostTag = { kind: 'same' | 'moved' | 'added' | 'skipped'; change?: DayChange; say?: string | null; open?: OpenVisit | null };

// TEST app only: one stop on the day timeline (mockup E5). Times sit in the
// left column, each stop is a dot on the line with the drive between stops on
// the line itself; shoot stops are cards with their weather at their time and
// the planner's chance, logistics stops stay one thin row.
export function TimelineRow({ item, index, isLast, weather, planner, onPress, ghost, change, onChip, popover, dayDate, onHold, drive: driveIn, overlap, past, over, underWay, dayRows, posOf, camNow, tz, missed, streak }: {
  item: any; index: number; isLast: boolean; weather?: WeatherRow; planner: DayPlanner | null; onPress: () => void; dayDate?: string | null;
  // the trip's time zone (a finished day may have no plan to read it from)
  tz?: string | null;
  // Every stop's weather row of the day and where each stop is: a card whose time is not its row's own (T moved it)
  // shows the reading for the time it shows (cardWeather weatherAt, round 10 R3-1).
  dayRows?: Record<string, WeatherRow>; posOf?: (stopId: string) => Pos;
  // today: what the cameras see now (round 10, R3-2), said on the card when it reads against the card's chance
  camNow?: CamNow | null;
  // Hold a shoot card: mark how the shot went (x, y = where the finger is).
  onHold?: (x: number, y: number) => void;
  ghost?: GhostTag | null; change?: DayChange | null; onChip?: () => void; popover?: React.ReactNode;
  // The drive from the row above in clock order (tripClock driveBetween); undefined = the stored leg (old callers).
  drive?: { min: number | null; gap: number | null; overlap?: number } | null;
  // Names of the rows this one overlaps in time (tripClock overlapsOf).
  overlap?: string[] | null;
  // The day is over (history: what was there and Phil's marks, nothing to act on); over = this row's own time has passed.
  past?: boolean; over?: boolean;
  // Today, its time has come and it is not over yet: the card says "Under way" beside its number (NEW-4, round 5).
  underWay?: boolean;
  // The day's review marked this stop as missed (end-of-day review, 6 Dec 2026): a row that is over shows "MISSED".
  missed?: boolean;
  // today, a stop still ahead or under way: a streak on the range (services/streak), said under the card's chance
  streak?: StreakShown | null;
}) {
  const shoot = !!item.shot_type && item.shot_type !== 'logistics';
  const g = ghost?.kind;
  const fresh = g === 'moved' || g === 'added';
  const drive = index === 0 ? null : driveIn === undefined ? item.drive_override_minutes : driveIn?.min ?? null;
  // A drive longer than the time between the two stops: the times on the list cannot both hold. Rows that overlap say so
  // (round 8, NEWER-6); a drive that does not fit says how late it arrives (round 10, R3-4), never "5 min between stops".
  // A drive into a row that is over (a finished day, or today's row whose time has passed) is history: the minutes only,
  // no amber "late" / "overlap" advice (sweep 2, A-3: finished days kept "overlap by 5h 45m" under "This day is over").
  const dw = drive ? (past || over ? driveWords(drive, null) : driveWords(drive, driveIn ? driveIn.gap : null, driveIn?.overlap)) : null;
  // A faded row is Phil's own list, checked at his own times (round 10, R3-9): it says the clash is on his list, since the
  // row it names may show at T's time on screen.
  const ov = overlap?.length ? `${g === 'skipped' ? 'On your list it overlaps' : 'Overlaps'} ${overlap.map(shortStop).join(', ')}` : null;
  return (
    <View>
      {index > 0 ? (
        <View style={styles.driveRow}>
          <View style={styles.gutter} />
          {OPTION3_UI ? null : <View style={styles.lineCol}><View style={styles.lineFill} /></View>}
          {drive ? (
            <View style={styles.drive}>
              <Ionicons name="car-outline" size={11} color={colors.textTertiary} />
              <Text style={[styles.driveText, dw?.late && { color: AMBER }]}>{dw?.text}</Text>
            </View>
          ) : null}
        </View>
      ) : null}
      <TouchableOpacity style={[styles.row, g === 'skipped' && styles.dim]} onPress={onPress} activeOpacity={0.75}
        onLongPress={shoot && onHold ? e => onHold(e.nativeEvent.pageX, e.nativeEvent.pageY) : undefined} delayLongPress={350}
        accessibilityRole="button" accessibilityLabel={`${item.time_label ?? ''} ${item.name}${g === 'added' ? ', new in T\'s plan' : g === 'moved' ? ', new time in T\'s plan' : g === 'skipped' ? ', not in T\'s plan' : ''}`}>
        <View style={[styles.gutter, styles.gutterTime]}>
          <Text style={[styles.time, shoot && styles.timeShoot, fresh && styles.timeNew]}>{item.time_label || ''}</Text>
          {item.duration_minutes && item.time_label ? (
            <Text style={styles.endTime}>{addMinutesToTimeLabel(item.time_label, item.duration_minutes)}</Text>
          ) : null}
        </View>
        {OPTION3_UI ? null : (
          <View style={styles.lineCol}>
            <View style={[styles.lineTop, index === 0 && styles.lineHidden]} />
            <View style={[styles.dot, shoot ? styles.dotShoot : styles.dotStop]} />
            <View style={[styles.lineFill, isLast && styles.lineHidden]} />
          </View>
        )}
        <View style={styles.body}>
          {shoot && OPTION3_UI ? <ShootCard3 item={item} weather={weather} planner={planner} ghost={ghost} dayDate={dayDate} overlap={ov} past={past} over={over} underWay={underWay} dayRows={dayRows} posOf={posOf} camNow={camNow} tz={tz} missed={missed} streak={streak} /> : shoot ? <ShootCard item={item} weather={weather} planner={planner} ghost={ghost} change={change} onChip={onChip} dayDate={dayDate} /> : (
            <View style={[styles.logRow, fresh && styles.ghostLog]}>
              <Text style={styles.logEmoji}>{item.emoji || '📍'}</Text>
              <Text style={styles.logName} numberOfLines={1}>{item.name}</Text>
              {ov ? <Text style={[styles.logDur, { color: AMBER, flexShrink: 1 }]} numberOfLines={3}>{ov}</Text>
                : item.duration_minutes ? <Text style={styles.logDur}>{minutesToHoursMin(item.duration_minutes)}</Text> : null}
            </View>
          )}
          {popover}
        </View>
      </TouchableOpacity>
    </View>
  );
}

// What T's plan does to this stop, in a few words, for the ghost card.
function ghostLine(ghost: GhostTag): string | null {
  if (ghost.say !== undefined) return ghost.say;
  const c = ghost.change;
  // T's verdict, never a bare % (one chance per stop, the same words everywhere).
  const vd = (x?: number | null) => (x == null ? null : VERDICT_TEXT[verdictOf(x)]);
  if (ghost.kind === 'moved') return [c?.was ? `was ${c.was}` : null, vd(c?.wasP) && vd(c?.p_good) && vd(c?.wasP) !== vd(c?.p_good) ? `${vd(c?.wasP)} → ${vd(c?.p_good)}` : vd(c?.p_good)].filter(Boolean).join(' · ');
  if (ghost.kind === 'added') return [c?.fromDay ? 'from another day' : 'added by T', vd(c?.p_good)].filter(Boolean).join(' · ');
  if (ghost.kind === 'skipped') return "not in T's plan · stays on your day";
  return null;
}

function ShootCard({ item, weather: w, planner, ghost, change, onChip, dayDate }: {
  item: any; weather?: WeatherRow; planner: DayPlanner | null; ghost?: GhostTag | null; change?: DayChange | null; onChip?: () => void;
  dayDate?: string | null;
}) {
  const wxTag = w && w.temperature_c != null ? forecastTag(w, dayDate) : null;
  const tier = planner?.tiers.get(item.id) ?? null;
  const base = stopHint(item.id, planner, item.name, item.time_label);
  // C2: a stop T's best plan changes gets a chip even without a better-time hint; tapping opens the popover.
  const chip = base?.chip ?? (change?.kind === 'moved' ? `T: ${change.now}` : change?.kind === 'skipped' ? 'T skips this' : null);
  const hint = base ? { ...base, chip: ghost ? null : chip } : null;
  const g = ghost?.kind;
  const line = ghost ? ghostLine(ghost) : null;
  const sc = w && w.temperature_c != null ? readScore(item.shot_type, w) : null;
  const windK = w ? windKmhOf(w) : null;
  const wind = windK != null ? Math.round(kmhToMph(windK)) : null;
  const gust = w?.wind_gusts_kmh != null ? Math.round(kmhToMph(w.wind_gusts_kmh)) : null;
  const wxLine = w && w.temperature_c != null ? [
    `${Math.round(cToF(tempCOf(w) ?? w.temperature_c))}° ${conditionsText(w.weather_code).toLowerCase()}`,
    wind != null ? `${wind}${gust != null ? `/${gust}` : ''} mph` : null,
    w.visibility_m != null ? visibilityText(w.visibility_m) : null,
  ].filter(Boolean).join(' · ') : null;
  const contested = w?.display?.agreement?.level === 'CONTESTED';
  const darkLine = !hint && !ghost && tier ? darkRow(item, dayDate, planner?.run?.params?.tz) : null;
  return (
    <View style={[styles.card, (g === 'moved' || g === 'added') && styles.cardGhost]}>
      <View style={styles.cardHead}>
        <Text style={styles.cardEmoji}>{item.emoji || '📷'}</Text>
        <Text style={styles.cardName} numberOfLines={1}>{item.name}</Text>
        {tier ? <Text style={styles.tier}>{tier}</Text> : null}
        {item.signal_status === 'none' ? <Ionicons name="wifi-outline" size={12} color={colors.signalNone} /> : null}
        {item.alltrails_url ? <Ionicons name="trail-sign-outline" size={12} color={colors.accentDim} /> : null}
        {item.duration_minutes ? <Text style={styles.cardDur}>{minutesToHoursMin(item.duration_minutes)}</Text> : null}
      </View>
      {wxLine ? (
        <View style={styles.wxRow}>
          <Ionicons name={conditionIcon(w!.weather_code) as any} size={13} color={colors.textSecondary} />
          {wxTag ? <Text style={styles.wxTag} numberOfLines={1}>{wxTag.toUpperCase()}</Text> : null}
          <Text style={styles.wxText} numberOfLines={1}>{wxLine}</Text>
          {contested ? <Ionicons name="warning" size={11} color={colors.signalWarning} /> : null}
          {sc ? (
            <View style={styles.stars}>
              {[0, 1, 2, 3].map(i => (
                <Ionicons key={i} name={i < sc.stars ? 'star' : 'star-outline'} size={9}
                  color={i < sc.stars ? colors.textSecondary : colors.textTertiary} />
              ))}
            </View>
          ) : null}
        </View>
      ) : null}
      {line ? <Text style={[styles.ghostText, g === 'skipped' && styles.ghostSkip]}>{line}</Text> : null}
      {hint ? <ChanceLine hint={hint} onChip={!ghost && chip && change && change.kind !== 'added' ? onChip : undefined} /> : null}
      {darkLine ? <Text style={styles.darkLine} accessibilityLabel={darkLine}>{darkLine}</Text> : null}
      {!hint && !ghost && chip && change ? (
        <TouchableOpacity onPress={onChip} style={styles.loneChip} accessibilityRole="button" accessibilityLabel={`${chip}. Part of T's best plan`}>
          <Text style={styles.loneChipText}>{chip}</Text>
        </TouchableOpacity>
      ) : null}
    </View>
  );
}

// Planner look round 2 (Phil, 28 Nov 2026): no dots on a line; each shoot card shows its chance at its time as a number on
// the right ("61%" over CHANCE, green for a good bet, amber for a long shot) and a thin bar along its bottom. T's added
// stops are dashed green, your stops T leaves out are faded and struck with where they went.
function ShootCard3({ item, weather: own, planner, ghost, dayDate, overlap, past, over, underWay, dayRows, posOf, camNow, tz, missed, streak }: {
  item: any; weather?: WeatherRow; planner: DayPlanner | null; ghost?: GhostTag | null; dayDate?: string | null; tz?: string | null;
  streak?: StreakShown | null;
  overlap?: string | null; past?: boolean; over?: boolean; underWay?: boolean; missed?: boolean;
  dayRows?: Record<string, WeatherRow>; posOf?: (stopId: string) => Pos; camNow?: CamNow | null;
}) {
  // the reading for the time this card shows (T's time when T moved the stop), never another hour's (R3-1)
  const w = weatherAt(own, dayRows ? Object.values(dayRows) : null,
    tripMs(dayDate, parseTimeLabel(item.time_label), planner?.run?.params?.tz), posOf, item.id) ?? undefined;
  const tier = planner?.tiers.get(item.id) ?? null;
  const hint = stopHint(item.id, planner, item.name, item.time_label);
  const g = ghost?.kind;
  const gone = g === 'skipped';
  const fresh = g === 'added' || g === 'moved';
  const line = ghost ? ghostLine(ghost) : null;
  // A day the forecast does not reach yet is planned on typical light: its numbers are not a weather forecast, so the
  // card says so instead of a green chance (Phil, 28 Nov 2026: Tuesday read 93% / 91% / 81% with no weather behind it).
  const typical = isLightOnly(planner?.run);
  // The weather words come from the same sources as the number (Phil, 30 Nov 2026: "mainly clear", one source's word,
  // sat beside T's 38% from all of them): "26°F · 5 of 6 say peaks hidden". The old one-source word stays only where T
  // has no sky for the day (a trip T does not plan); a typical-light day shows the temperature alone.
  const sk = typical ? null : skyAt(planner?.sky, item.time_label, item.duration_minutes, planner?.run?.params?.tz, hint && !hint.dark ? Math.round(hint.p * 100) : null);
  // no reading near the card's time: said, not left out (round 15, N7-8)
  // the stop card's temperature (parity Q-01 / Q-13): the middle of T's own sources, as the stop page's weather card
  const tempF = w && w.temperature_c != null ? `${Math.round(cToF(tempCOf(w) ?? w.temperature_c))}°F` : null;
  const temp = tempF ?? (typical || !planner?.run ? null : noTempText(w, dayRows ? Object.values(dayRows) : null, item.time_label));
  // the count's words read against the card's own number: "sources split on the peaks" when they point different ways
  const wx = sk ? [temp, skyWords(sk.start, hint && !hint.dark ? Math.round(hint.p * 100) : null)].filter(Boolean).join(' · ')
    : temp ? (planner?.run || !tempF ? temp : `${temp} · ${conditionsText(w!.weather_code).toLowerCase()}`) : null;
  // One number, called CHANCE (Phil, 30 Nov 2026: "we are looking at the percent chance of a hit shot, with that
  // percent being decided upon mainly by are the peaks out"): the visit's p_good, which the plan loaders set to the
  // chance the peaks are out at its time (plannerWords oneChance), so the card, the day number, the tiles and the stop
  // page all show the same number. A fine-under-cloud stop shows the same number as every other stop plus a badge
  // ("Fine in cloud should just get a badge"); T still knows it works under cloud when it plans. A stay wholly before
  // sunrise / after sunset says so instead of a verdict.
  const cloudOk = !!planner?.cloudOk?.has(item.id);
  const mark = planner?.nailed?.has(item.id) ? 'nailed' as const : planner?.got?.has(item.id) ? 'got' as const : null;
  const markOn = mark ? planner?.markedOn?.get(item.id) ?? null : null;
  // A stop that is over (a finished day, or today past its time) is history: what was there and Phil's mark, else
  // "Not marked" (Phil, 3 Dec 2026: one word everywhere for a visit that is over with no mark; it was "Done" here while the
  // stop page said "Not marked"); no chance, no verdict, no advice (App walk-through T7 / T11, 1 Dec 2026).
  const history = !!(past || over || hint?.done) && !fresh && !gone;
  const main = hint ? hint.p : 0;
  // a nailed place has no chance word (round 13, N5-6: Thu "Glacier View Turnout · GOD · T leaves it out: nailed · Long shot")
  const vd = !history && hint && !typical && !hint.dark && mark !== 'nailed' ? verdictOf(main) : null;
  const col = vd === 'good' ? colors.signalOk : vd === 'even' ? colors.textPrimary : vd === 'long' ? AMBER : '#8a8a8a';
  const pct = !history && hint && !typical && mark !== 'nailed' ? Math.round(main * 100) : null;
  const dark = !history && !hint && !ghost && tier ? darkRow(item, dayDate, planner?.run?.params?.tz) : null;
  // Phil's own row that starts in daylight and runs past sunset (T17): said, display only (T never plans past dark).
  const lateEnd = !history && !dark && !hint?.dark && endsAfterSunset(item, dayDate, planner?.run?.params?.tz);
  // A row T leaves out shows the numbers next to where it went (look-around #1): "23% here · Wed 61%", in its own Text
  // after T's words (the line itself stays as it is). Not on a typical-light day, a nailed place, a row in the dark or one
  // that is over.
  // A row with no chance of its own (no hint) still shows T's day: "Wed 61%".
  const streakOn = !gone && pct != null && streak ? streak : null;
  const goneNums = gone && !hint?.done && !hint?.dark && !(!hint && darkRow(item, dayDate, planner?.run?.params?.tz)) && !typical && mark !== 'nailed' && !past && !over && dayDate
    ? goneNumbers(planner, item.id, dayDate, dateAt(tz ?? planner?.run?.params?.tz), !hint || hint.offTime ? null : hint.p, item.name) : null;
  if (history) {
    // a stay of Phil's that ran on after sunset, said on the history card too (sweep 2, A-9: Jenny Lake 10:45 AM-5:15 PM and
    // Emily's Pond to 5:50 PM, sunset ~4:47 PM, said nothing once over)
    const ranLate = endsAfterSunset(item, dayDate, tz ?? planner?.run?.params?.tz);
    // one that started after sunset says so too (sweep 2 review, N3: Fri Oxbow Bend 5:27-6:37 PM, sunset 4:46 PM, said nothing)
    // (and one that was over before sunrise says that, never "After sunset": 24 Dec 2026)
    const inDark = !ranLate && tier ? darkRow(item, dayDate, tz ?? planner?.run?.params?.tz) : null;
    return (
      <View style={[styles.card3, styles.card3Past]}>
        <View style={{ flex: 1, minWidth: 0, gap: 2 }}>
          <View style={styles.cardHead}>
            <Text style={styles.cardName} numberOfLines={2}>{item.name}</Text>
            {tier ? <Text style={styles.tier3}>{tier}</Text> : null}
          </View>
          {/* a mark follows the place to every visit: the visit that earned it shows the pill, the others say which day did
              (round 10, T11: NAILED on Glacier View's Fri and Sat alike) */}
          {mark && markOn && dayDate && markOn !== dayDate
            ? <Text style={styles.meta3} accessibilityLabel={markOnText(mark, markOn)}>{markOnText(mark, markOn)}</Text>
            : mark ? <MarkPill status={mark} /> : missed ? <MarkPill status="missed" /> : <Text style={styles.meta3} accessibilityLabel="Not marked">Not marked</Text>}
          {ranLate ? <Text style={styles.meta3} accessibilityLabel="Ran past sunset">Ran past sunset</Text> : null}
          {inDark ? <Text style={styles.meta3} accessibilityLabel={inDark}>{inDark}</Text> : null}
          {/* no overlap line: a stop that is over has nothing to act on (emulator run 7, 1 Dec 2026) */}
        </View>
      </View>
    );
  }
  return (
    <View style={[styles.card3, g === 'added' && styles.card3New, gone && styles.card3Gone, mark === 'nailed' && !gone && styles.card3Nailed, streakOn && styles.card3Wrap]}>
      <View style={{ flex: 1, minWidth: 0, gap: 2 }}>
        <View style={styles.cardHead}>
          <Text style={[styles.cardName, gone && styles.struck]} numberOfLines={2}>{item.name}</Text>
          {tier ? <Text style={styles.tier3}>{tier}</Text> : null}
          {item.signal_status === 'none' ? <Ionicons name="wifi-outline" size={12} color={colors.signalNone} /> : null}
        </View>
        <View style={styles.meta3Row}>
          {[gone ? null : wx, fresh || gone ? line : null].some(Boolean) ? (
            <Text style={styles.meta3} numberOfLines={2}>{[gone ? null : wx, fresh || gone ? line : null].filter(Boolean).join(' · ')}</Text>
          ) : null}
          {/* A fine-under-cloud stop is there because cloud suits it: the badge speaks, not "Skip". */}
          {vd && !cloudOk ? <Text style={[styles.meta3, { color: col, fontWeight: '700' }]}>{VERDICT_TEXT[vd]}</Text> : null}
          {goneNums ? <Text style={styles.meta3} accessibilityLabel={goneNums}>{goneNums}</Text> : null}
          {cloudOk && !gone ? <Text style={styles.badge3} accessibilityLabel="Fine in cloud">Fine in cloud</Text> : null}
          {typical && hint && !gone ? <Text style={styles.meta3} accessibilityLabel="No forecast yet">No forecast yet · typical light</Text> : null}
          {dark ? <Text style={styles.meta3} accessibilityLabel={dark}>{dark}</Text> : null}
          {hint?.dark && !typical ? <Text style={styles.meta3} accessibilityLabel={hint.dark === 'before sunrise' ? 'Before sunrise' : 'After sunset'}>{hint.dark === 'before sunrise' ? 'Before sunrise' : 'After sunset'}</Text> : null}
          {/* on both lists alike (round 12, T17: your faded Cunningham 4:30-5:10 PM said nothing while T's Snake River 4:30-5:15 PM said it) */}
          {lateEnd ? <Text style={[styles.meta3, { color: AMBER }]} accessibilityLabel="Ends after sunset">Ends after sunset</Text> : null}
          {underWay && !gone ? <Text style={[styles.meta3, { color: colors.signalOk, fontWeight: '700' }]} accessibilityLabel="Under way">Under way</Text> : null}
          {/* your end is the row's end on every screen; T's longer stay is said (round 15, N7-1) */}
          {item.t_stays_to && !gone ? <Text style={styles.meta3} accessibilityLabel={`T stays to ${item.t_stays_to}`}>T stays to {item.t_stays_to}</Text> : null}
        </View>
        {/* The cameras now read against this card's chance (R3-2): said, the chance stays T's. */}
        {!gone && pct != null && camerasDisagree(camNow, pct) ? <Text style={[styles.meta3, { color: AMBER, fontWeight: '600' }]} accessibilityLabel={camNowText(camNow!)}>{camNowText(camNow!)}</Text> : null}
        {/* Phil's own row overlaps another, faded (T leaves it out) or not: it is still on his day, so it says so (T1). */}
        {overlap ? <Text style={[styles.meta3, { color: AMBER }]} numberOfLines={3}>{overlap}</Text> : null}
        {!gone && hint?.chip && mark !== 'nailed' && !past ? <Text style={styles.chip3} numberOfLines={1}>{hint.chip}</Text> : null}
        {/* A place nailed on another visit: one plain word here, the NAILED pill stays on the visit that is over. */}
        {!gone && mark === 'nailed' ? <Text style={styles.meta3}>{markOn && markOn !== dayDate ? `Nailed ${wdOf(markOn)}` : 'Already nailed'}</Text> : !gone ? <MarkPill status={mark} /> : null}
      </View>
      {!gone && pct != null ? (
        <View style={styles.pct3} accessibilityLabel={`${pct} percent chance`}>
          <Text style={[styles.pct3N, { color: col }]}>{pct}%</Text>
          <Text style={styles.pct3L}>CHANCE</Text>
        </View>
      ) : null}
      {/* A streak on the range (Phil, 17 Dec 2026, #49): T's number above may read high. Today, on a card that shows a
          chance; the card's full width, so the line is never cut. */}
      {streakOn ? <View style={styles.streakRow}><StreakLine streak={streakOn} tz={tz ?? planner?.run?.params?.tz} small /></View> : null}
      {!gone && pct != null ? (
        <View style={styles.cbar3}><View style={[styles.cbar3Fill, { width: `${Math.max(2, pct)}%`, backgroundColor: col }]} /></View>
      ) : null}
    </View>
  );
}

// "Wanted, not today" (TEST app, Phil 5 Dec 2026, mockup "Wanted, Not Today"): at the bottom of today's page, the rated
// stops an Accept took off their day (still rated: T can put them on a later day). A small grey head, then one faded card
// each, the look of a row T leaves out: name + tier, one line ("T left it off Tue · it can go on a later day · Best Wed
// 74%"). A tap opens the stop's page.
export function WantedHead() {
  return (
    <View style={styles.row}>
      <View style={styles.gutter} />
      <Text style={styles.wantedHead} accessibilityRole="header">WANTED, NOT TODAY</Text>
    </View>
  );
}
export function WantedRow({ item, tier, lead, best, bestPct, onPress }: {
  item: any; tier: string | null; lead: string; best: string | null; bestPct: number | null; onPress: () => void;
}) {
  const vd = bestPct != null ? verdictOf(bestPct / 100) : null;
  const col = vd === 'good' ? colors.signalOk : vd === 'even' ? colors.textPrimary : vd === 'long' ? AMBER : '#8a8a8a';
  const said = [lead, best].filter(Boolean).join(' · ');
  return (
    <View style={styles.wantedRow}>
      <View style={styles.gutter} />
      <TouchableOpacity style={[styles.card3, styles.card3Wanted]} onPress={onPress} activeOpacity={0.75} accessibilityRole="button"
        accessibilityLabel={`Wanted, not today: ${item.name}${tier ? `, ${tier}` : ''}. ${said}`}>
        <View style={{ flex: 1, minWidth: 0, gap: 2 }}>
          <View style={styles.cardHead}>
            <Text style={styles.cardName} numberOfLines={2}>{item.name}</Text>
            {tier ? <Text style={styles.tier3}>{tier}</Text> : null}
          </View>
          <Text style={styles.meta3} numberOfLines={2}>
            {lead}{best ? ' · ' : ''}{best ? <Text style={{ color: col, fontWeight: '700' }}>{best}</Text> : null}
          </Text>
        </View>
      </TouchableOpacity>
    </View>
  );
}

const GUTTER = 58;
const styles = StyleSheet.create({
  wantedHead: { flex: 1, paddingLeft: 6, paddingTop: spacing.lg, paddingBottom: 4, fontSize: 10, fontWeight: '700', letterSpacing: 1.2, color: colors.textTertiary },
  wantedRow: { flexDirection: 'row', paddingVertical: 3 },
  card3Wanted: { flex: 1, marginLeft: 6, opacity: 0.55 },
  card3Nailed: { opacity: 0.55 },
  card3Past: { opacity: 0.7, paddingBottom: 9 },
  darkLine: { fontSize: 11, color: colors.textSecondary, marginTop: 4 },
  row: { flexDirection: 'row', alignItems: 'stretch' },
  driveRow: { flexDirection: 'row', alignItems: 'center', minHeight: 22 },
  gutter: { width: GUTTER },
  gutterTime: { paddingTop: 11 },
  time: { fontSize: 11, color: colors.textTertiary },
  timeShoot: { color: colors.textPrimary, fontWeight: '600' },
  timeNew: { color: colors.signalOk, fontWeight: '700' },
  dim: { opacity: 0.4 },
  cardGhost: { borderStyle: 'dashed', borderWidth: 1, borderColor: colors.signalOk },
  ghostLog: { borderStyle: 'dashed', borderWidth: 1, borderColor: colors.signalOk, borderRadius: radius.sm, paddingHorizontal: 6 },
  ghostText: { fontSize: 11, color: colors.signalOk, fontWeight: '600' },
  ghostSkip: { color: colors.textSecondary, fontWeight: '400' },
  loneChip: { alignSelf: 'flex-start', borderWidth: 1, borderColor: colors.signalOk, borderRadius: radius.full, paddingHorizontal: 8, paddingVertical: 2 },
  loneChipText: { fontSize: 10, fontWeight: '700', color: colors.signalOk },
  endTime: { fontSize: 10, color: colors.textTertiary, marginTop: 1 },
  lineCol: { width: 20, alignItems: 'center', alignSelf: 'stretch' },
  lineTop: { width: StyleSheet.hairlineWidth * 2, height: 12, backgroundColor: colors.border },
  lineFill: { width: StyleSheet.hairlineWidth * 2, flex: 1, backgroundColor: colors.border },
  lineHidden: { backgroundColor: 'transparent' },
  dot: { width: 10, height: 10, borderRadius: 5, borderWidth: 2 },
  dotShoot: { backgroundColor: colors.textPrimary, borderColor: colors.textPrimary },
  dotStop: { width: 8, height: 8, backgroundColor: colors.background, borderColor: '#555555' },
  drive: { flexDirection: 'row', alignItems: 'center', gap: 4, paddingLeft: 6 },
  driveText: { fontSize: 10, color: colors.textTertiary },
  body: { flex: 1, paddingLeft: 6, paddingVertical: 3 },
  logRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm, minHeight: 34 },
  logEmoji: { fontSize: 14, width: 20, opacity: 0.8 },
  logName: { flex: 1, fontSize: 13, color: colors.textSecondary },
  logDur: { fontSize: 10, color: colors.textTertiary },
  card: {
    padding: spacing.sm + 2, gap: 6, borderRadius: radius.md, backgroundColor: colors.surface,
    borderWidth: StyleSheet.hairlineWidth, borderColor: colors.border,
  },
  cardHead: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  cardEmoji: { fontSize: 15 },
  cardName: { flexShrink: 1, fontSize: 14, fontWeight: '600', color: colors.textPrimary },
  tier: {
    fontSize: 9, fontWeight: '800', color: colors.textInverse, backgroundColor: colors.accent,
    paddingHorizontal: 5, paddingVertical: 1, borderRadius: 4, overflow: 'hidden',
  },
  cardDur: { marginLeft: 'auto', fontSize: 10, color: colors.textTertiary },
  wxRow: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  wxText: { flexShrink: 1, fontSize: 11, color: colors.textSecondary },
  wxTag: { fontSize: 9, fontWeight: '700', letterSpacing: 0.5, color: colors.signalWarning, borderWidth: StyleSheet.hairlineWidth,
    borderColor: colors.signalWarning, borderRadius: 3, paddingHorizontal: 4, paddingVertical: 1 },
  stars: { flexDirection: 'row', gap: 1, marginLeft: 'auto' },
  card3: {
    flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: 10, paddingTop: 9, paddingBottom: 13, borderRadius: 12,
    backgroundColor: colors.surface, borderWidth: 1, borderColor: '#262626', overflow: 'hidden',
  },
  card3Wrap: { flexWrap: 'wrap', rowGap: 2 },
  streakRow: { flexBasis: '100%' },
  card3New: { borderStyle: 'dashed', borderColor: colors.signalOk, backgroundColor: '#0d140f' },
  card3Gone: { opacity: 0.42 },
  struck: { textDecorationLine: 'line-through' },
  tier3: { fontSize: 9, fontWeight: '800', borderWidth: 1, borderColor: '#444444', borderRadius: 5, paddingHorizontal: 4, color: '#cccccc' },
  meta3: { fontSize: 11, color: '#8a8a8a', flexShrink: 1 },
  meta3Row: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 6, rowGap: 1 },
  chip3: { fontSize: 10, fontWeight: '700', color: colors.signalOk },
  badge3: { fontSize: 9.5, fontWeight: '600', color: '#9fb7c9', borderWidth: 1, borderColor: '#2c3a45', borderRadius: 8, paddingHorizontal: 6, overflow: 'hidden' },
  pct3: { alignItems: 'flex-end' },
  pct3N: { fontFamily: 'Georgia', fontSize: 19, lineHeight: 21 },
  pct3L: { fontSize: 8.5, letterSpacing: 0.8, color: '#8a8a8a', fontWeight: '700' },
  pct3S: { fontSize: 10.5, color: '#8a8a8a', marginTop: 2 },
  pct3SB: { color: '#cccccc', fontWeight: '600' },
  cbar3: { position: 'absolute', left: 10, right: 10, bottom: 6, height: 3, borderRadius: 2, backgroundColor: '#232323', overflow: 'hidden' },
  cbar3Fill: { height: 3, borderRadius: 2 },
});
