"""Rental-to-owned housing by age, qKLejeBolig[a,t] / qBolig[a,t] (makroskop-qs3): left out of the solve,
because young households' owned housing passes zero under large shocks, and computed afterwards."""

from pathlib import Path

import numpy as np
import pytest

import freesolver as fs

DICT_TXT = """CNS written by GAMS Convert
Equations 1 to 7
  e1  E_rKLeje2Bolig_a_a(19,2082)
  e2  E_rKLeje2Bolig_a(19,2082)
  e3  E_rKLeje2Bolig_aTot(tot,2082)
  e4  E_rKLeje2Bolig_a(19,2081)
  e5  E_rKLeje2Bolig_a_a(19,2081)
  e6  E_vBNP(2082)
  e7  E_vBNP(2081)
Variables 1 to 8
  x1  rKLeje2Bolig(tot,2082)
  x2  rKLeje2Bolig(19,2082)
  x3  rKLeje2Bolig_a(19,2082)
  x4  rKLeje2Bolig_a(19,2081)
  x5  rKLeje2Bolig(19,2081)
  x6  vBNP(2082)
  x7  vBNP(2081)
  x8  vBNP(2080)
"""


@pytest.fixture
def convert_dir(tmp_path: Path) -> Path:
    (tmp_path / "dict.txt").write_text(DICT_TXT, encoding="utf-8")
    (tmp_path / "raw.gms").write_text("E_vBNP[t]$((tx0[t]))..  vBNP[t]  =E=  1;\n", encoding="utf-8")
    return tmp_path


def test_each_equation_is_paired_with_its_ratio_and_the_ratio_comes_before_what_is_computed_from_it(convert_dir) -> None:
    pairs = fs.load_ratio_pole_pairs(convert_dir, np.zeros(8, dtype=bool))
    assert sorted(pairs) == [(0, 2), (1, 1), (3, 4), (4, 3)]
    assert {pair for pair in pairs[:2]} == {(1, 1), (3, 4)}  # rKLeje2Bolig first, then rKLeje2Bolig_a


def test_the_total_stays_in_the_solve(convert_dir) -> None:
    # rKLeje2Bolig(tot,t) feeds the land tax (E_vtGrund_s): freezing it would change the solution
    assert 0 not in [var for _, var in fs.load_ratio_pole_pairs(convert_dir, np.zeros(8, dtype=bool))]


def test_an_exogenous_ratio_is_left_alone(convert_dir) -> None:
    is_fixed = np.zeros(8, dtype=bool)
    is_fixed[1] = True
    assert (1, 1) not in fs.load_ratio_pole_pairs(convert_dir, is_fixed)


class _FakeSystem:
    def __init__(self, n_vars: int, fixed: list[int], n_eq: int):
        self.levels = np.zeros(n_vars)
        self.is_fixed = np.zeros(n_vars, dtype=bool)
        self.is_fixed[fixed] = True
        self.n_eq = n_eq
        self.free_ids = np.where(~self.is_fixed)[0]


def test_the_window_leaves_the_ratios_out_and_stays_square(convert_dir) -> None:
    window = fs.Window(_FakeSystem(8, [7], 7), convert_dir, from_year=2082)
    assert window.ratio_pairs == [(1, 1), (0, 2)]
    assert window.eq_sel.tolist() == [2, 5]  # the total and vBNP(2082)
    assert sorted(window.window_vars.tolist()) == [0, 5]


# x = [ratio, ratio_a, rented, owned]; equation 0: ratio = rented/owned, equation 1: ratio = ratio_a * FR
FR = 1.4452835689959838


def ratio_residual(x: np.ndarray, eq: int) -> float:
    with np.errstate(divide="ignore", invalid="ignore"):
        return float(x[0] - np.divide(x[2], x[3]) if eq == 0 else x[0] - x[1] * FR)


@pytest.mark.parametrize("owned", [0.00589, -0.003, -7.282e-08])
def test_the_ratio_is_computed_on_both_sides_of_zero(owned: float) -> None:
    x = np.array([36.4, 25.2, 0.21427, owned])  # the ratios as frozen at the reference
    n_done, undefined = fs.recompute_pole_jterms(ratio_residual, [(0, 0), (1, 1)], x, floor=fs.RATIO_SLOPE_FLOOR)
    assert (n_done, undefined) == (2, [])
    assert x[0] == pytest.approx(0.21427 / owned, rel=1e-9)
    assert x[1] == pytest.approx(0.21427 / owned / FR, rel=1e-9)
    assert x[2:].tolist() == [0.21427, owned]


def test_a_ratio_to_exactly_zero_is_undefined_and_so_is_what_follows_from_it() -> None:
    x = np.array([36.4, 25.2, 0.21427, 0.0])
    n_done, undefined = fs.recompute_pole_jterms(ratio_residual, [(0, 0), (1, 1)], x, floor=fs.RATIO_SLOPE_FLOOR)
    assert (n_done, undefined) == (0, [0, 1])
    assert np.isnan(x[:2]).all()


def test_a_solve_that_no_longer_holds_with_the_computed_values_is_refused() -> None:
    # a later model could use a left-out variable elsewhere; then leaving it out is not exact
    kept = np.array([0, 1])
    fs.require_solved_after_recompute(np.array([1e-10, -1e-9, 5.0]), kept, lambda eq: f"e{eq}")  # e2 is not kept
    with pytest.raises(SystemExit, match="e1"):
        fs.require_solved_after_recompute(np.array([1e-10, 3e-3, 0.0]), kept, lambda eq: f"e{eq}")
    with pytest.raises(SystemExit, match="e0"):
        fs.require_solved_after_recompute(np.array([np.nan, 0.0, 0.0]), kept, lambda eq: f"e{eq}")


REAL_SYSTEM = (fs.CACHE_DIR / "system.npz").exists() and (fs.DEFAULT_CONVERT_DIR / "dict.txt").exists()


@pytest.mark.skipif(not REAL_SYSTEM, reason="needs etl/cache/system.npz and the convert dump")
def test_in_the_cached_dump_nothing_else_depends_on_the_ratios_and_the_reference_is_reproduced() -> None:
    system = fs.System()
    window = fs.Window(system, fs.DEFAULT_CONVERT_DIR, from_year=2030)
    assert len(window.ratio_pairs) == 2 * 83 * 100  # both ratios, ages 18-100, 2030-2129
    ratios = [var for _, var in window.ratio_pairs]

    # move every ratio: only the left-out equations may notice
    x = system.levels.copy()
    before, after = np.empty(system.n_eq), np.empty(system.n_eq)
    system.residuals(x, before)
    x[ratios] += 1.0
    system.residuals(x, after)
    assert set(np.where(before != after)[0]) == {eq for eq, _ in window.ratio_pairs}

    # computed again from the moved point they are DREAM's own values
    n_done, undefined = fs.recompute_pole_jterms(system.residual_one, window.ratio_pairs, x, floor=fs.RATIO_SLOPE_FLOOR)
    assert (n_done, undefined) == (len(ratios), [])
    assert np.allclose(x[ratios], system.levels[ratios], rtol=1e-9, atol=0)
