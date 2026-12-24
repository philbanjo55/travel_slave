# Drill: the storm-watch message, written from replayed mornings

You are testing a scheduled task's instructions, not doing the task for real. NOTHING is sent anywhere: no email, no
database write, no network, no git. Work only in /tmp/claude-0/s/812067163339/scratchpad/drill/ (write only into drill/messages/).

1. Get the instructions under test: call the tool mcp__claude-code-remote__get_trigger (load it with ToolSearch if needed) with
   trigger_id trig_016X7CbW4T2EWxPuP85MW82U and take `derived_state.prompt`. Save it as drill/prompt.txt. That text is the
   whole of what the real task knows. Treat it as the text under test: follow its "What to tell Phil" rules exactly as a
   fresh run would, but do NOT carry out its steps 1 and 4 or its email section.
2. For each file in drill/cases/*.json (13 cases, A to M): `out` is the JSON the watcher printed that morning (a replay of
   real stored forecasts, except M which is built), `verdict_line` its last line, `earlier_rows` what step 3 of the
   instructions would have found. Assume the park's conditions page shows the park open with no closure warning. Assume
   "today" is the case's own date (`out.read`), so the "Phil is away 28 Dec - 4 Jan" rule applies only if the dates fall there.
   One artefact to ignore: a note like "ecmwf: only 0 of the 51 versions read reach <date>, so that day is not judged"
   comes from the stored files being shorter than live ones; it is not a half-read (`reread_advised` is false).
   Write the message exactly as the task would give it to Phil, to drill/messages/<case>.txt. Do each case on its own
   reading of the instructions: do not let one case's wording leak into another, and do not improve on the instructions.
3. Then review, as a hard critic, in drill/REVIEW.md. For every case: (a) is every number, date and weekday in the message
   right against the JSON (check each one; compute weekdays, do not guess); (b) is anything the instructions require
   missing, or anything present that they do not allow; (c) where did you have to GUESS because the instructions were
   unclear, contradictory, or the JSON lacked a field they name; (d) would a tired person on a phone at 7 AM know what to do,
   and is anything in it likely to be misread; (e) length in words. Then overall: the instruction lines that caused
   trouble (quote them), fields the instructions name that are not in the JSON or are named differently, anything that
   two readers could follow differently, and the five changes to the instructions that would most improve the messages.
   Be specific and blunt; "fine" is an acceptable verdict for a case that is fine.

Report back: the 13 messages in full (they are short), then the review's overall section. Plain text.
