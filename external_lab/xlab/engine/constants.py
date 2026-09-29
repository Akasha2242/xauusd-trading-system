"""Constants copied from XAUUSD_5M_Research_Strategy_v2_3_DEEP_LAB.pine."""

# State machine codes
ST_WAIT = 0
ST_RANGE = 1
ST_BUY_ARMED = 2
ST_SELL_ARMED = 3
ST_BUY_CONF = 4
ST_SELL_CONF = 5
ST_BUY_RETEST = 6
ST_SELL_RETEST = 7
ST_BUY_HIT = 8
ST_SELL_HIT = 9
ST_BUY_INV = 10
ST_SELL_INV = 11
ST_BUY_MOVED = 12
ST_SELL_MOVED = 13
ST_BUY_RTC = 14
ST_SELL_RTC = 15

# Modes
M_CTRL = 0
M_A = 1       # PHASE2 first-wave A (level memory) — secondary parity diagnostics only
M_E = 5       # PHASE2 first-wave E (clustered zones) — secondary parity diagnostics only
M_AE = 6

# Structure codes (f_classify)
S_BEAR = -1
S_RANGE = 0
S_BULL = 1
S_TRANS = 2

# Level / setup origin codes
SRC_PIV = 0
SRC_MEM = 1
SRC_PDH = 2
SRC_PDL = 3
SRC_PWH = 4
SRC_PWL = 5
SRC_ASH = 6
SRC_ASL = 7
SRC_NAMES = {SRC_PIV: "PIV", SRC_MEM: "MEM", SRC_PDH: "PDH", SRC_PDL: "PDL",
             SRC_PWH: "PWH", SRC_PWL: "PWL", SRC_ASH: "ASH", SRC_ASL: "ASL"}

# Exit codes
EX_TARGET = 1
EX_STOP = 2
EX_THESIS = 3
EX_AMBIG = 4
EX_ENGINE = 5
EX_GAPSTOP = 6
EX_TIME = 7
EX_NAMES = {0: "OPEN", EX_TARGET: "TARGET", EX_STOP: "STOP", EX_THESIS: "THESIS", EX_AMBIG: "AMBIG",
            EX_ENGINE: "ENGINE", EX_GAPSTOP: "GAP (excl.)", EX_TIME: "TIME"}

# Ledger kinds
K_BASE = 0
K_TOUCH = 1
K_CONT = 2
K_ROLL = 3
K_TIME = 4
K_CAL = 5

VARIANTS = ["B0", "T1", "T2", "T3", "T4", "T5"]
VARIANT_NAMES = {"B0": "B0 BASE CLOSE", "T1": "T1 TOUCH", "T2": "T2 REJ + CONT",
                 "T3": "T3 ROLLOVER EXCL", "T4": "T4 TIME STOP", "T5": "T5 CALENDAR LEVELS"}
VARIANT_KIND = {"B0": K_BASE, "T1": K_TOUCH, "T2": K_CONT, "T3": K_ROLL, "T4": K_TIME, "T5": K_CAL}
# Which engine drives each ledger: eB = A+E close rejection, eT = touch, eC = calendar
VARIANT_ENGINE = {"B0": "B", "T1": "T", "T2": "B", "T3": "B", "T4": "B", "T5": "C"}

SESSION_NAMES = ["ROLL", "ASIA", "LONDON", "NY", "LCLOSE", "OTHER"]
