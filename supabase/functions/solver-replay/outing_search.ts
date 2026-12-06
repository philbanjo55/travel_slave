// Outing-day search of the every-place planner (fm1 v3), pulled out of index.ts on 2 Dec 2026 so it can be
// tested on its own (tools/missed_first/outing_search_test.ts: with missed_first off it gives exactly what the
// old inline search gave). index.ts imports it.
//
// Each long place (a once-only outing >= 90 min, plus places protect_long_big / missed_first add) gets a remaining
// trip day or none: depth first over every placement, a day holding at most what its size allows (win), the best
// total of gains wins, a place left out costs 10 (tier_first: 10 x (1 + its tier weight)). A place is left out only
// when no day has room for it, unless leaveAny (a protected place is on the list: any place may then be left out at
// its cost).
//
// missed_first (run config, 2 Dec 2026, Phil: "Go."; lab only): a GOD / S place that was visited and missed must get
// a day ahead of any lower-tier outing on the days it has a fair chance (fair[m][day]). An assignment is refused when
// a missed place m is not on a fair day although one of its fair days could hold it with only the places of a LOWER
// tier than m taken off that day (places of m's tier or higher stay: GOD first). Lower-tier outings may then be left
// out at their cost too (otherwise a place is only left out when no day has room for it, so an earlier lower-tier
// outing in the list that still has room always keeps its day). A missed place with no fair day that can hold it
// changes nothing. If the search finds no assignment that keeps the rule (call cap), the best one found at all is used
// (fallback). Off (mf null, no units, or no fair day) = the old search, call for call.

export type OutingSearchIn = {
  nDays: number;           // remaining trip days (tomorrow = 0)
  dur: number[];           // [place] minutes it needs (durOf)
  tw: number[];            // [place] tier weight (highest of its stops)
  win: number[][];         // [place][day] minutes it could use that day (winOn)
  gain: number[][];        // [place][day] what putting it there is worth (gainT)
  tierFirst: boolean;
  leaveAny: boolean;
  maxCalls?: number;       // default 200000
  mf?: { units: number[]; fair: boolean[][] } | null;
};

export type OutingSearchOut = { assign: number[]; score: number; calls: number; rejected: number; fallback: boolean };

export function outingSearch(o: OutingSearchIn): OutingSearchOut {
  const n = o.dur.length, cap = o.maxCalls ?? 200000;
  const used = new Array(o.nDays).fill(0), assign: number[] = [];
  let bestA: number[] = [], bestS = -Infinity, calls = 0;
  // Only missed places with a fair day that can hold them count: one with none (grey everywhere) changes nothing.
  const act = o.mf ? o.mf.units.filter(m => o.mf!.fair[m].some((f, i) => f && o.win[m][i] >= o.dur[m])) : [];
  const mf = act.length ? { units: act, fair: o.mf!.fair } : null;
  const mfMaxW = mf ? Math.max(...mf.units.map(m => o.tw[m])) : 0;
  let anyA: number[] = [], anyS = -Infinity, rejected = 0;
  // missed_first: is every missed place on a fair day, or kept off all of them only by places of its tier or higher?
  const keepsRule = () => {
    for (const m of mf!.units) {
      const am = assign[m];
      if (am >= 0 && mf!.fair[m][am]) continue;
      for (let i = 0; i < o.nDays; i++) {
        if (!mf!.fair[m][i] || o.win[m][i] < o.dur[m]) continue;
        let hi = 0;
        for (let k = 0; k < n; k++) if (k !== m && assign[k] === i && o.tw[k] >= o.tw[m]) hi += o.dur[k];
        if (hi + o.dur[m] <= o.win[m][i]) return false;
      }
    }
    return true;
  };
  const dfs = (k: number, sc: number) => {
    if (++calls > cap) return;
    if (k === n) {
      if (mf && !keepsRule()) { rejected++; if (sc > anyS) { anyS = sc; anyA = [...assign]; } return; }
      if (sc > bestS) { bestS = sc; bestA = [...assign]; }
      return;
    }
    const d = o.dur[k];
    let any = false;
    for (let i = 0; i < o.nDays; i++) {
      if (used[i] + d > o.win[k][i]) continue;
      used[i] += d; assign.push(i); dfs(k + 1, sc + o.gain[k][i]); assign.pop(); used[i] -= d; any = true;
    }
    if (!any || o.leaveAny || (mf && o.tw[k] < mfMaxW)) { assign.push(-1); dfs(k + 1, sc - (o.tierFirst ? 10 * (1 + o.tw[k]) : 10)); assign.pop(); }
  };
  dfs(0, 0);
  const fallback = !!mf && bestS === -Infinity && anyS > -Infinity;
  return fallback ? { assign: anyA, score: anyS, calls, rejected, fallback } : { assign: bestA, score: bestS, calls, rejected, fallback };
}
