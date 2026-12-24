# Yosemite storm watch: can the morning alert fail without anyone noticing?

Audit of 24 Dec 2026 (19:25 to 20:50 UTC). Nothing was deployed, pushed, written to the database, emailed or changed on
a scheduled task. Database access was SELECT only. Everything built is in this folder,
`/tmp/claude-0/s/812067163339/scratchpad/alert_audit/`.

## The short answer

Yes, it can, in two ways that matter.

1. **A morning on which the task never runs looks exactly like a quiet morning.** Quiet days send no email by
   design, so "no email" means either "no storm" or "the watch is dead". The two things that should tell them apart
   are an afternoon task on the same Claude account (phone push only, which he does not see) and a GitHub backup that
   GitHub starts 6 to 8 hours late.
2. **A morning on which the task runs but the email cannot be sent leaves no trace he will see.** The prompt tells the
   run to add "(The email copy could not be sent.)" to its reply, and the reply only goes to the phone push. The log
   row exists, so every backup stays quiet.

The first is closed, and the second is closed for the strong calls, by plumbing that adds a backup and changes
nothing he is told: the database starts the backup workflow itself, on time (built and tested here). The rest of the
second needs his OK. And one thing only he can settle: the backup's alert is a GitHub notification, and it lands in his other mailbox ((mailbox)),
under the Updates tab, not in the philmframe inbox the storm emails go to.

The chain has run on its schedule **once** in its present form (24 Dec, 12:10 UTC; the task was created 24 Dec
01:08 UTC). Every reliability figure below rests on that one morning plus the tests.

## Top five risks

| # | Risk | Evidence | State after the built fixes |
|---|---|---|---|
| 1 | No run at all = silence. Most likely cause: the account's usage limit at 7 AM after a night of heavy agent work (on 12 Nov it was hit twice in one day, and that evening's scheduled night sessions "never started" for that reason). Also: scheduler late or not firing, task disabled or suspended. | Quiet messages carry `email: false` (message.py:502-506). The afternoon task has no connectors and `notifications: push` only (trigger read today); the account's scheduled-task emails are off; Phil, 24 Dec: the push "did not show". The backup's first scheduled run today started 19:39 UTC for a 13:37 cron. | Closed for timing: pg_cron starts the backup at 12:40 UTC when the row is missing. The alert's last hop works but lands off to the side: GitHub's mail for the drill issue #13 arrived 21 seconds after the issue, in **(mailbox)**, filed under Updates (labels CATEGORY_UPDATES + INBOX), not in (mailbox). A phone set to notify for the Primary tab only stays quiet. |
| 2 | Email send fails on a call morning (connector missing, token expired, refused). | Prompt: "add as the last line of your reply (The email copy could not be sent.)". No row records the send; the heartbeat only asks whether a row exists. | Half closed without his OK: on FLY TOMORROW / POSSIBLE mornings the dispatcher also starts the backup, whose own alert goes out by GitHub within minutes. Fully closed only with phase 2 (two log rows from the task: needs his OK). |
| 3 | The backup itself fails quietly. | Tests on the file on master: its own read ending in ERROR kills the step under `bash -e` and no alert is opened; an unreadable heartbeat gives a green run and no alert (4 cases); a run 18+ hours late raises a false alarm (2 of 65 runs were that late); odd watcher output crashes the alert script before it alerts. | Closed in the proposed workflow file (29 tests pass). Needs a master push (30 Netlify credits unless batched). |
| 4 | Degraded mornings depend on the model doing things its tools fight. `sleep 1200` and a 25-minute run are longer than the 10-minute limit of one command; a re-read overwrites `out.json`, so a good first read can be replaced by an ERROR output; "the last line is VERDICT" is not true with `--log`; a run on a hanging host ends well after its own limit. None of this has run live. | Prompt steps 1 to 3; test A3 (last line is the insert result or `LOG FAILED`); time-limit test: limit 3 s, files 6 s each, the pinned watcher ended after 18.8 s, the patched one after 3.4 s. | Open: prompt edits and a small watch.py patch, both need his OK. Whatever goes wrong here still ends in the "not an all-clear" message if the model follows rule 2, so it is loud, not silent, as long as risk 2 is closed. |
| 5 | The email arrives but does not alert him. It is sent from (mailbox) to (mailbox). | Both emails sent so far (test 24 Dec 01:22 UTC, drill 13:10 UTC) carry labels SENT + INBOX: not spam, no Important marker. Whether a phone notifies for mail one sends to oneself was not verified. From 14 Mar to 15 Apr (33 mornings) the alert lands at 8:10 AM, not 7:10 (the cron is UTC). | Open: his to check, and a prompt / cron edit that needs his OK. |

## GitHub's schedule: the numbers

`gh api repos/philbanjo55/travel_slave/actions/workflows/<file>/runs` for the three workflows, raw lists in
`gh_runs/`, script `gh_runs/delay_stats.py`.

**webcam-clip.yml** (cron `23 3 * * *` UTC, unchanged since 19 Oct): 65 scheduled runs from 20 Oct to 24 Dec, 66 daily
slots, one slot with no run of its own.

| Delay after the cron time | |
|---|---|
| minimum / 10th percentile | 1.2 h / 5.4 h |
| median / mean | 8.0 h / 8.9 h |
| 90th percentile / maximum | 15.2 h / 23.3 h |
| started within 1 hour | 0 of 65 |
| started within 2 hours | 1 of 65 (4 Dec, 1.2 h; it may as well be the slot of the day before, 25 h late) |
| started within 7 hours | 17 of 65 |
| started within 10 hours | 51 of 65 |

By period: 20-31 Oct median 5.6 h (4.9 to 6.8); November 8.2 h (7.1 to 10.6); 1-16 Dec 14.7 h (1.2 to 23.3);
17-24 Dec 6.9 h (6.1 to 7.5). The delay is the rule, not a bad week.

**yose-storm-backup.yml** (cron `37 13 * * *`, on master since 24 Dec 00:38 UTC): first scheduled run started
**19:39:10 UTC, 6 h 02 min late** (2:39 PM Eastern), ran 71 seconds, green. The only other run is the manual drill of
24 Dec 00:38 UTC, which started at once.

**tigge-fetch.yml** (cron `23 */2 * * *`, fixed on master 24 Dec 09:08 UTC): slots 10:23, 12:23, 14:23, 16:23, 18:23,
20:23 passed by 20:42 UTC; **one** scheduled run in those six slots, at 17:23:05. Two manual starts (09:08, 13:16) began
within seconds.

What the same delays mean for a 13:37 UTC storm backup (8:37 AM Eastern): the alert would have come before noon
Eastern on 1 day of 65, after 3 PM Eastern on 54 of 65, and on 2 of 65 so late that the Yosemite day had changed
(after 08:00 UTC), where the file on master raises a false "the morning watch did NOT run".

## The logged rows

`select ... from app_logs where message like 'yose_storm_watch%'` (10 rows in all; copy in
`tests/fixture/prod_watch_rows.json`):

| Read day | Rows | When (UTC) | Level | Note |
|---|---|---|---|---|
| 24 Dec | 2 | 12:11:55, 13:09:28 | HEADS-UP, HEADS-UP | First = the scheduled run (fired 12:10; row 5 min after 12:07; run under 2 min). Second = the fire drill, which did a normal run first although its prompt says "do ONLY this": a second row for the day. |
| 23 Dec | 5 | 19:48 to 01:21 next day | WATCHING x5 | All by hand, the day version 3 went live. |
| 22 Dec | 1 (`watch2`) + 2 (`watch` v1) | | | Older versions, other message prefixes. |

No gap since version 3 went live, but that is two days. No `yose_storm_watch3_pm` row exists: the afternoon task
writes one only on a call day, so the database cannot show whether the afternoon task ran on any other day.
The afternoon task's first run on its 20:37 UTC schedule happened during this audit; see "Afternoon task" at the end.

## Failure modes, link by link

Likelihood words are a judgement, not a measurement: the chain has one scheduled morning on record. "Loud" = he
gets a message that says it is not an all-clear; "silent" = nothing reaches the channel he reads (email).
Line numbers: the pinned commit `6ef2ef38` (same watcher files as `storm_wt`), the backup file on `master`.

| # | Link | How likely | What happens today | Would anyone notice | Fix |
|---|---|---|---|---|---|
| 1 | Task does not fire, or fires hours late | Low to medium; unknown platform record (1 scheduled morning; the drill ran 40 min late after a "session restart") | No row, no message | Afternoon task: push only, same account. Backup: 6-8 h late, GitHub issue. In practice: silent | **Built**: dispatcher at 12:40 / 13:10 UTC + dead-man row at 13:30 |
| 2 | Usage limit reached at 7 AM | Medium on heavy-work nights (12 Nov: two limit hits in a day, and the scheduled night sessions did not start) | Same as 1, and the afternoon task is stopped by the same limit | Silent | Same as 1 (the backup does not use the Claude account) |
| 3 | Task disabled / suspended / ended (`update_trigger` cannot change connectors, so each change means a new task and disabling the old one) | Low; rises at every re-make of the task | Same as 1 | Silent. Next season: nothing would remind anyone to switch it back on | Same as 1; from 1 Nov the dead-man and the dispatcher also catch a watch that was never re-enabled |
| 4 | Cloud session cannot fetch the commit (GitHub down, proxy, commit no longer reachable) | Low. The three pinned commits are reachable only through the work branch; no tag holds them | `cd` fails, no `out.json`; prompt rule 2: retry after 10 min, then "could not read the forecast ... not an all-clear" by email | Loud, if the model and Gmail work (see 12, 18) | Tag the pinned commits at the next push; message.py already answers a missing file with the fallback (test F7) |
| 5 | `pip install` fails | Low | `import eccodes` fails inside the error net: `VERDICT: ERROR`, exit 2 (watch.py:42-49, 544-553; test_watch_faults.py:62-65) | Loud (rule 2) | None needed |
| 6 | A forecast host down | Medium over a season | The other forecast is read, status partial, said in the message; both down = ERROR (watch.py:182-195, 466; test_watch_faults.py:38, 66-67; my B6) | Loud | None needed |
| 7 | A host slow, cutting transfers or answering 5xx | Medium | Retries (ens_fetch.py:18-27). Measured: with every transfer cut, the retry pauses alone are about 65 min per run day against a 25-min limit, so it ends as ERROR at the limit (B5). The run then ends only after the downloads in flight (limit 3 s, files 6 s: 18.8 s) | Loud but late: 25 min + up to about 24 min, twice (the retry), is past 8 AM. The model's single command may run 10 min at most, so it has to cope by itself | **Needs OK**: `watch_deadline.patch` (ends at the limit: 3.4 s in the same test) and a `timeout` around the command in the prompt |
| 8 | Half-read forecasts (short, a day old, misread) | Medium | `reread_advised`; message says half a read / "No all-clear today" when the American forecast is the one affected (message.py:93-120, 438-454). Listing empty, files cut short, 5 of 31 versions lost, stale file under today's name: all handled (B1-B4, B7) | Loud when it matters: a quiet day on a half-read American forecast is emailed. A quiet day with only the European forecast missing is not (by design) | The re-read loop itself: see 9 |
| 9 | The re-read loop of the prompt | Runs on every degraded morning; never run live | "sleep 1200" is over the 10-minute limit of one command. The re-run writes over `out.json`; if it errors, the good first output is gone and message.py gets an ERROR file: he gets "could not be built" instead of, say, a FLY TOMORROW on half a read | Loud but wrong: a real call can be replaced by a failure notice | **Needs OK**: prompt edit (write the re-read to a second file, keep the first unless the new one is good; wait in pieces under 10 min) |
| 10 | Watcher crashes | Low (429 checks pass) | Error net prints `VERDICT: ERROR`, exit 2; **no log row** on this path (watch.py:544-553) | Loud by rule 2. In the log it looks like "never ran" | Dispatcher treats it as missing and starts the backup (right) |
| 11 | `app_logs` write fails (Management API down, token rotated, database read-only at its size cap) | Low | Verdict stands, message is built (A1, A2). No row: tomorrow there is no TRACKING; the morning after a FLY TOMORROW reads "late, but a strong option: a flight TODAY" (A5). message.py adds "Earlier mornings could not be read ... ask Claude" (A8) | Message still goes out. The backup raises a false "did not run" (loud, harmless) | None needed. Monitoring view shows the missing row |
| 12 | Gmail connector missing / refuses / token expired | Low to medium over 4 months (OAuth re-authorisation, connector re-made with the task) | Reply gets "(The email copy could not be sent.)"; the reply is a push | **Silent on the channel he reads.** The row exists, so no backup fires | **Built (partly)**: on FLY TOMORROW / POSSIBLE mornings the dispatcher starts the backup anyway (second channel by GitHub). **Needs OK** for the rest: `tasklog.py` rows + `20261225020000_storm_mail_status.sql` |
| 13 | Email in spam, or no notification | Unknown. Not spam so far (2 of 2 in INBOX). Sender = recipient | He finds it only when he opens the inbox | No | His check: did the phone notify at 8:10 AM on 24 Dec. If not: send from the other connected mailbox to this one, or a Gmail filter (star, never spam). Prompt edit: needs OK |
| 14 | Park page unreadable | Low (plain HTML, 76 KB, read here in 0.1 s) | `--park unread`: the message says "I could not read the park's alerts page: check it before you book the room" and the subject is tagged (message.py:166-167) | Loud | None. The one judgement left to the model is open / closed; a wrong "open" on a closed park is not caught by anything |
| 15 | message.py crashes | Low (342 checks) | Its own net prints "could not be built ... This is not an all-clear", `email: true` (message.py:542-543); empty, cut, crash and ERROR inputs all tested (F6, F7; test_message.py:275-287). The prompt has a second fallback | Loud | None |
| 16 | Owner away | Certain on known dates | `--away 2026-12-27 2027-01-04` is written into the prompt. Today's real HEADS-UP became "a storm you cannot reach (away)", no email, as designed | By design | After 4 Jan the dates are dead text. A new away period means a prompt edit; the proposed backup file carries the same dates (`AWAY`) and must follow |
| 17 | Pinned commit points at code with a bug | Low | Same wrong message every morning. Three pins: morning `6ef2ef38`, afternoon `30f1afd3` (older watch.py reading the newer rows), backup `fc47cda9` (same watcher files as the morning) | Only by tests and review | Keep the three in step; `test_all.sh` passes on a clean checkout of the morning pin (below) |
| 18 | Model does not pass the message through unchanged | Low so far | A changed word can change what he does | Not by itself | Checked today: the drill email of 24 Dec is word for word what `drill.py` prints at the pinned commit (`tests/drill_email_vs_code.txt`); the email test of 24 Dec 01:22 UTC also matches. No model is set on the task, so the model can change under it: repeat the comparison at each monthly drill |
| 19 | Season dates | Certain on 16 Apr | The "season is over, switch this watch off" line is on quiet messages only, which are not emailed (E3). A strong storm on 16 Apr is still called and emailed (E4) | The switch-off line: push only | Low. A dated backlog item for 16 Apr; the dispatcher and dead-man stop by themselves out of season (tested) |
| 20 | Daylight saving | Certain | 12:10 UTC = 7:10 AM EST until 13 Mar 2027, 8:10 AM EDT from 14 Mar to 15 Apr: 33 mornings (D5). The fly-today option (midday flight) loses an hour | No | **Needs OK**: cron `CRON_TZ=America/New_York 7 7 * * *` (forecast runs are complete by about 08:30 UTC, so 11:07 UTC is safe). The 12:40 UTC check still works, 93 min after instead of 33 |
| 21 | Day boundary | Only on late manual runs | The read day is UTC minus 8 h (watch.py:161). A re-run at 07:59 UTC next day still reads the old day and says the runs are 32 hours old, but that alone is not "degraded" (D3): "FLY TOMORROW" then means a date that is already today in the East. At 08:01 UTC it flips and says so (D4) | The date is printed in the message | Low. Known when asking for a late-evening re-run |
| 22 | Leap day, year end | n/a | 27-29 Feb 2028 and 31 Dec: right dates in level and message (E5) | | None |
| 23 | Duplicate rows for one morning | Happens (24 Dec: 2; 23 Dec: 5) | message.py keeps the newest row per day; the watcher's own memory of a call keeps any FLY / POSSIBLE row. An early HEADS-UP followed by a later quiet re-run is forgotten: no "cancel the flight" line next day (F5) | No | Low. Do not re-run with `--log` after the morning message went out |
| 24 | Days without a row | After any outage | A heads-up is remembered for 4 days only (message.py:439-440): after four mornings without rows a held flight is never mentioned again (F2). One or two missing mornings are handled (F1, F3) | No | Low; **needs OK** (message.py) |
| 25 | The afternoon "morning watch ran" check | | Push only, no email, same account. Its first scheduled run was today (20:37:21 UTC, on time, 82 s) | No | Not relied on any more once the dispatcher is live. To make it a real third line it needs the Gmail connector (a new task: needs OK) |
| 26 | GitHub backup: late | Certain | 6-8 h late | | **Built**: started from the database |
| 27 | GitHub backup: its own read fails | Whenever the forecast hosts are down for the runner | Run steps use `bash -e`: the step ends at the failing `python3 watch.py`, the later steps have no `always()`, **no alert is opened**, the run is red (master file lines 46-54, 57, 63) | Only as GitHub's own "run failed" mail to the account that owns the schedule | **Built**: proposed workflow file |
| 28 | GitHub backup: heartbeat unreadable (database down, key rotated, function missing) | Low | `known` is false: green run, no alert, in all four cases tried (master file lines 80-82, 96) | No: silent | **Built**: an alert "could not check whether the morning watch ran" |
| 29 | GitHub backup: the alert reaches the wrong inbox | Certain as things stand | The alert is an issue that @-mentions him. GitHub did mail it: drill issue #13 was created 24 Dec 00:39:40 UTC and the mail arrived 00:40:01 in (mailbox), labels CATEGORY_UPDATES + INBOX. Nothing arrived in (mailbox), the address the storm emails use | Only if he reads that mailbox's Updates tab that morning | His: a Gmail filter in (mailbox) (from (mailbox), subject "Storm watch": never spam, mark important, move to Primary, forward to (mailbox)), or change the GitHub account's notification address. Optional private email step in the proposed file (needs four secrets that do not exist) |
| 30 | GitHub backup: says too much | Certain on a call day | The repository is public. The issue body carries "fly on ... stay through ..." (master file lines 88-89): his travel dates, in public | | **Built**: level only in the issue; the full message only in the optional private email. His call (`ISSUE_DETAIL: full` brings the dates back) |
| 31 | The dispatcher's token | Low | `GITHUB_DISPATCH_TOKEN` last started a workflow on 7 Dec; it still lists runs daily (18:10 UTC). Fine-grained tokens expire | With the new plumbing: a `failed` row and an `error` row in `app_logs`, plus the dead-man warning. No email | Read `yose_storm_watch_days` in the nightly review; note the token's expiry date |
| 32 | Supabase down or read-only | Low | The log write fails (11); pg_cron and the dispatcher are down too; GitHub's own late schedule is all that is left, and the file on master is silent when the heartbeat is unreadable (28) | | Proposed workflow alerts in that case, late |

Side finding, not part of the storm watch: **the nightly emulator walk has not run since 7 Dec.** A run of
`app-emulator-test.yml` (id 47899845218, branch `claude/planner-option3-emu2`) has sat in "queued" since
7 Dec 19:16 UTC, and `e2e-nightly` skips whenever a run is queued: 15 skips since 8 Dec, each logged as `ok: true`. The
new dispatcher ignores a queued run older than 3 hours for that reason (tested).

## Paths where a broken run still ends calm, or with nothing (item 4 of the brief)

The task prompt's rule 2 and message.py's fallback cover every failure the script can see. These get past them:

1. **The run never starts.** No rule can fire. (Risks 1-3 above.)
2. **The email cannot be sent.** The failure is written into a reply nobody reads. Applies to the two failure messages
   too: "could not read the forecast today" goes out by the same email step.
3. **The run dies after the watcher and before the email** (session killed, limit reached mid-run). A row exists, so
   the heartbeat says "ran"; no message. Nothing notices. Phase 2 closes it (a logged message without a logged send).
4. **A re-read that errors replaces a good read** (prompt step 3): not calm, but the real call is lost behind
   "could not be built".
5. **The unreadable log is not a degraded read.** The morning after a FLY TOMORROW, with the database unreachable, the
   watcher falls from TRACKING to LATE with status `ok` and no re-read advised (A6, A7). message.py's own read fails
   in the same outage and adds "Earlier mornings could not be read ... ask Claude" (A8), which is what saves it. If
   only the watcher's read failed, a traveller would get the stay-at-home "late" wording with no hint.
6. **A stale `out.json` is not recognised by message.py** (F8): nothing compares the file's read day with the clock.
   The prompt's `rm -rf /tmp/yw` at the start is the only protection; it holds as long as the command is run as
   written.
7. **Quiet on a half read of the European forecast only** is sent as quiet (not emailed). Intended: every tested fly
   call came from the American forecast. Noted for completeness.
8. **Park closed, read as open** by the model: a plain fly call. Nothing checks the one judgement left to the model.
9. **Away dates**: a real storm inside the dates is "nothing to do", no email. Intended; wrong dates would hide a storm.

## Tests run

| Test | Result | Where |
|---|---|---|
| `bash tools/yose_storm/test_all.sh` in the storm worktree | **ALL PASS**: replay pass, faults 36, extras 13, two-forecast 38, message 342 (429 checks), oracle pass; 1 min 31 s | `test_all_storm_wt.txt` |
| The same on a clean checkout of the morning pin `6ef2ef38` | ALL PASS, same counts | `tests/test_all_pinned_checkout.txt` |
| The same with the proposed time-limit patch applied | ALL PASS | `tests/test_proposals_out.txt` |
| Watcher end to end from a clean checkout of the pin, **without `--log`** | fetch + unpack 3 s, pip 2 s (already installed), watcher **70 s**, total **75 s**; `VERDICT: HEADS-UP`, status ok, 50 + 31 versions, nothing degraded | `e2e/e2e_log.txt`, `e2e/yw/out.json` |
| `message.py out.json --park unread` on that output | 2.9 s; kind `heads_up`, `email: true`, subject "Storm watch: heads-up: book a flight for Sun 27 Dec [park page unread]". With the prompt's `--away` dates the same output is kind `away`, `email: false` (what he got this morning) | `e2e/yw/msg_unread.json` |
| Drill email against the code | The email delivered 24 Dec 13:10 UTC equals `drill.py` at the pin, word for word, body and subject | `tests/drill_email_vs_code.txt` |
| New scratch tests on the watcher and message builder (below) | 35 pass, 2 holes, 11 facts | `tests/test_uncovered.py`, `tests/test_uncovered_out.txt` |
| The backup file on master, run locally | 13 pass, **9 holes** | `tests/test_backup_decide_current.txt` |
| The proposed backup file | 29 pass | `tests/test_backup_decide_fixed.txt` |
| The dispatcher's decisions (fake database, GitHub, clock) | 64 pass | `tests/test_dispatch_logic_out.txt` |
| The migrations, the dead-man check, the view, the cron file, on a local Postgres 16 with a copy of the real rows | 78 pass | `tests/test_sql_out.txt` |
| The edge function as written, run by Deno against a fake GitHub and the local database | 19 pass; `deno check` clean | `tests/test_function_e2e_out.txt` |
| The two proposals that need his OK | 9 pass | `tests/test_proposals_out.txt` |

`tests/run_all.sh` reruns all of it. The local Postgres lives in `/var/lib/postgresql/alert_audit_pg` (Postgres
will not run as root and its user cannot enter the scratch folder); `tests/pg_local.sh start | stop | wipe`.

### What the suite did not cover, and what the new tests show

`tests/test_uncovered.py` (run on the clean checkout of the pin):

| Not covered before | What the test shows |
|---|---|
| `app_logs` write failure | Verdict printed, exit 0, last line `LOG FAILED (the verdict above stands)`; message.py still builds the fly message (A1, A2). With `--log` the last line of `out.json` is never the VERDICT line: it is the insert result or `LOG FAILED` (A3), against what the prompt says |
| The log unreadable the morning after a call | The watcher notes it but the read is not "degraded"; the level falls from TRACKING to LATE (A5-A7); message.py's own note covers it (A8) |
| The real download code (the suite replaces the fetch with a stand-in) | Run against a local fake forecast host serving two real fields: healthy = 31 of 31 versions through 3,727 requests in 10 s (B0); empty listing = ERROR, exit 2 (B1); every file cut short at 60% = ERROR, no garbage value read (B2); files of 5 versions cut = PARTIAL "26 of 31 arrived" (B3); of 8 versions = run not used (B4); every transfer cut mid-download = ERROR, and the retry pauses alone would be about 65 min a run day (B5); 500 on everything = ERROR (B6); yesterday's run under today's name = refused (B7) |
| The time limit against the real download pools | It fires, but the run ends only when the downloads in flight are done (C1, C2; 18.8 s against a 3 s limit in `test_proposals.py`). With real timeouts (90 s x 5 tries a file, three files in a row) that is up to about 24 minutes past the 25-minute limit |
| Clock at 23:59 UTC and across 08:00 UTC | D1-D4, as in row 21 of the table |
| Daylight saving | 33 mornings at 8:10 AM (D5); the watcher's day and the heartbeat's day disagree only between 07:00 and 08:00 UTC from mid-March (D6) |
| Day after the season ends | Quiet message says "switch this watch off" but is not emailed (E3: hole); a strong storm is still called (E4) |
| Leap day, year end | Right (E5) |
| message.py with a missing day | Handled for one or two days (F1, F3, F4); a heads-up is forgotten after four mornings without rows (F2: hole) |
| Broken watcher output (empty file, crash output, full ERROR read, no file) | "could not be built ... not an all-clear", emailed, in all four (F6, F7) |

The two holes are small (rows 19 and 24). The serious finds came from testing the **backup file on master** as GitHub
would run it (`tests/test_backup_decide.py`): rows 27, 28, 30 of the table, the false alarm on a very late run, and
a crash of the alert script on odd watcher output.

## What was built (all in `build/`, nothing deployed)

### Plumbing that only adds a backup (no change to what he is told; needs no wording decision)

| File | What it is |
|---|---|
| `build/supabase/functions/storm-backup-dispatch/index.ts`, `logic.ts` | Edge function, same style as `e2e-nightly`. Called by pg_cron. For the storm backup: finds today's read day (UTC minus 8 h, the watcher's own rule), does nothing out of season (1 Nov to 15 Apr) or before 12:30 UTC, and starts `yose-storm-backup.yml` on `master` by workflow_dispatch when (a) no good morning row exists, (b) the rows are all ERROR, (c) the state cannot be read, (d) the morning level is FLY TOMORROW or POSSIBLE (the workflow's existing second channel, now on time), or (e) with phase 2, the email was not logged as sent. At most one start per day (a claim row with a unique index, plus GitHub's own run list); a failed start frees the day for the next call. GitHub refusing = answer 502 + a `failed` row + an `error` row in `app_logs`. Allow-list of two workflows; `tigge-fetch.yml` is started on every call unless a run is under way or began in the last 100 minutes. `{"dry": true}` decides without acting; `{"selftest": true}` starts the backup although the row is there. Uses the existing secret `GITHUB_DISPATCH_TOKEN`; no new secret |
| `build/supabase/migrations/20261225010000_storm_backup_dispatch.sql` | `yose_storm_read_day`, `yose_storm_in_season`, `yose_storm_watch_state` (the one definition of "today's good row"), `yose_storm_deadman`, table `workflow_dispatch_log` with its three functions, and the monitoring table `yose_storm_watch_days` / `yose_storm_watch_days_at(moment)`. Re-runnable; no schedule, no secret, none of the words the Supabase connector hangs on. Backend only (closed to anon / authenticated) |
| `build/sql/storm_backup_cron.sql` | pg_cron lines: the storm check at 12:40 and 13:10 UTC; the dead-man check at 13:30 UTC; `tigge-fetch.yml` every two hours (odd hours :53); a weekly self-test on Sundays 13:20 UTC. Every call has `timeout_milliseconds := 30000` |
| `build/sql/storm_backup_undo.sql` | Takes it all out again |
| `build/sql/storm_watch_monitor_now.sql` | The monitoring query in a form that runs today with no new object. Run read-only on the live database: `tests/monitor_raw.json` (24 Dec: 2 rows, first 07:11 AM Eastern, run at most 115 s; 23 Dec: 5 rows, flagged "first row after 13:00 UTC; 5 rows for one morning") |
| `build/.github/workflows/yose-storm-backup.yml` | The backup workflow, full file. Against master: survives its own failed read, alert step always runs, unreadable heartbeat = alert, no false alarm between 07:00 and 12:40 UTC, a second run the same day comments instead of opening another issue, level only in the public issue, optional private email step that is skipped until its secrets exist. Its input is still only `drill`, so the dispatcher works with the file on master as it is |

**Order to put it live** (each step is harmless without the next): migration, then deploy the function
(`--no-verify-jwt`, compare the sha), call it once with `{"dry": true}`, then the cron file. The workflow file can
wait for the next batched master push; until then the dispatcher starts the file on master, which already opens the
"did NOT run" issue (with holes 27, 28, 30). One thing to settle first: on a FLY TOMORROW / POSSIBLE morning the
file on master writes the day to fly and the stay dates into a public issue. That is what it would have done anyway,
seven hours later; if he wants level only, push the workflow file before the cron lines, or deploy the function
with `SECOND_CHANNEL` empty until then. After the function is deployed, a `{"dry": true}` call made after 12:30 UTC
on a day the watch ran must answer `row_present`; an answer that says the state could not be read means the
migration is not visible to the API yet.

**What the dead-man check does** (item 3d): at 13:30 UTC, in season, when today has no good morning row, one row
`level 'warning'`, `message 'yose_storm_watch_missing'`, with the day and whether there were only ERROR rows. One per
day; nothing out of season; no GitHub and no function involved. The watcher's own queries do not see it (tested).

**What the backup workflow does when started this way** (item 3c): today it runs the watcher (no log row), asks the
heartbeat, and opens a GitHub issue that mentions him when the main watch left no good row or when its own read is
FLY TOMORROW / POSSIBLE. It does not build the message and it cannot email. The alert reaches him only through
GitHub's notification for the mention, and GitHub's "run failed" mail to the account that started the run. The
proposed file also builds the message with `message.py` (kept out of the public log) and can send it by SMTP, but
only if four repository secrets are created: `ALERT_SMTP_URL`, `ALERT_SMTP_USER`, `ALERT_SMTP_PASSWORD` (an app
password), `ALERT_MAIL_TO`. **None of them exists**; without them the step is skipped.

### Built, but it changes the task, the pinned code or what he receives: needs his OK

| File | What it is | Why it needs him |
|---|---|---|
| `build/needs_owner_ok/tools/yose_storm/tasklog.py` | Two log rows from the morning task: `yose_storm_msg: <kind>` (did the message ask for an email) and `yose_storm_mail: sent / failed`. Never fails the run | A new file at the pinned commit and two lines in the prompt |
| `build/supabase/migrations/20261225020000_storm_mail_status.sql` | The state and the public heartbeat report those rows; `mail_missing` = a message that asked for an email, 10 minutes old, no "sent" row. Harmless until the task writes the rows | Goes with the prompt change; replaces the live heartbeat function (same fields plus three) |
| `build/needs_owner_ok/watch_deadline.patch` | At the time limit the watcher prints `VERDICT: ERROR` and ends at once instead of waiting for downloads in flight (18.8 s to 3.4 s in the test; `test_all.sh` still passes) | watch.py is frozen ("No changes until I approve") |

Prompt edits to propose with these (text only, not drafted into the task): find the VERDICT line with `grep`, not
`tail -1`; `timeout` around the watcher; the re-read into a second file and the wait in pieces under ten minutes;
log the message and the send with `tasklog.py`; one more send attempt before giving up; cron in Eastern time;
a sender that is not the recipient; the afternoon task with an email of its own.

### His to decide or check

1. **The backup's alert goes to (mailbox), Updates tab** (found today: the mail for drill issue #13, 24 Dec
   00:40 UTC). Either a filter there (mark important, move to Primary, forward to (mailbox)) or the GitHub
   account's notification address changed to the philmframe one. Until then the on-time backup alerts an inbox he
   may not look at.
2. Did his phone notify him of the drill email at 8:10 AM on 24 Dec, or did he find it by looking?
3. Public issue: level only (proposed) or with the travel dates (as on master).
4. Phase 2 and the prompt edits.
5. A private email path that depends on neither Claude nor GitHub notifications needs a mail secret (the four SMTP
   secrets above for the workflow, or a mail service key for the edge function). Not built into the function.

## Monitoring from here

- **Daily table**: `select * from yose_storm_watch_days` (after the migration), or `build/sql/storm_watch_monitor_now.sql`
  today. One row per season day: morning row or not, first and last level, when it landed in Eastern time, minutes
  after 12:07 UTC, run time (at most), whether an afternoon row was expected and exists, dead-man flag, whether the
  backup was started or could not be, and a `problem` column that is empty on a good day.
  `where problem is not null` is the line for the nightly review.
- **Weekly, automatic, no noise**: the Sunday 13:20 UTC self-test starts the backup although the row is there. A
  `dispatched` row with slot `<day>:selftest` proves the token and GitHub; the run reads the forecast and the
  heartbeat and ends green. A broken workflow shows as a failed run.
- **Monthly, with him**: the existing FIRE DRILL (`fire_trigger` with the text `FIRE DRILL`) on the first of the month,
  the backup's drill (`drill: yes`) the same day, and the email-against-code comparison done here today. He confirms
  both arrived and whether the phone rang.
- **Afternoon task**: it cannot be watched from the database (it writes nothing on a quiet day). If it is kept as a
  check, it needs one row per run; that is a watcher change.

## Afternoon task

The afternoon task ("Yosemite storm watch (afternoon read)", cron `37 20 * * *`) made its **first run on its schedule
during this audit**: fired 20:37:21 UTC (21 seconds after the minute), finished 20:38:43 (82 s), status succeeded.
The morning level was HEADS-UP, so by its script and prompt the answer is "Storm watch ran this morning: quiet. No
afternoon read needed." (the session's own text was not read) and it wrote no row (checked: still no
`yose_storm_watch3_pm` row). A small wording slip in that prompt: it says "quiet" for every morning that was not
FLY TOMORROW / POSSIBLE / UNDER THE BAR, a heads-up morning like today's included. What this shows: the scheduler fired both tasks on time today.
What it does not change: the task has no connectors and notifies by phone push only, so its "the morning storm watch
did not complete today" message would not reach the channel he reads; it runs on the same account as the morning
task; and it pins an older watcher (`30f1afd3`) than the morning task.

The two older morning tasks (`trig_01Xds...`, `trig_01QdC...`) are disabled, and today has no row from them: no
duplicate sender.
