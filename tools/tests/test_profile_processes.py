import unittest

from profile_processes import cpu_percent


class ProcessProfileTests(unittest.TestCase):
    def test_cpu_units_and_logical_processor_normalization(self):
        before = {"created": 1, "cpu_s": 4}
        after = {"created": 1, "cpu_s": 6}
        self.assertEqual(cpu_percent(before, after, 1, 8), (200, 25))

    def test_first_sample_or_reused_pid_is_not_false_cpu_spike(self):
        after = {"created": 2, "cpu_s": 6}
        for before in (None, {"created": 1, "cpu_s": 4}):
            self.assertEqual(cpu_percent(before, after, 1, 8), (None, None))

    def test_invalid_time_or_regressed_counter_is_unavailable(self):
        before = {"created": 1, "cpu_s": 4}
        after = {"created": 1, "cpu_s": 3}
        self.assertEqual(cpu_percent(before, after, 1, 8), (None, None))
        self.assertEqual(cpu_percent(before, before, 0, 8), (None, None))
