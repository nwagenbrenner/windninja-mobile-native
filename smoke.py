import tempfile, os
from pathlib import Path
from fastapi.testclient import TestClient

with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    cfg=folder/"terrain.lcp"
    cfg.touch()
    (folder/"cycle").write_text("2026010112")
    cache=folder/"2026010112"
    cache.mkdir()
    for hour in range(19): (cache/f"f{hour:02}.grib2").touch()
    cli=folder/"stub"
    cli.write_text("""#!/bin/sh
grep -q 'momentum_flag = true' "$1" || exit 1
for type in ang vel; do
printf 'ncols 2\nnrows 1\nxllcorner 0\nyllcorner 0\ncellsize 100\nNODATA_value -9999\n' > test_${type}.asc
done
echo '270 -9999' >> test_ang.asc
echo '15 -9999' >> test_vel.asc
""")
    cli.chmod(0o700)
    os.environ.update(DATA=tmp,API_TOKEN="a"*32,WN_LANDFIRE=str(cfg),WN_ZONE='America/Denver',WN_CLI=str(cli))
    from api import app
    from worker import run_one
    client=TestClient(app)
    assert client.post("/runs",json={}).status_code in (401,403)
    client.headers["Authorization"]="Bearer "+"a"*32
    for first,last in [(-1,0),(0,19),(3,2)]:
        assert client.post("/runs",json=dict(first=first,last=last)).status_code==422
    frames=client.post("/runs",json=dict(first=1,last=18)).json()["frames"]
    assert len(frames)==18 and frames[-1]["valid"]=="2026-01-02 06:00 UTC"
    (folder/"cycle").write_text("2026010113")
    for frame in frames:
        path="/runs/"+frame["id"]
        assert client.get(path+"/result").status_code==409
        assert run_one()
        assert client.get(path+"/result").json()["arrows"]==[[0,0,15,270]]
    assert not run_one()
    assert "forecast_time = 20260102T060000" in (folder/frames[-1]["id"]/"run.cfg").read_text()
    print("Smoke test passed")
