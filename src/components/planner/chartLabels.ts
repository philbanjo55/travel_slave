// Where the stop chart's labels go (BEST OF DAY, YOU, T, NOW over the GOOD BET line): pure, so the rule can be tested
// (tools/sense_sweep2/stop_b_test.ts). Each label takes the first row from the top where it touches no label already
// placed; it is kept inside the chart's width BEFORE that test (sweep 2 #11, B-7: it was clamped after it, so "BEST" placed
// left of the chart missed "YOU 7:30" in the test and was then drawn on top of it: "BEYOU 7:30").
export type LabelWant = { key: string; text: string; x: number; right: boolean };
export type Box = { l: number; r: number; top: number };
export const LAB_ROW = 14;
export const labelWidth = (text: string) => text.length * 6.2 + 4;
export function placeLabels<T extends LabelWant>(wants: T[], width: number, taken: Box[], rows = 5): (T & { left: number; top: number })[] {
  const placed = [...taken];
  return wants.map(lb => {
    const wd = labelWidth(lb.text);
    const l0 = lb.right ? lb.x - 4 - wd : lb.x + 4;
    const l = Math.max(0, Math.min(l0, Math.max(0, width - wd))), r = l + wd;
    let top = 0;
    for (let k = 0; k < rows; k++) {
      top = k * LAB_ROW;
      if (!placed.some(b => b.l < r && l < b.r && Math.abs(b.top - top) < LAB_ROW)) break;
    }
    placed.push({ l, r, top });
    return { ...lb, left: l, top };
  });
}
