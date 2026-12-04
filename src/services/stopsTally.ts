// The Stops page's rank groups and their counts (pure: tools/sense_sweep2/stops_tally_test.ts).
// todo = not marked and a visit still ahead ("to shoot"); unmarked = not marked and every visit over ("not marked";
// Phil, 3 Dec 2026, sweep 2 C-3: after the trip the Stops page and the old Planner still said "2 to shoot").
import type { ShotStatus } from './planner';

export const RANKS = ['GOD', 'S', 'A', 'B', 'C', 'D'];
export const rankIndex = (t: string) => { const i = RANKS.indexOf(t); return i < 0 ? RANKS.length : i; };

type Tallied = { tier: string; status: ShotStatus; over: boolean };
export type TallyGroup<P extends Tallied> = { tier: string; places: P[]; todo: number; unmarked: number; redo: number; nailed: number };

const statusOrder = (s: ShotStatus) => (s === 'nailed' ? 2 : s === 'got' ? 1 : 0);

// GOD, S, A, B, C, D (any other rank after them); inside a rank: not shot, could do better, nailed.
export function rankGroups<P extends Tallied>(places: P[]): TallyGroup<P>[] {
  const tiers = [...new Set(places.map(p => p.tier))].sort((a, b) => rankIndex(a) - rankIndex(b) || a.localeCompare(b));
  return tiers.map(tier => {
    const ps = places.filter(p => p.tier === tier).sort((a, b) => statusOrder(a.status) - statusOrder(b.status));
    return {
      tier, places: ps,
      todo: ps.filter(p => !p.status && !p.over).length, unmarked: ps.filter(p => !p.status && p.over).length,
      redo: ps.filter(p => p.status === 'got').length, nailed: ps.filter(p => p.status === 'nailed').length,
    };
  });
}

export function tallyText(g: { todo: number; unmarked: number; redo: number; nailed: number }): string {
  return [g.todo ? `${g.todo} to shoot` : null, g.unmarked ? `${g.unmarked} not marked` : null,
          g.redo ? `${g.redo} to redo` : null, g.nailed ? `${g.nailed} nailed` : null].filter(Boolean).join(' · ');
}
