# Public release plan

Proposed API base https://ninjastorm.firelab.org/windninja/v1/ behind Apache.
No routes deployed. Keep the prototype private.

## Mobile flow
Open on a CONUS map. Pan under a center marker or use opt-in location.
Outline the simulation footprint and show its dimensions. A bottom sheet
shows HRRR cycle, available local forecast hours with zone, height, resolution
and queue estimate. Choose a single hour or inclusive range through +18 h. Let users dismiss the sheet,
resume by job ID and download the result. Keep the valid time and legend visible
on the map. Show wind-from bearings on tap and arrows pointing downwind.
Label downloaded forecasts with age and source. Validate projection and true
north rotation against reference points before using the overlay.

## Server
Resolve map selections against a CONUS land boundary and actual DEM coverage.
Use a server-side DEM and forecast catalog. Pin each request to a published
cycle and valid time. Cache by cycle, valid time, footprint, terrain version,
solver version and options. Deduplicate jobs without exposing other users' history.
Never accept client paths, config text or URLs.

For anonymous access issue short-lived sessions and scope results to their owner.
Apply per-session and IP limits, a global queue cap, disk quotas, retention and
worker deadlines. Avoid logging exact locations. Benchmark one four-thread
worker before expanding. Test overload, restart recovery and cross-user denial
before opening Apache access.

## Private HRRR check
Based on https://github.com/firelab/windninja/blob/master/autotest/config/pass/nomads_hrrr.cfg
and src/ninja/cli.cpp. Verify flags against the installed version. Use a known
projected LANDFIRE landscape and its IANA time zone. Example settings only, including a coarse momentum mesh,
20 ft height, diurnal winds and an 18-hour download.

    python hrrr.py /path/to/area.lcp America/Denver /tmp/wn-example
    WindNinja_cli /tmp/wn-example/hrrr.cfg

For a cached model add --forecast /path/to/file --valid 2026-06-01T18Z
to the Python command using an hour available in that file and a new directory.
Inspect timestamps, units, projection and output names. This standalone test
can produce multiple grids. The API worker uses one cached valid hour per job and expects one pair per job.
