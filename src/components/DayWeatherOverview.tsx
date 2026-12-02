import React, { useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, ActivityIndicator } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { colors, typography, spacing, radius } from '../theme';
import {
  WeatherRow, summarizeDay, conditionIcon, conditionsText, shortDate, cToF, kmhToMph,
  verificationStatus, forecastConfidence, lastFetchedISO, updatedAgoText,
} from '../services/weather';
import { daylit, gustKmhOf, middleOfModels, rainChanceOf, tempCOf } from '../services/stopPagePure';
import { SkyCard, skyParts } from '../services/daySky';
import { UNSURE_MEANS, UNSURE_WORDS, sourcesLine } from '../services/plannerWords';
export type { SkyCard } from '../services/daySky';
export { skyParts } from '../services/daySky';

interface Props {
  rows: WeatherRow[];
  dayDate?: string | null;
  // When provided, shows a refresh button (day view). Omit for read-only (week view).
  onRefresh?: () => void;
  loading?: boolean;
  error?: string | null;
}

export default function DayWeatherOverview({ rows, dayDate, onRefresh, loading, error }: Props) {
  const ov = summarizeDay(rows, dayDate);
  // Lead-time confidence: HIGH <=3 days out, MEDIUM 4-7, LOW 8+. Rendered as
  // a chip beside LIVE/PREVIEW so a green LIVE badge on a 12-day forecast
  // can't be mistaken for a settled one.
  const conf = forecastConfidence(dayDate);
  const confColor = conf?.level === 'HIGH' ? colors.signalOk
    : conf?.level === 'MEDIUM' ? colors.signalWarning : colors.accent;
  const [showVerify, setShowVerify] = useState(false);

  // Aggregate verification across the day's stops (derived from provenance).
  const statuses = rows.map(r => ({ row: r, st: verificationStatus(r) }));
  const verifiedCount = statuses.filter(s => s.st.verified).length;
  const allVerified = statuses.length > 0 && verifiedCount === statuses.length;

  return (
    <View style={styles.card}>
      <View style={styles.headerRow}>
        <View>
          <Text style={styles.label}>DAY WEATHER</Text>
          {updatedAgoText(lastFetchedISO(rows)) ? (
            <Text style={styles.updatedText}>{updatedAgoText(lastFetchedISO(rows))}</Text>
          ) : null}
        </View>
        <View style={styles.headerRight}>
          {statuses.length ? (
            <TouchableOpacity
              activeOpacity={0.7}
              onPress={() => setShowVerify(v => !v)}
              style={[styles.vBadge, { borderColor: allVerified ? colors.signalOk : colors.accent }]}
            >
              <Ionicons
                name={allVerified ? 'shield-checkmark' : 'shield-outline'}
                size={9}
                color={allVerified ? colors.signalOk : colors.accent}
              />
              <Text style={[styles.flagText, { color: allVerified ? colors.signalOk : colors.accent }]}>
                {allVerified ? 'VERIFIED' : `${statuses.length - verifiedCount} UNVERIFIED`}
              </Text>
              <Ionicons name={showVerify ? 'chevron-up' : 'chevron-down'} size={9}
                color={allVerified ? colors.signalOk : colors.accent} />
            </TouchableOpacity>
          ) : null}
          {ov ? (
            <View style={[styles.flag, ov.preview ? styles.flagPreview : styles.flagReal]}>
              <Ionicons
                name={ov.preview ? 'flask-outline' : 'calendar-outline'}
                size={9}
                color={ov.preview ? colors.signalWarning : colors.signalOk}
              />
              <Text style={[styles.flagText, { color: ov.preview ? colors.signalWarning : colors.signalOk }]}>
                {ov.preview ? `PREVIEW · ${shortDate(ov.forecastDate)}` : `LIVE · ${shortDate(ov.forecastDate)}`}
              </Text>
            </View>
          ) : null}
          {conf ? (
            <View style={[styles.flag, { borderColor: confColor }]}>
              <Text style={[styles.flagText, { color: confColor }]}>
                {conf.level} · {conf.daysOut}d
              </Text>
            </View>
          ) : null}
          {onRefresh ? (
            <TouchableOpacity style={styles.btn} onPress={onRefresh} disabled={loading} activeOpacity={0.7}>
              {loading
                ? <ActivityIndicator size="small" color={colors.accent} />
                : <Ionicons name="refresh-outline" size={15} color={colors.textPrimary} />}
            </TouchableOpacity>
          ) : null}
        </View>
      </View>

      {ov ? (
        <>
          <View style={styles.headline}>
            <Ionicons name={conditionIcon(ov.code) as any} size={26} color={colors.textPrimary} />
            <Text style={styles.range}>{Math.round(cToF(ov.tempMin))}–{Math.round(cToF(ov.tempMax))}°F</Text>
            <Text style={styles.summary} numberOfLines={2}>{ov.summary}</Text>
          </View>
          <View style={styles.metrics}>
            <Metric icon="cloud-outline" value={`${ov.avgCloud}%`} sub="cloud" />
            <Metric icon="rainy-outline" value={`${ov.maxPrecip}%`} sub="max rain" />
            <Metric icon="navigate-outline" value={`${Math.round(kmhToMph(ov.maxGust))}`} sub="gust mph" />
            {ov.foggy ? <Metric icon="cloudy-outline" value={`${ov.foggy}`} sub="fog stops" /> : null}
            {ov.golden ? <Metric icon="sunny-outline" value={`${ov.golden}`} sub="golden" /> : null}
          </View>
        </>
      ) : error ? (
        <Text style={styles.muted}>{error}</Text>
      ) : (
        <Text style={styles.muted}>{onRefresh ? 'Tap refresh for the day forecast' : 'No weather pulled yet'}</Text>
      )}

      {showVerify && statuses.length ? (
        <View style={styles.verifyList}>
          <Text style={styles.verifyHint}>
            {allVerified
              ? 'Every stop matched its exact requested hour from Open-Meteo.'
              : 'Stops below need a re-pull (no exact-hour match or missing data).'}
          </Text>
          {statuses.map(({ row, st }, i) => {
            const p = row.raw?.provenance;
            return (
              <View key={row.stop_id ?? i} style={styles.verifyItem}>
                <Ionicons
                  name={st.verified ? 'checkmark-circle' : 'alert-circle-outline'}
                  size={12}
                  color={st.verified ? colors.signalOk : colors.accent}
                />
                <Text style={styles.verifyItemLabel} numberOfLines={1}>
                  {p?.requested_time_label ?? '—'} → {p?.matched_time_local?.slice(11) ?? '—'}
                </Text>
                <Text style={styles.verifyItemCoord}>
                  {p ? `${Number(p.source_lat).toFixed(3)},${Number(p.source_lng).toFixed(3)}` : st.reason}
                </Text>
              </View>
            );
          })}
        </View>
      ) : null}
    </View>
  );
}

// The trip page's day weather on the new look (App walk-through T10 / X7, 1 Dec 2026). The old card above read ONE
// source ("Partly cloudy, calm · 42% cloud" over stops that all said "5 of 6 say peaks hidden"), counted every stop
// with weather, hotels and dinners included ("6 fog stops" on a 4-stop day, "4 UNVERIFIED" on 3), rounded the range
// in Celsius before converting (a 20°F stop under "21-36°F"), put a snowflake beside "high rain risk" and labelled
// days PREVIEW / LIVE by a date read in UTC. This one: the sky in words from T's own sources (the day's sky, the same
// numbers as the stop cards), and only the day's photo stops for temperature, wind and rain or snow.
export function TDayWeather({ stops, weather, sky, tz, cards, camLine }: {
  stops: any[]; weather: Record<string, WeatherRow>; tz?: string | null;
  sky?: { slots: { t: string; out: number; n: number; of: number }[] } | null;
  // the day's cards as shown: their time (ms) and the CHANCE each shows (0-100); see skyParts
  cards?: SkyCard[] | null;
  // today: what the cameras see now, when their majority reads against this hour's forecast (round 10, R3-2)
  camLine?: string | null;
}) {
  const shoot = stops.filter((st: any) => st.shot_type && st.shot_type !== 'logistics');
  const rows = shoot.map((st: any) => weather[st.id]).filter((w): w is WeatherRow => !!w && w.temperature_c != null);
  const first = stops.find((st: any) => st?.lat != null && st?.lng != null);
  const parts = skyParts(sky, tz, { cards, lit: first ? daylit(first.lat, first.lng) : null });
  if (!rows.length && !parts.length && !camLine) return null;
  // the same temperature as each stop's card: the middle of T's own sources (parity Q-01)
  const tc = rows.map(r => tempCOf(r) as number);
  const f = tc.map(c => cToF(c));
  const lo = f.length ? Math.round(Math.min(...f)) : null, hi = f.length ? Math.round(Math.max(...f)) : null;
  // the same rain chance and gust as each stop's card (round 15, N7-2: the middle of the forecast centres, not one model)
  const gust = rows.length ? Math.round(kmhToMph(Math.max(...rows.map(r => gustKmhOf(r) ?? 0)))) : null;
  const wet = rows.length ? Math.max(...rows.map(r => rainChanceOf(r) ?? 0)) : null;
  const cold = rows.length > 0 && tc.every(c => c <= 0);
  const line = [
    lo != null && hi != null ? (lo === hi ? `${lo}°F` : `${lo}–${hi}°F`) : null,
    gust != null ? `gusts to ${gust} mph` : null,
    // none at all is left out (round 8: "rain or snow chance up to 0%")
    wet != null && Math.round(wet) > 0 ? `${cold ? 'snow' : 'rain or snow'} chance up to ${Math.round(wet)}%` : null,
  ].filter(Boolean).join(' · ');
  // How many sources the day's counts are out of, and why it can differ from another day's (round 8: Thu's pages said
  // "6 of 7" where Tue / Wed said "of 6"): T plans each day on the forecasts that reach it.
  const of = sky?.slots?.length ? Math.max(...sky.slots.map(x => x.of ?? 0)) : 0;
  const models = rows.reduce((m, r) => { const x = middleOfModels(r); return x?.fromT ? Math.max(m, x.centres ?? 0) : m; }, 0);
  const srcLine = of > 0 ? sourcesLine(of, models || null) : null;
  // what "sources unsure" means, once, where the day's words use it (round 12, T16)
  const means = parts.some(x => x.includes(UNSURE_WORDS)) ? UNSURE_MEANS : null;
  return (
    <View style={styles.tCard} accessibilityLabel={`Day weather. ${line}. ${parts.join('. ')}${camLine ? `. ${camLine}` : ''}${srcLine ? `. ${srcLine}` : ''}${means ? ` ${means}` : ''}`}>
      <Text style={styles.label}>DAY WEATHER</Text>
      {line ? <Text style={styles.tLine}>{line}</Text> : null}
      {parts.length ? <Text style={styles.tSky}>{parts.join(' · ')}</Text> : null}
      {camLine ? <Text style={[styles.tSky, styles.tCam]}>{camLine}</Text> : null}
      {srcLine ? <Text style={styles.tSky}>{srcLine}</Text> : null}
      {means ? <Text style={styles.tSky}>{means}</Text> : null}
    </View>
  );
}

function Metric({ icon, value, sub }: { icon: any; value: string; sub: string }) {
  return (
    <View style={styles.metric}>
      <Ionicons name={icon} size={12} color={colors.textTertiary} />
      <Text style={styles.metricValue}>{value}</Text>
      <Text style={styles.metricSub}>{sub}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  tCard: { gap: 3, paddingTop: 6, borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border },
  tLine: { fontSize: 13, color: colors.textPrimary },
  tSky: { fontSize: 12, color: colors.textSecondary, lineHeight: 17 },
  tCam: { color: '#e0b34a', fontWeight: '600' },
  card: {
    backgroundColor: colors.surface,
    paddingVertical: spacing.sm,
    paddingHorizontal: spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
  headerRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  updatedText: { color: colors.textTertiary, fontSize: 10, letterSpacing: 0.4, marginTop: 2 },
  label: { ...typography.labelMedium, color: colors.textTertiary },
  headerRight: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  flag: {
    flexDirection: 'row', alignItems: 'center', gap: 3,
    borderWidth: 1, borderRadius: radius.sm,
    paddingHorizontal: 5, paddingVertical: 2,
  },
  flagPreview: { borderColor: colors.signalWarning },
  flagReal: { borderColor: colors.signalOk },
  flagText: { fontSize: 8, fontWeight: '700', letterSpacing: 0.8 },
  btn: {
    borderWidth: StyleSheet.hairlineWidth, borderColor: colors.border, borderRadius: radius.sm,
    paddingHorizontal: spacing.sm, paddingVertical: spacing.xs, minWidth: 32, alignItems: 'center',
  },
  headline: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm, marginTop: spacing.sm },
  range: { fontFamily: 'Georgia', fontSize: 22, fontWeight: '400', color: colors.textPrimary },
  summary: { ...typography.bodySmall, color: colors.textSecondary, flex: 1 },
  metrics: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.lg, marginTop: spacing.sm },
  metric: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  metricValue: { fontSize: 12, fontWeight: '600', color: colors.textPrimary },
  metricSub: { fontSize: 10, color: colors.textTertiary },
  muted: { ...typography.bodySmall, color: colors.textTertiary, marginTop: spacing.sm },
  vBadge: {
    flexDirection: 'row', alignItems: 'center', gap: 3,
    borderWidth: 1, borderRadius: radius.sm, paddingHorizontal: 5, paddingVertical: 2,
  },
  verifyList: {
    marginTop: spacing.sm, paddingTop: spacing.sm,
    borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border, gap: 4,
  },
  verifyHint: { fontSize: 10, color: colors.textTertiary, fontStyle: 'italic', marginBottom: 2 },
  verifyItem: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  verifyItemLabel: { fontSize: 11, color: colors.textSecondary, flex: 1, fontVariant: ['tabular-nums'] },
  verifyItemCoord: { fontSize: 10, color: colors.textTertiary, fontVariant: ['tabular-nums'] },
});
