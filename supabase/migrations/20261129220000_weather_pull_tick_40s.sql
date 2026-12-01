-- One weather day every 40 s (was 20): with weather-pull v36 waiting out 429s (up to 60 s a call), calls no longer overlap.
select cron.alter_job((select jobid from cron.job where jobname = 'weather-pull-tick'), schedule := '40 seconds');
