# Yosemite past-winter cloud record (stand-in truth)

`goes_month.py YYYY-MM out.csv dl_dir` reads the GOES-West Clear Sky Mask (ABI-L2-ACMC, public NOAA bucket)
at six Yosemite rim points (Half Dome, El Capitan, Sentinel Dome, Glacier Point, Yosemite Point,
Cathedral Rocks), one file near the top of each daylight UTC hour, and writes `goes/<YYYY-MM>.csv`
(source `goes_rims`, value = share of good-quality points cloudy, extra = per-point BCM / ACM / DQF + file).
Run by `.github/workflows/yose-goes.yml`; the rows are loaded into table `yose_truth_hist` from here.
