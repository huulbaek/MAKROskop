"""make_direct_solver's order of attempts (makroskop-qs3.4): MKL Pardiso factorizes now and then a matrix to
garbage, the same one every time, but not one a trillionth away; UMFPACK takes ten minutes and up to 63 GB."""

import sys
import types

import numpy as np
import pytest
from scipy import sparse

import freesolver as fs

MATRIX = sparse.csc_matrix(np.array([[4.0, 1.0, 0.0], [0.0, 3.0, 1.0], [2.0, 0.0, 5.0]]))


@pytest.fixture
def pardiso(monkeypatch):
    """A stand-in pypardiso. Like the real one it answers with garbage for a certain matrix each time it is
    factorized: `log.unlucky(values)` says for which."""
    log = types.SimpleNamespace(unlucky=lambda values: False, matrices=[], freed=[], alive_at_build=[])

    class PyPardisoSolver:
        def set_iparm(self, index: int, value: int) -> None:
            pass

        def factorize(self, matrix) -> None:
            log.alive_at_build.append(len(log.matrices) - len(log.freed))
            self.number, self.matrix = len(log.matrices), matrix.toarray()
            log.matrices.append(self.matrix)

        def solve(self, matrix, b: np.ndarray) -> np.ndarray:
            assert np.array_equal(matrix.toarray(), self.matrix), "pypardiso would factorize again"
            return np.linalg.solve(self.matrix, b) * (1e25 if log.unlucky(self.matrix) else 1.0)

        def free_memory(self, everything: bool = False) -> None:
            log.freed.append(self.number)

    monkeypatch.setitem(sys.modules, "pypardiso", types.SimpleNamespace(PyPardisoSolver=PyPardisoSolver))
    monkeypatch.setattr(fs, "_PARDISO_REJECTIONS", [0])
    monkeypatch.delenv("FREESOLVER_BACKEND", raising=False)
    return log


def solves(solve_fn) -> bool:
    b = np.array([1.0, 2.0, 3.0])
    return np.allclose(MATRIX @ solve_fn(b), b, rtol=1e-9)


def only_the_exact(log):
    """Garbage for the matrix as it is, right for any other."""
    return lambda values: np.array_equal(values, log.matrices[0])


def test_a_good_factorization_is_used_at_once(pardiso) -> None:
    assert solves(fs.make_direct_solver(MATRIX))
    assert (len(pardiso.matrices), pardiso.freed) == (1, [])


def test_an_unlucky_matrix_is_tried_again_a_hair_away(pardiso, capsys) -> None:
    pardiso.unlucky = only_the_exact(pardiso)
    assert solves(fs.make_direct_solver(MATRIX))
    first, second = pardiso.matrices
    assert not np.array_equal(first, second)
    assert np.allclose(first, second, rtol=1e-10, atol=0)
    assert np.array_equal(first == 0, second == 0)  # no new entries
    assert pardiso.freed == [0] and pardiso.alive_at_build == [0, 0]  # the garbage LU is gone before the next
    out = capsys.readouterr().out
    assert "pardiso: factorization rejected" in out and "trying again" in out and "falling back" not in out


def test_the_attempts_differ_from_each_other_and_repeat_from_run_to_run(pardiso) -> None:
    pardiso.unlucky = lambda values: True
    fs.make_direct_solver(MATRIX)
    fs._PARDISO_REJECTIONS[0] = 0
    fs.make_direct_solver(MATRIX)
    a, b, c, *again = pardiso.matrices
    assert not np.array_equal(a, b) and not np.array_equal(b, c)
    assert all(np.array_equal(x, y) for x, y in zip((a, b, c), again, strict=True))


def test_three_times_garbage_falls_back_and_pardiso_is_left_alone(pardiso, capsys) -> None:
    pardiso.unlucky = lambda values: True
    for _ in range(4):
        assert solves(fs.make_direct_solver(MATRIX))
    assert (len(pardiso.matrices), pardiso.freed) == (3, [0, 1, 2])
    assert "falling back" in capsys.readouterr().out
