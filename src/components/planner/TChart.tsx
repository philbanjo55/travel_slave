import React, { useMemo, useRef, useState } from 'react';
import { View, Text, StyleSheet, LayoutChangeEvent, PanResponder } from 'react-native';
import { colors } from '../../theme';
import { minutesLabel, tzMinutes } from '../../services/planner';
import { TSlot, bestWindow } from '../../services/tCurve';
import { peaksOutIn } from '../../services/plannerWords';

// Charts for the planner look round 2 (Phil, 28 Nov 2026; mockup https://claude.ai/artifact/5o13SQdCPoAyhJzDwwez9P), drawn
// with plain Views (no SVG package in the app): an area (thin columns) under a line (short rotated bars), the GOOD line
// at 60, the best window shaded with a dot, your time as a white line, and touch-and-drag for the exact numbers.

const GREEN = colors.signalOk;
const H = 128, L = 6, R = 6, T = 16, B = 18;
const LAB_H = 11, LAB_ROW = 14;

type Pt = { x: number; y: number };
function Segment({ a, b, color, width = 2 }: { a: Pt; b: Pt; color: string; width?: number }) {
  const dx = b.x - a.x, dy = b.y - a.y, len = Math.sqrt(dx * dx + dy * dy);
  if (len < 0.5) return null;
  return <View pointerEvents="none" style={{ position: 'absolute', left: (a.x + b.x) / 2 - len / 2, top: (a.y + b.y) / 2 - width / 2, width: len + 0.5, height: width,
    backgroundColor: color, borderRadius: width / 2, transform: [{ rotate: `${Math.atan2(dy, dx)}rad` }] }} />;
}
function Dashes({ x0, x1, y, color, dash = 3, gap = 4, h = 1 }: { x0: number; x1: number; y: number; color: string; dash?: number; gap?: number; h?: number }) {
  const out: React.ReactNode[] = [];
  for (let x = x0; x < x1; x += dash + gap) out.push(<View key={x} pointerEvents="none" style={{ position: 'absolute', left: x, top: y, width: Math.min(dash, x1 - x), height: h, backgroundColor: color }} />);
  return <>{out}</>;
}

// The day's chart. slots null = no forecast that day: `typical` (0-100 per slot, light only) is drawn dotted grey.
export function TDayChart({ slots, typical, tz, youMin, youLabel, tMin, goodAt = 60, nowMin, nowLabel, lit, done }: {
  // A place nailed for the trip (round 15, N5-6: Glacier View's chart still drew a BEST band and the GOOD BET line): the
  // sky's line only, no best time and no bet.
  done?: boolean;
  // The daylight rule for the BEST mark (stopPagePure daylit): never a slot with the sun down (round 8, NEWER-2).
  lit?: ((iso: string) => boolean) | null;
  // Today only: the time where the trip is (a dashed NOW line, the hours before it shaded).
  nowMin?: number | null; nowLabel?: string | null;
  // Where the dashed line sits: 70 when the curve is T's chance (a Good bet from there), 60 for the raw value.
  goodAt?: number;
  slots: TSlot[] | null; typical?: { t: string; pct: number }[] | null; tz?: string; youMin: number | null; youLabel: string | null;
  // When T's plan visits the stop this day (a green line marked T), when that is not your own time.
  tMin?: number | null;
}) {
  const [w, setW] = useState(0);
  const [touch, setTouch] = useState<number | null>(null);
  const onLayout = (e: LayoutChangeEvent) => setW(e.nativeEvent.layout.width);
  // Daylight only (round 12, R4-5: Wed's line climbed past the BEST band after the 4:47 PM sunset, which read as a
  // contradiction): the chart runs from sunrise to sunset at the stop, the hours a shot can be had, so its line, its
  // highest point and the BEST band all end at sunset.
  const sl = slots && lit ? slots.filter(x => lit(x.t)) : slots;
  const ty = typical && lit ? typical.filter(x => lit(x.t)) : typical;
  const data: { t: string; pct: number; good?: number; of?: number }[] = sl ?? ty ?? [];
  const n = data.length;
  const dim = !sl;
  const x = (i: number) => L + (w - L - R) * (n > 1 ? i / (n - 1) : 0.5);
  const y = (v: number) => T + (H - T - B) * (1 - Math.max(0, Math.min(100, v)) / 100);
  const mins = data.map(s => tzMinutes(s.t, tz) ?? 0);
  const best = sl && !done ? bestWindow(sl, lit) : null;
  let you: number | null = null;
  // Sweep 2 (#11, B-8): a visit before the chart's first slot (the chart starts at sunrise: Snake River 7:05 AM, sunrise
  // 7:39) or after its last one had no YOU mark at all. It is pinned to that edge and says why ("YOU 7:05 · before sunrise").
  let youEdge: 'before' | 'after' | null = null;
  if (youMin != null && n) {
    let bi = 0;
    mins.forEach((m, i) => { if (Math.abs(m - youMin) < Math.abs(mins[bi] - youMin)) bi = i; });
    if (Math.abs(mins[bi] - youMin) <= 20) you = bi;
    else if (youMin < mins[0]) { you = 0; youEdge = 'before'; }
    else if (youMin > mins[n - 1]) { you = n - 1; youEdge = 'after'; }
  }
  const edgeWords = youEdge ? (lit ? (youEdge === 'before' ? ' · before sunrise' : ' · after sunset') : youEdge === 'before' ? ' · earlier' : ' · later') : '';
  let tAt: number | null = null;
  if (tMin != null && n) {
    let bi = 0;
    mins.forEach((m, i) => { if (Math.abs(m - tMin) < Math.abs(mins[bi] - tMin)) bi = i; });
    if (Math.abs(mins[bi] - tMin) <= 20 && bi !== you) tAt = bi;
  }
  // NOW: its place between the two slots around it; before the first slot no line, after the last all shaded.
  let nowX: number | null = null, nowAll = false;
  if (nowMin != null && n > 1 && w > 0) {
    if (nowMin >= mins[n - 1]) nowAll = true;
    else if (nowMin > mins[0]) {
      let i = 0;
      while (i < n - 2 && mins[i + 1] <= nowMin) i++;
      const f = mins[i + 1] > mins[i] ? (nowMin - mins[i]) / (mins[i + 1] - mins[i]) : 0;
      nowX = x(i) + (x(i + 1) - x(i)) * Math.max(0, Math.min(1, f));
    }
  }
  // The labels over the chart (BEST, YOU, T, NOW, GOOD BET) each take the first row from the top where they don't touch
  // another (walk-through S15: "BEST" was drawn on top of "YOU 7:15"). Widths are estimated from the text.
  type Lab = { key: string; text: string; x: number; right: boolean; color: string; weight: '700' | '800' };
  const wants: Lab[] = [];
  // Sweep 2 (#9, B-9): the band is the day's best window; the page's "best of your stay" can be another time (Jenny Lake:
  // band 9:00-9:45 AM, stay 10:45 AM-5:15 PM), so the label says whose best it is.
  if (best) wants.push({ key: 'best', text: 'BEST OF DAY', x: x(best[1]) + 3, right: true, color: GREEN, weight: '800' });
  if (you != null) {
    const yt = `YOU${youLabel ? ` ${youLabel}` : ''}${edgeWords}`;
    wants.push({ key: 'you', text: yt, x: x(you), right: youEdge === 'after' || (youEdge !== 'before' && x(you) > w - (yt.length * 6.2 + 10)), color: '#dddddd', weight: '700' });
  }
  if (tAt != null) wants.push({ key: 't', text: 'T', x: x(tAt), right: x(tAt) > w - 40, color: GREEN, weight: '700' });
  if (nowX != null) wants.push({ key: 'now', text: `NOW${nowLabel ? ` ${nowLabel}` : ''}`, x: nowX, right: nowX > w - 80, color: GREEN, weight: '800' });
  const goodTop = y(goodAt) - 13;
  const placed: { l: number; r: number; top: number }[] = [{ l: L + 2, r: L + 2 + (goodAt === 70 ? 82 : 40), top: goodTop }];
  // A label is LAB_H tall (fixed line height, no font padding) and rows are LAB_ROW apart, so two labels in one column
  // never share a pixel (emulator run 2, 1 Dec 2026: rows 12 apart with ~13-high text, "BEST" touched "YOU 9:30").
  // Sweep 2 (#11, B-7): each label is kept inside the chart BEFORE the clash test (it was clamped after it: BEST, right of
  // a best window at the first slot, sat left of the chart, "missed" YOU 7:30, then was pushed onto it: "BEYOU 7:30").
  const labs = wants.map(lb => {
    const wd = lb.text.length * 6.2 + 4;
    const l0 = lb.right ? lb.x - 4 - wd : lb.x + 4;
    const l = Math.max(0, Math.min(l0, Math.max(0, w - wd))), r = l + wd;
    let top = 0;
    for (const t of [0, 1, 2, 3, 4].map(k => k * LAB_ROW)) {
      top = t;
      if (!placed.some(b => b.l < r && l < b.r && Math.abs(b.top - t) < LAB_ROW)) break;
    }
    placed.push({ l, r, top });
    return { ...lb, left: l, top };
  });
  const pick = (px: number) => Math.max(0, Math.min(n - 1, Math.round(((px - L) / Math.max(1, w - L - R)) * (n - 1))));
  const colW = n > 1 ? (w - L - R) / (n - 1) : 4;
  const tip = touch != null && n ? data[touch] : null;
  // Only a sideways drag reads the chart: an up / down swipe that starts on it scrolls the page (the first build took
  // every touch, so the page would not scroll over the chart: emulator run 186).
  const pickRef = useRef(pick); pickRef.current = pick;
  const pan = useMemo(() => PanResponder.create({
    onStartShouldSetPanResponder: () => false,
    onMoveShouldSetPanResponder: (_e, g) => Math.abs(g.dx) > 8 && Math.abs(g.dx) > 1.5 * Math.abs(g.dy),
    onPanResponderGrant: e => setTouch(pickRef.current(e.nativeEvent.locationX)),
    onPanResponderMove: e => setTouch(pickRef.current(e.nativeEvent.locationX)),
    onPanResponderRelease: () => setTouch(null),
    onPanResponderTerminate: () => setTouch(null),
    onPanResponderTerminationRequest: () => true,
  }), []);
  return (
    <View onLayout={onLayout} style={{ height: H }} accessibilityLabel={dim ? 'Typical light only: no forecast for this day yet' : 'How good each 15 minutes is'}>
      {w > 0 && n > 0 ? (
        <>
          {best ? <View pointerEvents="none" style={[s.bestBox, { left: x(best[0]) - 3, width: Math.max(6, x(best[1]) - x(best[0]) + 6) }]} /> : null}
          {done ? null : <Dashes x0={L} x1={w - R} y={y(goodAt)} color="rgba(90,170,122,0.55)" />}
          <View pointerEvents="none" style={[s.base, { top: y(0), left: L, width: w - L - R }]} />
          {dim ? data.map((d, i) => (
            <View key={i} pointerEvents="none" style={{ position: 'absolute', left: x(i) - 1, top: y(d.pct) - 1, width: 2, height: 2, borderRadius: 1, backgroundColor: '#6a6a6a' }} />
          )) : (
            <>
              {data.map((d, i) => (
                <View key={`a${i}`} pointerEvents="none" style={{ position: 'absolute', left: x(i) - colW / 2, top: y(d.pct), width: colW + 0.5, height: Math.max(0, y(0) - y(d.pct)),
                  backgroundColor: 'rgba(90,170,122,0.16)' }} />
              ))}
              {data.slice(1).map((d, i) => <Segment key={`l${i}`} a={{ x: x(i), y: y(data[i].pct) }} b={{ x: x(i + 1), y: y(d.pct) }} color={GREEN} />)}
            </>
          )}
          {nowX != null || nowAll ? (
            <View pointerEvents="none" style={[s.past, { left: L, width: (nowAll ? w - R : nowX!) - L, top: T - 8, height: y(0) - T + 8 }]} />
          ) : null}
          {nowX != null ? (
            <>
              <View pointerEvents="none" style={[s.now, { left: nowX - 0.75, top: T + 14, height: y(0) - T - 14 }]} />
            </>
          ) : null}
          {you != null ? (
            <>
              <View pointerEvents="none" style={[s.you, { left: x(you) - 0.75, top: T - 8, height: y(0) - T + 8 }]} />
            </>
          ) : null}
          {tAt != null ? (
            <>
              <View pointerEvents="none" style={[s.you, { left: x(tAt) - 0.75, top: T + 4, height: y(0) - T - 4, backgroundColor: GREEN }]} />
            </>
          ) : null}
          {best ? (
            <>
              <View pointerEvents="none" style={[s.dot, { left: x(best[0]) - 5, top: y(data[best[0]].pct) - 5 }]} />
            </>
          ) : null}
          {/* drawn over the YOU / T / NOW lines on the card's own background, so no line runs through its words (round 8,
              S15: the YOU and T lines crossed "GOOD BET · 70%" on Moulton's page) */}
          {done ? null : <Text style={[s.goodLab, { top: goodTop }]}>{goodAt === 70 ? 'GOOD BET · 70%' : 'GOOD'}</Text>}
          {labs.map(lb => (
            <Text key={lb.key} pointerEvents="none" numberOfLines={1} style={[s.lab, { left: lb.left, top: lb.top, color: lb.color, fontWeight: lb.weight }]}>{lb.text}</Text>
          ))}
          {mins.map((m, i) => (m % 120 === 0 ? (
            <Text key={`t${i}`} pointerEvents="none" style={[s.tick, { left: x(i) - 12 }]}>{String(((Math.floor(m / 60) + 11) % 12) + 1)}</Text>
          ) : null))}
          {tip ? (
            <>
              <View pointerEvents="none" style={[s.cross, { left: x(touch!) - 0.5, top: T - 8, height: y(0) - T + 8 }]} />
              <View pointerEvents="none" style={[s.tip, x(touch!) > w / 2 ? { right: w - x(touch!) + 6 } : { left: x(touch!) + 6 }, { top: Math.max(0, y(tip.pct) - 30) }]}>
                <Text style={s.tipText}>
                  {minutesLabel(mins[touch!])} · <Text style={s.tipNum}>{tip.pct}%</Text>{goodAt === 70 && !dim ? ' chance' : ''}{tip.of ? ` · ${peaksOutIn(tip.good ?? 0, tip.of, goodAt === 70 && !dim ? tip.pct : null, '')}` : dim ? ' · typical' : ''}
                </Text>
              </View>
            </>
          ) : null}
          <View style={StyleSheet.absoluteFill} {...pan.panHandlers} />
        </>
      ) : null}
    </View>
  );
}

// A tiny curve for a day card or a week tile. values 0-100; null = no forecast (a dotted flat line).
export function MiniCurve({ values, width, height, dim }: { values: number[] | null | undefined; width: number; height: number; dim?: boolean }) {
  if (!values || values.length < 2) {
    return (
      <View style={{ width, height }} pointerEvents="none">
        <Dashes x0={2} x1={width - 2} y={height - 4} color="#4a4a4a" dash={2} gap={3} />
      </View>
    );
  }
  const n = values.length;
  const x = (i: number) => 1 + ((width - 2) * i) / (n - 1);
  const y = (v: number) => height - 1.5 - ((height - 3) * Math.max(0, Math.min(100, v))) / 100;
  const cw = (width - 2) / (n - 1);
  const line = dim ? '#5a6a60' : GREEN;
  return (
    <View style={{ width, height }} pointerEvents="none">
      {values.map((v, i) => (
        <View key={`a${i}`} style={{ position: 'absolute', left: x(i) - cw / 2, top: y(v), width: cw + 0.3, height: Math.max(0, height - 1.5 - y(v)),
          backgroundColor: dim ? 'rgba(90,170,122,0.10)' : 'rgba(90,170,122,0.22)' }} />
      ))}
      {values.slice(1).map((v, i) => <Segment key={`l${i}`} a={{ x: x(i), y: y(values[i]) }} b={{ x: x(i + 1), y: y(v) }} color={line} width={1.5} />)}
    </View>
  );
}

const s = StyleSheet.create({
  bestBox: { position: 'absolute', top: T - 8, height: H - T - B + 8, borderRadius: 4, backgroundColor: 'rgba(90,170,122,0.12)' },
  goodLab: { position: 'absolute', left: L, paddingHorizontal: 2, fontSize: 9, lineHeight: LAB_H, includeFontPadding: false, fontWeight: '700', color: GREEN, backgroundColor: colors.surface, borderRadius: 2, overflow: 'hidden' },
  base: { position: 'absolute', height: 1, backgroundColor: '#2a2a2a' },
  you: { position: 'absolute', width: 1.5, backgroundColor: 'rgba(255,255,255,0.7)' },
  past: { position: 'absolute', backgroundColor: 'rgba(255,255,255,0.05)' },
  now: { position: 'absolute', width: 1.5, backgroundColor: GREEN, opacity: 0.85 },
  lab: { position: 'absolute', fontSize: 9, lineHeight: LAB_H, includeFontPadding: false },
  dot: { position: 'absolute', width: 10, height: 10, borderRadius: 5, backgroundColor: GREEN, borderWidth: 2, borderColor: colors.surface },
  tick: { position: 'absolute', bottom: 0, width: 24, textAlign: 'center', fontSize: 9, color: '#666666' },
  cross: { position: 'absolute', width: 1, backgroundColor: 'rgba(255,255,255,0.4)' },
  tip: { position: 'absolute', backgroundColor: '#1d1d1d', borderWidth: 1, borderColor: '#333333', borderRadius: 8, paddingHorizontal: 8, paddingVertical: 4 },
  tipText: { fontSize: 11, color: colors.textPrimary },
  tipNum: { fontWeight: '700' },
});
