# Research Rules

Persistent rules for all research and development work in this repository.
These rules apply to every session, human or AI, until explicitly changed by the repository owner.

## 1. Baseline Protection

- `XAUUSD_5M_Structure_Zones_v1_1.pine.txt` is the current baseline.
- Never overwrite, rename, delete, reformat or silently modify it.
- Future research strategies and indicators must use new filenames.

## 2. Reference Purpose

- Everything under `references/` is research material.
- References are not automatically trusted.
- Do not blindly combine their logic.
- Identify redundancy, repainting / future-leak risk and questionable assumptions.

## 3. Licensing Restrictions

| Reference | Status | Rule |
|---|---|---|
| `04_Liquidity_Entry_Zones` | Licensing unclear | Study concepts only unless licensing is independently verified. Do not copy its source into our final implementation. |
| `07_Supply_Demand_Zones_Pro` | Licensing unclear | Study concepts only unless licensing is independently verified. Do not copy its source into our final implementation. |
| `06_LuxAlgo_Smart_Money_Concepts` | CC BY-NC-SA 4.0 | Study architecture and concepts only. Do not copy substantial source into our final v2. |
| `10_LuxAlgo_Order_Blocks_Breakers` | CC BY-NC-SA 4.0 | Study architecture and concepts only. Do not copy substantial source into our final v2. |
| `02_MarketLogic_Confluence_SR_MTF` | Depends on `Market_Logic_India/ml_calib/2` | The library source is not present. Do not invent its implementation or claim it was fully audited. |

## 4. Research Principles

- No repainting or future leak.
- Completed 5M candle confirmation remains fundamental unless testing gives a strong reason otherwise.
- Do not treat a touch as an automatic BUY/SELL.
- Do not create fake probability / confidence percentages.
- Do not assume more confluence is better.
- Treat correlated indicators as potentially redundant.
- Every added feature must earn its place through testing.
- Prefer simpler architecture when performance is comparable.
- Preserve WAIT / no-trade states.
- No automatic order execution.
- Never interact with a broker or FTMO account.

## 5. Copyright

- Open-source references may be studied according to their licenses.
- Protected / paid / invite-only systems may only be studied from publicly documented behavior and concepts.
- Do not use leaked or pirated proprietary source.
- Final v2 should be our own implementation.
