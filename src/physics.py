"""Model fisika UCI 322: chamber pencampur (pers. 2) dan sensor MOX orde satu (pers. 3), diferensiabel di PyTorch."""
from __future__ import annotations

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from config import TAU_C, TAU_MIN, TS


def chamber_response(c_in: np.ndarray, tau_c: float = TAU_C, nd: int = 0, ts: float = TS) -> np.ndarray:
    """tau_c dc/dt = c_in(t-td) - c. Diskritisasi ZOH eksak: c[n] = a c[n-1] + (1-a) c_in[n-nd], a = exp(-ts/tau_c)."""
    a = float(np.exp(-ts / tau_c))
    d = np.concatenate([np.full(nd, c_in[0]), c_in[:len(c_in) - nd]]) if nd > 0 else np.asarray(c_in, float)
    c = np.empty(len(d))
    c[0] = d[0]
    for n in range(1, len(d)):
        c[n] = a * c[n - 1] + (1 - a) * d[n]
    return c


class MOXArray(nn.Module):
    """Per sensor i: tau_i(+-) dy/dt = y_eq(cX,cE) - y,  y_eq = g0 + beta ln(1 + kX cX + kE cE),  y = ln G.

    Konsentrasi masukan ternormalisasi (cX/100, cE/10). tau = TAU_MIN + exp(theta) > TAU_MIN
    sehingga Euler eksplisit stabil (Ts < 2 tau). kX,kE >= 0 lewat softplus.
    """

    def __init__(self, g0_init: np.ndarray, symmetric: bool = False):
        super().__init__()
        s = len(g0_init)
        self.symmetric = symmetric
        self.g0 = nn.Parameter(torch.tensor(g0_init, dtype=torch.float32))
        self.beta = nn.Parameter(torch.full((s,), 0.5))
        self.raw_kx = nn.Parameter(torch.zeros(s))
        self.raw_ke = nn.Parameter(torch.zeros(s))
        self.th_up = nn.Parameter(torch.full((s,), float(np.log(15.0 - TAU_MIN))))
        self.th_dn = nn.Parameter(torch.full((s,), float(np.log(30.0 - TAU_MIN))))

    @property
    def kx(self): return F.softplus(self.raw_kx)
    @property
    def ke(self): return F.softplus(self.raw_ke)
    @property
    def tau_up(self): return TAU_MIN + torch.exp(self.th_up)
    @property
    def tau_dn(self): return self.tau_up if self.symmetric else TAU_MIN + torch.exp(self.th_dn)

    def y_eq(self, cx: torch.Tensor, ce: torch.Tensor) -> torch.Tensor:
        """cx, ce: [...]; keluaran [..., S]."""
        z = self.kx * cx.unsqueeze(-1) + self.ke * ce.unsqueeze(-1)
        return self.g0 + self.beta * torch.log1p(z)

    def tau_of(self, yeq: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
        return torch.where(yeq >= y, self.tau_up, self.tau_dn)

    def simulate(self, y0: torch.Tensor, cx: torch.Tensor, ce: torch.Tensor) -> torch.Tensor:
        """Euler eksplisit y[n+1] = y[n] + Ts/tau (yeq[n]-y[n]). y0 [B,S]; cx,ce [B,L] -> y[1..L] [B,L,S]."""
        yeq = self.y_eq(cx, ce)
        y = y0
        out = []
        for n in range(cx.shape[1]):
            y = y + TS / self.tau_of(yeq[:, n], y) * (yeq[:, n] - y)
            out.append(y)
        return torch.stack(out, 1)

    def residual(self, ydot: torch.Tensor, y: torch.Tensor, cx: torch.Tensor, ce: torch.Tensor) -> torch.Tensor:
        """Pers. 5: r_i = ydot_i - (yeq_i(c) - y_i)/tau_i(+-). cx,ce: [N] (dugaan konsentrasi di chamber)."""
        yeq = self.y_eq(cx, ce)
        return ydot - (yeq - y) / self.tau_of(yeq, y)
