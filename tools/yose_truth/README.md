# Yosemite past-winter cloud record (stand-in truth)

`goes_month.py YYYY-MM out.csv dl_dir` reads the GOES-West Clear Sky Mask (ABI-L2-ACMC, public NOAA bucket)
at six Yosemite rim points (Half Dome, El Capitan, Sentinel Dome, Glacier Point, Yosemite Point,
Cathedral Rocks), one file near the top of each daylight UTC hour, and writes `goes/<YYYY-MM>.csv`
(source `goes_rims`, value = share of good-quality points cloudy, extra = per-point BCM / ACM / DQF + file).
Run by `.github/workflows/yose-goes.yml`; the rows are loaded into table `yose_truth_hist` from here.

## halfdome.net archive (Yosemite Conservancy timelapses, permission from the archive owner; 10 Dec 2026)

`.github/workflows/yose-halfdome-frames.yml` (run by hand) runs `halfdome_frames.py` per camera x winter: one MP4 a day,
the frame nearest every daylight hour by OCR of the printed time (green caption bar, 2024 on); older caption styles
can't be read, so their clock comes from the light (first / last bright frame = sunrise - 15 / sunset + 15 min,
`time_src` 'light', off by up to ~25 min against OCR). Cameras: tb = YO-ELCAP, gp = YO-SENTINEL, ahw = YO-HALFDOME,
falls = YO-FALLS (checked against live frames). Winters 2024-25 and 2025-26: frames saved to Storage
`webcams/history/<code>/<date>/<HH-mm>.jpg` and labelled by Claude (webcam_history_labels, webcam-history v5 reads
them from Storage). Every winter: metric rows in `frames/<cam>/<YYYY-MM>.csv` and `yose_truth_hist`
(source `halfdome_<cam>`, value = edge strength of the top half, extra = 4 x 6 edge / luma grids), written through
edge function `halfdome-upload` (OIDC, this workflow only). `halfdome_load.py` loads committed CSVs by hand.
