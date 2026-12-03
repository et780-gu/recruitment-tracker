import unittest
from services.pagination import page_bounds, page_numbers

class PaginationTests(unittest.TestCase):
    def test_120_results(self):
        self.assertEqual(page_bounds(120, 1), (1, 3, 0, 40))
        self.assertEqual(page_bounds(120, 2), (2, 3, 40, 80))
        self.assertEqual(page_bounds(120, 3), (3, 3, 80, 120))
    def test_partial_page_and_clamping(self):
        self.assertEqual(page_bounds(81, 9), (3, 3, 80, 81))
        self.assertEqual(page_bounds(0, 4), (1, 1, 0, 0))
    def test_numbers(self):
        self.assertEqual(page_numbers(2, 3), [1, 2, 3])
        self.assertEqual(page_numbers(5, 10), [1, None, 4, 5, 6, None, 10])
