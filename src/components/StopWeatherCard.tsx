import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, ActivityIndicator, ScrollView } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { colors, typography, spacing, radius } from '../theme';
import {
  WeatherRow, fetchLatestWeatherForStop,
  conditionsText, tempText, windText, windDir, visibilityText, clockFromISO, fogBadge,
  conditionIcon, readScore, forecastMode, forecastConfidence, shortDate, stopWeatherAge,
  buildSourceComparison, cToF, kmhToMph, rainCell, inchesText, kmToMiles,
  verifyStopWeather, VerifyResult, verificationStatus,
  allFields, fieldLabel, fieldValueText, SourceReading, middleOfModels, rainAmountText, forecastLocalDate,
} from '../services/weather';
import { dateAt } from '../services/planner';
import { cloudHigh, tempCOf, windKmhOf, windDegOf } from '../services/stopPagePure';
import { fmtMinute } from '../utils/sunEngine';
import { sunTimes } from './StopWeatherCompact';

interface Props {
  stopId: string;
  // shot_type drives the rating (how good these conditions are for THIS kind
  // of shot). Pass it from the stop record.
  shotType?: string | null;
  // The day's real date — used to flag preview (today+2) vs real trip-date data.
  dayDate?: string | null;
  // If the parent already loaded the day's weather, pass the row to avoid a
  // second fetch. Otherwise the card self-fetches the latest stored forecast.
  weather?: WeatherRow | null;
  // TEST stop screen (camera picture on top): start folded to one line, and
  // when open skip the temperature headline the picture already shows.
  foldable?: boolean;
  hideHeadline?: boolean;
  // fromT (walk-through S1, 1 Dec 2026): T plans this trip and its own sources already gave the verdict at the top of
  // the card ("5 of 6 say peaks hidden"), so this card keeps to plain facts: no stars, no "Excellent · go", no
  // "9 of 10 shootable", no golden hour / dark badges (one source's light words; T's light is on its own card).
  fromT?: boolean;
  timeLabel?: string | null;               // the stop's time, for "about 0.1 mm at 3:30 PM"
  sunAt?: { lat: number; lng: number } | null;   // the stop's pin: sunrise / sunset with Sun & Moon's maths
  tz?: string;
}

// The comparison table, declared as data. Adding a column is one line here;
// the header, every row and the horizontal width all follow from it. Fields
// not given a column still appear — tap a source to expand the rest.
const mph = (k: number | null) => k == null ? '—' : `${Math.round(kmhToMph(k))}`;
const pct = (v: number | null) => v == null ? '—' : `${Math.round(v)}%`;
const miT = (km: number | null) => {
  if (km == null) return '—';
  const mi = kmToMiles(km);
  return mi < 10 ? `${mi.toFixed(1)}` : `${Math.round(mi)}`;
};
const ft  = (m: number | null) => m == null ? '—' : `${Math.round(m * 3.28084 / 100) * 100}`;
const inch = (v: number | null) => v == null ? '—' : inchesText(v / 25.4).replace(' in', '');
const num = (v: any) => v == null ? '—' : typeof v === 'number' ? `${Math.round(v)}` : String(v);

// Ensemble and consensus name their variables the way Open-Meteo does
// (cloud_cover, wind_gusts_10m). Map them onto the unit-bearing field names so
// the shared formatter knows a gust is mph and a temperature is °F. An
// unmapped variable still renders — it just falls through to a bare number.
const ENS_UNIT_KEY: Record<string, string> = {
  cloud_cover: 'cloud_cover_pct',
  cloud_cover_low: 'cloud_cover_low_pct',
  cloud_base: 'cloud_base_m',
  precipitation: 'precip_mm',
  precipitation_probability: 'precip_probability_pct',
  temperature_2m: 'temperature_c',
  wind_gusts_10m: 'wind_gusts_kmh',
  wind_speed_10m: 'wind_speed_kmh',
  relative_humidity_2m: 'relative_humidity_pct',
  surface_pressure: 'surface_pressure_hpa',
  visibility: 'visibility_m',
};
const ensKey = (k: string) => ENS_UNIT_KEY[k] ?? k;

// Contract v2 moved the ensemble member count under each variable, so the
// top-level one reads null and the label rendered "? ENSEMBLE MEMBERS".
const memberCount = (u: any): number | null => {
  const counts = Object.values(u?.byVariable ?? {})
    .map((v: any) => v?.members).filter((m: any) => typeof m === 'number');
  return counts.length ? Math.max(...counts) : null;
};

type Col = { key: string; head: string; unit: string; hint: string; get: (s: SourceReading) => string; wide?: boolean };

const COLUMNS: Col[] = [
  // The same scorer the day page runs, but against THIS model's numbers
  // instead of the primary's — so a row says whether it thinks the hour is
  // shootable, not just what it measured. Blank on rows stored before the
  // backend carried per-model scores.
  { key: 'rate',  head: 'RATE', unit: '',   wide: true,
    hint: "this model's own verdict — the day-page scorer run on its numbers",
    get: s => s.stars == null ? '—' : '\u2605'.repeat(s.stars) + '\u2606'.repeat(Math.max(0, 4 - s.stars)) },
  { key: 'grid',  head: 'GRID', unit: 'km',  hint: 'model resolution in km — the smallest thing it can resolve',
    get: s => s.resolutionKm == null ? '—' : `${s.resolutionKm}k` },
  { key: 'away',  head: 'AWAY', unit: 'mi',  hint: 'km from this stop to the grid point the model actually sampled',
    get: s => miT(s.distanceKm) },
  { key: 'cond',  head: 'COND', unit: '',   hint: "the model's own word for the hour", wide: true,
    get: s => (s.values?.conditions as string) ?? '—' },
  { key: 'cloud', head: 'CLOUD', unit: '%', hint: 'total cloud cover, all layers stacked', get: s => pct(s.cloud_cover_pct) },
  { key: 'low',   head: 'LOW', unit: '%',   hint: 'low cloud, below ~6,500 ft — the layer that hides a summit',
    get: s => pct(s.cloud_cover_low_pct) },
  { key: 'mid',   head: 'MID', unit: '%',   hint: 'mid cloud, 6,500–20,000 ft — the grey lid that flattens light',
    get: s => pct(s.values?.cloud_cover_mid_pct ?? null) },
  { key: 'high',  head: 'HIGH', unit: '%',  hint: 'high cloud, above 20,000 ft — cirrus. Texture in the sky without losing the light',
    get: s => pct(s.values?.cloud_cover_high_pct ?? null) },
  { key: 'base',  head: 'BASE', unit: 'ft',  hint: 'cloud base in feet — compare to the height of your subject',
    get: s => ft(s.cloud_base_m) },
  { key: 'top',   head: 'TOP', unit: 'ft',   hint: 'cloud top in feet — thin deck or deep overcast',
    get: s => ft(s.values?.cloud_top_m ?? null) },
  { key: 'vis',   head: 'VIS', unit: 'mi',   hint: 'visibility in miles', get: s => s.visibility_m == null ? '—'
    : s.visibility_m < 1609 ? `${(s.visibility_m / 1609.34).toFixed(1)}` : `${Math.round(s.visibility_m / 1609.34)}` },
  { key: 'fog',   head: 'FOG', unit: '%',   hint: 'cloud sitting at 2 m — the native fog field; only DMI reports it, so it is blank outside northern Europe',
    get: s => pct(s.values?.cloud_cover_2m_pct ?? null) },
  { key: 'rain',  head: 'RAIN', unit: 'in',  hint: 'precipitation for the hour, in inches', get: s => inch(s.rain_mm) },
  { key: 'pop',   head: 'POP', unit: '%',   hint: 'chance of precipitation — only some models report it',
    get: s => pct(s.precip_probability_pct) },
  { key: 'gust',  head: 'GUST', unit: 'mph',  hint: 'gusts in mph', get: s =>
    `${mph(s.wind_gusts_kmh)}${s.wind_gusts_kmh != null && !s.gustMeasured ? '*' : ''}` },
  { key: 'wind',  head: 'WIND', unit: 'mph',  hint: 'mean wind in mph', get: s => mph(s.wind_speed_kmh) },
  { key: 'dir',   head: 'DIR', unit: '',   hint: 'wind direction', get: s => {
    const d = s.values?.wind_direction_deg; return d == null ? '—' : windDir(d); }, wide: true },
  { key: 'temp',  head: 'TEMP', unit: '°F',  hint: 'temperature in °F',
    get: s => s.temperature_c == null ? '—' : `${Math.round(cToF(s.temperature_c))}` },
];
const COL_W = 46, COL_W_WIDE = 58, COL_W_COND = 86, SRC_W = 132;
const colW = (c: Col) => c.key === 'cond' ? COL_W_COND : c.wide ? COL_W_WIDE : COL_W;
const TABLE_W = SRC_W + COLUMNS.reduce((w, c) => w + colW(c), 0);

// How the centre vote reads on the face of the card. CONTESTED is a warning
// about the stars beside it — the centres do not agree this is shootable.
// AGREED is deliberately NOT green: eleven centres agreeing conditions are
// awful is still agreement, so it reads neutral and lets the stars speak.
function voteTone(level: string | null | undefined) {
  if (level === 'CONTESTED') return { icon: 'alert-circle-outline', color: colors.signalWarning };
  if (level === 'MIXED')     return { icon: 'help-circle-outline',  color: colors.textSecondary };
  return { icon: 'checkmark-circle-outline', color: colors.textTertiary };
}

// Plain words for the centre vote (it qualifies the stars, so it only shows where they do).
const VOTE_WORDS: Record<string, string> = { AGREED: 'Models agree', MIXED: 'Models differ a little', CONTESTED: 'Models disagree' };

export default function StopWeatherCard({ stopId, shotType, dayDate, weather, foldable, hideHeadline, fromT, timeLabel, sunAt, tz }: Props) {
  const [row, setRow] = useState<WeatherRow | null>(weather ?? null);
  const [folded, setFolded] = useState(!!foldable);
  const [loaded, setLoaded] = useState(weather !== undefined);
  const [verifying, setVerifying] = useState(false);
  const [verify, setVerify] = useState<VerifyResult | null>(null);
  const [showVerify, setShowVerify] = useState(false);
  const [showCompare, setShowCompare] = useState(false);
  // Which source's full field list is open. Only one at a time — eighteen
  // sources times twenty-six fields is not a thing to scroll past.
  const [openSource, setOpenSource] = useState<string | null>(null);
  // The analysis blocks below the table. Off by default: the dropdown exists
  // to compare sources, and this used to sit in front of that.
  const [showDetail, setShowDetail] = useState(false);
  // The sources table's long footnote, behind one link (Phil, 13 Nov 2026: "look at all walls through the app").
  const [showKey, setShowKey] = useState(false);

  useEffect(() => {
    if (weather !== undefined) { setRow(weather ?? null); setLoaded(true); return; }
    let cancelled = false;
    fetchLatestWeatherForStop(stopId)
      .then(r => { if (!cancelled) { setRow(r); setLoaded(true); } })
      .catch(() => { if (!cancelled) setLoaded(true); });
    return () => { cancelled = true; };
  }, [stopId, weather]);

  // Nothing stored yet — render nothing so the stop screen stays clean until
  // a forecast has been pulled from the day view.
  if (!loaded || !row || row.temperature_c == null) return null;

  const fog = fogBadge(row.fog_risk);
  // every number on the card is the middle of T's own sources (parity Q-01 / Q-13): temperature, feels-like and wind too
  const mid = middleOfModels(row);
  const tempC = tempCOf(row);
  const feels = mid?.fromT ? mid.feelsC : row.apparent_temperature_c;
  const showFeels = feels != null && tempC != null && Math.abs(feels - tempC) >= 2;
  const dir = windDir(windDegOf(row));
  const visM = mid?.fromT ? (mid.visibilityM ?? row.visibility_m) : row.visibility_m;
  const humid = mid?.fromT ? (mid.humidity ?? row.relative_humidity_pct) : row.relative_humidity_pct;
  const hpa = mid?.fromT ? (mid.pressureHpa ?? row.surface_pressure_hpa) : row.surface_pressure_hpa;
  const prov = row.raw?.provenance;
  const score = fromT ? null : readScore(shotType ?? null, row);
  const mode = forecastMode(row, dayDate);
  const conf = forecastConfidence(dayDate, dateAt(tz));
  const offMin = prov?.utc_offset_seconds != null ? Math.round(prov.utc_offset_seconds / 60) : null;
  const sun = sunTimes(sunAt, forecastLocalDate(row) ?? dayDate, offMin);
  const confColor = conf?.level === 'HIGH' ? colors.signalOk
    : conf?.level === 'MEDIUM' ? colors.signalWarning : colors.accent;
  const vstatus = verificationStatus(row);
  const cmp = buildSourceComparison(row);

  // Precip split — only show parts that are non-zero.
  const precipParts: string[] = [];
  if ((row.rain_mm ?? 0) > 0) precipParts.push(`${row.rain_mm} mm rain`);
  if ((row.showers_mm ?? 0) > 0) precipParts.push(`${row.showers_mm} mm showers`);
  if ((row.snowfall_cm ?? 0) > 0) precipParts.push(`${row.snowfall_cm} cm snow`);

  // Folded: the rating, the centre vote and fog on one line. Tap to open.
  if (foldable && folded) {
    const vote = cmp.voteShootable != null && cmp.voteCentres != null ? `${cmp.voteShootable} of ${cmp.voteCentres} shootable` : null;
    return (
      <TouchableOpacity style={[styles.section, styles.foldRow]} onPress={() => setFolded(false)} activeOpacity={0.7}
        accessibilityRole="button" accessibilityState={{ expanded: false }}
        accessibilityLabel={`Weather: ${[score?.label, vote, fog?.label].filter(Boolean).join(', ')}. Tap to open.`}>
        <Text style={styles.label}>WEATHER</Text>
        {score ? (
          <View style={styles.stars}>
            {[0, 1, 2, 3].map(i => (
              <Ionicons key={i} name={i < score.stars ? 'star' : 'star-outline'} size={11}
                color={i < score.stars ? colors.textPrimary : colors.textTertiary} />
            ))}
          </View>
        ) : null}
        <Text style={styles.foldText} numberOfLines={1}>
          {[score?.label?.toUpperCase(), vote, fog?.label?.toLowerCase()].filter(Boolean).join(' · ')}
        </Text>
        <Ionicons name="chevron-down" size={16} color={colors.textSecondary} />
      </TouchableOpacity>
    );
  }

  return (
    <View style={styles.section}>
      <View style={styles.headerCol}>
        <View style={styles.titleRow}>
          <Text style={styles.label}>WEATHER</Text>
          {stopWeatherAge(row?.fetched_at) ? (
            <Text style={styles.updatedText}>· {stopWeatherAge(row?.fetched_at)}</Text>
          ) : null}
          {foldable ? (
            <TouchableOpacity onPress={() => setFolded(true)} style={styles.foldBtn} hitSlop={10}
              accessibilityRole="button" accessibilityLabel="Fold the weather">
              <Ionicons name="chevron-up" size={16} color={colors.textSecondary} />
            </TouchableOpacity>
          ) : null}
        </View>
        <View style={styles.badgeFlow}>
          {/* Plain words (walk-through S7 / S21): no LIVE / PREVIEW / HIGH · 1d / VERIFIED codes. A row that is not this
              day's forecast says so; otherwise the compact card above already says how far out it is. */}
          {mode.preview ? (
            <View style={[styles.flag, styles.flagPreview]}>
              <Ionicons name="alert-circle-outline" size={9} color={colors.signalWarning} />
              <Text style={[styles.flagText, { color: colors.signalWarning }]}>
                {mode.forecastDate ? `Stand-in: forecast for ${shortDate(mode.forecastDate)}` : 'Stand-in: not this day\'s forecast'}
              </Text>
            </View>
          ) : !fromT && conf ? (
            <Text style={styles.plainTag}>{conf.daysOut === 0 ? 'Forecast for today' : `Forecast ${conf.daysOut} day${conf.daysOut === 1 ? '' : 's'} out`}</Text>
          ) : null}
          {cmp.hasMulti ? (
            <TouchableOpacity
              activeOpacity={0.7}
              onPress={() => setShowCompare(v => !v)}
              style={[styles.badge, styles.vBadge, { borderColor: cmp.cloudOutlier ? colors.signalWarning : colors.textTertiary }]}
              accessibilityRole="button" accessibilityLabel={showCompare ? 'Hide the models side by side' : 'Compare the models side by side'}
            >
              <Ionicons name="git-compare-outline" size={9}
                color={cmp.cloudOutlier ? colors.signalWarning : colors.textSecondary} />
              <Text style={[styles.badgeText, { color: cmp.cloudOutlier ? colors.signalWarning : colors.textSecondary }]}>
                Compare models
              </Text>
              <Ionicons name={showCompare ? 'chevron-up' : 'chevron-down'} size={9}
                color={cmp.cloudOutlier ? colors.signalWarning : colors.textSecondary} />
            </TouchableOpacity>
          ) : null}
          {!fromT && row.is_golden_hour ? (
            <View style={[styles.badge, { borderColor: colors.signalWarning }]}>
              <Ionicons name="sunny-outline" size={9} color={colors.signalWarning} />
              <Text style={[styles.badgeText, { color: colors.signalWarning }]}>Golden hour</Text>
            </View>
          ) : null}
          {!fromT && row.is_dark ? (
            <View style={[styles.badge, { borderColor: colors.textTertiary }]}>
              <Ionicons name="moon-outline" size={9} color={colors.textTertiary} />
              <Text style={[styles.badgeText, { color: colors.textTertiary }]}>Dark</Text>
            </View>
          ) : null}
          {fog ? (
            <View style={[styles.badge, { borderColor: fog.tone === 'alert' ? colors.accent : colors.signalWarning }]}>
              <Ionicons name="cloud-outline" size={9} color={fog.tone === 'alert' ? colors.accent : colors.signalWarning} />
              <Text style={[styles.badgeText, { color: fog.tone === 'alert' ? colors.accent : colors.signalWarning }]}>{fog.label}</Text>
            </View>
          ) : null}
        </View>
      </View>

      {/* Headline: condition logo + temperature + rating */}
      {hideHeadline ? null : <View style={styles.headline}>
        <Ionicons name={conditionIcon(row.weather_code) as any} size={30} color={colors.textPrimary} />
        <Text style={styles.temp}>{tempText(tempC)}</Text>
        <View style={{ flex: 1 }}>
          <Text style={styles.conditions}>{conditionsText(row.weather_code)}</Text>
          {showFeels ? <Text style={styles.feels}>feels {tempText(feels)}</Text> : null}
        </View>
      </View>}

      {/* Shot-type rating */}
      {score ? (
        <View style={styles.rating}>
          <View style={styles.stars}>
            {[0, 1, 2, 3].map(i => (
              <Ionicons
                key={i}
                name={i < score.stars ? 'star' : 'star-outline'}
                size={13}
                color={i < score.stars ? colors.textPrimary : colors.textTertiary}
              />
            ))}
          </View>
          <Text style={styles.ratingLabel}>{score.label.toUpperCase()}</Text>
          <Text style={styles.ratingReason} numberOfLines={1}>· {score.reason}</Text>
        </View>
      ) : null}

      {/* How far the centres agree with the stars above. This qualifies the
          rating directly, so it belongs beside it rather than buried in the
          sources dropdown — the score is one model's verdict, and this says
          how alone that model is. Absent on unrated stops, where there is no
          verdict to qualify. */}
      {score && cmp.agreement ? (
        <View style={styles.voteRow}>
          <Ionicons name={voteTone(cmp.agreement).icon as any} size={11}
            color={voteTone(cmp.agreement).color} />
          <Text style={[styles.voteLevel, { color: voteTone(cmp.agreement).color }]}>
            {VOTE_WORDS[cmp.agreement] ?? cmp.agreement}
          </Text>
          <Text style={styles.voteNote} numberOfLines={1}>
            {cmp.voteShootable != null && cmp.voteCentres != null
              ? `· ${cmp.voteShootable} of ${cmp.voteCentres} shootable`
              : `· ${cmp.verdict}`}
          </Text>
        </View>
      ) : null}

      {/* Detail grid */}
      <View style={styles.grid}>
        {/* The middle of the models for this hour (walk-through S2), each labelled for what it is; the one-model numbers
            stay in Compare models. A sky of mostly high cloud says so under the number, as the small card does (round 10,
            S2: "CLOUD 96%" under "All 6 say peaks out"). */}
        <Metric icon="cloud-outline" label="CLOUD" value={pct(mid?.cloud ?? row.cloud_cover_pct)}
          sub={mid ? `low cloud ${pct(mid.low)}${cloudHigh(mid.cloud, mid.low, mid.fromT ? mid.high : row.cloud_cover_high_pct) ? ' · mostly high cloud' : ''}`
            : `L ${n(row.cloud_cover_low_pct)} · M ${n(row.cloud_cover_mid_pct)} · H ${n(row.cloud_cover_high_pct)}`} />
        <Metric icon="rainy-outline" label="RAIN CHANCE" value={pct(mid?.rainChance ?? row.precip_probability_pct)}
          sub={(mid ? rainAmountText(mid.rainMm, timeLabel) : null) ?? (precipParts.length ? precipParts.join(' · ') : 'none expected')} />
        <Metric icon="navigate-outline" label="WIND" value={windText(windKmhOf(row))}
          sub={`gusts ${windText(mid?.gustKmh ?? row.wind_gusts_kmh)}${dir ? ` · from ${dir}` : ''}`} />
        {visM != null ? (
          <Metric icon="eye-outline" label="VISIBILITY" value={visibilityText(visM)}
            sub={humid != null ? `${Math.round(humid)}% humidity` : ' '} />
        ) : null}
        {/* Sun times: Sun & Moon's own maths at the stop's pin when the page gives it (same rounding as the slider);
            else raw.sunrise/sunset, the location's local wall clock (Open-Meteo timezone=auto). */}
        <Metric icon="sunny-outline" label="SUNRISE" value={sun ? fmtMinute(sun.rise) : clockFromISO(row.raw?.sunrise ?? row.sunrise)}
          sub={row.uv_index != null ? `UV ${Math.round(row.uv_index)}` : ' '} />
        <Metric icon="moon-outline" label="SUNSET" value={sun ? fmtMinute(sun.set) : clockFromISO(row.raw?.sunset ?? row.sunset)}
          sub={hpa != null ? `${Math.round(hpa)} hPa` : ' '} />
      </View>

      {/* Source comparison dropdown — toggled by the SOURCES badge.
          Everything here comes from the backend render contract, already
          ordered by grid size then distance. Adding a model changes nothing
          in this file. */}
      {showCompare && cmp.hasMulti ? (
        <View style={styles.compareWrap}>
          {/* How many models the card's numbers are the middle of: here only, so the card's face carries one count, T's
              sources (S14, round 5). */}
          {mid?.centres ? <Text style={styles.voteNote}>{mid.fromT ? `The card's numbers are the middle of T's ${mid.centres} sources.` : `The card's numbers are the middle of ${mid.centres} models.`}</Text> : null}
          {/* The centre vote now reads on the face of the card, so it is not
              repeated here. What is left is the one thing this dropdown knows
              and the face does not: a single source sitting far off the others
              on cloud, which is why the SOURCES badge is tinted. */}
          {cmp.cloudOutlier ? (
            <View style={styles.compareVerdict}>
              <Ionicons name="alert-circle-outline" size={14} color={colors.signalWarning} />
              <Text style={[styles.compareVerdictText, { color: colors.signalWarning }]}>
                {`${cmp.sources.find(s => s.key === cmp.cloudOutlier)?.name ?? 'One source'}`
                 + ` is${cmp.cloudOutlierDelta != null ? ` ${cmp.cloudOutlierDelta} points` : ''}`
                 + ` off the others on cloud`}
              </Text>
            </View>
          ) : null}

          {/* Ensemble probabilities. Rain and wind uncertainty are measurable;
              fog uncertainty is not, because no ensemble serves visibility. */}
          {cmp.uncertainty ? (
              <View style={styles.uncertaintyRow}>
                <Text style={styles.uncertaintyLabel}>
                  {cmp.uncertainty.members ?? memberCount(cmp.uncertainty) ?? '?'} ENSEMBLE MEMBERS
                </Text>
                <View style={styles.uncertaintyChips}>
                  {cmp.uncertainty.probAnyRainPct != null ? (
                    <Text style={styles.uncertaintyChip}>{cmp.uncertainty.probAnyRainPct}% rain</Text>
                  ) : null}
                  {cmp.uncertainty.probGustOver40Pct != null ? (
                    <Text style={styles.uncertaintyChip}>{cmp.uncertainty.probGustOver40Pct}% gust&gt;25mph</Text>
                  ) : null}
                  {cmp.uncertainty.probBrokenSkyPct != null ? (
                    <Text style={styles.uncertaintyChip}>{cmp.uncertainty.probBrokenSkyPct}% broken sky</Text>
                  ) : null}
                </View>
              </View>
          ) : null}

          {/* Observed conditions at Vagar. The only real-time measured cloud
              base in the Faroes — everything else above is a forecast. */}
          {cmp.groundTruth ? (
            <View style={styles.truthRow}>
              <Ionicons name="eye-outline" size={11} color={colors.signalOk} />
              <Text style={styles.truthText} numberOfLines={2}>
                {cmp.groundTruth.station} observed
                {cmp.groundTruth.observedAt ? ` ${clockFromISO(cmp.groundTruth.observedAt)}` : ''}
                {cmp.groundTruth.flightCategory ? ` · ${cmp.groundTruth.flightCategory}` : ''}
              </Text>
            </View>
          ) : null}

          {/* The table scrolls sideways because there are more real columns
              than a phone is wide, and truncating them would be choosing for
              you which measurements matter. Tap any source for the rest. */}
          <ScrollView horizontal showsHorizontalScrollIndicator={true}
                      style={styles.cmpScroll} contentContainerStyle={{ width: TABLE_W }}>
            <View>
              <View style={styles.cmpHeadRow}>
                <Text style={[styles.cmpCellSource, styles.cmpHeadText]}>SOURCE</Text>
                {COLUMNS.map(c => (
                  <View key={c.key} style={{ width: colW(c) }}>
                    <Text style={[styles.cmpHeadText, styles.cmpHeadCell]}>{c.head}</Text>
                    {c.unit ? (
                      <Text style={[styles.cmpHeadUnit, styles.cmpHeadCell]}>{c.unit}</Text>
                    ) : null}
                  </View>
                ))}
              </View>

              {cmp.sources.map(s => {
                const isOutlier = s.key === cmp.cloudOutlier;
                const dim = !s.present;
                const open = openSource === s.key;
                const extra = open ? allFields(s.values, { skipTableFields: true }) : [];
                return (
                  <View key={s.key}>
                    <TouchableOpacity
                      activeOpacity={0.7}
                      onPress={() => setOpenSource(open ? null : s.key)}
                      style={[styles.cmpRow, isOutlier ? styles.cmpRowOutlier : null,
                              open ? styles.cmpRowOpen : null]}>
                      <View style={styles.cmpCellSource}>
                        <Text style={[styles.cmpSourceName, dim ? styles.cmpDim : null]} numberOfLines={1}>
                          {s.name}
                        </Text>
                        <View style={styles.cmpTags}>
                          {s.isPrimary ? <Text style={styles.cmpTagLocal}>PRIMARY</Text> : null}
                          {s.isBlend ? <Text style={styles.cmpTagNote}>blend</Text> : null}
                          {s.note ? <Text style={styles.cmpTagNote}>{s.note}</Text> : null}
                          <Ionicons name={open ? 'chevron-down' : 'chevron-forward'}
                                    size={10} color={colors.textTertiary} />
                        </View>
                      </View>
                      {COLUMNS.map(c => (
                        <Text key={c.key}
                              style={[styles.cmpCell, { width: colW(c) },
                                      dim ? styles.cmpDim : null,
                                      c.key === 'rate' ? styles.cmpRate : null,
                                      c.key === 'rate' && (s.stars ?? 0) >= 3 ? styles.cmpRateGood : null,
                                      isOutlier && c.key === 'cloud' ? styles.cmpOutlierVal : null]}>
                          {c.get(s)}
                        </Text>
                      ))}
                    </TouchableOpacity>

                    {/* Everything this model reported that has no column of its
                        own. Read straight off the contract, so a field the
                        backend starts collecting appears here by itself. */}
                    {open ? (
                      <View style={[styles.cmpDetail, { width: TABLE_W }]}>
                        {s.centre ? (
                          <Text style={styles.cmpDetailCentre}>
                            {s.centre}{s.blendNote ? ` · ${s.blendNote}` : ''}
                          </Text>
                        ) : null}
                        {s.scoreLabel ? (
                          <Text style={styles.cmpDetailVerdict}>
                            {s.scoreLabel}{s.scoreReason ? ` — ${s.scoreReason}` : ''}
                          </Text>
                        ) : null}
                        <View style={styles.cmpDetailGrid}>
                          {extra.map(f => (
                            <View key={f.key} style={styles.cmpDetailItem}>
                              <Text style={styles.cmpDetailLabel} numberOfLines={1}>{f.label}</Text>
                              <Text style={styles.cmpDetailValue} numberOfLines={1}>{f.text}</Text>
                            </View>
                          ))}
                        </View>
                        {extra.length === 0 ? (
                          <Text style={styles.cmpDetailLabel}>No further fields reported.</Text>
                        ) : null}
                      </View>
                    ) : null}
                  </View>
                );
              })}
            </View>
          </ScrollView>

          {/* Everything below is analysis, not comparison. It used to sit
              above the table, which meant scrolling past thirty lines of it to
              reach the thing the dropdown is for. Collapsed by default. */}
          <TouchableOpacity
            activeOpacity={0.7}
            onPress={() => setShowDetail(d => !d)}
            style={styles.detailToggle}>
            <Ionicons name={showDetail ? 'chevron-down' : 'chevron-forward'}
                      size={11} color={colors.textSecondary} />
            <Text style={styles.detailToggleText}>
              {showDetail ? 'HIDE' : 'SHOW'} SPREAD, DRIFT, SEA &amp; OBSERVED
            </Text>
          </TouchableOpacity>

          {showDetail ? (
            <View>
              {/* The spread behind those probabilities. "60% chance of rain"
                  hides whether the members disagree between a drizzle and a
                  downpour; p10–p90 does not. Every ensemble variable is listed
                  — a new one appears here on its own. */}
              {cmp.uncertainty && Object.keys(cmp.uncertainty.byVariable).length ? (
                <View style={styles.driftRow}>
                  <Text style={styles.driftLabel}>SPREAD ACROSS MEMBERS (p10 · median · p90)</Text>
                  {Object.entries(cmp.uncertainty.byVariable).map(([k, v]: [string, any]) => (
                    <Text key={k} style={styles.driftText}>
                      {fieldLabel(ensKey(k))}: {fieldValueText(ensKey(k), v.p10) ?? '—'} · {fieldValueText(ensKey(k), v.median) ?? '—'} · {fieldValueText(ensKey(k), v.p90) ?? '—'}
                      {v.members != null ? `  (${v.members})` : ''}
                    </Text>
                  ))}
                </View>
              ) : null}

          {/* How much this model has changed its mind about this hour across
              its last four runs. Drift near zero means it has settled. */}
          {cmp.convergence && Object.keys(cmp.convergence.byVariable).length ? (
            <View style={styles.driftRow}>
              <Text style={styles.driftLabel}>
                RUN-TO-RUN DRIFT{cmp.convergence.model ? ` · ${cmp.convergence.model}` : ''}
              </Text>
              {Object.entries(cmp.convergence.byVariable).map(([k, v]: [string, any]) => (
                <Text key={k} style={styles.driftText}>
                  {fieldLabel(ensKey(k))}: {v.runs.map((r: number) => fieldValueText(ensKey(k), r) ?? '—').join(' → ')}
                </Text>
              ))}
            </View>
          ) : null}

          {/* Sea state. It decides whether the ferry sails and whether a sea
              stack is shootable from the water at all. */}
          {cmp.sea ? (
            <View style={styles.seaRow}>
              <Ionicons name="water-outline" size={11} color={colors.textSecondary} />
              <Text style={styles.seaText} numberOfLines={3}>
                {allFields(cmp.sea as any).map((f: any) => `${f.label} ${f.text}`).join(' · ')}
              </Text>
            </View>
          ) : null}

          {/* The rest of the observation, rendered the same way a model's
              fields are. Observed temperature next to observed dew point is
              the one thing eighteen forecasts cannot give you: when they meet,
              the airfield is already in fog. */}
          {cmp.groundTruth ? (
            <View style={styles.cmpDetailGrid}>
              {allFields(cmp.groundTruth.values, { skipNonValues: true }).map((f: any) => (
                <View key={f.key} style={styles.cmpDetailItem}>
                  <Text style={styles.cmpDetailLabel} numberOfLines={1}>{f.label}</Text>
                  <Text style={styles.cmpDetailValue} numberOfLines={1}>{f.text}</Text>
                </View>
              ))}
            </View>
          ) : null}

          {/* The raw strings, because they carry things no parse keeps: the
              TAF's TEMPO groups, and remarks like the Skeið wind. */}
          {cmp.groundTruth?.rawMetar || cmp.groundTruth?.rawTaf ? (
            <View style={styles.rawRow}>
              {cmp.groundTruth.rawMetar ? (
                <Text style={styles.rawText} numberOfLines={3}>{cmp.groundTruth.rawMetar}</Text>
              ) : null}
              {cmp.groundTruth.rawTaf ? (
                <Text style={styles.rawText} numberOfLines={4}>{cmp.groundTruth.rawTaf}</Text>
              ) : null}
            </View>
          ) : null}

          {/* Spread across forecasting CENTRES, one representative each, so
              six ECMWF derivatives cannot vote six times. This is the real
              disagreement — the table below shows who is saying what. */}
          {cmp.consensus && Object.keys(cmp.consensus).length ? (
            <View style={styles.driftRow}>
              <Text style={styles.driftLabel}>
                SPREAD ACROSS CENTRES (min · median · max)
              </Text>
              {Object.entries(cmp.consensus).map(([k, v]: [string, any]) => (
                <Text key={k} style={styles.driftText}>
                  {fieldLabel(ensKey(k))}: {fieldValueText(ensKey(k), v.min) ?? '—'} · {fieldValueText(ensKey(k), v.median) ?? '—'} · {fieldValueText(ensKey(k), v.max) ?? '—'}
                  {v.centres_reporting != null ? `  (${v.centres_reporting} centre${v.centres_reporting === 1 ? '' : 's'})` : ''}
                </Text>
              ))}
            </View>
          ) : null}

            </View>
          ) : null}

          <TouchableOpacity onPress={() => setShowKey(k => !k)} hitSlop={{ top: 8, bottom: 8 }} accessibilityRole="button"
            accessibilityLabel={showKey ? 'Hide what the columns mean' : 'What the columns mean'}>
            <Text style={styles.cmpKeyLink}>{showKey ? 'Hide' : 'What the columns mean ›'}{cmp.fromContract ? '' : ' · cached, pull to refresh'}</Text>
          </TouchableOpacity>
          {showKey ? (
          <Text style={styles.cmpFootnote}>
            Units are in the header. Everything is imperial except GRID, which stays
            in km because that is how every forecast centre names its models — the
            2 km one really is called the 2 km model. Scroll sideways for the rest of
            the columns; tap a source for every field it reported. Sorted by grid
            size, then distance: a coarse model whose sampled point happens to land
            nearby is still averaging over its whole cell. Compare BASE to the height
            of what you are shooting. FOG is cloud at 2 m, which only DMI reports (northern Europe; blank elsewhere).
            RAIN is fall for the hour, POP the chance of any — most models report one
            or the other, not both. CLOUD is every layer stacked; LOW is the one that
            hides a summit, MID flattens the light, HIGH is cirrus and gives the sky
            texture without taking the light away. Tap a source for dew point, humidity
            and pressure. * gust estimated from mean wind.
            {cmp.fromContract ? '' : ' (Cached before source detail existed — pull to refresh.)'}
          </Text>
          ) : null}
        </View>
      ) : null}

      {/* The pull's own check (was a VERIFIED / UNVERIFIED badge in the header): a plain link at the end */}
      <TouchableOpacity onPress={() => setShowVerify(v => !v)} hitSlop={{ top: 8, bottom: 8 }} accessibilityRole="button"
        accessibilityLabel={showVerify ? 'Hide the forecast check' : 'Check this forecast against Open-Meteo'}>
        <Text style={styles.cmpKeyLink}>{showVerify ? 'Hide the check' : 'Check this forecast ›'}</Text>
      </TouchableOpacity>
      {showVerify ? (
        <View style={styles.verifyResult}>
          <View style={styles.verifyHead}>
            <Ionicons
              name={vstatus.verified ? 'checkmark-circle' : 'alert-circle-outline'}
              size={14}
              color={vstatus.verified ? colors.signalOk : colors.accent}
            />
            <Text style={[styles.verifyVerdict, { color: vstatus.verified ? colors.signalOk : colors.accent }]}>
              {vstatus.verified ? 'Verified' : 'Not verified'}
            </Text>
          </View>
          <Text style={styles.verifyMuted}>{vstatus.reason}</Text>

          {prov ? (
            <>
              <Text style={styles.provLine}>
                Coords  {Number(prov.source_lat)?.toFixed(4)}, {Number(prov.source_lng)?.toFixed(4)}
              </Text>
              <Text style={styles.provLine}>
                Hour  {prov.requested_time_label ?? '—'} → {prov.matched_time_local?.replace('T', ' ') ?? '—'} ({prov.match_method})
              </Text>
              <Text style={styles.provLine}>
                Zone  {prov.timezone ?? '—'} · {prov.date_mode === 'preview' ? 'preview date' : 'trip date'}
              </Text>
            </>
          ) : null}

          {/* Independent live re-check */}
          <TouchableOpacity
            style={styles.verifyBtn}
            activeOpacity={0.7}
            disabled={verifying}
            onPress={async () => { setVerifying(true); setVerify(null); try { setVerify(await verifyStopWeather(row)); } finally { setVerifying(false); } }}
          >
            {verifying
              ? <ActivityIndicator size="small" color={colors.textSecondary} />
              : <Ionicons name="sync-outline" size={13} color={colors.textSecondary} />}
            <Text style={styles.verifyBtnText}>{verifying ? 'CHECKING…' : 'RE-CHECK AGAINST OPEN-METEO'}</Text>
          </TouchableOpacity>

          {verify ? (
            verify.error ? (
              <Text style={styles.verifyMuted}>{verify.error}</Text>
            ) : (
              <>
                <Text style={[styles.verifyVerdict, { color: verify.ok ? colors.signalOk : colors.signalWarning, marginTop: 2 }]}>
                  {verify.ok ? '✓ Live values match' : '⚠ Live values differ'}
                </Text>
                {verify.checks.map(c => (
                  <View key={c.field} style={styles.verifyRow}>
                    <Text style={styles.verifyField}>{c.field}</Text>
                    <Text style={styles.verifyVals}>{c.stored ?? '—'} / {c.source ?? '—'}</Text>
                    <Ionicons name={c.match ? 'checkmark' : 'close'} size={12} color={c.match ? colors.signalOk : colors.signalWarning} />
                  </View>
                ))}
                {!verify.ok ? (
                  <Text style={styles.verifyMuted}>Open-Meteo has a newer forecast than the pull. Refresh the day to sync.</Text>
                ) : null}
              </>
            )
          ) : null}
        </View>
      ) : null}
    </View>
  );
}

function n(v: number | null): string { return v == null ? '–' : `${v}%`; }

function Metric({ icon, label, value, sub }: { icon: any; label: string; value: string; sub?: string }) {
  return (
    <View style={styles.metric}>
      <View style={styles.metricHead}>
        <Ionicons name={icon} size={11} color={colors.textTertiary} />
        <Text style={styles.metricLabel}>{label}</Text>
      </View>
      <Text style={styles.metricValue}>{value}</Text>
      {/* two lines (round 8, NEWER-8: "about 0.3 mm at 11:…", "gusts 17 mph · from …" were cut) */}
      {sub ? <Text style={styles.metricSub} numberOfLines={2}>{sub}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  section: {
    marginHorizontal: spacing.xl,
    marginBottom: spacing.lg,
    paddingTop: spacing.md,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: colors.border,
  },
  headerCol: {
    flexDirection: 'column',
    gap: spacing.xs,
    marginBottom: spacing.md,
  },
  titleRow: { flexDirection: 'row', alignItems: 'baseline', gap: 6, flexWrap: 'wrap' },
  foldRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm, minHeight: 48, paddingTop: 0 },
  foldText: { flex: 1, fontSize: 12, color: colors.textSecondary },
  foldBtn: { marginLeft: 'auto', alignSelf: 'center' },
  badgeFlow: { flexDirection: 'row', alignItems: 'center', gap: spacing.xs, flexWrap: 'wrap', rowGap: spacing.xs },
  label: { ...typography.labelLarge, color: colors.textTertiary },
  updatedText: { color: colors.textTertiary, fontSize: 10, letterSpacing: 0.4 },
  flag: {
    flexDirection: 'row', alignItems: 'center', gap: 3,
    borderWidth: 1, borderRadius: radius.sm,
    paddingHorizontal: 5, paddingVertical: 2,
  },
  flagPreview: { borderColor: colors.signalWarning },
  flagReal: { borderColor: colors.signalOk },
  flagText: { fontSize: 10, fontWeight: '700' },
  plainTag: { fontSize: 11, color: colors.textTertiary },
  badge: {
    flexDirection: 'row', alignItems: 'center', gap: 3,
    borderWidth: 1, borderRadius: radius.sm,
    paddingHorizontal: 5, paddingVertical: 2,
  },
  badgeText: { fontSize: 10, fontWeight: '600' },

  headline: { flexDirection: 'row', alignItems: 'center', gap: spacing.md, marginBottom: spacing.sm },
  temp: { fontFamily: 'Georgia', fontSize: 34, fontWeight: '400', color: colors.textPrimary },
  conditions: { ...typography.bodyLarge, color: colors.textPrimary },
  feels: { ...typography.bodySmall, color: colors.textTertiary, marginTop: 1 },

  rating: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm, marginBottom: spacing.md },
  stars: { flexDirection: 'row', gap: 1 },
  ratingLabel: { fontSize: 10, fontWeight: '700', letterSpacing: 1, color: colors.textPrimary },
  ratingReason: { ...typography.bodySmall, color: colors.textTertiary, flex: 1 },

  grid: { flexDirection: 'row', flexWrap: 'wrap' },
  metric: {
    width: '33.33%',
    paddingVertical: spacing.sm,
    paddingRight: spacing.sm,
  },
  metricHead: { flexDirection: 'row', alignItems: 'center', gap: 4, marginBottom: 3 },
  metricLabel: { fontSize: 8, fontWeight: '700', letterSpacing: 1, color: colors.textTertiary },
  metricValue: { fontSize: 15, fontWeight: '600', color: colors.textPrimary },
  metricSub: { fontSize: 10, color: colors.textTertiary, marginTop: 1 },

  verifyBtn: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 6,
    marginTop: spacing.sm, paddingVertical: spacing.sm,
    borderWidth: StyleSheet.hairlineWidth, borderColor: colors.border, borderRadius: radius.sm,
  },
  vBadge: { gap: 3 },
  provLine: { fontSize: 10, color: colors.textSecondary, fontVariant: ['tabular-nums'] },
  verifyBtnText: { fontSize: 10, fontWeight: '700', letterSpacing: 1, color: colors.textSecondary },
  verifyResult: { marginTop: spacing.sm, gap: 4 },
  verifyHead: { flexDirection: 'row', alignItems: 'center', gap: 5 },
  verifyVerdict: { fontSize: 12, fontWeight: '600' },
  verifyMeta: { fontSize: 10, color: colors.textTertiary },
  verifyRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  verifyField: { fontSize: 11, color: colors.textSecondary, width: 80 },
  verifyVals: { fontSize: 11, color: colors.textPrimary, flex: 1 },
  verifyMuted: { fontSize: 10, color: colors.textTertiary, fontStyle: 'italic', marginTop: 2 },

  compareWrap: { marginTop: spacing.sm, gap: 3 },
  voteRow: { flexDirection: 'row', alignItems: 'center', gap: 5, marginTop: -spacing.sm, marginBottom: spacing.md },
  voteLevel: { fontSize: 9, fontWeight: '700', letterSpacing: 0.8 },
  voteNote: { ...typography.bodySmall, color: colors.textTertiary, flex: 1 },

  compareVerdict: { flexDirection: 'row', alignItems: 'center', gap: 5, marginBottom: 4 },
  compareVerdictText: { fontSize: 12, fontWeight: '600', flex: 1 },
  cmpHeadRow: { flexDirection: 'row', alignItems: 'center', marginTop: 4, marginBottom: 1 },
  cmpHeadText: { fontSize: 8, fontWeight: '700', letterSpacing: 0.5, color: colors.textTertiary },
  cmpRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: 2 },
  cmpRowOutlier: { backgroundColor: 'rgba(170,170,170,0.08)', borderRadius: radius.sm },
  cmpCellSource: { width: SRC_W, paddingLeft: 2 },
  // Fixed width, not flex: the table is inside a horizontal scroll, so the
  // columns have to be sized rather than sharing whatever is left.
  cmpCell: { width: COL_W, textAlign: 'center', fontSize: 11, color: colors.textPrimary, fontVariant: ['tabular-nums'] },
  // Stars are glyphs, not digits — tabular-nums does nothing for them and the
  // default size crowds four of them, so this cell sets its own.
  cmpRate: { fontSize: 9, letterSpacing: -0.5, color: colors.textSecondary },
  cmpRateGood: { color: colors.signalOk },
  cmpScroll: { marginHorizontal: -2 },
  cmpHeadCell: { textAlign: 'center' },
  cmpHeadUnit: {
    fontSize: 7, fontWeight: '600', letterSpacing: 0.3,
    color: colors.textTertiary, marginTop: -1,
  },
  detailToggle: {
    flexDirection: 'row', alignItems: 'center', gap: 4,
    marginTop: 8, paddingVertical: 4,
  },
  detailToggleText: {
    fontSize: 8, fontWeight: '700', letterSpacing: 0.5,
    color: colors.textSecondary,
  },
  cmpRowOpen: { backgroundColor: 'rgba(255,255,255,0.04)', borderRadius: radius.sm },
  cmpDetail: {
    paddingVertical: 6, paddingHorizontal: 8, marginBottom: 4,
    backgroundColor: 'rgba(255,255,255,0.03)', borderRadius: radius.sm,
  },
  cmpDetailCentre: {
    fontSize: 9, fontWeight: '700', letterSpacing: 0.4,
    color: colors.textTertiary, marginBottom: 4,
  },
  cmpDetailVerdict: { fontSize: 11, color: colors.textSecondary, marginBottom: 6 },
  cmpDetailGrid: { flexDirection: 'row', flexWrap: 'wrap', rowGap: 4 },
  cmpDetailItem: { width: 118, paddingRight: 6 },
  cmpDetailLabel: { fontSize: 8, letterSpacing: 0.3, color: colors.textTertiary },
  cmpDetailValue: { fontSize: 11, color: colors.textPrimary, fontVariant: ['tabular-nums'] },
  seaRow: {
    flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap',
    gap: spacing.xs, marginBottom: spacing.xs,
  },
  seaText: { fontSize: 10, color: colors.textSecondary, flex: 1 },
  driftRow: { marginBottom: spacing.xs },
  driftLabel: {
    fontSize: 8, fontWeight: '700', letterSpacing: 0.5,
    color: colors.textTertiary, marginBottom: 2,
  },
  driftText: { fontSize: 10, color: colors.textSecondary },
  rawRow: { marginTop: 6 },
  rawText: {
    fontSize: 9, color: colors.textTertiary, fontFamily: undefined,
    fontVariant: ['tabular-nums'], marginTop: 2,
  },
  cmpSourceName: { fontSize: 11, color: colors.textPrimary, fontWeight: '600' },
  cmpDim: { color: colors.textTertiary },
  cmpOutlierVal: { color: colors.signalWarning, fontWeight: '700' },
  cmpTags: { flexDirection: 'row', gap: 3, marginTop: 1 },
  cmpTagLocal: { fontSize: 7, fontWeight: '700', letterSpacing: 0.4, color: colors.signalOk },
  cmpTagNote: { fontSize: 7, fontWeight: '700', letterSpacing: 0.4, color: colors.textTertiary, fontStyle: 'italic' },
  uncertaintyRow: {
    flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap',
    gap: spacing.xs, marginBottom: spacing.xs,
  },
  uncertaintyLabel: {
    color: colors.textTertiary,
    fontSize: 9, letterSpacing: 0.5,
  },
  uncertaintyChips: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xs, flex: 1 },
  uncertaintyChip: {
    fontSize: 10, color: colors.textSecondary,
    backgroundColor: colors.surfaceElevated, borderRadius: radius.sm,
    paddingHorizontal: 6, paddingVertical: 1, overflow: 'hidden',
  },
  truthRow: {
    flexDirection: 'row', alignItems: 'center', gap: spacing.xs,
    marginBottom: spacing.xs,
  },
  truthText: { fontSize: 10, color: colors.signalOk, flex: 1 },
  cmpFootnote: { fontSize: 9, color: colors.textTertiary, fontStyle: 'italic', marginTop: 6 },
  cmpKeyLink: { fontSize: 11, color: colors.textSecondary, fontWeight: '600', marginTop: 6 },
});
