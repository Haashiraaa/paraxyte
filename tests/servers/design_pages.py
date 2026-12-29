"""One page with planted design mistakes, and the same page done well."""
from __future__ import annotations

BAD = """<!doctype html><html><head><meta name="viewport" content="width=device-width, user-scalable=no"></head>
<body style="font-family: Georgia; font-size: 16px; color: #222222">
<img src="/shoe.jpg"><img src="/gone.jpg" alt="A shoe">
<p style="color: #bbbbbb; background: #ffffff">Hard to read</p>
<p style="font-size: 9px; color: #232323">Terms</p>
<p style="font-family: Arial; color: #242424">One</p><p style="font-family: Verdana; font-size: 17px">Two</p>
<p style="font-family: Courier; font-size: 18px">Three</p><p style="font-size: 19px">4</p>
<p style="font-size: 20px">5</p><p style="font-size: 21px">6</p><p style="font-size: 22px">7</p>
<p style="font-size: 23px">8</p>
<input name="email"><button></button><a href="/cart"></a>
<div style="width: 1500px">Wide</div><script>pay()</script></body></html>"""

GOOD = """<!doctype html><html lang="en"><head><title>Shop</title>
<meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body style="font-family: Arial; font-size: 16px; color: #222222; background: #ffffff">
<main><h1>Shoes</h1><p>Red ones and blue ones.</p>
<label for="email">Email</label> <input id="email" style="font: inherit; height: 40px">
<button style="font: inherit; height: 44px">Send</button></main></body></html>"""

OLD = GOOD.replace('<meta name="viewport" content="width=device-width, initial-scale=1">', "")
