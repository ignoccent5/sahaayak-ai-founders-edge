from __future__ import annotations

import os
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from app.guardrails import redact_pii

DB_PATH = Path("/tmp/founder_edge.db") if os.environ.get("VERCEL") else Path(__file__).resolve().parent.parent / "founder_edge.db"


def get_conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS founders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                language TEXT NOT NULL,
                city TEXT NOT NULL,
                business_idea TEXT NOT NULL,
                monthly_budget_inr REAL NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS inventory_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                founder_id INTEGER NOT NULL,
                sku TEXT NOT NULL,
                unit_cost_inr REAL NOT NULL,
                selling_price_inr REAL NOT NULL,
                stock_qty INTEGER NOT NULL,
                reorder_level INTEGER NOT NULL
            )
            """
        )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="SahaayakAI — Founder's Edge Prototype",
    version="0.2.0",
    lifespan=lifespan,
)


class IdeaCheckRequest(BaseModel):
    founder_name: str = Field(..., min_length=1)
    language: Literal["en", "hi", "te"] = "te"
    city: str = "Vijayawada"
    idea: str = Field(..., min_length=5)
    unit_cost_inr: float = Field(..., gt=0)
    selling_price_inr: float = Field(..., gt=0)
    fixed_monthly_cost_inr: float = Field(..., ge=0)
    initial_budget_inr: float = Field(..., gt=0)


class InventoryUpsertRequest(BaseModel):
    founder_id: int
    sku: str = Field(..., min_length=1)
    unit_cost_inr: float = Field(..., gt=0)
    selling_price_inr: float = Field(..., gt=0)
    stock_qty: int = Field(..., ge=0)
    reorder_level: int = Field(..., ge=0)


class PitchRequest(BaseModel):
    language: Literal["en", "hi", "te"] = "te"
    business_name: str = Field(..., min_length=1)
    target_customer: str = Field(..., min_length=1)
    value_prop: str = Field(..., min_length=1)
    ask_inr: float = Field(..., gt=0)


def compute_unit_economics(
    unit_cost: float, selling_price: float, fixed_cost: float, budget: float
) -> dict:
    contribution = selling_price - unit_cost
    margin_pct = (contribution / selling_price) * 100 if selling_price else 0.0
    break_even_units = (fixed_cost / contribution) if contribution > 0 else None
    runway_months = (budget / fixed_cost) if fixed_cost > 0 else None

    red_flags: list[str] = []
    if contribution <= 0:
        red_flags.append("Negative or zero unit contribution: selling below cost.")
    elif margin_pct < 25:
        red_flags.append("Thin gross margin (<25%): packaging/delivery fees can erase profit.")
    if break_even_units is not None and break_even_units > 500:
        red_flags.append("High break-even volume (>500 units/mo) for a first-time founder.")
    if runway_months is not None and runway_months < 2:
        red_flags.append("Short cash runway (<2 months) before revenue stabilizes.")

    return {
        "contribution_per_unit_inr": round(contribution, 2),
        "gross_margin_pct": round(margin_pct, 1),
        "break_even_units_per_month": round(break_even_units, 1) if break_even_units else None,
        "runway_months_at_fixed_cost": round(runway_months, 1) if runway_months else None,
        "fatal_flaws": red_flags,
        "tomorrow_action": (
            "Pre-sell 10 units to neighbors or local groups before buying bulk inventory."
            if not red_flags
            else "Raise price by 15-20% or reduce packaging cost before spending initial budget."
        ),
    }


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "sahaayak-ai"}


@app.post("/api/pressure-test")
def pressure_test_idea(req: IdeaCheckRequest) -> dict:
    init_db()
    safe_idea = redact_pii(req.idea)
    econ = compute_unit_economics(
        req.unit_cost_inr,
        req.selling_price_inr,
        req.fixed_monthly_cost_inr,
        req.initial_budget_inr,
    )
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO founders (name, language, city, business_idea, monthly_budget_inr)
            VALUES (?, ?, ?, ?, ?)
            """,
            (redact_pii(req.founder_name), req.language, req.city, safe_idea, req.initial_budget_inr),
        )
        founder_id = cur.lastrowid

    return {
        "founder_id": founder_id,
        "language": req.language,
        "sanitized_idea": safe_idea,
        "unit_economics": econ,
        "compliance_checklist": [
            "Udyam Registration (free MSME portal check)",
            "Local Municipal Trade License / Shop Act verification",
            "GST registration check (threshold & inter-state supply rules)",
            "FSSAI registration check (food/beverage SKUs)",
        ],
        "scheme_matches": [
            {"name": "PM Mudra (Shishu/Kishore)", "status": "Indicative - verify eligibility"},
            {"name": "State Women / MSME Grant Track", "status": "Indicative - verify portal"},
        ],
    }


@app.post("/api/pitch-draft")
def draft_pitch(req: PitchRequest) -> dict:
    headers = {
        "en": "30-Second Founder Pitch",
        "hi": "30-सेकंड संस्थापक पिच",
        "te": "30-సెకన్ల ఫౌండర్ పిచ్",
    }
    biz = redact_pii(req.business_name)
    cust = redact_pii(req.target_customer)
    val = redact_pii(req.value_prop)
    summary = {
        "en": f"{biz} serves {cust} with {val}. Seeking INR {req.ask_inr:,.0f} for stock and working capital.",
        "hi": f"{biz}, {cust} के लिए {val} प्रदान करता है। स्टॉक और कार्यशील पूंजी के लिए ₹{req.ask_inr:,.0f} आवश्यक है।",
        "te": f"{biz}, {cust} కోసం {val} అందిస్తుంది. స్టాక్ మరియు నిర్వహణ కోసం ₹{req.ask_inr:,.0f} అవసరం.",
    }
    return {"header": headers[req.language], "pitch": summary[req.language]}


@app.post("/api/inventory")
def upsert_inventory(req: InventoryUpsertRequest) -> dict:
    init_db()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO inventory_items
                (founder_id, sku, unit_cost_inr, selling_price_inr, stock_qty, reorder_level)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                req.founder_id,
                redact_pii(req.sku),
                req.unit_cost_inr,
                req.selling_price_inr,
                req.stock_qty,
                req.reorder_level,
            ),
        )
    alert = req.stock_qty <= req.reorder_level
    return {
        "sku": req.sku,
        "reorder_alert": alert,
        "recommended_action": "Reorder now" if alert else "Stock healthy",
    }


@app.get("/api/inventory/{founder_id}")
def list_inventory(founder_id: int) -> dict:
    init_db()
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM inventory_items WHERE founder_id = ?", (founder_id,)
        ).fetchall()
    if not rows:
        raise HTTPException(status_code=404, detail="No inventory found for founder")
    return {"items": [dict(r) for r in rows]}


@app.get("/", response_class=HTMLResponse)
def ui() -> str:
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>SahaayakAI — Founder's Edge</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 780px; margin: 2rem auto; padding: 0 1rem; }
    .card { border: 1px solid #ddd; border-radius: 10px; padding: 1rem; margin-bottom: 1rem; }
    label { display: block; margin-top: 0.5rem; font-weight: 600; }
    input, select, button { margin-top: 0.25rem; padding: 0.5rem; width: 100%; box-sizing: border-box; }
    button { background: #111827; color: #fff; border: 0; border-radius: 6px; cursor: pointer; margin-top: 0.75rem; }
    pre { background: #f3f4f6; padding: 0.75rem; border-radius: 8px; overflow-x: auto; }
  </style>
</head>
<body>
  <h1>SahaayakAI — Founder's Edge Copilot</h1>
  <p>Interactive prototype for idea stress-testing, vernacular pitch drafts, and inventory alerts. <a href="/docs">API Docs</a></p>

  <div class="card">
    <h3>1. Pressure-Test Business Idea</h3>
    <form id="ideaForm">
      <label>Founder Name <input name="founder_name" value="Lakshmi Devi" required /></label>
      <label>Language
        <select name="language">
          <option value="te" selected>Telugu (te)</option>
          <option value="hi">Hindi (hi)</option>
          <option value="en">English (en)</option>
        </select>
      </label>
      <label>City <input name="city" value="Kakinada" required /></label>
      <label>Idea <input name="idea" value="Home-style millet snacks & pickles" required /></label>
      <label>Unit Cost (INR) <input type="number" step="0.1" name="unit_cost_inr" value="85" required /></label>
      <label>Selling Price (INR) <input type="number" step="0.1" name="selling_price_inr" value="140" required /></label>
      <label>Fixed Monthly Cost (INR) <input type="number" step="1" name="fixed_monthly_cost_inr" value="8000" required /></label>
      <label>Initial Budget (INR) <input type="number" step="1" name="initial_budget_inr" value="35000" required /></label>
      <button type="submit">Run Pressure Test</button>
    </form>
    <pre id="ideaOut">Waiting for run...</pre>
  </div>

  <script>
    document.getElementById("ideaForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const payload = Object.fromEntries(fd.entries());
      for (const k of ["unit_cost_inr", "selling_price_inr", "fixed_monthly_cost_inr", "initial_budget_inr"]) {
        payload[k] = Number(payload[k]);
      }
      const res = await fetch("/api/pressure-test", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      document.getElementById("ideaOut").textContent = JSON.stringify(await res.json(), null, 2);
    });
  </script>
</body>
</html>"""
