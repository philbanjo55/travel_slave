# Triage round 4 (emulator run 4)

Same setup and rules as TRIAGE.md / TRIAGE2.md / TRIAGE3.md here (read them, BRIEF.md, PROOF.md). App branch `claude/sense-fixes` (worktree `sense/base`, at b192edd). Tests `claude/planner-option3-emu2` (worktree `wt_emu`, at 9b88a08). Commit, never push, never write to the database, do not change T.

Run 4: proof 51/51 (only honest skips), p1 46/46, offline 15/15. Logs `sense/logs4/` (142674722145 = robot, 142674722164 = o3, 142674722209 = find spot).

## Left
1. walk-1-planned-newest / walk-2-planned-newest: "bar: None, newest T plan: None" (both None). Run 3 passed them. Did the bar's "T planned …" line change shape (helper A moved the trip time onto its own line; round 3 changed words), or did the test's reading break? Make sure the bar still says when T planned, and fix the reader.
2. o3-chip-reason: "chips on the day but none found to tap" (your round 3 made this strict). Are the chips tappable on the phone (app) or is the test's tap search wrong? Fix.
3. o3-settings-fold: "no close row". This passed before. Did helper B / round 3 change the stop page's folded settings row (the T card's settings row, `StopTCard.tsx` / `SettingsEditor.tsx`)? If its close / fold control is gone or renamed, decide: app regression -> restore; renamed -> update the test.
4. spot-3d-save-cancel ("cancelled, nothing saved") and spot-3d-refphoto-btn ("photo button in the full screen"): the Find my spot 3D view. Run 3 had find spot 51/51. Any change in `src/components/sun/*` by helper B (buttons moved above the small view, Smoothness under About, shot codes removed) that hides the reference photo button or the save prompt in full screen? Or an emulator freeze (look for ANR / "isn't responding" in the log)? Fix the app if it is ours.

Final report: per item verdict, cause, fix, commit; last commit on each branch.
