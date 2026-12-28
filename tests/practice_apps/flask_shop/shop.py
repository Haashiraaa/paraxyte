"""A small shop, full of mistakes on purpose. Never run it. Each mistake is listed in expected.toml."""
import hashlib
import os
import pickle
import sqlite3
import subprocess

import requests
from flask import Flask, redirect, request
from markupsafe import escape

from models import Product, User

app = Flask(__name__)
app.secret_key = "practice-only-not-a-real-key"
db = sqlite3.connect("shop.db")


@app.get("/orders")
def orders():
    status = request.args["status"]
    return db.execute(f"SELECT * FROM orders WHERE status = '{status}'").fetchall()


@app.get("/ping")
def ping():
    host = request.args["host"]
    return subprocess.check_output("ping -c 1 " + host, shell=True)


@app.get("/file")
def file():
    return open("uploads/" + request.args["name"]).read()


@app.get("/preview")
def preview():
    return requests.get(request.args["url"], timeout=5).text


@app.get("/go")
def go():
    return redirect(request.args["next"])


@app.get("/buyers")
def buyers():
    names = []
    for product in Product.query.all():
        owner = User.query.get(product.owner_id)
        names.append(owner.name)
    return names


@app.post("/cart")
def cart():
    return pickle.loads(request.data)


@app.get("/hello")
def hello():
    name = request.args["name"]
    return f"<h1>Hello {name}</h1>"


@app.get("/safe-hello")
def safe_hello():
    """Written the right way: nothing may be reported here."""
    return f"<h1>Hello {escape(request.args['name'])}</h1>"


@app.get("/invoices/<path:name>")
def invoice(name):
    return open("invoices/" + name).read()


@app.get("/receipts/<int:number>")
def safe_receipt(number: int):
    """Written the right way: nothing may be reported here."""
    return open(f"receipts/{number}.txt").read()


def add(item, basket=[]):
    basket.append(item)
    return basket


def fingerprint(password):
    return hashlib.md5(password.encode()).hexdigest()


def total(prices):
    try:
        return sum(prices) + shipping
    except:
        pass


def safe_order(number):
    """Written the right way: nothing may be reported here."""
    return db.execute("SELECT * FROM orders WHERE id = ?", (number,)).fetchone()


def safe_key():
    return os.environ["SECRET_KEY"]


if __name__ == "__main__":
    app.run(debug=True)
