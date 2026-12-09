-- Self-healing camera addresses (Phil, 16 Dec 2026: "i want it to jus self heal", no alarm).
-- 15 Dec: four voting Teton cameras sat for days on frozen YouTube live thumbnails (the owner restarted the
-- stream, which gets a new video id, so the old id's thumbnail froze). webcam-archive now notices a stuck
-- camera (its last 3 daylight pictures all stale, or near-black with the sun above 5 deg, or 3 daylight
-- fetch errors in a row) and switches it to a working address by itself:
--   discover_url  owner page that names the current stream (its og:image or the YouTube id it repeats)
--   alt_urls      ordered fallback still addresses (the old address goes here after a switch, max 5)
--   heal_state    {status ok|healing|down, last_try, tries, last_switch, from, to, reason, fails, last_warn}
-- Camera plumbing only: which cameras vote and every planner reader are unchanged.

alter table webcam_cameras
  add column if not exists alt_urls text[],
  add column if not exists discover_url text,
  add column if not exists heal_state jsonb;

-- SeeJH cameras: the SeeJH timed still and the YouTube still are each other's fallback; the seejh.ai live page
-- names the current source in its og:image (cams.seejh.ai/thumb/<id>.jpg or i.ytimg.com/vi/<id>/...).
update webcam_cameras set discover_url = 'https://seejh.ai/live/grand-tetons-ptz/',
  alt_urls = array['https://i.ytimg.com/vi/j-0fhrHzEiM/maxresdefault_live.jpg'] where code = 'GT-EGVB';
update webcam_cameras set discover_url = 'https://seejh.ai/live/lost-creek-ranch/',
  alt_urls = array['https://i.ytimg.com/vi/7Li473oJI30/maxresdefault_live.jpg'] where code = 'GT-LOSTCREEK';
update webcam_cameras set discover_url = 'https://seejh.ai/live/jackson-hole-golf-tennis/',
  alt_urls = array['https://i.ytimg.com/vi/3mE_mpsx_nU/maxresdefault_live.jpg'] where code = 'GT-GOLF';
update webcam_cameras set discover_url = 'https://seejh.ai/live/grand-targhee-summit-ptz/',
  alt_urls = array['https://i.ytimg.com/vi/a5jEZeNTAsE/maxresdefault_live.jpg'] where code = 'GT-TARGHEE-SUMMIT';
update webcam_cameras set discover_url = 'https://seejh.ai/live/dornans/',
  alt_urls = array['https://i.ytimg.com/vi/o4fKtgPVpoU/maxresdefault_live.jpg'] where code = 'GT-DORNANS';
update webcam_cameras set discover_url = 'https://seejh.ai/live/driggs-habitat/' where code = 'GT-DRIGGS';
update webcam_cameras set discover_url = 'https://seejh.ai/live/spring-creek-ranch/' where code = 'GT-SPRINGCREEK';
update webcam_cameras set discover_url = 'https://seejh.ai/live/sunset-deck-cam-the-bird/' where code = 'GT-THEBIRD';
-- YouTube cameras whose stream SeeJH also shows (same video id in the page's og:image, checked 16 Dec).
update webcam_cameras set discover_url = 'https://seejh.ai/live/grand-tetons-idaho-side/' where code = 'GT-IDAHO';
update webcam_cameras set discover_url = 'https://seejh.ai/live/buffalo-valley/' where code = 'GT-MORAN';
update webcam_cameras set discover_url = 'https://seejh.ai/live/hatchet-resort/' where code = 'GT-HATCHET';
update webcam_cameras set discover_url = 'https://seejh.ai/live/grand-teton-range/' where code = 'GT-MOOSE';
-- GT-DRIGGS / GT-SPRINGCREEK / GT-THEBIRD were added straight as SeeJH stills (no YouTube address known);
-- GT-MORAN has no SeeJH still: its page is its only way to a new address.
-- GT-HEARTSIX, YO-MAMMOTH: no owner page found that names the stream (heartsix.com/webcam/ names no video id,
-- Mammoth's cam pages 404): left null, so they can only go 'down' with a daily warning.
