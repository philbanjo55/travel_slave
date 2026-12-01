import React, { useEffect, useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { colors, spacing, radius } from '../theme';
import {
  WeatherRow, fetchLatestWeatherForStop, conditionsText, tempText, windDir, kmhToMph, clockFromISO,
  readScore, forecastConfidence, updatedAgoText, buildSourceComparison,
} from '../services/weather';
import StopWeatherCard from './StopWeatherCard';

// The stop page's weather, small and always showing (Phil, 29 Nov 2026: "redesign the weather per stop card, and make it
// always there so I don't have to click for it, but smaller"; "I still wanna see the stars, and ... see the old view stuff
// we don't see on the collapsed view if I click in"; "Keep last updated time too"). Temperature and sky at the stop's
// time, the stars, a strip of cloud for the hours around it, one row of numbers, how far out / how many models / when
// updated; More opens the full card underneath (chips, sources, verify, every number), Less folds it.

type Hours = { h: number; cloud: number | null; low: number | null }[];
const hourCache = new Map<string, Hours | null>();

// The hours around the stop's time from the same forecast point the stored row came from (provenance); no signal = no strip.
async function hoursAround(row: WeatherRow): Promise<Hours | null> {
  const prov = (row as any).raw?.provenance;
  if (!prov || prov.source_lat == null || prov.source_lng == null || !prov.forecast_date) return null;
  const key = `${prov.source_lat},${prov.source_lng},${prov.forecast_date}`;
  if (hourCache.has(key)) return hourCache.get(key)!;
  try {
    const url = `https://api.open-meteo.com/v1/forecast?latitude=${prov.source_lat}&longitude=${prov.source_lng}`
      + `&hourly=cloud_cover,cloud_cover_low&timezone=auto&start_date=${prov.forecast_date}&end_date=${prov.forecast_date}`;
    const j = await (await fetch(url)).json();
    const t: string[] = j?.hourly?.time ?? [];
    const out: Hours = t.map((s, i) => ({ h: Number(s.slice(11, 13)), cloud: j.hourly.cloud_cover?.[i] ?? null, low: j.hourly.cloud_cover_low?.[i] ?? null }));
    hourCache.set(key, out.length ? out : null);
    return out.length ? out : null;
  } catch { return null; }
}

const hourText = (h: number) => (h === 0 ? '12 AM' : h < 12 ? `${h} AM` : h === 12 ? '12 PM' : `${h - 12} PM`);
const shortHour = (h: number) => (h === 0 ? '12' : h <= 12 ? `${h}` : `${h - 12}`);
const sunShort = (iso: string | null) => clockFromISO(iso).replace(/\s?[AP]M$/i, '');

// skyText (1 Dec 2026): what T's own weather sources say about the peaks at this time ("5 of 6 say peaks hidden"). When it
// is there it replaces the one-source weather word and the star rating: Phil's card read "mainly clear" and EXCELLENT
// beside T's 38% (the word was one source's, and the stars judge rain and wind, not whether the peaks show).
export default function StopWeatherCompact({ stopId, shotType, dayDate, weather, timeLabel, skyText }: {
  stopId: string; shotType?: string | null; dayDate?: string | null; weather?: WeatherRow | null; timeLabel?: string | null;
  skyText?: string | null;
}) {
  const [row, setRow] = useState<WeatherRow | null>(weather ?? null);
  const [open, setOpen] = useState(false);
  const [hours, setHours] = useState<Hours | null>(null);
  // The page's copy of the weather can be the phone's saved one (Phil's card read "Updated 11h ago" while the server had a
  // pull 5 h old): show it at once, then the newest stored row when that is newer.
  useEffect(() => {
    let alive = true;
    if (weather !== undefined) setRow(weather ?? null);
    fetchLatestWeatherForStop(stopId)
      .then(r => { if (alive && r) setRow(cur => (!cur || (r.fetched_at ?? '') > (cur.fetched_at ?? '') ? r : cur)); })
      .catch(() => {});
    return () => { alive = false; };
  }, [stopId, weather]);
  useEffect(() => {
    let alive = true;
    if (row) hoursAround(row).then(h => { if (alive) setHours(h); });
    return () => { alive = false; };
  }, [row]);
  if (!row || row.temperature_c == null) return null;

  const score = skyText ? null : readScore(shotType ?? null, row);
  const words = skyText ? skyText.charAt(0).toUpperCase() + skyText.slice(1) : conditionsText(row.weather_code);
  const cmp = buildSourceComparison(row);
  const conf = forecastConfidence(dayDate);
  const models = cmp.sources.filter(s => s.present).length;
  const vote = cmp.voteShootable != null && cmp.voteCentres != null ? `${cmp.voteShootable} of ${cmp.voteCentres} shootable` : null;
  const reason = score?.reason || undefined;
  const at = (row as any).raw?.provenance?.matched_time_local as string | undefined;
  const hourNow = at ? Number(at.slice(11, 13)) : (row as any).raw?.local_hour ?? null;
  const strip = hours && hourNow != null ? hours.filter(x => x.h >= hourNow - 3 && x.h <= hourNow + 3) : null;
  const wind = row.wind_speed_kmh != null ? `${Math.round(kmhToMph(row.wind_speed_kmh))}${row.wind_direction_deg != null ? ` ${windDir(row.wind_direction_deg)}` : ''}` : '—';
  const pctT = (v: number | null | undefined) => (v == null ? '—' : `${Math.round(v)}%`);
  const rise = (row as any).raw?.sunrise ?? row.sunrise, set = (row as any).raw?.sunset ?? row.sunset;
  const updated = updatedAgoText(row.fetched_at);
  const foot = [conf ? `Forecast ${conf.daysOut === 0 ? 'today' : `${conf.daysOut} day${conf.daysOut === 1 ? '' : 's'} out`}` : null,
    models > 1 ? `${models} models` : null, updated ? `updated ${updated.replace(/^Updated /i, '')}` : null].filter(Boolean).join(' · ');

  return (
    <View style={st.card}>
      <TouchableOpacity onPress={() => setOpen(o => !o)} activeOpacity={0.8} accessibilityRole="button"
        accessibilityState={{ expanded: open }}
        accessibilityLabel={`Weather${timeLabel ? ` at ${timeLabel}` : ''}: ${tempText(row.temperature_c)}, ${words}${score ? `, ${score.label}` : ''}. ${open ? 'Show less' : 'Show more'}`}>
        <View style={st.r1}>
          <Text style={st.temp}>{tempText(row.temperature_c)}</Text>
          <Text style={st.cond} numberOfLines={1}>{words}{timeLabel ? ` at ${timeLabel}` : ''}</Text>
        </View>
        {score ? (
          <View style={st.rate}>
            <View style={st.stars}>
              {[0, 1, 2, 3].map(i => (
                <Ionicons key={i} name={i < score.stars ? 'star' : 'star-outline'} size={12}
                  color={i < score.stars ? colors.textPrimary : colors.textSecondary} />
              ))}
            </View>
            <Text style={st.rateText} numberOfLines={1}>
              <Text style={st.rateLabel}>{(score.label ?? '').toUpperCase()}</Text>
              {reason ? ` · ${reason}` : ''}{vote ? <Text style={st.dim}>{` · ${vote}`}</Text> : null}
            </Text>
          </View>
        ) : null}
        {strip && strip.length ? (
          <View style={st.hours} accessibilityLabel={`Cloud by hour: ${strip.map(x => `${hourText(x.h)} ${pctT(x.cloud)}`).join(', ')}`}>
            {strip.map(x => {
              const c = x.cloud ?? 50;
              const shade = Math.round(26 + (c / 100) * 70);   // clear = dark, cloudy = light grey
              const on = x.h === hourNow;
              return (
                <View key={x.h} style={st.hr}>
                  <View style={[st.hrBar, { backgroundColor: `rgb(${shade},${shade},${shade})` }, on && st.hrOn]} />
                  <Text style={[st.hrText, on && st.hrTextOn]}>{x === strip[0] ? hourText(x.h) : shortHour(x.h)}</Text>
                </View>
              );
            })}
          </View>
        ) : null}
        <View style={st.nums}>
          <Num k="Cloud" v={pctT(row.cloud_cover_pct)} />
          <Num k="Low" v={pctT(row.cloud_cover_low_pct)} />
          <Num k="Rain" v={pctT(row.precip_probability_pct)} />
          <Num k="Wind" v={wind} />
          <Num k="Sun" v={rise && set ? `${sunShort(rise)}–${sunShort(set)}` : '—'} />
        </View>
        <View style={st.foot}>
          <Text style={st.footText} numberOfLines={1}>{foot}</Text>
          <Text style={st.more}>{open ? 'Less ▴' : 'More ▾'}</Text>
        </View>
      </TouchableOpacity>
      {open ? <View style={st.full}><StopWeatherCard stopId={stopId} shotType={shotType} dayDate={dayDate} weather={row} hideHeadline /></View> : null}
    </View>
  );
}

function Num({ k, v }: { k: string; v: string }) {
  return (
    <View style={st.num}>
      <Text style={st.numK}>{k}</Text>
      <Text style={st.numV} numberOfLines={1}>{v}</Text>
    </View>
  );
}

const st = StyleSheet.create({
  card: { marginHorizontal: spacing.xl, marginTop: spacing.sm, backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border,
          borderRadius: radius.md, paddingHorizontal: 14, paddingVertical: 12 },
  r1: { flexDirection: 'row', alignItems: 'baseline', gap: 10 },
  temp: { fontSize: 24, color: colors.textPrimary },
  cond: { fontSize: 14, color: '#dddddd', flexShrink: 1 },
  rate: { flexDirection: 'row', alignItems: 'center', gap: 6, marginTop: 6 },
  stars: { flexDirection: 'row', gap: 1 },
  rateText: { fontSize: 13, color: '#aaaaaa', flexShrink: 1 },
  rateLabel: { color: colors.textPrimary, fontWeight: '700', letterSpacing: 1 },
  dim: { color: '#777777' },
  hours: { flexDirection: 'row', gap: 4, marginTop: 10 },
  hr: { flex: 1, alignItems: 'center' },
  hrBar: { alignSelf: 'stretch', height: 14, borderRadius: 3 },
  hrOn: { borderWidth: 1, borderColor: colors.signalOk },
  hrText: { fontSize: 10, color: '#777777', marginTop: 3 },
  hrTextOn: { color: colors.textPrimary, fontWeight: '700' },
  nums: { flexDirection: 'row', justifyContent: 'space-between', marginTop: 10, gap: 6 },
  num: { flexShrink: 1 },
  numK: { fontSize: 12, color: colors.textSecondary },
  numV: { fontSize: 15, color: colors.textPrimary, fontWeight: '500', marginTop: 1 },
  foot: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginTop: 10, gap: 8 },
  footText: { fontSize: 11, color: '#666666', flexShrink: 1 },
  more: { fontSize: 12, color: colors.signalOk, fontWeight: '600' },
  full: { marginTop: 10, marginHorizontal: -spacing.xl, borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border, paddingTop: 4 },
});
