# WindNinja Mobile

See [public CONUS and HRRR plan](PUBLIC.md) for the target app and standalone HRRR configuration test.
Private prototype for one fixed terrain and one shared token. Keep behind a VPN.
No public rate limits, automatic cleanup, crash recovery, offline storage or basemap.
The preview uses grid coordinates, assumes north up and meteorological wind-from
degrees, and omits projection corrections. Verify against known outputs before field use.

## Server
Use Linux, Python 3.11+, SQLite 3.35+, Docker Compose and an unprivileged
account with WindNinja installed. Run from this directory.

    python3 -m venv .venv
    source .venv/bin/activate
    pip install fastapi httpx
    python smoke.py
    mkdir -p data
    export HOST_UID=$(id -u) HOST_GID=$(id -g)
    export API_TOKEN=$(openssl rand -hex 32)
    export WN_CLI=/absolute/path/to/WindNinja_cli
    export WN_LANDFIRE=/absolute/path/to/prepared-area.lcp
    export WN_ZONE=America/Denver
    docker compose up -d --build
    python worker.py

Save the token securely for the clients and future restarts. Use one worker.
Use a WindNinja build with NinjaFoam and the required OpenFOAM runtime.
Set WN_ZONE to the terrain time zone. Supply a pre-clipped projected LANDFIRE
landscape with elevation and surface bands in WindNinja-compatible order.
Never pass the full CONUS dataset. Stage locally supported HRRR files under
data/YYYYMMDDHH/f00.grib2 through f18.grib2, where the directory is the UTC
cycle and each file contains its matching valid hour. Publish that ten-digit
cycle in data/cycle after staging. Keep old cycles until outstanding runs finish.
The server trusts the staged filenames. Confirm GRIB compatibility on the host.
Use immutable terrain and cycle inputs while the queue drains.
Check data/<id>/log on failure. Monitor disk usage and remove old jobs manually.

In the existing Apache HTTPS virtual host with proxy and proxy_http enabled,
restrict access to the private network and add these directives before catch-all rules.

    ProxyPass /windninja/ http://127.0.0.1:8787/
    ProxyPassReverse /windninja/ http://127.0.0.1:8787/

Check apachectl configtest before reloading. Use https://your-host/windninja
in both apps with a trusted certificate. The API accepts POST /runs with
{"first":1,"last":18} (inclusive lead hours 0–18, equal for one hour), returning frames with individual IDs, GET /runs/{id} and GET /runs/{id}/result.
Use Authorization: Bearer <token>. Keep the app open while polling.

## Clients
In ios run xcodegen generate, open WindNinja.xcodeproj in Xcode 16,
select your signing team and run. For Android use JDK 17, SDK 35 and
Gradle 8.9 in android with gradle assembleDebug. Both clients are unverified.
