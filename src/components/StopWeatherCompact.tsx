import React, { useEffect, useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { colors, spacing, radius } from '../theme';
import {
  WeatherRow, fetchLatestWeatherForStop, conditionsText, tempText, windDir, kmhToMph, clockFromISO,
  readScore, forecastConfidence, stopWeatherAge, buildSourceComparison, middleOfModels, forecastLocalDate,
} from '../services/weather';
import { DaySky, dateAt, labelMinutes, tzMinutes } from '../services/planner';
import { cloudHigh, rainChanceOf, skyHours, tempCOf, weatherAgesLine, windKmhOf, windDegOf } from '../services/stopPagePure';
import { dayEvents, dayStartMs, fmtMinute } from '../utils/sunEngine';
import StopWeatherCard from './StopWeatherCard';
import { sourcesLine } from '../services/plannerWords';

// T's peaks-out chance averaged per local hour (stopPagePure.skyHours, trip time).
export const skyByHour = (sky: DaySky | null | undefined, tz?: string) => skyHours(sky?.slots, t => tzMinutes(t, tz));

// Sunrise / sunset with the same sun maths and the same rounding as Sun & Moon (sunEngine.dayEvents), so the card and
// the slider can't read 7:34 and 7:35 for one sunrise (walk-through S18). Open-Meteo's own times are cut to the minute.
export function sunTimes(at: { lat: number; lng: number } | null | undefined, date: string | null | undefined, utcOffsetMin: number | null | undefined) {
  if (!at || !date || utcOffsetMin == null || !/^\d{4}-\d{2}-\d{2}$/.test(date)) return null;
  const ev = dayEvents(at, dayStartMs(date, utcOffsetMin));
  return ev.rise != null && ev.set != null ? { rise: ev.rise, set: ev.set } : null;
}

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
// sky (1 Dec 2026, walk-through S1 / S2 / S14): T's own day sky. With it the hour strip is T's peaks-out chance by hour
// (one source for the words, the strip and T's number), and the full card under More drops its own verdict.
// fromT: T plans this trip, so its sources give the verdict even when they have no reading at this hour (a 6:25 AM
// stop before the first daylight slot showed one model's "Light snow" and "POOR · After dark": walk-through S1).
// skyAtLabel (round 5): when the words are for another moment than the stop's start (a long stay's best moment), what
// follows "at" in the headline ("9:00 AM, best of your stay"); else the stop's time.
// skyLine (round 11): the whole sky line when the page has written it (a long stay's best moment, stopPagePure
// staySkyLine); it then replaces "<words> at <time>".
// numbersFrom (7 Dec 2026, F1): the stop page shows a day this place has no row on (a T visit there); the numbers row is
// then the nearest stop's forecast of that day, named in the foot ("Numbers: Oxbow Bend's forecast, 9:00 AM").
export default function StopWeatherCompact({ stopId, shotType, dayDate, weather, timeLabel, skyText, skyAtLabel, skyLine, sky, tz, sunAt, fromT: fromTIn, numbersFrom, numbersAt }: {
  stopId: string; shotType?: string | null; dayDate?: string | null; weather?: WeatherRow | null; timeLabel?: string | null;
  skyText?: string | null; skyAtLabel?: string | null; skyLine?: string | null; sky?: DaySky | null; tz?: string; sunAt?: { lat: number; lng: number } | null; fromT?: boolean;
  numbersFrom?: string | null;
  // numbersAt (24 Dec 2026): the borrowed numbers are for another time than the page's; printed beside the temperature
  numbersAt?: string | null;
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
    // with T's sky the strip is T's (one source with the words); the one-model cloud strip only without it
    if (row && !skyText && !fromTIn) hoursAround(row).then(h => { if (alive) setHours(h); });
    return () => { alive = false; };
  }, [row, !!skyText, !!fromTIn]);
  if (!row || row.temperature_c == null) return null;

  const fromT = fromTIn ?? !!skyText;
  const score = fromT ? null : readScore(shotType ?? null, row);
  const words = skyText ? skyText.charAt(0).toUpperCase() + skyText.slice(1) : fromT ? 'No sky reading' : conditionsText(row.weather_code);
  const cmp = buildSourceComparison(row);
  const conf = forecastConfidence(dayDate, dateAt(tz));
  const mid = middleOfModels(row);
  const vote = cmp.voteShootable != null && cmp.voteCentres != null ? `${cmp.voteShootable} of ${cmp.voteCentres} shootable` : null;
  const reason = score?.reason || undefined;
  const at = (row as any).raw?.provenance?.matched_time_local as string | undefined;
  // the stop's own hour (9:30 AM is the 9 o'clock block), not the forecast hour it was matched to (10)
  const stopMin = labelMinutes(timeLabel);
  const hourNow = stopMin != null ? Math.floor(stopMin / 60) : at ? Number(at.slice(11, 13)) : (row as any).raw?.local_hour ?? null;
  const tSky = fromT && sky ? skyByHour(sky, tz) : null;
  const tStrip = tSky && tSky.size && hourNow != null
    ? Array.from({ length: 7 }, (_, k) => hourNow - 3 + k).filter(h => h >= 0 && h <= 23).map(h => ({ h, out: tSky.get(h) ?? null })) : null;
  const strip = !tStrip && hours && hourNow != null ? hours.filter(x => x.h >= hourNow - 3 && x.h <= hourNow + 3) : null;
  // temperature and wind: the middle of T's own sources, as every other number on the card (parity Q-01 / Q-13)
  const tempC = tempCOf(row), windK = windKmhOf(row), windD = windDegOf(row);
  const wind = windK != null ? `${Math.round(kmhToMph(windK))} mph${windD != null ? ` ${windDir(windD)}` : ''}` : '—';
  const pctT = (v: number | null | undefined) => (v == null ? '—' : `${Math.round(v)}%`);
  // A sky full of HIGH cloud with little low cloud (round 10, S2: Jenny Lake "All 6 say peaks out" above "Cloud 96% · Low
  // cloud 39%", the layers 100% high / 22% low): the peaks can be out under it, so the number says it is high cloud.
  const cloudV = mid?.cloud ?? row.cloud_cover_pct;
  const lowV = mid ? mid.low : row.cloud_cover_low_pct;
  const highCloud = cloudHigh(cloudV, lowV, mid?.fromT ? mid.high : row.cloud_cover_high_pct);
  const offMin = (row as any).raw?.provenance?.utc_offset_seconds != null ? Math.round((row as any).raw.provenance.utc_offset_seconds / 60) : null;
  const sun = sunTimes(sunAt, forecastLocalDate(row) ?? dayDate, offMin);
  const rise = (row as any).raw?.sunrise ?? row.sunrise, set = (row as any).raw?.sunset ?? row.sunset;
  const sunText = sun ? `${fmtMinute(sun.rise).replace(/\s?[AP]M$/, '')}–${fmtMinute(sun.set).replace(/\s?[AP]M$/, '')}`
    : rise && set ? `${sunShort(rise)}–${sunShort(set)}` : '—';
  // Sweep 2 (#10, B-6): the foot said "stop weather 47m old" while the peaks words above came from T's forecast, 8 h
  // older. On a trip T plans, each part says where it is from and its age: "Peaks: T's forecast, 8 h old · numbers: 47 min old".
  const updated = fromT && sky?.made ? weatherAgesLine(sky.made, row.fetched_at, Date.now()) : stopWeatherAge(row.fetched_at);
  const foot = [conf ? `Forecast ${conf.daysOut === 0 ? 'today' : `${conf.daysOut} day${conf.daysOut === 1 ? '' : 's'} out`}` : null,
    updated, numbersFrom ? `Numbers: ${numbersFrom}` : null].filter(Boolean).join(' · ');
  const outShade = (v: number | null) => (v == null ? '#1a1a1a' : `rgba(90,170,122,${(0.12 + 0.88 * Math.max(0, Math.min(100, v)) / 100).toFixed(2)})`);

  return (
    <View style={st.card}>
      <TouchableOpacity onPress={() => setOpen(o => !o)} activeOpacity={0.8} accessibilityRole="button"
        accessibilityState={{ expanded: open }}
        accessibilityLabel={`Weather${timeLabel ? ` at ${timeLabel}` : ''}: ${tempText(tempC)}${numbersAt ? ` at ${numbersAt}` : ''}, ${skyLine ?? `${words}${skyAtLabel ? ` at ${skyAtLabel}` : ''}`}${score ? `, ${score.label}` : ''}. ${open ? 'Show less' : 'Show more'}`}>
        <View style={st.r1}>
          <View>
            <Text style={st.temp}>{tempText(tempC)}</Text>
            {/* the temperature is the stop's own hour; the line beside it may be another moment of the stay (sweep 2, B-4) */}
            {numbersAt ? <Text style={st.tempAt}>at {numbersAt}</Text> : skyLine && timeLabel ? <Text style={st.tempAt}>at {timeLabel}</Text> : null}
          </View>
          <Text style={st.cond} numberOfLines={2}>{skyLine ?? `${words}${skyAtLabel ? ` at ${skyAtLabel}` : timeLabel ? ` at ${timeLabel}` : ''}`}</Text>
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
        {tStrip && tStrip.length ? (
          <View style={st.hoursWrap}>
            <Text style={st.hoursCap}>Chance the peaks are out, by hour</Text>
            <View style={st.hours} accessibilityLabel={`Chance the peaks are out by hour: ${tStrip.map(x => `${hourText(x.h)} ${x.out == null || (!!sun && ((x.h + 1) * 60 <= sun.rise || x.h * 60 >= sun.set)) ? 'dark' : `${Math.round(x.out)}%`}`).join(', ')}`}>
              {tStrip.map((x, i) => {
                const on = x.h === hourNow;
                // each hour's number over its bar (look-around #8: shaded bars only); an hour wholly before sunrise or
                // after sunset stays blank
                const darkH = !!sun && ((x.h + 1) * 60 <= sun.rise || x.h * 60 >= sun.set);
                const pctH = x.out != null && !darkH ? `${Math.round(x.out)}%` : '';
                return (
                  <View key={x.h} style={st.hr}>
                    <Text style={[st.hrPct, on && st.hrTextOn]} numberOfLines={1} adjustsFontSizeToFit minimumFontScale={0.7}>{pctH}</Text>
                    <View style={[st.hrBar, { backgroundColor: outShade(x.out) }, on && st.hrOn]} />
                    <Text style={[st.hrText, on && st.hrTextOn]}>{i === 0 ? hourText(x.h) : shortHour(x.h)}</Text>
                  </View>
                );
              })}
            </View>
          </View>
        ) : strip && strip.length ? (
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
          {/* "high" on a small line of its own (round 15, N7-7: "90% high" squeezed the row to "Wind 3 mph …", "Sun 7:39–4:…") */}
          <Num k="Cloud" v={pctT(cloudV)} sub={cloudV != null && highCloud ? 'high cloud' : null} />
          <Num k="Low cloud" v={pctT(mid ? mid.low : row.cloud_cover_low_pct)} />
          <Num k="Rain chance" v={pctT(rainChanceOf(row))} />
          <Num k="Wind" v={wind} />
          <Num k="Sun" v={sunText} />
        </View>
        <View style={st.foot}>
          <Text style={st.footText} numberOfLines={3}>{foot}</Text>
          <Text style={st.more}>{open ? 'Less ▴' : 'More ▾'}</Text>
        </View>
      </TouchableOpacity>
      {/* how many sources the count is out of and why it can differ by day (round 13, N5-7), once, under More */}
      {open && fromT && sky?.slots?.length ? <Text style={st.footText} accessibilityLabel={sourcesLine(Math.max(...sky.slots.map(x => x.of ?? 0)))}>{sourcesLine(Math.max(...sky.slots.map(x => x.of ?? 0)))}</Text> : null}
      {open ? <View style={st.full}><StopWeatherCard stopId={stopId} shotType={shotType} dayDate={dayDate} weather={row} hideHeadline fromT={fromT} timeLabel={timeLabel} sunAt={sunAt} tz={tz} /></View> : null}
    </View>
  );
}

// One number of the row: never cut with "…" (round 15, N7-7): a value too wide for its column is drawn smaller.
function Num({ k, v, sub }: { k: string; v: string; sub?: string | null }) {
  return (
    <View style={st.num}>
      <Text style={st.numK} numberOfLines={1} adjustsFontSizeToFit minimumFontScale={0.7}>{k}</Text>
      <Text style={st.numV} numberOfLines={1} adjustsFontSizeToFit minimumFontScale={0.7}>{v}</Text>
      {sub ? <Text style={st.numS} numberOfLines={1}>{sub}</Text> : null}
    </View>
  );
}

const st = StyleSheet.create({
  card: { marginHorizontal: spacing.xl, marginTop: spacing.sm, backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border,
          borderRadius: radius.md, paddingHorizontal: 14, paddingVertical: 12 },
  r1: { flexDirection: 'row', alignItems: 'baseline', gap: 10 },
  temp: { fontSize: 24, color: colors.textPrimary },
  tempAt: { fontSize: 10, color: colors.textSecondary, marginTop: -2 },
  cond: { fontSize: 14, color: '#dddddd', flexShrink: 1 },
  rate: { flexDirection: 'row', alignItems: 'center', gap: 6, marginTop: 6 },
  stars: { flexDirection: 'row', gap: 1 },
  rateText: { fontSize: 13, color: '#aaaaaa', flexShrink: 1 },
  rateLabel: { color: colors.textPrimary, fontWeight: '700', letterSpacing: 1 },
  dim: { color: '#777777' },
  hours: { flexDirection: 'row', gap: 4, marginTop: 10 },
  hoursWrap: { marginTop: 10 },
  hoursCap: { fontSize: 11, color: colors.textSecondary, marginBottom: -4 },
  hr: { flex: 1, alignItems: 'center' },
  hrBar: { alignSelf: 'stretch', height: 14, borderRadius: 3 },
  hrOn: { borderWidth: 1, borderColor: colors.signalOk },
  hrText: { fontSize: 10, color: '#777777', marginTop: 3 },
  hrPct: { fontSize: 10, color: '#aaaaaa', marginBottom: 2, minHeight: 13 },
  hrTextOn: { color: colors.textPrimary, fontWeight: '700' },
  nums: { flexDirection: 'row', justifyContent: 'space-between', marginTop: 10, gap: 6 },
  num: { flexShrink: 1 },
  numK: { fontSize: 12, color: colors.textSecondary },
  numV: { fontSize: 15, color: colors.textPrimary, fontWeight: '500', marginTop: 1 },
  numS: { fontSize: 10, color: colors.textSecondary, marginTop: 1 },
  foot: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginTop: 10, gap: 8 },
  footText: { fontSize: 11, color: '#666666', flexShrink: 1 },
  more: { fontSize: 12, color: colors.signalOk, fontWeight: '600' },
  full: { marginTop: 10, marginHorizontal: -spacing.xl, borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border, paddingTop: 4 },
});
