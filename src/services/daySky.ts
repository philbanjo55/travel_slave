// The day weather's Morning / Afternoon words (pure: tools/day_number/round10_test.ts).
import { peaksWords } from './plannerWords';

// "Morning: 5 of 6 say peaks hidden · 41%", "Afternoon: 4 of 6 say peaks out · 62%", from T's sources per 15 minutes (t_day_sky).
// One rule and one source with the cards (round 10, T10: Thu's "Afternoon: 6 of 7 say peaks hidden" sat over 12:00 PM and
// 12:45 PM cards reading "sources split on the peaks · 40%": the summary averaged every afternoon slot, night ones too,
// against the slots' own chance, while each card reads the count at its time against the number it shows). A part of the
// day that has cards is read off those cards: the count at each card's time, beside the CHANCE the card shows, through the
// same words (peaksWords). A part without cards reads its daylight slots only.
export type SkyCard = { at: number; pct: number };
export function skyParts(sky: { slots: { t: string; out: number; n: number; of: number }[] } | null | undefined, tz?: string | null,
  opts: { cards?: SkyCard[] | null; lit?: ((iso: string) => boolean) | null } = {}): string[] {
  if (!sky?.slots?.length) return [];
  const hourOf = (iso: string) => {
    try { return Number(new Intl.DateTimeFormat('en-US', { timeZone: tz || undefined, hour: 'numeric', hourCycle: 'h23' }).format(new Date(iso))); }
    catch { return new Date(iso).getHours(); }
  };
  const lit = opts.lit ?? null;
  const day = sky.slots.filter(x => !lit || lit(x.t));
  const am = (iso: string) => hourOf(iso) < 12;
  const nearest = (ms: number) => {
    let best: (typeof sky.slots)[number] | null = null, gap = 31 * 60_000;
    for (const x of sky.slots) { const d = Math.abs(Date.parse(x.t) - ms); if (d < gap) { gap = d; best = x; } }
    return best;
  };
  const out: string[] = [];
  for (const [name, isAm] of [['Morning', true], ['Afternoon', false]] as const) {
    const cs = (opts.cards ?? []).filter(c => Number.isFinite(c.at) && am(new Date(c.at).toISOString()) === isAm)
      .map(c => ({ c, sl: nearest(c.at) })).filter(x => x.sl);
    let n: number, of: number, pct: number;
    if (cs.length) {
      of = Math.max(...cs.map(x => x.sl!.of));
      n = Math.round(cs.reduce((t, x) => t + x.sl!.n, 0) / cs.length);
      pct = Math.round(cs.reduce((t, x) => t + x.c.pct, 0) / cs.length);
    } else {
      const sl = day.filter(x => am(x.t) === isAm);
      if (!sl.length) continue;
      of = Math.max(...sl.map(x => x.of));
      n = Math.round(sl.reduce((t, x) => t + x.n, 0) / sl.length);
      pct = Math.round(sl.reduce((t, x) => t + x.out, 0) / sl.length);
    }
    // the count's words agree with the chance beside them, else "sources split" / "sources unsure" (peaksWords); the chance
    // itself follows the words (look-around #9, 5 Dec 2026: it was worked out and dropped): "Morning: 5 of 6 say peaks hidden · 41%"
    out.push(`${name}: ${peaksWords(n, of, pct)} · ${pct}%`);
  }
  return out;
}
