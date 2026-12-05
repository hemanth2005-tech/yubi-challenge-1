from __future__ import annotations

from datetime import date
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from src.daycount import DayCountConvention
from src.instruments import Bond, Frequency
from src.pricing import price_from_yield, yield_from_price
from src.risk import compute_risk_metrics

app = FastAPI(title="Yubi High-Precision Bond Pricing Engine", version="1.0.0")


class BondPriceRequest(BaseModel):
    issue_date: date
    maturity_date: date
    settlement_date: date
    coupon_rate: float
    frequency: int = 2
    day_count: str = "30/360_US"
    face_value: float = 100.0
    ytm: float


class YtmRequest(BaseModel):
    issue_date: date
    maturity_date: date
    settlement_date: date
    coupon_rate: float
    frequency: int = 2
    day_count: str = "30/360_US"
    face_value: float = 100.0
    clean_price: float


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/price")
def price_endpoint(req: BondPriceRequest) -> dict:
    try:
        bond = Bond(
            issue_date=req.issue_date,
            maturity_date=req.maturity_date,
            coupon_rate=req.coupon_rate,
            frequency=Frequency(req.frequency),
            day_count=DayCountConvention(req.day_count),
            face_value=req.face_value,
        )
        px = price_from_yield(bond, req.settlement_date, req.ytm)
        risk = compute_risk_metrics(bond, req.settlement_date, req.ytm)
        return {
            "clean_price": px.clean_price,
            "dirty_price": px.dirty_price,
            "accrued_interest": px.accrued_interest,
            "macaulay_duration": risk.macaulay_duration,
            "modified_duration": risk.modified_duration,
            "convexity": risk.convexity,
            "dv01": risk.dv01,
            "price_semi_elasticity": risk.price_semi_elasticity,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/ytm")
def ytm_endpoint(req: YtmRequest) -> dict:
    try:
        bond = Bond(
            issue_date=req.issue_date,
            maturity_date=req.maturity_date,
            coupon_rate=req.coupon_rate,
            frequency=Frequency(req.frequency),
            day_count=DayCountConvention(req.day_count),
            face_value=req.face_value,
        )
        ytm = yield_from_price(bond, req.settlement_date, req.clean_price, is_clean=True)
        return {"ytm": ytm}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
