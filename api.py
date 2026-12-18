import os, secrets, sqlite3, uuid
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from pathlib import Path

root = Path(os.getenv("DATA", "data")).resolve()
root.mkdir(exist_ok=True)
token = os.environ["API_TOKEN"]
if len(token)<32:
    raise ValueError("Use a random API token of at least 32 characters")

def authorize(credentials=Depends(HTTPBearer())):
    if not secrets.compare_digest(token, credentials.credentials):
        raise HTTPException(403)

app = FastAPI(dependencies=[Depends(authorize)])

def db():
    return sqlite3.connect(root/"jobs.db", isolation_level=None)

db().execute("CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, speed REAL, direction INTEGER, status TEXT)")

from datetime import datetime, timedelta

db().execute("""CREATE TABLE IF NOT EXISTS frames(
 id TEXT PRIMARY KEY, cycle TEXT, lead INTEGER, status TEXT)""")

class Run(BaseModel):
    first: int = Field(ge=0, le=18, strict=True)
    last: int = Field(ge=0, le=18, strict=True)

@app.post("/runs", status_code=202)
def submit(run: Run):
    if run.first > run.last:
        raise HTTPException(422, "Reversed range")
    try:
        cycle=datetime.strptime((root/"cycle").read_text().strip(),"%Y%m%d%H")
    except (OSError,ValueError):
        raise HTTPException(503,"No staged HRRR cycle")
    stamp=cycle.strftime("%Y%m%d%H")
    frames=[]
    for lead in range(run.first,run.last+1):
        if not (root/stamp/f"f{lead:02}.grib2").is_file():
            raise HTTPException(409,"Forecast hour unavailable")
        frames.append(dict(id=uuid.uuid4().hex, lead=lead,
                           valid=(cycle+timedelta(hours=lead)).strftime("%Y-%m-%d %H:00 UTC")))
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.executemany("INSERT INTO frames VALUES(?,?,?,'queued')",
                         [(f["id"],stamp,f["lead"]) for f in frames])
    return {"cycle":stamp,"frames":frames}

@app.get("/runs/{key}")
def status(key:str):
    row=db().execute("SELECT status FROM frames WHERE id=?", (key,)).fetchone()
    if not row:
        raise HTTPException(404)
    return {"status":row[0]}

@app.get("/runs/{key}/result")
def result(key:str):
    if status(key)["status"]!="done":
        raise HTTPException(409)
    return FileResponse(root/key/"grid.json")
