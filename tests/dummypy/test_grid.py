"""Unit tests for Grid class.

Test Structure:
---------------
``grid`` exposes a single ``Grid`` class, so all ``Grid`` tests live in one
``TestGrid`` class (keeping the test layout mirroring the source 1:1). Within
it the tests are grouped by concern:

- core initialization, structure, and methods
- input validation on ``n``
- immutability of the frozen value type, and its value semantics
- property-based invariants (hypothesis) across a range of ``n``
- integration with numpy/pandas and method behaviour

Fixture Organization:
--------------------
The test suite uses several module-level fixtures to provide reusable test data:

- default_grid: Grid() with default parameters (n=10)
- small_grid: Grid(n=2) for detailed testing with minimal data
- tiny_grid: Grid(n=3) for structure verification
- medium_grid: Grid(n=5) for integration testing
- edge_case_grid: Grid(n=0) for boundary condition testing
- parametrized_grid: Parametrized fixture testing multiple sizes [1, 5, 10, 20]
"""

import contextlib

import attrs
import numpy as np
import pandas as pd
import pytest
from hypothesis import given
from hypothesis import strategies as st

from dummypy import Grid


# Fixtures
@pytest.fixture
def default_grid():
    """Fixture for Grid with default parameters."""
    return Grid()


@pytest.fixture
def small_grid():
    """Fixture for small Grid (n=2) for detailed testing."""
    return Grid(n=2)


@pytest.fixture
def tiny_grid():
    """Fixture for tiny Grid (n=3) for structure testing."""
    return Grid(n=3)


@pytest.fixture
def medium_grid():
    """Fixture for medium Grid (n=5) for integration testing."""
    return Grid(n=5)


@pytest.fixture
def edge_case_grid():
    """Fixture for edge case Grid (n=0)."""
    return Grid(n=0)


@pytest.fixture(params=[1, 5, 10, 20])
def parametrized_grid(request):
    """Parametrized fixture for testing different grid sizes."""
    return Grid(n=request.param)


class TestGrid:
    """Test cases for the Grid class."""

    # --- Core functionality --------------------------------------------------

    def test_grid_initialization_default(self, default_grid):
        """Test Grid initialization with default parameters."""
        grid = default_grid

        # Check default n value
        assert grid.n == 10

        # Check that x and y grids exist
        assert hasattr(grid, "x")
        assert hasattr(grid, "y")

        # Check dimensions
        assert grid.x.shape == (11, 11)  # n+1 for 0 to n inclusive
        assert grid.y.shape == (11, 11)

    def test_grid_initialization_custom(self):
        """Test Grid initialization with custom n value."""
        n = 5
        grid = Grid(n=n)

        # Check custom n value
        assert grid.n == n

        # Check dimensions
        assert grid.x.shape == (n + 1, n + 1)
        assert grid.y.shape == (n + 1, n + 1)

    def test_grid_x_y_structure(self, tiny_grid):
        """Test that x and y grids have correct structure."""
        grid = tiny_grid  # n=3

        # Expected structure for n=3:
        # y grid should have columns and rows representing coordinates
        # x grid should be transpose of y grid
        expected_y = pd.DataFrame(
            [[0, 1, 2, 3], [0, 1, 2, 3], [0, 1, 2, 3], [0, 1, 2, 3]],
            index=["0", "1", "2", "3"],
            columns=["0", "1", "2", "3"],
        )

        expected_x = expected_y.T

        pd.testing.assert_frame_equal(grid.y, expected_y)
        pd.testing.assert_frame_equal(grid.x, expected_x)

    def test_diff_method(self, small_grid):
        """Test the diff method returns correct differences."""
        grid = small_grid  # n=2

        result = grid.diff()

        # Check dimensions
        assert result.shape == (3, 3)

        # Check specific values
        # When x=0, y=0: diff should be 0
        assert result.loc["0", "0"] == 0
        # When x=2, y=1: diff should be 1
        assert result.loc["2", "1"] == 1
        # When x=1, y=2: diff should be -1
        assert result.loc["1", "2"] == -1

        # Check that result is x - y
        expected = grid.x - grid.y
        pd.testing.assert_frame_equal(result, expected)

    def test_grid_symmetry_properties(self, medium_grid):
        """Test mathematical properties of the grids."""
        grid = medium_grid  # n=5

        # Test that x is transpose of y
        pd.testing.assert_frame_equal(grid.x, grid.y.T)

        # Test that diff is antisymmetric
        diff = grid.diff()
        pd.testing.assert_frame_equal(diff, -diff.T)

    def test_grid_edge_cases(self, edge_case_grid):
        """Test edge cases for Grid."""
        grid = edge_case_grid  # n=0
        assert grid.n == 0
        assert grid.x.shape == (1, 1)
        assert grid.y.shape == (1, 1)
        assert grid.x.loc["0", "0"] == 0
        assert grid.y.loc["0", "0"] == 0

    def test_grid_data_types(self, default_grid):
        """Test that the grids contain correct data types."""
        grid = default_grid

        # Check that x and y are pandas DataFrames
        assert isinstance(grid.x, pd.DataFrame)
        assert isinstance(grid.y, pd.DataFrame)

        # Check that values are numeric
        assert pd.api.types.is_numeric_dtype(grid.x.dtypes.iloc[0])
        assert pd.api.types.is_numeric_dtype(grid.y.dtypes.iloc[0])

    def test_grid_index_and_columns(self, tiny_grid):
        """Test that indexes and columns are properly set."""
        grid = tiny_grid  # n=3

        expected_labels = ["0", "1", "2", "3"]

        # Check x grid
        assert list(grid.x.index) == expected_labels
        assert list(grid.x.columns) == expected_labels

        # Check y grid
        assert list(grid.y.index) == expected_labels
        assert list(grid.y.columns) == expected_labels

    def test_grid_repr(self, medium_grid):
        """Test the string representation of Grid."""
        grid = medium_grid  # n=5
        repr_str = repr(grid)

        assert "Grid" in repr_str
        assert "n=5" in repr_str

    def test_grid_different_sizes(self, parametrized_grid):
        """Test Grid with different n values using parametrized fixture."""
        grid = parametrized_grid
        n = grid.n

        assert grid.x.shape == (n + 1, n + 1)
        assert grid.y.shape == (n + 1, n + 1)

        # Test that methods work correctly
        diff = grid.diff()

        assert diff.shape == (n + 1, n + 1)

        # Test corner values for diff method
        assert diff.iloc[0, 0] == 0  # 0 - 0
        assert diff.iloc[n, 0] == n  # n - 0
        assert diff.iloc[0, n] == -n  # 0 - n

    # --- Input validation ----------------------------------------------------

    def test_negative_n_raises_value_error(self):
        """Grid(n=-1) should raise a clear ValueError, not build a degenerate grid."""
        with pytest.raises(ValueError, match="non-negative"):
            Grid(n=-1)

    def test_float_n_raises_type_error(self):
        """Grid(n=2.5) should raise a clear TypeError, not a deep numpy error."""
        with pytest.raises(TypeError, match="must be an integer"):
            Grid(n=2.5)

    def test_bool_n_raises_type_error(self):
        """Bool is a subclass of int; Grid(n=True) should still be rejected."""
        with pytest.raises(TypeError, match="must be an integer"):
            Grid(n=True)

    @pytest.mark.parametrize("dtype", [np.int64, np.uint8])
    def test_numpy_integer_n_is_stored_as_int(self, dtype):
        """A NumPy integer is accepted and normalised, so the grid equals its int twin."""
        grid = Grid(n=dtype(100))
        assert type(grid.n) is int
        assert grid == Grid(n=100)
        assert repr(grid) == "Grid(n=100)"

    def test_largest_numpy_uint8_does_not_overflow(self):
        """Side n + 1 is computed on an int, so the top of a narrow dtype is safe."""
        assert Grid(n=np.uint8(255)).x.shape == (256, 256)

    def test_numpy_bool_n_raises_type_error(self):
        """A NumPy bool is rejected just as a Python bool is."""
        with pytest.raises(TypeError, match="must be an integer"):
            Grid(n=np.True_)

    def test_zero_n_is_valid(self):
        """Grid(n=0) remains valid (boundary case)."""
        grid = Grid(n=0)
        assert grid.n == 0

    # --- Immutability --------------------------------------------------------

    @pytest.mark.parametrize("attribute", ["n", "x", "y"])
    def test_attribute_assignment_is_rejected(self, small_grid, attribute):
        """Grid is frozen: none of n, x or y may be reassigned.

        x and y are derived from n, so any reassignment would break an invariant
        established at construction — either x == y.T, or n describing the frames
        it generated.
        """
        with pytest.raises(attrs.exceptions.FrozenInstanceError):
            setattr(small_grid, attribute, pd.DataFrame())

    def test_rejected_assignment_leaves_the_grid_intact(self, small_grid):
        """A refused assignment must not leave the grid partially updated."""
        with pytest.raises(attrs.exceptions.FrozenInstanceError):
            small_grid.x = pd.DataFrame()

        assert small_grid.n == 2
        pd.testing.assert_frame_equal(small_grid.x, small_grid.y.T)

    @pytest.mark.parametrize("attribute", ["x", "y"])
    @pytest.mark.parametrize(
        "write",
        [
            lambda frame: frame.iloc.__setitem__((0, 1), 99),
            lambda frame: frame.loc.__setitem__(("0", "1"), 99),
            lambda frame: frame.__setitem__("0", 99),
        ],
        ids=["iloc", "loc", "column"],
    )
    def test_in_place_frame_writes_cannot_corrupt_the_grid(self, small_grid, attribute, write):
        """An in-place write to x or y never reaches the grid's own data.

        Which way it fails depends on pandas, and either is acceptable: pandas 2
        rejects an element write to the read-only data with ValueError, pandas 3's
        copy-on-write confines it to the frame that was handed out. What must hold
        on every version is that the grid still matches the n it was built from.
        """
        frame = getattr(small_grid, attribute)
        with contextlib.suppress(ValueError):
            write(frame)

        pd.testing.assert_frame_equal(small_grid.x, small_grid.y.T)
        pd.testing.assert_frame_equal(small_grid.diff(), Grid(n=2).diff())

    # --- Value semantics -----------------------------------------------------

    def test_grids_of_equal_size_are_equal(self):
        """Equality is decided by n alone, since x and y are derived from it."""
        assert Grid(n=3) == Grid(n=3)
        assert Grid(n=3) != Grid(n=4)

    def test_grid_is_hashable(self):
        """Equal grids hash alike, so a Grid can be a set member or a dict key."""
        assert hash(Grid(n=3)) == hash(Grid(n=3))
        assert len({Grid(n=3), Grid(n=3)}) == 1

    # --- Property-based invariants -------------------------------------------

    @given(n=st.integers(min_value=0, max_value=30))
    def test_shape_is_n_plus_one_square(self, n):
        """Both x and y are square with side n+1 for any non-negative n."""
        grid = Grid(n=n)
        assert grid.x.shape == (n + 1, n + 1)
        assert grid.y.shape == (n + 1, n + 1)

    @given(n=st.integers(min_value=0, max_value=30))
    def test_x_is_transpose_of_y(self, n):
        """X is always the transpose of y."""
        grid = Grid(n=n)
        pd.testing.assert_frame_equal(grid.x, grid.y.T)

    @given(n=st.integers(min_value=0, max_value=30))
    def test_diff_equals_x_minus_y(self, n):
        """diff() equals the element-wise x - y for any n."""
        grid = Grid(n=n)
        pd.testing.assert_frame_equal(grid.diff(), grid.x - grid.y)

    @given(n=st.integers(min_value=0, max_value=30))
    def test_diff_is_antisymmetric(self, n):
        """diff() is antisymmetric: diff == -diff.T for any n."""
        grid = Grid(n=n)
        diff = grid.diff()
        pd.testing.assert_frame_equal(diff, -diff.T)

    # --- Integration with numpy/pandas ---------------------------------------

    def test_grid_with_numpy_operations(self, tiny_grid):
        """Test that Grid works well with numpy operations."""
        grid = tiny_grid  # n=3

        # Test numpy operations on the dataframes
        x_array = grid.x.values
        y_array = grid.y.values

        assert isinstance(x_array, np.ndarray)
        assert isinstance(y_array, np.ndarray)

        # Test mathematical operations
        diff_array = x_array - y_array

        np.testing.assert_array_equal(diff_array, grid.diff().values)

    def test_grid_is_deterministic_for_given_n(self, medium_grid):
        """Grid is a pure function of n: same n yields equal, independent grids.

        Asserts Grid's determinism contract rather than pandas comparison
        internals — two grids built with the same ``n`` compare equal via
        DataFrame.equals(), and they are distinct objects.
        """
        grid1 = medium_grid  # n=5
        grid2 = Grid(n=5)

        # Same n produces equal coordinate data...
        assert grid1.x.equals(grid2.x)
        assert grid1.y.equals(grid2.y)
        assert grid1.diff().equals(grid2.diff())

        # ...on genuinely independent objects.
        assert grid1 is not grid2

    # --- Method behaviour with fixtures --------------------------------------

    @pytest.fixture
    def grid_with_results(self, small_grid):
        """Fixture that provides a grid with pre-computed results."""
        grid = small_grid
        return {
            "grid": grid,
            "diff": grid.diff(),
        }

    def test_method_consistency(self, grid_with_results):
        """Test that methods return consistent results."""
        data = grid_with_results
        grid = data["grid"]

        # Methods should return the same result when called multiple times
        pd.testing.assert_frame_equal(data["diff"], grid.diff())

    def test_diff_returns_fresh_frame_each_call(self, small_grid):
        """diff() returns a fresh frame each call (a documented Grid guarantee).

        Mutating a frame returned by diff() must not affect the result of a
        subsequent call — this asserts Grid's fresh-copy-per-call contract,
        not pandas copy semantics.
        """
        first = small_grid.diff()
        first.iloc[0, 0] = 999

        # A later diff() is computed anew and is unaffected by the mutation.
        assert small_grid.diff().iloc[0, 0] == 0
