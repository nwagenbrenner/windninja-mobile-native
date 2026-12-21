import json, math, os, subprocess, time, traceback
from pathlib import Path
from api import root, db

def grid(path):
    with path.open() as f:
        header=dict(next(f).lower().split() for _ in range(6))
        rows=[list(map(float,line.split())) for line in f if line.strip()]
    if len(rows)!=int(header["nrows"]) or any(len(r)!=int(header["ncols"]) for r in rows):
        raise ValueError("Invalid grid dimensions")
    return header, rows

def convert(folder):
    speed, direction = (
        list(folder.rglob("*_vel.asc")), list(folder.rglob("*_ang.asc")))
    [vel], [ang] = speed, direction
    h,s=grid(vel)
    h2,d=grid(ang)
    if h!=h2:
        raise ValueError("Grid mismatch")
    step=math.ceil(max(len(s),len(s[0]))/20)
    arrows=[]
    for i in range(0,len(s),step):
        for j in range(0,len(s[0]),step):
            v,a=s[i][j],d[i][j]
            if float(h["nodata_value"]) in (v,a):
                continue
            if not (0<=a<=360 and 0<=v<math.inf):
                raise ValueError("Invalid vector")
            arrows.append([j,i,v,a])
    if not arrows:
        raise ValueError("Empty grid")
    (folder/"grid.json").write_text(json.dumps(dict(cols=len(s[0]),rows=len(s),arrows=arrows)))

def run_one():
    conn=db()
    job=conn.execute("""UPDATE frames SET status='running' WHERE id=(
      SELECT id FROM frames WHERE status='queued' ORDER BY rowid LIMIT 1)
      RETURNING id,cycle,lead""").fetchone()
    if not job:
        return False
    key,cycle,lead=job
    folder=root/key
    try:
        folder.mkdir()
        from hrrr import config as make_config
        from datetime import datetime, timedelta
        valid=datetime.strptime(cycle,"%Y%m%d%H")+timedelta(hours=lead)
        config=make_config(os.environ["WN_LANDFIRE"],os.environ["WN_ZONE"],folder,
                           root/cycle/f"f{lead:02}.grib2",valid.strftime("%Y-%m-%dT%HZ"))
        cfg=folder/"run.cfg"
        cfg.write_text(config)
        with (folder/"log").open("w") as log:
            subprocess.run([os.getenv("WN_CLI","WindNinja_cli"),str(cfg)],cwd=folder,
                           stdout=log,stderr=subprocess.STDOUT,timeout=3600,check=True)
        convert(folder)
        state="done"
    except Exception:
        traceback.print_exc()
        state="failed"
    conn.execute("UPDATE frames SET status=? WHERE id=?", (state,key))
    return True

if __name__=="__main__":
    while True:
        if not run_one():
            time.sleep(2)
