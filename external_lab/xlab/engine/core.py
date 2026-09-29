"""Exact port of the DEEP LAB engine (PHASE2 A+E engine + the three [LAB] hooks).

Source: XAUUSD_5M_Research_Strategy_v2_3_DEEP_LAB.pine
  f_dist, f_pushP, f_markBroken, f_invFresh, f_target, f_cluster, f_lockMeta, f_adoptLevel,
  f_adoptCal, f_adopt, f_confMeta, f_track, f_engine, f_plan, f_boDiag, shared pivot step.

Conventions: float na = nan; int na = None. bar_index = i (0-based index of the loaded bar).
Pine comparisons with na are false; Python's nan comparisons are also false for <, <=, >, >=, ==.
Every `!=` on a possibly-na operand is guarded exactly like the Pine source.
"""
from __future__ import annotations

from ..config import MODE_USD, EngineParams, LabConst
from ..pine.ta import isna, nz
from .constants import (M_A, M_AE, M_CTRL, M_E, SRC_ASH, SRC_ASL, SRC_MEM, SRC_PDH, SRC_PDL, SRC_PIV, SRC_PWH,
                        SRC_PWL, ST_BUY_ARMED, ST_BUY_CONF, ST_BUY_HIT, ST_BUY_INV, ST_BUY_MOVED,
                        ST_BUY_RETEST, ST_BUY_RTC, ST_RANGE, ST_SELL_ARMED, ST_SELL_CONF, ST_SELL_HIT,
                        ST_SELL_INV, ST_SELL_MOVED, ST_SELL_RETEST, ST_SELL_RTC, ST_WAIT)

NA = float("nan")


def f_dist(mode, usd, mult, atrV):
    return usd if mode == MODE_USD else mult * atrV


def f_isA(mode):
    # PHASE2: f_isA(int mode) => mode == M_A or mode == M_AE   (DEEP LAB only ever uses M_AE / M_CTRL)
    return mode == M_A or mode == M_AE


def f_isE(mode):
    # PHASE2: f_isE(int mode) => mode == M_E or mode == M_AE
    return mode == M_E or mode == M_AE


class Pivot:
    __slots__ = ("price", "bar", "confBar", "kind", "brokenBar")

    def __init__(self, price, bar, confBar, kind):
        self.price = price
        self.bar = bar
        self.confBar = confBar
        self.kind = kind
        self.brokenBar = None


class MLvl:
    __slots__ = ("price", "origRole", "role", "confBar", "breakBar", "buf", "active", "adopted", "retireBar")

    def __init__(self, price, origRole, role, confBar, breakBar, buf):
        self.price = price
        self.origRole = origRole
        self.role = role
        self.confBar = confBar
        self.breakBar = breakBar
        self.buf = buf
        self.active = True
        self.adopted = False
        self.retireBar = None


class PivotStore:
    """SHARED PIVOT STORAGE: majPH/majPL/minPH/minPL, filled once per confirmed bar."""

    def __init__(self, cap):
        self.cap = cap
        self.majPH: list[Pivot] = []
        self.majPL: list[Pivot] = []
        self.minPH: list[Pivot] = []
        self.minPL: list[Pivot] = []
        # intact subsets (brokenBar is na and still stored) - an exact speed-up of f_markBroken,
        # which only ever writes brokenBar on pivots whose brokenBar is na.
        self._intact = {id(self.majPH): [], id(self.majPL): [], id(self.minPH): [], id(self.minPL): []}

    def _push(self, arr, p):
        # f_pushP
        arr.append(p)
        self._intact[id(arr)].append(p)
        if len(arr) > self.cap:
            old = arr.pop(0)
            lst = self._intact[id(arr)]
            if old.brokenBar is None:
                lst.remove(old)

    def _mark(self, arr, close, tol, i):
        # f_markBroken: close beyond level by tol marks the pivot broken (first bar only)
        lst = self._intact[id(arr)]
        keep = []
        for p in lst:
            if (p.kind == 1 and close > p.price + tol) or (p.kind == -1 and close < p.price - tol):
                p.brokenBar = i
            else:
                keep.append(p)
        self._intact[id(arr)] = keep

    def step(self, ctx, i):
        """Shared step (identical to PHASE2): store confirmed pivots, then mark decisively broken pivots."""
        p = ctx.params
        if not isna(ctx.mph[i]):
            self._push(self.minPH, Pivot(ctx.mph[i], i - p.min_r, i, 1))
        if not isna(ctx.mpl[i]):
            self._push(self.minPL, Pivot(ctx.mpl[i], i - p.min_r, i, -1))
        if not isna(ctx.ph5[i]):
            self._push(self.majPH, Pivot(ctx.ph5[i], i - p.p5r, i, 1))
        if not isna(ctx.pl5[i]):
            self._push(self.majPL, Pivot(ctx.pl5[i], i - p.p5r, i, -1))
        breakTol = f_dist(p.trig_mode, p.trig_usd, p.trig_atr, ctx.atr[i])
        c = ctx.close[i]
        self._mark(self.majPH, c, breakTol, i)
        self._mark(self.majPL, c, breakTol, i)
        self._mark(self.minPH, c, breakTol, i)
        self._mark(self.minPL, c, breakTol, i)


def f_invFresh(arr, lvl, d, maxAge, i):
    res = NA
    n = len(arr)
    if n > 0 and not isna(lvl):
        for k in range(n - 1, -1, -1):
            p = arr[k]
            if i - p.bar > maxAge:
                break
            side = p.price < lvl if d == 1 else p.price > lvl
            if side and p.brokenBar is None:
                res = p.price
                break
    return res


def f_lastBelowAny(arr, lvl):
    if len(arr) and not isna(lvl):
        for k in range(len(arr) - 1, -1, -1):
            if arr[k].price < lvl:
                return arr[k].price
    return NA


def f_lastAboveAny(arr, lvl):
    if len(arr) and not isna(lvl):
        for k in range(len(arr) - 1, -1, -1):
            if arr[k].price > lvl:
                return arr[k].price
    return NA


def f_target(arr, lvl, d, fresh, maxAge, i):
    best = NA
    if not isna(lvl):
        for p in arr:
            ok = p.price > lvl if d == 1 else p.price < lvl
            if fresh:
                ok = ok and p.brokenBar is None and (i - p.bar) <= maxAge and p.confBar < i
            if ok and (isna(best) or (p.price < best if d == 1 else p.price > best)):
                best = p.price
    return best


def f_cluster(arr, anchor, tol, maxW, maxAge, i):
    top = anchor
    bot = anchor
    for _ps in range(3):
        for p in arr:
            if p.brokenBar is None and i - p.bar <= maxAge and p.confBar <= i:
                if p.price > top and p.price - top <= tol and p.price - bot <= maxW:
                    top = p.price
                elif p.price < bot and bot - p.price <= tol and top - p.price <= maxW:
                    bot = p.price
    n = 0
    for p in arr:
        if p.brokenBar is None and i - p.bar <= maxAge and p.confBar <= i and p.price >= bot and p.price <= top:
            n += 1
    return top, bot, n


def f_firstHi(hs, lvl, start):
    n = len(hs)
    if start >= 0 and start < n:
        for k in range(start, n):
            if hs[k] >= lvl:
                return k
    return -1


def f_firstLo(ls, lvl, start):
    n = len(ls)
    if start >= 0 and start < n:
        for k in range(start, n):
            if ls[k] <= lvl:
                return k
    return -1


def f_firstFav(hs, ls, d, lvl, start):
    return f_firstHi(hs, lvl, start) if d == 1 else f_firstLo(ls, lvl, start)


def f_firstAdv(hs, ls, d, lvl, start):
    return f_firstLo(ls, lvl, start) if d == 1 else f_firstHi(hs, lvl, start)


def f_touchAfterAway(hs, ls, d, awayLvl, zNear):
    res = 0
    if len(hs) > 1:
        ia = f_firstFav(hs, ls, d, awayLvl, 0)
        if ia >= 0:
            sameMinute = ls[ia] <= zNear if d == 1 else hs[ia] >= zNear
            ib = f_firstAdv(hs, ls, d, zNear, ia + 1)
            res = 1 if ib >= 0 else (0 if sameMinute else -1)
    return res


def f_orderAdvFav(hs, ls, d, advLvl, favLvl):
    """Which came first inside the 5M bar: adverse A (1) or favourable B (-1); 0 = unknown."""
    res = 0
    if len(hs) > 1:
        ia = f_firstAdv(hs, ls, d, advLvl, 0)
        ib = f_firstFav(hs, ls, d, favLvl, 0)
        if ia >= 0 and ib >= 0:
            res = 1 if ia < ib else (-1 if ia > ib else 0)
    return res


class Engine:
    """One `Eng` object (+ its `EngX`) and the per-engine functions of the DEEP LAB script."""

    _EV = ("evBuyArmed", "evSellArmed", "evBuyConf", "evSellConf", "evBuyHit", "evSellHit", "evBuyInv",
           "evSellInv", "evBuyMoved", "evSellMoved", "evBuyReady", "evSellReady", "evBuyRtc", "evSellRtc",
           "evUnknown", "evBuyLock", "evSellLock", "evInvPreRtc", "evInvPostRtc", "evBuyRtcPlan",
           "evSellRtcPlan", "evBuyRtcNoPlan", "evSellRtcNoPlan", "evMemAdopt", "evMemRetire", "evClustChanged")

    def __init__(self, name, ctx, pivots: PivotStore, touch=False, cal=False, mode=M_AE, h1=None):
        self.name = name
        self.ctx = ctx
        self.pv = pivots
        self.p: EngineParams = ctx.params
        self.lc: LabConst = ctx.lab
        self.mode = mode
        self.sigAllowed = True  # XAUUSD 5M (symbol/TF gate satisfied by construction)
        # ---- Eng fields ----
        self.state = ST_WAIT
        self.rebuildPending = False
        self.lastEvent = "—"
        self.lastUnknown = "none"
        self.resLevel = NA
        self.resBar = None
        self.resBuf = NA
        self.resZone = NA
        self.resLockBar = None
        self.supLevel = NA
        self.supBar = None
        self.supBuf = NA
        self.supZone = NA
        self.supLockBar = None
        self.setDir = 0
        self.setLevel = NA
        self.setTrig = NA
        self.setConfBar = None
        self.setConfTime = None
        self.setConfClose = NA
        self.setZoneTop = NA
        self.setZoneBot = NA
        self.setInv = NA
        self.setTp1 = NA
        self.setTp2 = NA
        self.setTp1Proj = False
        self.setTp2Proj = False
        self.setReclaim = NA
        self.setMoveDist = NA
        self.setMoved = False
        self.setReady = False
        self.setHit = False
        self.setRtc = False
        self.setRtcClose = NA
        self.setRtcBar = None
        self.retestStatus = "N/A"
        for k in self._EV:
            setattr(self, k, False)
        self.evResetWhy = ""
        self.tradePlanValid = False
        self.planGap = "NO ACTIVE SETUP"
        self.resSrc = 0
        self.supSrc = 0
        self.resZoneBot = NA
        self.supZoneTop = NA
        self.resMembers = 0
        self.supMembers = 0
        self.resClust = False
        self.supClust = False
        self.resTol = NA
        self.supTol = NA
        self.resAtrL = NA
        self.supAtrL = NA
        self.resArmed = False
        self.resTestOpen = False
        self.resTestBar = None
        self.resTests = 0
        self.resHolds = 0
        self.resBreaks = 0
        self.resAbs = 0
        self.resLastTest = None
        self.resLastDep = None
        self.supArmed = False
        self.supTestOpen = False
        self.supTestBar = None
        self.supTests = 0
        self.supHolds = 0
        self.supBreaks = 0
        self.supAbs = 0
        self.supLastTest = None
        self.supLastDep = None
        self.setSrc = 0
        self.setTests = 0
        self.setHolds = 0
        self.setAge = 0
        self.setClust = False
        self.setMembers = 1
        self.resAnchor = NA
        self.supAnchor = NA
        self.resMemBreak = None
        self.supMemBreak = None
        self.resMemOrig = 0
        self.supMemOrig = 0
        self.setAnchor = NA
        self.setClW = 0.0
        self.setMemBreak = None
        self.setMemOrig = 0
        self.mem: list[MLvl] = []
        # ---- EngX ----
        self.touch = touch
        self.h1 = h1              # research/43 H1: None (frozen B0) | 'reset' | 'expiry'
        self.setNoPlan = False
        self.cal = cal
        self.usedPDH = NA
        self.usedPDL = NA
        self.usedPWH = NA
        self.usedPWL = NA
        self.usedASH = NA
        self.usedASL = NA
        self.adPDH = self.adPDL = self.adPWH = self.adPWL = self.adASH = self.adASL = 0
        self.adoptLog = []        # (bar, origin) of every calendar adoption (T5 reporting; diagnostic only)
        self.bRng = NA
        self.bBody = NA
        self.bLoc = NA
        self.bBeyond = NA
        self.bGap = False
        self.bCR = NA
        self.bVR = NA

    # ---------------------------------------------------------------- f_resetEv
    def reset_events(self):
        for k in self._EV:
            setattr(self, k, False)
        self.evResetWhy = ""

    # ---------------------------------------------------------------- f_lockMeta
    def lock_meta(self, side, src, mode, i):
        p = self.p
        atr = self.ctx.atr[i]
        t = f_dist(p.ent_mode, p.ent_usd, p.ent_atr, atr)
        if side == 1:
            self.resAnchor = self.resLevel
            self.resMemBreak = None
            self.resMemOrig = 0
            self.resSrc = src
            self.resTol = t
            self.resAtrL = atr
            self.resZoneBot = self.resLevel
            self.resMembers = 1
            self.resClust = False
            if f_isE(mode) and src == SRC_PIV:
                zt, zb, zn = f_cluster(self.pv.majPH, self.resLevel, self.lc.clust_tol_atr * atr,
                                       self.lc.clust_maxw_atr * atr, p.max_tgt_age, i)
                self.resClust = zt != self.resLevel or zb != self.resLevel
                self.evClustChanged = self.resClust
                self.resLevel = zt
                self.resZoneBot = zb
                self.resMembers = zn
            self.resArmed = False
            self.resTestOpen = False
            self.resTests = 0
            self.resHolds = 0
            self.resBreaks = 0
            self.resAbs = 0
            self.resLastTest = None
            self.resLastDep = None
        else:
            self.supAnchor = self.supLevel
            self.supMemBreak = None
            self.supMemOrig = 0
            self.supSrc = src
            self.supTol = t
            self.supAtrL = atr
            self.supZoneTop = self.supLevel
            self.supMembers = 1
            self.supClust = False
            if f_isE(mode) and src == SRC_PIV:
                zt, zb, zn = f_cluster(self.pv.majPL, self.supLevel, self.lc.clust_tol_atr * atr,
                                       self.lc.clust_maxw_atr * atr, p.max_tgt_age, i)
                self.supClust = zt != self.supLevel or zb != self.supLevel
                self.evClustChanged = self.supClust
                self.supLevel = zb
                self.supZoneTop = zt
                self.supMembers = zn
            self.supArmed = False
            self.supTestOpen = False
            self.supTests = 0
            self.supHolds = 0
            self.supBreaks = 0
            self.supAbs = 0
            self.supLastTest = None
            self.supLastDep = None

    # ---------------------------------------------------------------- f_adoptLevel
    def adopt_level(self, side, price, src, i):
        p = self.p
        atr = self.ctx.atr[i]
        if side == 1:
            self.resLevel = price
            self.resBar = i
            self.resLockBar = i
            self.evBuyLock = True
            self.resBuf = f_dist(p.trig_mode, p.trig_usd, p.trig_atr, atr)
            self.resZone = f_dist(p.zone_mode, p.zone_usd, p.zone_atr, atr)
        else:
            self.supLevel = price
            self.supBar = i
            self.supLockBar = i
            self.evSellLock = True
            self.supBuf = f_dist(p.trig_mode, p.trig_usd, p.trig_atr, atr)
            self.supZone = f_dist(p.zone_mode, p.zone_usd, p.zone_atr, atr)
        self.lock_meta(side, src, M_CTRL, i)

    # ---------------------------------------------------------------- f_adoptCal  [LAB] T5
    def adopt_cal(self, i):
        c = self.ctx
        close = c.close[i]
        pdH, pdL, pwH, pwL, asHv, asLv = c.pdH[i], c.pdL[i], c.pwH[i], c.pwL[i], c.asHv[i], c.asLv[i]
        rv = NA
        rs = -1
        if not isna(pdH) and pdH > close and (isna(self.resLevel) or pdH < self.resLevel) and (isna(self.usedPDH) or pdH != self.usedPDH):
            rv = pdH
            rs = SRC_PDH
        if not isna(pwH) and pwH > close and (isna(self.resLevel) or pwH < self.resLevel) and (isna(self.usedPWH) or pwH != self.usedPWH) and (isna(rv) or pwH < rv):
            rv = pwH
            rs = SRC_PWH
        if not isna(asHv) and asHv > close and (isna(self.resLevel) or asHv < self.resLevel) and (isna(self.usedASH) or asHv != self.usedASH) and (isna(rv) or asHv < rv):
            rv = asHv
            rs = SRC_ASH
        if rs >= 0:
            self.adoptLog.append((i, rs))
            self.usedPDH = rv if (not isna(pdH) and pdH == rv) else self.usedPDH
            self.usedPWH = rv if (not isna(pwH) and pwH == rv) else self.usedPWH
            self.usedASH = rv if (not isna(asHv) and asHv == rv) else self.usedASH
            self.adPDH += 1 if rs == SRC_PDH else 0
            self.adPWH += 1 if rs == SRC_PWH else 0
            self.adASH += 1 if rs == SRC_ASH else 0
            self.adopt_level(1, rv, rs, i)
        sv = NA
        ss = -1
        if not isna(pdL) and pdL < close and (isna(self.supLevel) or pdL > self.supLevel) and (isna(self.usedPDL) or pdL != self.usedPDL):
            sv = pdL
            ss = SRC_PDL
        if not isna(pwL) and pwL < close and (isna(self.supLevel) or pwL > self.supLevel) and (isna(self.usedPWL) or pwL != self.usedPWL) and (isna(sv) or pwL > sv):
            sv = pwL
            ss = SRC_PWL
        if not isna(asLv) and asLv < close and (isna(self.supLevel) or asLv > self.supLevel) and (isna(self.usedASL) or asLv != self.usedASL) and (isna(sv) or asLv > sv):
            sv = asLv
            ss = SRC_ASL
        if ss >= 0:
            self.adoptLog.append((i, ss))
            self.usedPDL = sv if (not isna(pdL) and pdL == sv) else self.usedPDL
            self.usedPWL = sv if (not isna(pwL) and pwL == sv) else self.usedPWL
            self.usedASL = sv if (not isna(asLv) and asLv == sv) else self.usedASL
            self.adPDL += 1 if ss == SRC_PDL else 0
            self.adPWL += 1 if ss == SRC_PWL else 0
            self.adASL += 1 if ss == SRC_ASL else 0
            self.adopt_level(-1, sv, ss, i)

    # ---------------------------------------------------------------- f_adopt
    def adopt(self, mode, i):
        close = self.ctx.close[i]
        if f_isA(mode) and len(self.mem) > 0:
            bi = -1
            bp = NA
            si = -1
            sp = NA
            for k, m in enumerate(self.mem):
                if m.active and not m.adopted:
                    if m.role == -1 and m.price > close and (isna(self.resLevel) or m.price < self.resLevel) and (isna(bp) or m.price < bp):
                        bi = k
                        bp = m.price
                    if m.role == 1 and m.price < close and (isna(self.supLevel) or m.price > self.supLevel) and (isna(sp) or m.price > sp):
                        si = k
                        sp = m.price
            if bi >= 0:
                mb = self.mem[bi]
                mb.adopted = True
                self.adopt_level(1, mb.price, SRC_MEM, i)
                self.resMemBreak = mb.breakBar
                self.resMemOrig = mb.origRole
                self.evMemAdopt = True
            if si >= 0:
                ms = self.mem[si]
                ms.adopted = True
                self.adopt_level(-1, ms.price, SRC_MEM, i)
                self.supMemBreak = ms.breakBar
                self.supMemOrig = ms.origRole
                self.evMemAdopt = True
        if self.cal:
            self.adopt_cal(i)

    # ---------------------------------------------------------------- f_confMeta
    def conf_meta(self, side, mode, i):
        self.setSrc = self.resSrc if side == 1 else self.supSrc
        self.setTests = self.resTests if side == 1 else self.supTests
        self.setHolds = self.resHolds if side == 1 else self.supHolds
        lb = self.resLockBar if side == 1 else self.supLockBar
        self.setAge = i - lb
        self.setClust = self.resClust if side == 1 else self.supClust
        self.setMembers = self.resMembers if side == 1 else self.supMembers
        self.setAnchor = self.resAnchor if side == 1 else self.supAnchor
        self.setClW = (self.resLevel - nz(self.resZoneBot, self.resLevel)) if side == 1 else (nz(self.supZoneTop, self.supLevel) - self.supLevel)
        self.setMemBreak = self.resMemBreak if side == 1 else self.supMemBreak
        self.setMemOrig = self.resMemOrig if side == 1 else self.supMemOrig
        if f_isA(mode):
            lvl = self.resLevel if side == 1 else self.supLevel
            if self.setSrc == SRC_MEM:
                for m in self.mem:
                    if m.active and m.price == lvl:
                        m.active = False
                        m.retireBar = i
                        self.evMemRetire = True
            elif self.setSrc == SRC_PIV:  # [LAB] only pivot-origin levels flip into A memory
                self.mem.append(MLvl(lvl, -1 if side == 1 else 1, 1 if side == 1 else -1, lb, i,
                                     self.resBuf if side == 1 else self.supBuf))
                if len(self.mem) > self.lc.mem_cap:
                    self.mem.pop(0)

    # ---------------------------------------------------------------- f_track
    def track(self, mode, i):
        c = self.ctx
        close, high, low, close1, atr = c.close[i], c.high[i], c.low[i], c.close1[i], c.atr[i]
        lc = self.lc
        if not isna(self.resLevel):
            zb = (self.resLevel if isna(self.resZoneBot) else self.resZoneBot) - nz(self.resTol)
            zt = self.resLevel + nz(self.resBuf)
            ra = lc.rearm_atr * nz(self.resAtrL, atr)
            if not self.resTestOpen:
                if close <= zb - ra:
                    if not self.resArmed:
                        self.resLastDep = i
                    self.resArmed = True
                if self.resArmed and high >= zb and close1 < zb:
                    self.resTestOpen = True
                    self.resTestBar = i
            if self.resTestOpen:
                if close < zb:
                    self.resTests += 1
                    self.resHolds += 1
                    self.resLastTest = i
                    self.resTestOpen = False
                    self.resArmed = False
                elif close > zt:
                    self.resTests += 1
                    self.resBreaks += 1
                    self.resLastTest = i
                    self.resTestOpen = False
                    self.resArmed = False
                elif i - self.resTestBar >= lc.test_ttl:
                    self.resAbs += 1
                    self.resTestOpen = False
                    self.resArmed = False
        if not isna(self.supLevel):
            zt2 = (self.supLevel if isna(self.supZoneTop) else self.supZoneTop) + nz(self.supTol)
            zb2 = self.supLevel - nz(self.supBuf)
            ra2 = lc.rearm_atr * nz(self.supAtrL, atr)
            if not self.supTestOpen:
                if close >= zt2 + ra2:
                    if not self.supArmed:
                        self.supLastDep = i
                    self.supArmed = True
                if self.supArmed and low <= zt2 and close1 > zt2:
                    self.supTestOpen = True
                    self.supTestBar = i
            if self.supTestOpen:
                if close > zt2:
                    self.supTests += 1
                    self.supHolds += 1
                    self.supLastTest = i
                    self.supTestOpen = False
                    self.supArmed = False
                elif close < zb2:
                    self.supTests += 1
                    self.supBreaks += 1
                    self.supLastTest = i
                    self.supTestOpen = False
                    self.supArmed = False
                elif i - self.supTestBar >= lc.test_ttl:
                    self.supAbs += 1
                    self.supTestOpen = False
                    self.supArmed = False
        if f_isA(mode):
            for m in self.mem:
                if m.active:
                    brokenAgain = (m.role == 1 and close < m.price - m.buf) or (m.role == -1 and close > m.price + m.buf)
                    if brokenAgain or i - m.breakBar > lc.mem_max_bars:
                        m.active = False
                        m.retireBar = i
                        self.evMemRetire = self.evMemRetire or brokenAgain

    # ---------------------------------------------------------------- f_engine
    def step(self, i):
        """f_engine(e, mode) on confirmed bar i (after the shared pivot step)."""
        c = self.ctx
        p = self.p
        mode = self.mode
        close, high, low, open_ = c.close[i], c.high[i], c.low[i], c.open[i]
        atr = c.atr[i]
        close1 = c.close1[i]
        armDist = f_dist(p.arm_mode, p.arm_usd, p.arm_atr, atr)
        prevState = self.state

        # (0) INVALIDATED is a one-bar transient state
        if self.state == ST_BUY_INV or self.state == ST_SELL_INV:
            self.state = ST_WAIT

        # (1) STRUCTURE
        ph5 = c.ph5[i]
        if not isna(ph5):
            self.rebuildPending = False
            sigH = (ph5 - c.winLow[i]) >= p.min_swing_atr * atr
            if isna(self.resLevel) or ph5 > self.resLevel or (sigH and (self.resLevel - ph5) >= p.min_shift_atr * atr):
                self.resLevel = ph5
                self.resBar = i - p.p5r
                self.resLockBar = i
                self.evBuyLock = True
                self.resBuf = f_dist(p.trig_mode, p.trig_usd, p.trig_atr, atr)
                self.resZone = f_dist(p.zone_mode, p.zone_usd, p.zone_atr, atr)
                self.lock_meta(1, SRC_PIV, mode, i)
        pl5 = c.pl5[i]
        if not isna(pl5):
            self.rebuildPending = False
            sigL = (c.winHigh[i] - pl5) >= p.min_swing_atr * atr
            if isna(self.supLevel) or pl5 < self.supLevel or (sigL and (pl5 - self.supLevel) >= p.min_shift_atr * atr):
                self.supLevel = pl5
                self.supBar = i - p.p5r
                self.supLockBar = i
                self.evSellLock = True
                self.supBuf = f_dist(p.trig_mode, p.trig_usd, p.trig_atr, atr)
                self.supZone = f_dist(p.zone_mode, p.zone_usd, p.zone_atr, atr)
                self.lock_meta(-1, SRC_PIV, mode, i)

        # (2) MANAGE AN ACTIVE (FROZEN) SETUP
        doReset = False
        if self.setDir != 0:
            d = self.setDir
            side = "BUY" if d == 1 else "SELL"
            age = i - self.setConfBar
            favExt = high if d == 1 else low
            advExt = low if d == 1 else high
            zNear = self.setZoneTop if d == 1 else self.setZoneBot
            awayLvl = zNear + d * self.setMoveDist
            tpFinal = self.setTp1 if isna(self.setTp2) else self.setTp2
            touchZone = d * (advExt - zNear) <= 0
            reachAway = d * (favExt - awayLvl) >= 0
            touchTp1 = (not isna(self.setTp1)) and d * (favExt - self.setTp1) >= 0
            touchTpF = (not isna(tpFinal)) and d * (favExt - tpFinal) >= 0
            invTouch = (not isna(self.setInv)) and d * (advExt - self.setInv) <= 0
            rejClose = d * (close - self.setLevel) > 0
            if p.use_1m:
                ltfH, ltfL = c.ltf(i)
                seqAvail = len(ltfH) > 1
            else:
                ltfH = ltfL = ()
                seqAvail = False

            why = ""
            if not isna(self.setInv) and d * (close - self.setInv) < 0:
                why = "CLOSE BEYOND STRUCTURAL INVALIDATION"
            elif d * (close - self.setLevel) < -self.setReclaim:
                why = (("FALSE BREAKOUT / RECLAIM" if d == 1 else "FALSE BREAKDOWN / RECLAIM") if age <= 1 else
                       ("FAILED AFTER RETEST CONFIRMATION — CLOSED BACK THROUGH BROKEN LEVEL" if self.setRtc
                        else "RETEST FAILED — CLOSED BACK THROUGH BROKEN LEVEL"))

            invNow = why != ""
            resetNow = False
            resetWhy = ""
            hitNow = False
            rtcNow = False
            movedNow = False

            if (not invNow) and age >= p.expiry and (p.compat or not self.setRtc or (self.h1 == 'expiry' and self.setNoPlan)):
                resetNow = True
                resetWhy = "SETUP EXPIRED"
            elif (not invNow) and p.compat:
                if not self.setHit and touchZone:
                    hitNow = True
                elif not self.setHit and touchTp1:
                    resetNow = True
                    resetWhy = "TP1 REACHED WITHOUT RETEST (NOT CHASED)"
                elif self.setHit and touchTpF:
                    resetNow = True
                    resetWhy = "SETUP COMPLETE: FINAL TARGET REACHED"
            elif not invNow:
                # Stage A: MOVE AWAY
                if not self.setMoved:
                    if reachAway:
                        movedNow = True
                        if touchZone:
                            if d * (open_ - awayLvl) >= 0:
                                after = 1
                            elif seqAvail:
                                after = f_touchAfterAway(ltfH, ltfL, d, awayLvl, zNear)
                            else:
                                after = 0
                            if after == 1:
                                hitNow = True
                            elif after == 0:
                                self.evUnknown = True
                                self.lastUnknown = side + ": MOVE-AWAY + ZONE TOUCH SAME BAR — NOT COUNTED AS RETEST"
                    if touchTp1 and not hitNow:
                        resetNow = True
                        resetWhy = "TP1 REACHED WITHOUT RETEST — NOT CHASED"
                elif not self.setHit:
                    if touchZone:
                        hitNow = True
                    elif touchTp1:
                        resetNow = True
                        resetWhy = "TP1 REACHED WITHOUT RETEST — NOT CHASED"

                # Stage B: ZONE HIT on this bar
                if hitNow and not resetNow:
                    if touchTp1:
                        if d * (open_ - zNear) <= 0:
                            o = 1
                        elif d * (open_ - self.setTp1) >= 0:
                            o = -1
                        elif seqAvail:
                            o = f_orderAdvFav(ltfH, ltfL, d, zNear, self.setTp1)
                        else:
                            o = 0
                        hitNow = False
                        resetNow = True
                        if o == 0:
                            self.evUnknown = True
                            self.lastUnknown = side + ": ZONE TOUCH + TP1 SAME BAR"
                        resetWhy = ("ZONE HIT THEN TP1 REACHED BEFORE 5M REJECTION — NOT CHASED" if o == 1 else
                                    "TP1 REACHED WITHOUT RETEST — NOT CHASED" if o == -1 else
                                    "ZONE + TP1 SAME BAR — INTRABAR ORDER UNKNOWN — NOT CHASED")
                    elif self.touch or rejClose:  # [LAB] per-engine retest mode
                        rtcNow = True
                # Stage C: zone already hit, waiting for a completed rejection candle
                elif self.setHit and not self.setRtc and not resetNow:
                    if touchTp1:
                        resetNow = True
                        resetWhy = "TP1 REACHED BEFORE RETEST CONFIRMATION — NOT CHASED"
                    elif touchZone and rejClose:
                        rtcNow = True
                # Stage D: retest confirmed, watch final target
                elif self.setRtc and not resetNow:
                    if touchTpF:
                        if invTouch:
                            o = f_orderAdvFav(ltfH, ltfL, d, self.setInv, tpFinal) if seqAvail else 0
                            if o == -1:
                                resetNow = True
                                resetWhy = "SETUP COMPLETE: FINAL TARGET REACHED (1M: target first)"
                            elif o == 1:
                                invNow = True
                                why = "INVALIDATION PRICE TOUCHED BEFORE TARGET (1M sequencing)"
                            else:
                                self.evUnknown = True
                                self.lastUnknown = side + ": TARGET + INVALIDATION PRICE SAME BAR"
                                resetNow = True
                                resetWhy = "TARGET AND INVALIDATION PRICE SAME BAR — INTRABAR ORDER UNKNOWN (NO OUTCOME ASSUMED)"
                        else:
                            resetNow = True
                            resetWhy = "SETUP COMPLETE: FINAL TARGET REACHED"

            # apply results
            if invNow:
                if self.setHit:
                    self.retestStatus = "FAILED"
                self.state = ST_BUY_INV if d == 1 else ST_SELL_INV
                self.evBuyInv = d == 1
                self.evSellInv = d == -1
                self.evInvPreRtc = not self.setRtc
                self.evInvPostRtc = self.setRtc
                self.lastEvent = side + " INVALIDATED: " + why
                doReset = True
            elif resetNow:
                self.state = ST_WAIT
                self.lastEvent = side + ": " + resetWhy
                self.evResetWhy = resetWhy
                doReset = True
            else:
                if movedNow:
                    self.setMoved = True
                    self.evBuyMoved = d == 1
                    self.evSellMoved = d == -1
                    self.lastEvent = side + " MOVED AWAY — RETEST NOW POSSIBLE"
                if hitNow:
                    self.setHit = True
                    self.retestStatus = "ZONE TOUCHED"
                    self.evBuyHit = d == 1
                    self.evSellHit = d == -1
                    self.lastEvent = side + " ZONE HIT — WAIT FOR 5M REJECTION"
                if rtcNow:
                    self.setRtc = True
                    self.setRtcClose = close
                    self.setRtcBar = i
                    self.retestStatus = "HOLDING" if p.compat else "CONFIRMED"
                    self.evBuyRtc = d == 1
                    self.evSellRtc = d == -1
                    self.lastEvent = side + " RETEST CONFIRMED"
                if p.compat:
                    if hitNow:
                        self.retestStatus = "HOLDING"
                    self.state = ((ST_BUY_HIT if d == 1 else ST_SELL_HIT) if self.setHit else
                                  (ST_BUY_RETEST if d == 1 else ST_SELL_RETEST) if d * (advExt - zNear) <= armDist else
                                  (ST_BUY_CONF if d == 1 else ST_SELL_CONF))
                else:
                    nearZone = self.setMoved and not self.setHit and d * (advExt - zNear) <= armDist
                    self.state = ((ST_BUY_RTC if d == 1 else ST_SELL_RTC) if self.setRtc else
                                  (ST_BUY_HIT if d == 1 else ST_SELL_HIT) if self.setHit else
                                  (ST_BUY_RETEST if d == 1 else ST_SELL_RETEST) if nearZone else
                                  (ST_BUY_MOVED if d == 1 else ST_SELL_MOVED) if self.setMoved else
                                  (ST_BUY_CONF if d == 1 else ST_SELL_CONF))
                    if nearZone and not self.setReady:
                        self.setReady = True
                        self.evBuyReady = d == 1
                        self.evSellReady = d == -1
                        self.lastEvent = side + " RETEST READY — PRICE NEAR ENTRY ZONE"

        # RESET
        if doReset:
            self.setNoPlan = False
            self.setDir = 0
            self.setLevel = NA
            self.setTrig = NA
            self.setConfBar = None
            self.setConfTime = None
            self.setConfClose = NA
            self.setZoneTop = NA
            self.setZoneBot = NA
            self.setInv = NA
            self.setTp1 = NA
            self.setTp2 = NA
            self.setTp1Proj = False
            self.setTp2Proj = False
            self.setReclaim = NA
            self.setMoveDist = NA
            self.setMoved = False
            self.setReady = False
            self.setHit = False
            self.setRtc = False
            self.setRtcClose = NA
            self.setRtcBar = None
            self.rebuildPending = True

        # (3) NO ACTIVE SETUP
        elif self.setDir == 0:
            self.adopt(mode, i)
            buyTrig = NA if isna(self.resLevel) else self.resLevel + self.resBuf
            sellTrig = NA if isna(self.supLevel) else self.supLevel - self.supBuf
            buyFresh = (not isna(buyTrig)) and (p.compat or (self.resLockBar is not None and self.resLockBar < i and close1 <= buyTrig))
            sellFresh = (not isna(sellTrig)) and (p.compat or (self.supLockBar is not None and self.supLockBar < i and close1 >= sellTrig))
            if self.rebuildPending or not self.sigAllowed:
                self.state = ST_WAIT
            elif buyFresh and close > buyTrig:
                tol = f_dist(p.ent_mode, p.ent_usd, p.ent_atr, atr)
                self.setDir = 1
                self.setLevel = self.resLevel
                self.setTrig = buyTrig
                self.setConfBar = i
                self.setConfTime = c.time[i]
                self.setConfClose = close
                self.setZoneTop = buyTrig + tol
                self.setZoneBot = (self.resLevel if isna(self.resZoneBot) else self.resZoneBot) - tol
                self.setReclaim = f_dist(p.rec_mode, p.rec_usd, p.rec_atr, atr)
                self.setMoveDist = f_dist(p.move_mode, p.move_usd, p.move_atr, atr)
                mi = f_lastBelowAny(self.pv.minPL, self.resLevel) if p.compat else f_invFresh(self.pv.minPL, self.setZoneBot, 1, p.max_inv_age, i)
                baseInv = self.supLevel if (isna(mi) and p.compat) else mi
                self.setInv = NA if isna(baseInv) else baseInv - p.inv_buf_atr * atr
                self.setTp1Proj = False
                self.setTp2Proj = False
                if p.show_targets:
                    tgtFrom = self.setZoneTop if p.compat else self.setZoneTop + self.setMoveDist
                    t1 = f_target(self.pv.majPH, tgtFrom, 1, not p.compat, p.max_tgt_age, i)
                    t2 = NA if isna(t1) else f_target(self.pv.majPH, t1, 1, not p.compat, p.max_tgt_age, i)
                    proj = NA if isna(self.supLevel) else self.resLevel + (self.resLevel - self.supLevel)
                    if isna(t1) and p.allow_proj and not isna(proj) and proj > tgtFrom:
                        t1 = proj
                        self.setTp1Proj = True
                    elif (not isna(t1)) and isna(t2) and p.allow_proj and not isna(proj) and proj > t1:
                        t2 = proj
                        self.setTp2Proj = True
                    self.setTp1 = t1
                    self.setTp2 = t2
                else:
                    self.setTp1 = NA
                    self.setTp2 = NA
                self.setHit = False
                self.setRtc = False
                self.setReady = False
                self.setMoved = p.compat or close >= self.setZoneTop + self.setMoveDist
                self.evBuyMoved = self.setMoved and not p.compat
                self.retestStatus = "PENDING"
                self.state = ST_BUY_MOVED if (self.setMoved and not p.compat) else ST_BUY_CONF
                self.evBuyConf = True
                self.conf_meta(1, mode, i)
                self.lastEvent = "BUY BREAKOUT CONFIRMED"
                self.resLevel = NA
                self.resBar = None
                self.resLockBar = None
            elif sellFresh and close < sellTrig:
                tol = f_dist(p.ent_mode, p.ent_usd, p.ent_atr, atr)
                self.setDir = -1
                self.setLevel = self.supLevel
                self.setTrig = sellTrig
                self.setConfBar = i
                self.setConfTime = c.time[i]
                self.setConfClose = close
                self.setZoneTop = (self.supLevel if isna(self.supZoneTop) else self.supZoneTop) + tol
                self.setZoneBot = sellTrig - tol
                self.setReclaim = f_dist(p.rec_mode, p.rec_usd, p.rec_atr, atr)
                self.setMoveDist = f_dist(p.move_mode, p.move_usd, p.move_atr, atr)
                mi = f_lastAboveAny(self.pv.minPH, self.supLevel) if p.compat else f_invFresh(self.pv.minPH, self.setZoneTop, -1, p.max_inv_age, i)
                baseInv = self.resLevel if (isna(mi) and p.compat) else mi
                self.setInv = NA if isna(baseInv) else baseInv + p.inv_buf_atr * atr
                self.setTp1Proj = False
                self.setTp2Proj = False
                if p.show_targets:
                    tgtFrom = self.setZoneBot if p.compat else self.setZoneBot - self.setMoveDist
                    t1 = f_target(self.pv.majPL, tgtFrom, -1, not p.compat, p.max_tgt_age, i)
                    t2 = NA if isna(t1) else f_target(self.pv.majPL, t1, -1, not p.compat, p.max_tgt_age, i)
                    proj = NA if isna(self.resLevel) else self.supLevel - (self.resLevel - self.supLevel)
                    if isna(t1) and p.allow_proj and not isna(proj) and proj < tgtFrom:
                        t1 = proj
                        self.setTp1Proj = True
                    elif (not isna(t1)) and isna(t2) and p.allow_proj and not isna(proj) and proj < t1:
                        t2 = proj
                        self.setTp2Proj = True
                    self.setTp1 = t1
                    self.setTp2 = t2
                else:
                    self.setTp1 = NA
                    self.setTp2 = NA
                self.setHit = False
                self.setRtc = False
                self.setReady = False
                self.setMoved = p.compat or close <= self.setZoneBot - self.setMoveDist
                self.evSellMoved = self.setMoved and not p.compat
                self.retestStatus = "PENDING"
                self.state = ST_SELL_MOVED if (self.setMoved and not p.compat) else ST_SELL_CONF
                self.evSellConf = True
                self.conf_meta(-1, mode, i)
                self.lastEvent = "SELL BREAKOUT CONFIRMED"
                self.supLevel = NA
                self.supBar = None
                self.supLockBar = None
            else:
                dB = NA if isna(buyTrig) else buyTrig - close
                dS = NA if isna(sellTrig) else close - sellTrig
                nearB = (not isna(dB)) and dB <= armDist and (p.compat or dB >= 0)
                nearS = (not isna(dS)) and dS <= armDist and (p.compat or dS >= 0)
                if nearB and ((not nearS) or dB <= dS):
                    self.state = ST_BUY_ARMED
                elif nearS:
                    self.state = ST_SELL_ARMED
                elif (not isna(self.resLevel)) and (not isna(self.supLevel)) and close < self.resLevel and close > self.supLevel and (self.resLevel - self.supLevel) <= p.range_max_atr * atr:
                    self.state = ST_RANGE
                else:
                    self.state = ST_WAIT

        self.evBuyArmed = self.state == ST_BUY_ARMED and prevState != ST_BUY_ARMED
        self.evSellArmed = self.state == ST_SELL_ARMED and prevState != ST_SELL_ARMED
        self.track(mode, i)
        return self.state

    # ---------------------------------------------------------------- f_plan (F-06)
    def plan(self):
        p = self.p
        d = self.setDir
        setAwayLvl = (self.setZoneTop + self.setMoveDist) if d == 1 else (self.setZoneBot - self.setMoveDist) if d == -1 else NA
        invValid = d != 0 and not isna(self.setInv) and (self.setInv < self.setZoneBot if d == 1 else self.setInv > self.setZoneTop)
        tp1Valid = d != 0 and not isna(self.setTp1) and (p.compat or d * (self.setTp1 - setAwayLvl) > 0)
        riskPositive = self.setRtc and invValid and not isna(self.setRtcClose) and d * (self.setRtcClose - self.setInv) > 0
        tpv = self.setRtc and invValid and tp1Valid and riskPositive
        self.planGap = ("NO ACTIVE SETUP" if d == 0 else
                        "PENDING — AWAITING RETEST CONFIRMATION" if not self.setRtc else
                        "NO VALID STRUCTURAL STOP" if isna(self.setInv) else
                        "STOP REFERENCE INSIDE ENTRY ZONE" if not invValid else
                        "NO VALID TP1" if not tp1Valid else
                        "INVALID RISK GEOMETRY" if not riskPositive else "COMPLETE")
        self.tradePlanValid = bool(tpv)
        self.evBuyRtcPlan = self.evBuyRtc and self.tradePlanValid
        self.evSellRtcPlan = self.evSellRtc and self.tradePlanValid
        self.evBuyRtcNoPlan = self.evBuyRtc and not self.tradePlanValid
        self.evSellRtcNoPlan = self.evSellRtc and not self.tradePlanValid
        if self.h1 and (self.evBuyRtcNoPlan or self.evSellRtcNoPlan):
            if self.h1 == 'expiry':
                self.setNoPlan = True
            elif self.h1 == 'reset':
                # research/43 H1a: release the setup at this bar's close (same reset as any other reset)
                self.state = ST_WAIT
                self.lastEvent = "RETEST CONFIRMED WITHOUT VALID PLAN — SETUP RELEASED (H1a)"
                for k, v in (("setDir", 0), ("setLevel", NA), ("setTrig", NA), ("setConfBar", None), ("setConfTime", None),
                             ("setConfClose", NA), ("setZoneTop", NA), ("setZoneBot", NA), ("setInv", NA), ("setTp1", NA),
                             ("setTp2", NA), ("setTp1Proj", False), ("setTp2Proj", False), ("setReclaim", NA),
                             ("setMoveDist", NA), ("setMoved", False), ("setReady", False), ("setHit", False),
                             ("setRtc", False), ("setRtcClose", NA), ("setRtcBar", None), ("rebuildPending", True),
                             ("setNoPlan", False)):
                    setattr(self, k, v)

    # ---------------------------------------------------------------- f_boDiag  (D2 / D3)
    def bo_diag(self, i):
        if self.evBuyConf or self.evSellConf:
            c = self.ctx
            d = self.setDir
            high, low, close, open_ = c.high[i], c.low[i], c.close[i], c.open[i]
            atr1 = c.atr1[i]
            rg = high - low
            self.bRng = rg / atr1 if atr1 > 0 else NA
            self.bBody = abs(close - open_) / rg if rg > 0 else NA
            self.bLoc = (((close - low) / rg) if d == 1 else ((high - close) / rg)) if rg > 0 else NA
            self.bBeyond = d * (close - self.setTrig) / atr1 if atr1 > 0 else NA
            self.bGap = (low > c.hi2[i]) if d == 1 else (high < c.lo2[i])
            self.bCR = c.cr12[i] / atr1 if atr1 > 0 else NA
            aa = c.atrAvg1[i]
            self.bVR = atr1 / aa if aa > 0 else NA
