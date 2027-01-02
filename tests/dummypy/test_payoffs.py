"""Unit tests for the vanilla option payoff functions.

``payoffs`` exposes plain functions (no classes), so these tests are plain
``test_*`` functions to keep the test layout mirroring the source 1:1.
"""

import math
from decimal import Decimal
from fractions import Fraction

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from dummypy import call_payoff, put_payoff

# Finite, non-negative strikes/spots for property-based tests.
_prices = st.floats(min_value=0.0, max_value=1e6, allow_nan=False, allow_infinity=False)


def test_call_in_the_money():
    """Call pays spot minus strike when in the money."""
    assert call_payoff(120.0, 100.0) == pytest.approx(20.0)


def test_call_out_of_the_money_floors_at_zero():
    """Call payoff never goes negative."""
    assert call_payoff(80.0, 100.0) == pytest.approx(0.0)


def test_call_at_the_money():
    """Call is worthless at the strike."""
    assert call_payoff(100.0, 100.0) == pytest.approx(0.0)


def test_call_vectorized():
    """Call payoff is computed element-wise over an array of spots."""
    result = call_payoff([80.0, 100.0, 130.0], 100.0)
    np.testing.assert_allclose(result, [0.0, 0.0, 30.0])


def test_call_returns_float_array():
    """Integer inputs are promoted to a float array."""
    result = call_payoff([120, 90], 100)
    assert result.dtype == np.float64


# --- Return-type contract ----------------------------------------------------
#
# The payoffs follow numpy.maximum: scalar in, scalar out; array-like in, array
# out. Asserted explicitly because it is a documented promise, and because the
# array path alone (test_call_returns_float_array above) let the docstrings and
# README claim "a float array" for scalar input for several releases without a
# single test disagreeing — pytest.approx is satisfied by either type.


@pytest.mark.parametrize("payoff", [call_payoff, put_payoff])
def test_scalar_spot_returns_a_numpy_scalar(payoff):
    """A scalar spot yields a numpy.float64, not a 0-d or 1-d array."""
    result = payoff(120.0, 100.0)
    assert isinstance(result, np.float64)
    assert not isinstance(result, np.ndarray)


@pytest.mark.parametrize("payoff", [call_payoff, put_payoff])
def test_array_like_spot_returns_a_float64_array(payoff):
    """An array-like spot yields a float64 ndarray of matching shape."""
    result = payoff([80.0, 100.0, 130.0], 100.0)
    assert isinstance(result, np.ndarray)
    assert result.dtype == np.float64
    assert result.shape == (3,)


def test_put_in_the_money():
    """Put pays strike minus spot when in the money."""
    assert put_payoff(80.0, 100.0) == pytest.approx(20.0)


def test_put_out_of_the_money_floors_at_zero():
    """Put payoff never goes negative."""
    assert put_payoff(120.0, 100.0) == pytest.approx(0.0)


def test_put_at_the_money():
    """Put is worthless at the strike."""
    assert put_payoff(100.0, 100.0) == pytest.approx(0.0)


def test_put_vectorized():
    """Put payoff is computed element-wise over an array of spots."""
    result = put_payoff([70.0, 100.0, 130.0], 100.0)
    np.testing.assert_allclose(result, [30.0, 0.0, 0.0])


def test_put_call_parity_at_expiry():
    """Call - put = spot - strike for every spot at expiry."""
    spots = [60.0, 100.0, 140.0]
    strike = 100.0
    parity = call_payoff(spots, strike) - put_payoff(spots, strike)
    np.testing.assert_allclose(parity, np.asarray(spots) - strike)


# --- Strike validation -------------------------------------------------------


def test_call_negative_strike_raises():
    """A negative strike is rejected with a clear ValueError."""
    with pytest.raises(ValueError, match="non-negative"):
        call_payoff(100.0, -1.0)


def test_put_negative_strike_raises():
    """A negative strike is rejected with a clear ValueError."""
    with pytest.raises(ValueError, match="non-negative"):
        put_payoff(100.0, -1.0)


def test_call_nan_strike_raises():
    """A NaN strike is rejected with a clear ValueError."""
    with pytest.raises(ValueError, match="finite"):
        call_payoff(100.0, math.nan)


def test_put_nan_strike_raises():
    """A NaN strike is rejected with a clear ValueError."""
    with pytest.raises(ValueError, match="finite"):
        put_payoff(100.0, math.nan)


@pytest.mark.parametrize("strike", [math.inf, -math.inf])
def test_call_infinite_strike_raises(strike):
    """An infinite strike is rejected rather than yielding a degenerate payoff."""
    with pytest.raises(ValueError, match="finite"):
        call_payoff(100.0, strike)


@pytest.mark.parametrize("strike", [math.inf, -math.inf])
def test_put_infinite_strike_raises(strike):
    """An infinite strike is rejected; it used to return an infinite payoff."""
    with pytest.raises(ValueError, match="finite"):
        put_payoff(100.0, strike)


@pytest.mark.parametrize("strike", [True, "100"])
def test_call_non_real_strike_raises(strike):
    """A bool or non-numeric strike is rejected with a TypeError naming it."""
    with pytest.raises(TypeError, match="strike must be a real number"):
        call_payoff(100.0, strike)


@pytest.mark.parametrize("strike", [True, "100"])
def test_put_non_real_strike_raises(strike):
    """A bool or non-numeric strike is rejected with a TypeError naming it."""
    with pytest.raises(TypeError, match="strike must be a real number"):
        put_payoff(100.0, strike)


@pytest.mark.parametrize("payoff", [call_payoff, put_payoff])
@pytest.mark.parametrize(
    "strike",
    [10**400, -(10**400), 10**5000, Fraction(10**400)],
    ids=["int", "negative int", "int beyond the str() limit", "Fraction"],
)
def test_oversized_strike_raises(payoff, strike):
    """A strike beyond the float range raises ValueError, not a raw OverflowError."""
    with pytest.raises(ValueError, match=r"strike must be a finite real number, got .* too large for a float"):
        payoff(1.0, strike)


# --- Spot validation ---------------------------------------------------------
#
# spot is checked as strictly as strike on type and sign, but NaN (and +inf)
# pass through by design: spot is routinely an array, and one missing price
# should yield one NaN payoff rather than reject the batch (#285).


@pytest.mark.parametrize("payoff", [call_payoff, put_payoff])
@pytest.mark.parametrize("spot", [-1.0, -math.inf, [80.0, -1.0, 120.0]])
def test_negative_spot_raises(payoff, spot):
    """A negative spot, alone or anywhere in an array, is rejected."""
    with pytest.raises(ValueError, match="spot must be non-negative"):
        payoff(spot, 100.0)


@pytest.mark.parametrize("payoff", [call_payoff, put_payoff])
def test_negative_spot_message_names_the_first_offender(payoff):
    """The error names the first negative entry and its index, not the whole input."""
    spot = [1.0] * 5000 + [-1.0, -2.0]
    with pytest.raises(ValueError, match=r"^spot must be non-negative, got -1\.0 at index 5000$") as excinfo:
        payoff(spot, 100.0)
    assert len(str(excinfo.value)) < 100


@pytest.mark.parametrize("payoff", [call_payoff, put_payoff])
@pytest.mark.parametrize("spot", [True, "100", "abc", 1j, None, [[1.0, 2.0], [3.0]]])
def test_non_real_spot_raises(payoff, spot):
    """A bool, string, complex, None or ragged spot is rejected with a TypeError."""
    with pytest.raises(TypeError, match="spot must be real-valued"):
        payoff(spot, 100.0)


# The two arguments deliberately admit different sets (#292): strike takes any
# numbers.Real, spot only what numpy stores as an integer or float array.
_TYPES = {
    "int": 100,
    "float": 100.0,
    "np.int64": np.int64(100),
    "np.float32": np.float32(100.0),
    "Fraction": Fraction(100),
    "Decimal": Decimal(100),
}


@pytest.mark.parametrize("payoff", [call_payoff, put_payoff])
@pytest.mark.parametrize(
    ("kind", "strike_ok", "spot_ok"),
    [
        ("int", True, True),
        ("float", True, True),
        ("np.int64", True, True),
        ("np.float32", True, True),
        ("Fraction", True, False),
        ("Decimal", False, False),
    ],
)
def test_accepted_numeric_types(payoff, kind, strike_ok, spot_ok):
    """Pin which numeric types each argument accepts; the two sets differ on purpose."""
    value = _TYPES[kind]
    if strike_ok:
        assert payoff(100.0, value) == 0.0
    else:
        with pytest.raises(TypeError, match="strike must be a real number"):
            payoff(100.0, value)
    if spot_ok:
        assert payoff(value, 100.0) == 0.0
    else:
        with pytest.raises(TypeError, match="spot must be real-valued"):
            payoff(value, 100.0)


@pytest.mark.parametrize("payoff", [call_payoff, put_payoff])
def test_nan_spot_propagates(payoff):
    """A NaN spot yields a NaN payoff in its own position and nowhere else."""
    assert math.isnan(payoff(math.nan, 100.0))
    result = payoff([120.0, math.nan, 80.0], 100.0)
    assert math.isnan(result[1])
    assert not np.isnan(result[[0, 2]]).any()


def test_infinite_spot_gives_limiting_payoffs():
    """+inf spot is allowed: the call is unbounded and the put is worthless."""
    assert call_payoff(math.inf, 100.0) == math.inf
    assert put_payoff(math.inf, 100.0) == 0.0


# --- Property-based invariants -----------------------------------------------


@given(spot=_prices, strike=_prices)
def test_call_payoff_is_non_negative(spot, strike):
    """A call payoff is never negative for any valid spot/strike."""
    assert call_payoff(spot, strike) >= 0.0


@given(spot=_prices, strike=_prices)
def test_put_payoff_is_non_negative(spot, strike):
    """A put payoff is never negative for any valid spot/strike."""
    assert put_payoff(spot, strike) >= 0.0


@given(spot_low=_prices, delta=_prices, strike=_prices)
def test_call_payoff_non_decreasing_in_spot(spot_low, delta, strike):
    """Raising the spot never lowers the call payoff (monotone non-decreasing)."""
    assert call_payoff(spot_low + delta, strike) >= call_payoff(spot_low, strike)


@given(spot_low=_prices, delta=_prices, strike=_prices)
def test_put_payoff_non_increasing_in_spot(spot_low, delta, strike):
    """Raising the spot never raises the put payoff (monotone non-increasing)."""
    assert put_payoff(spot_low + delta, strike) <= put_payoff(spot_low, strike)
