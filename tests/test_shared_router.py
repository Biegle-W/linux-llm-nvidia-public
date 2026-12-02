"""Run the shared router suite (router/shared/tests) with this repository's tests."""
from pathlib import Path
import sys
import unittest

TESTS = Path(__file__).resolve().parents[1] / 'router/shared/tests'
sys.path.insert(0, str(TESTS))


def load_tests(loader, standard_tests, pattern):
    return loader.discover(str(TESTS), pattern='test_shared_*.py', top_level_dir=str(TESTS))


if __name__ == '__main__':
    unittest.main()
