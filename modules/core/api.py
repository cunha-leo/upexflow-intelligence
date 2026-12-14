"""Core portfolio and product routes; no marketing-specific logic."""
import re


def _name(data):
    value = data.get("name")
    if isinstance(value, str) and 2 <= len(value.strip()) <= 150:
        return value.strip()
    return None


def _slug(data):
    value = data.get("slug")
    if isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", value):
        return value
    return None


def get(path, db):
    if path == "/api/portfolios":
        return 200, db("SELECT id,name,slug FROM core.portfolios ORDER BY id")
    if path == "/api/products":
        return 200, db("SELECT id,portfolio_id,name,slug FROM core.products ORDER BY id")
    return None


def post(path, data, db):
    if path not in ("/api/portfolios", "/api/products"):
        return None
    name, slug = _name(data), _slug(data)
    if not name:
        return 400, {"error": "invalid_name"}
    if not slug:
        return 400, {"error": "invalid_slug"}
    if path == "/api/portfolios":
        rows = db("INSERT INTO core.portfolios(name,slug) VALUES (%s,%s) RETURNING id,name,slug",
                  (name, slug))
    else:
        rows = db("INSERT INTO core.products(portfolio_id,name,slug) VALUES (%s,%s,%s) RETURNING id,name,slug",
                  (int(data["portfolio_id"]), name, slug))
    return 201, rows[0]
