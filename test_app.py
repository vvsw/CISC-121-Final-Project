"""
Tests for the Move-In Packing Priority app.

Run from the project folder with either of:
    python test_app.py
    python -m unittest -v

NOTE: sorted() is used in this file ONLY to check that our own Merge Sort gives
the right answer (the assignment allows built-in sorting for validation in tests).
"""

import math
import random
import unittest

import app


def make_items(scores):
    """Build item dicts with chosen scores, so we can test sorting directly."""
    return [{"id": i, "label": f"Item {i}", "weight": 1.0, "fragility": 1,
             "priority": 1, "score": s} for i, s in enumerate(scores)]


def ids_of(items):
    return [item["id"] for item in items]


def expected_ids(items):
    """Reference answer: highest score first; equal scores keep their original order."""
    return ids_of(sorted(items, key=lambda item: -item["score"]))


class TestMergeSort(unittest.TestCase):
    def check(self, scores):
        items = make_items(scores)
        result, steps, comparisons = app.merge_sort_with_steps(items)
        self.assertEqual(ids_of(result), expected_ids(items))
        return result, steps, comparisons

    def test_typical_list(self):
        self.check([30, 55.5, 12, 48, 20, 61, 7])

    def test_single_item(self):
        _, steps, comparisons = self.check([42])
        self.assertEqual(comparisons, 0)
        self.assertEqual([s["kind"] for s in steps], ["start", "done"])

    def test_two_items_in_both_orders(self):
        self.check([10, 20])
        self.check([20, 10])

    def test_already_sorted_highest_first(self):
        self.check([50, 40, 30, 20, 10])

    def test_reverse_sorted(self):
        self.check([10, 20, 30, 40, 50])

    def test_all_scores_equal_keeps_original_order(self):
        result, _, _ = self.check([25, 25, 25, 25, 25])
        self.assertEqual(ids_of(result), [0, 1, 2, 3, 4])

    def test_ties_are_stable(self):
        result, _, _ = self.check([30, 50, 30, 50, 30])
        self.assertEqual(ids_of(result), [1, 3, 0, 2, 4])

    def test_odd_and_even_lengths(self):
        for n in range(1, 16):
            self.check([random.randint(0, 9) for _ in range(n)])

    def test_many_random_lists(self):
        random.seed(121)
        for _ in range(300):
            n = random.randint(1, 15)
            self.check([round(random.uniform(8, 60), 2) for _ in range(n)])

    def test_input_list_is_not_modified(self):
        items = make_items([3, 1, 2])
        before = ids_of(items)
        app.merge_sort_with_steps(items)
        self.assertEqual(ids_of(items), before)

    def test_comparison_count_is_n_log_n_bounded(self):
        random.seed(7)
        for n in (2, 5, 8, 15):
            _, _, comparisons = self.check([random.random() for _ in range(n)])
            self.assertLessEqual(comparisons, n * math.ceil(math.log2(n)))

    def test_steps_start_and_end_correctly(self):
        result, steps, _ = self.check([5, 9, 1, 7])
        self.assertEqual(steps[0]["kind"], "start")
        self.assertEqual(steps[-1]["kind"], "done")
        self.assertEqual(steps[-1]["order"], ids_of(result))


class TestScore(unittest.TestCase):
    def test_known_value(self):
        # 10*5 + 1.5*5 - 3/10 = 57.2
        self.assertEqual(app.priority_score(3, 5, 5), 57.2)

    def test_weight_penalty_is_capped(self):
        self.assertEqual(app.priority_score(30, 2, 3), app.priority_score(500, 2, 3))

    def test_higher_priority_always_wins_the_tier(self):
        # Worst case for the higher tier vs best case for the lower tier.
        for p in range(1, 5):
            worst_higher = app.priority_score(1000, 1, p + 1)
            best_lower = app.priority_score(0.1, 5, p)
            self.assertGreater(worst_higher, best_lower)

    def test_fragile_item_beats_sturdy_item_in_same_tier(self):
        self.assertGreater(app.priority_score(5, 5, 3), app.priority_score(5, 1, 3))

    def test_heavier_item_comes_later_in_same_tier(self):
        self.assertGreater(app.priority_score(2, 3, 3), app.priority_score(20, 3, 3))


class TestInputValidation(unittest.TestCase):
    def test_valid_input(self):
        items, errors = app.parse_items("Laptop bag, 3, 5, 5\nBooks, 20, 1, 1")
        self.assertEqual(errors, [])
        self.assertEqual([i["label"] for i in items], ["Laptop bag", "Books"])
        self.assertEqual(items[0]["score"], 57.2)

    def test_example_text_is_valid(self):
        items, errors = app.parse_items(app.EXAMPLE_TEXT)
        self.assertEqual(errors, [])
        self.assertEqual(len(items), 12)

    def test_extra_spaces_blank_lines_and_comments(self):
        items, errors = app.parse_items("  # my list\n\n  Lamp ,  2.5 , 4 , 2  \n\n")
        self.assertEqual(errors, [])
        self.assertEqual(items[0]["weight"], 2.5)

    def test_empty_text(self):
        for text in ("", "   \n \n", None):
            items, errors = app.parse_items(text)
            self.assertEqual(items, [])
            self.assertEqual(len(errors), 1)

    def test_wrong_number_of_fields(self):
        _, errors = app.parse_items("Lamp, 2, 3")
        self.assertIn("Line 1", errors[0])
        self.assertIn("4 values", errors[0])

    def test_non_numeric_weight(self):
        _, errors = app.parse_items("Lamp, heavy, 3, 2")
        self.assertIn("not a number", errors[0])

    def test_nan_and_infinity_rejected(self):
        for bad in ("nan", "inf", "-inf"):
            _, errors = app.parse_items(f"Lamp, {bad}, 3, 2")
            self.assertEqual(len(errors), 1)

    def test_zero_negative_and_huge_weight(self):
        for bad in ("0", "-5", "1000.5"):
            _, errors = app.parse_items(f"Lamp, {bad}, 3, 2")
            self.assertIn("greater than 0", errors[0])

    def test_fragility_and_priority_out_of_range_or_not_whole(self):
        for bad in ("0", "6", "2.5", "abc", ""):
            _, errors = app.parse_items(f"Lamp, 2, {bad}, 2")
            self.assertIn("fragility", errors[0])
            _, errors = app.parse_items(f"Lamp, 2, 2, {bad}")
            self.assertIn("priority", errors[0])

    def test_empty_label(self):
        _, errors = app.parse_items(" , 2, 3, 2")
        self.assertIn("label is empty", errors[0])

    def test_label_too_long(self):
        _, errors = app.parse_items("x" * 31 + ", 2, 3, 2")
        self.assertIn("longer than", errors[0])

    def test_duplicate_labels_rejected_case_insensitive(self):
        _, errors = app.parse_items("Lamp, 2, 3, 2\nlamp, 5, 1, 1")
        self.assertIn("Line 2", errors[0])
        self.assertIn("already used", errors[0])

    def test_all_errors_reported_with_line_numbers(self):
        _, errors = app.parse_items("Lamp, x, 3, 2\nBooks, 20, 9, 1\nFine, 1, 1, 1")
        self.assertEqual(len(errors), 2)
        self.assertTrue(errors[0].startswith("Line 1"))
        self.assertTrue(errors[1].startswith("Line 2"))

    def test_too_many_items(self):
        text = "\n".join(f"Item {i}, 1, 1, 1" for i in range(app.MAX_ITEMS + 1))
        items, errors = app.parse_items(text)
        self.assertEqual(items, [])
        self.assertIn("maximum", errors[0])

    def test_exactly_max_items_is_allowed(self):
        text = "\n".join(f"Item {i}, 1, 1, 1" for i in range(app.MAX_ITEMS))
        items, errors = app.parse_items(text)
        self.assertEqual(errors, [])
        self.assertEqual(len(items), app.MAX_ITEMS)


class TestAppHandlers(unittest.TestCase):
    def test_on_sort_good_input(self):
        status, viz, table, steps, items, slider, playing, _timer, _btn = app.on_sort(app.EXAMPLE_TEXT)
        self.assertIn("Sorted 12 items", status)
        self.assertEqual(len(table), 12)
        self.assertTrue(playing)
        scores = [row[6] for row in table]
        self.assertEqual(scores, sorted(scores, reverse=True))      # sorted() only used to check
        self.assertEqual(table[0][2], "Laptop bag")                  # highest-score item first
        self.assertEqual(table[0][1], 12)                            # ...and loaded onto the truck last

    def test_on_sort_bad_input_gives_helpful_message(self):
        status, viz, table, steps, items, *_ = app.on_sort("Lamp, heavy, 9, 2")
        self.assertIn("Please fix", status)
        self.assertIn("Line 1", status)
        self.assertEqual(table, [])
        self.assertIsNone(steps)

    def test_on_sort_single_item(self):
        status, viz, table, steps, *_ = app.on_sort("Lamp, 2, 3, 2")
        self.assertIn("Only one item", status)
        self.assertEqual(len(table), 1)
        self.assertEqual(len(steps), 2)

    def test_every_step_renders_and_labels_are_escaped(self):
        items, errors = app.parse_items("<script>alert(1)</script>, 2, 3, 2\nBooks, 20, 1, 1\nLamp, 3, 4, 2")
        self.assertEqual(errors, [])
        _, steps, _ = app.merge_sort_with_steps(items)
        for index, step in enumerate(steps):
            page = app.render_frame(step, items, index, len(steps))
            self.assertNotIn("<script>", page)
            self.assertIn(f"Step {index + 1} of {len(steps)}", page)

    def test_add_random_item_never_breaks_validation(self):
        text = ""
        for _ in range(app.MAX_ITEMS):
            text, _ = app.add_random_item(text)
        items, errors = app.parse_items(text)
        self.assertEqual(errors, [])
        self.assertEqual(len(items), app.MAX_ITEMS)
        same_text, message = app.add_random_item(text)               # one more should be refused
        self.assertEqual(same_text, text)
        self.assertIn("maximum", message)


if __name__ == "__main__":
    unittest.main(verbosity=2)
