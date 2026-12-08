// What a multi-photo pick says when some photos failed (bug hunt 2, R7, 7 Dec 2026): "3 of 5 uploaded. 2 failed: <reason>";
// one photo: "Upload failed: <reason>"; null when all went. Pure (tools/day_number/bug_hunt2_test.ts).
export function uploadResultText(ok: number, total: number, reason: string | null): string | null {
  if (ok >= total) return null;
  if (total === 1) return `Upload failed: ${reason || 'unknown error'}`;
  return `${ok} of ${total} uploaded. ${total - ok} failed${reason ? `: ${reason}` : ''}`;
}
