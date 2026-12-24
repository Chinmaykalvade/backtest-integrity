"""Network-free controls for the daily strategy."""

import unittest

from demo import SCALE, WINDOW, decisions, simulate


class StrategyTests(unittest.TestCase):
    def test_warmup_and_reversion(self):
        prices = [100, 101] * 10 + [80, 105, 106]
        targets = [row[0] for row in decisions(prices)]
        self.assertEqual(targets, [0] * WINDOW + [1, 0, 0])

    def test_next_close_and_costs(self):
        prices = [100 * SCALE] * (WINDOW + 1) + [80 * SCALE, 88 * SCALE]
        targets = [0] * WINDOW + [1, 0, 0]
        buy, sell = simulate(prices, targets, 0.001)
        self.assertEqual((buy[0], sell[0]), ("buy", "sell"))
        self.assertAlmostEqual(sell[4], 10000 * 1.1 * 0.999 / 1.001)

    def test_flat_prices(self):
        self.assertEqual(decisions([100] * 30), [[0, 0.0]] * 30)
