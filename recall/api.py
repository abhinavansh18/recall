from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from . import Index, WEB

app = FastAPI(title="Recall synthetic demo")


@app.get("/")
async def home():
    return FileResponse(WEB/"index.html")


@app.get("/sample.json")
async def samples():
    return FileResponse(WEB/"sample.json")


@app.get("/search")
async def search(q: str = Query("",max_length=160), k: int = Query(10,ge=1,le=50)):
    index = Index()
    try:
        index.sync()
        return index.search(q,k)
    finally:
        index.db.close()
