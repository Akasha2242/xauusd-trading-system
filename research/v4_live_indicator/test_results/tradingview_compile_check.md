# TradingView compile check — XAUUSD_5M_Structure_Zones_v4_LIVE.pine.txt

**Date:** 2026-09-30.

## Method

- **Where:** TradingView's own Pine Editor, opened as a guest (not signed in) on the chart `OANDA:XAUUSD`, 5 minutes.
- **How the text got there:** it was sent into the page in chunks.
- **Transfer check:** each chunk and the full text were verified by SHA-256 against the local file before loading.
- **What was read:** after loading, the editor's own Pine v6 language-server diagnostics (`getCurrentModelMarkers()`).

## Transfer and diagnostics

| Item | Value |
|---|---|
| File lines | 2 450 (LF-normalised text; the file itself uses CRLF) |
| SHA-256 of the LF text loaded into the editor | `b5401bdc34c9e30c…`, identical to the local build |
| SHA-256 of the file (CRLF) | `13064e6072c77371c5ff5c9d15b332923427d119cfbfb07daa9eaf01b8e7d9fc` |
| Errors | **0** |
| Warnings | **0** |

## Controls

Each control proves the diagnostics really cover the whole script:

| Deliberate fault appended | Diagnostic reported |
|---|---|
| Undeclared identifier (line 2452) | `Undeclared identifier "undefinedSentinelY"` |
| Type mismatch | `Cannot assign a value of the "const string" type … declared with the "const float" type` |
| Wrong argument type in `label.new` | `Cannot call "label.new" with argument "text"="5" … "series string" is expected` |

After each control the clean file was restored, and it again reported 0 diagnostics.

## What this proves

- The script passes TradingView's Pine v6 compiler front end: syntax, identifiers and types.

## Not verified here

- **Adding the script to a chart.** TradingView requires a signed-in account for that, and this session does not sign in.
- **Runtime behaviour**, such as runtime-only errors or on-chart rendering.

The engine event parity with v3.1.2 does not depend on a chart run. It is proven by construction (`../ENGINE_PARITY_REPORT.md`).
