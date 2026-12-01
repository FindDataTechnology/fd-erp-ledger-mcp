"""非有限金额拒绝（change ledger-reject-nonfinite-amounts）。

DB-free：只测纯解析函数，不需要 Postgres。账本是 append-only，NaN/Infinity 一旦入账
会让科目余额永久变成 NaN/Inf，故三个金额入口都必须拒绝非有限数。
"""
from __future__ import annotations

import pytest

from fd_erp_ledger_mcp import billing, credit, ledger
from fd_erp_ledger_mcp.errors import ErpError

pytestmark = pytest.mark.no_db

BAD = ["NaN", "Infinity", "-Infinity", "inf", "-inf"]


@pytest.mark.parametrize("bad", BAD)
def test_ledger_dec_rejects_nonfinite(bad):
    with pytest.raises(ErpError) as ei:
        ledger._dec(bad)
    assert ei.value.code == "INVALID_ARGUMENT"


@pytest.mark.parametrize("bad", BAD)
def test_billing_and_credit_dec_reject_nonfinite(bad):
    for mod in (billing, credit):
        with pytest.raises(ErpError) as ei:
            mod._dec(bad, what="金额")
        assert ei.value.code == "INVALID_ARGUMENT"


def test_finite_amounts_still_parse():
    assert ledger._dec("12.50") == ledger._dec("12.5")
    assert ledger._dec(0) == 0
