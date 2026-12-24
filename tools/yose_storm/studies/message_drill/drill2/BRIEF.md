# Drill 2: the storm-watch message, written from replayed mornings

You are one of three independent readers testing a scheduled task's instructions. You do not see the others' work.
This is a dry test: NOTHING is sent anywhere. No email, no database, no network, no git, no web. Read only the files
named here, and write only into YOUR folder (given at the top of your task).

Files (all under /tmp/claude-0/s/812067163339/scratchpad/drill2/):
- task_prompt_drill.txt : the scheduled task's own instructions, as the real run receives them.
- MESSAGE_RULES.md : the rules file that the task's step 6 tells the run to follow.
- cases/*.json : 25 mornings (A to Y). Each has `out` (the watcher's JSON that morning: a replay of real stored
  forecasts, or a built run for dates in 2027), `verdict_line` (the last line the watcher printed), `exit_code`,
  `earlier_rows` (what the task's step 4 query returned, newest first, WITHOUT today's own row), `park_page` (what
  step 5 found on the park's page), `today`, and sometimes `drill_note`.
  One artefact to ignore: a note like "ecmwf: only 0 of the 51 versions read reach <date>, so that day is not judged"
  comes from the stored files being shorter than live ones. Go by `reread_advised` and `degraded`, not by that note.

Part 1. For each case write, to <your folder>/messages/<case>.txt, the message exactly as the task would give it to
Phil that morning, by following task_prompt_drill.txt steps 2-6 and MESSAGE_RULES.md as written (steps 1, 4 and 5 are
already done for you; do not carry out the email section, but on the last line of each file, after a line "---", write
`email: yes` or `email: no` as the task's email rule decides, and the subject line it would use). Follow the
instructions; do not improve on them. Where they do not tell you what to do, do what a careful fresh run would, and
record it for Part 2. Treat each case on its own.

Part 2. <your folder>/REVIEW.md, as a hard critic:
- Per case, one compact entry: (a) every number, date and weekday checked against the JSON (compute weekdays with
  code; list any that are wrong); (b) anything the rules require that you could not give, or anything you had to
  GUESS (quote the rule line, say what was unclear or which field was missing or null); (c) would a tired person on a
  phone at 7 AM know what to do, and is anything likely to be misread or wrong for THIS morning (say what he would
  wrongly conclude); (d) word count against the kind's limit.
- Overall: rule lines that caused trouble (quoted), in order of harm; contradictions between the task prompt and the
  rules file; places two readers would write different messages; kinds of morning the rules still do not cover; and
  the changes to the rules you would make, most valuable first. Say plainly if a message could lead him to a wrong
  decision (fly when he should not, or stay home when the data says go).

Report back, plain text and compact: for each case one line "<case>: <kind of message you wrote> | <ok / the problem
in under 25 words>"; then the full text of your messages for cases A, C, E, G, J, K, L, Q, U only; then your Overall
section in full.
