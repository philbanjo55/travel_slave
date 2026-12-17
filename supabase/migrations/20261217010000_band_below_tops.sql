-- Streak look (lab only, 17 Dec 2026): a per-picture reading "a cloud band lies across the slopes below the summits
-- while the tops show". Null = not read. Backfilled once from the existing free-text notes (edge function band-read,
-- text only, Opus 5.5, deleted after the run: frames 2,429 read / 202 band, history 2,197 / 37 band, $2.28).
-- webcam-archive's live prompt does NOT fill it yet (change waits for Phil's OK; see supabase/functions/webcam-archive).
alter table public.webcam_frames add column if not exists band_below_tops boolean;
alter table public.webcam_history_labels add column if not exists band_below_tops boolean;
comment on column public.webcam_frames.band_below_tops is 'Cloud band / layer lies across the slopes below the summits while the tops show (streak look, lab only, 17 Dec 2026). Null = not read.';
comment on column public.webcam_history_labels.band_below_tops is 'As webcam_frames.band_below_tops (streak look, lab only).';
