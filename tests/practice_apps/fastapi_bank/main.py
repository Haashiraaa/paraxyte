"""A small bank API, full of mistakes on purpose. Never run it. They are listed in expected.toml."""
import os
import random
import sqlite3
import subprocess
import time

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True)
db = sqlite3.connect("bank.db")
JWT_SECRET = "practice-only-not-a-real-secret"


@app.get("/accounts")
def accounts(owner: str):
    return db.execute(f"SELECT * FROM accounts WHERE owner = '{owner}'").fetchall()


@app.get("/payments")
async def payments(request: Request):
    month = request.query_params["month"]
    return db.execute("SELECT * FROM payments WHERE month = " + month).fetchall()


@app.post("/statement")
def statement(account: str):
    return subprocess.run(f"make-statement {account}", shell=True).returncode


@app.get("/files/{name:path}")
def files(name: str):
    return FileResponse("statements/" + name)


@app.get("/rates")
def rates(source: str):
    return httpx.get(source, timeout=5).json()


@app.get("/leave")
def leave(to: str):
    return RedirectResponse(to)


@app.get("/hello", response_class=HTMLResponse)
def hello(name: str):
    return HTMLResponse("<h1>Hello " + name + "</h1>")


@app.post("/code")
def login_code():
    return {"code": random.randint(100000, 999999)}


@app.get("/slow")
async def slow():
    time.sleep(2)
    return "done"


@app.get("/safe/accounts/{number}")
def safe_account(number: int, owner: str):
    """Written the right way: nothing may be reported here."""
    folder = os.environ["STATEMENTS"]
    row = db.execute("SELECT * FROM accounts WHERE id = ? AND owner = ?", (number, owner)).fetchone()
    return {"row": row, "folder": folder, "page": f"{number}"}


@app.get("/safe/files/{number}")
def safe_file(number: int):
    return FileResponse(f"statements/{number}.pdf")
