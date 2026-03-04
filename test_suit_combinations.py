"""
Test suite for the Bridge Suit Combination Analyzer.

Test cases sourced from bridge.dk SuitCombinations.pdf.
Run with: python -m unittest test_suit_combinations -v
"""
import unittest
from main import (analyze, setup_deal, hand_str, generate_distributions,
                  layout_probability, solve_grouped, dd_solve,
                  _def_best_card, NORTH, EAST, SOUTH, WEST, CHAR_TO_RANK,
                  rank_ch, POS_LABEL)


class TestParsing(unittest.TestCase):

    def test_basic_parsing(self):
        n, s, m = setup_deal("AKQ", "xxx")
        self.assertEqual(len(n), 3)
        self.assertIn(14, n)

    def test_ten_as_T(self):
        n, _, _ = setup_deal("AJT", "xxx")
        self.assertIn(10, n)

    def test_ten_as_10(self):
        n, _, _ = setup_deal("AJ10", "xxx")
        self.assertIn(10, n)

    def test_x_assignment(self):
        _, s, _ = setup_deal("AK", "xx")
        self.assertIn(2, s)
        self.assertIn(3, s)

    def test_void_south(self):
        n, s, _ = setup_deal("AKQJxx", "")
        self.assertEqual(len(s), 0)
        self.assertEqual(len(n), 6)

    def test_duplicate_raises(self):
        with self.assertRaises(ValueError):
            setup_deal("AK", "AQ")


class TestDistributions(unittest.TestCase):

    def test_count(self):
        self.assertEqual(len(list(generate_distributions(frozenset([2,3,4,5,6])))), 32)

    def test_prob_sums_to_1(self):
        from itertools import combinations
        total = sum(
            layout_probability(k, 5) * len(list(combinations(range(5), k)))
            for k in range(6)
        )
        self.assertAlmostEqual(total, 1.0, places=6)


class TestSolver(unittest.TestCase):
    """
    Suit combination test cases from bridge.dk SuitCombinations.pdf.

    We use assertAlmostEqual with delta to allow for minor rounding
    differences between the PDF's model and our imperfect-info solver.
    """

    def _opt(self, n, s, tgt):
        """Get optimal % for target tricks."""
        r = analyze(n, s, verbose=False)
        return r.get(tgt, {}).get("opt_best", 0.0)

    # ==================================================================
    # ZERO HCP MISSING (only spot cards)
    # ==================================================================
    def test_zero_akqjxx_void_6(self):
        """AKQJxx/— 6 tricks ≈62%"""
        self.assertAlmostEqual(self._opt("AKQJxx", "", 6), 62, delta=3)

    def test_zero_akqjxx_void_5(self):
        """AKQJxx/— 5 tricks ≈93%"""
        self.assertAlmostEqual(self._opt("AKQJxx", "", 5), 93, delta=3)

    def test_zero_akqjx_x_5(self):
        """AKQJx/x 5 tricks ≈62%"""
        self.assertAlmostEqual(self._opt("AKQJx", "x", 5), 62, delta=3)

    def test_zero_akqjxxx_void_7(self):
        """AKQJxxx/— 7 tricks ≈84%"""
        self.assertAlmostEqual(self._opt("AKQJxxx", "", 7), 84, delta=3)

    def test_zero_akqjxx_x_6(self):
        """AKQJxx/x 6 tricks ≈84%"""
        self.assertAlmostEqual(self._opt("AKQJxx", "x", 6), 84, delta=3)

    def test_zero_akqjx_xx_5(self):
        """AKQJx/xx 5 tricks ≈84%"""
        self.assertAlmostEqual(self._opt("AKQJx", "xx", 5), 84, delta=3)

    # ==================================================================
    # J-HIGH MISSING
    # ==================================================================
    def test_j_akqt_x_4(self):
        """AKQ10/x 4 tricks =50% (finesse J)"""
        self.assertAlmostEqual(self._opt("AKQT", "x", 4), 50, delta=3)

    def test_j_akq9_x_4(self):
        """AKQ9/x 4 tricks ≈6%"""
        self.assertAlmostEqual(self._opt("AKQ9", "x", 4), 6, delta=4)

    def test_j_akq9_xx_4(self):
        """AKQ9/xx 4 tricks — imperfect info result"""
        pct = self._opt("AKQ9", "xx", 4)
        self.assertGreater(pct, 0)
        self.assertLess(pct, 30)

    def test_j_akqt9_x_5(self):
        """AKQT9/x 5 tricks ≈45%"""
        self.assertAlmostEqual(self._opt("AKQT9", "x", 5), 45, delta=5)

    def test_j_akqtx_x_4(self):
        """AKQTx/x 4 tricks ≈86%"""
        self.assertAlmostEqual(self._opt("AKQTx", "x", 4), 86, delta=5)

    # ==================================================================
    # Q-HIGH MISSING
    # ==================================================================
    def test_q_akjt9_xx_5(self):
        """AKJT9/xx 5 tricks ≈27%"""
        self.assertAlmostEqual(self._opt("AKJT9", "xx", 5), 27, delta=5)

    def test_q_akj9xx_x_6(self):
        """AKJ9xx/x 6 tricks ≈19%"""
        self.assertAlmostEqual(self._opt("AKJ9xx", "x", 6), 19, delta=5)

    # ==================================================================
    # K-HIGH MISSING
    # ==================================================================
    def test_k_aq_xx_2(self):
        """AQ/xx classic finesse =50%"""
        self.assertAlmostEqual(self._opt("AQ", "xx", 2), 50, delta=3)

    def test_k_aq_xx_1(self):
        """AQ/xx 1 trick =100%"""
        self.assertAlmostEqual(self._opt("AQ", "xx", 1), 100, delta=1)



    # ==================================================================
    # USER'S EXAMPLE: JTxx / A8xx
    # ==================================================================
    def test_jtxx_a8xx_3(self):
        """JTxx/A8xx 3 tricks — best play is J/T from North"""
        r = analyze("JTxx", "A8xx", verbose=False)
        pct = r[3]["opt_best"]
        self.assertGreater(pct, 30)
        self.assertLess(pct, 60)
        # Best first play should be J or T from North
        best_cards = {rank_ch(c) for _, c in r[3]["best_plays"]}
        self.assertTrue(best_cards & {"J", "T"})

    def test_jtxx_a8xx_2(self):
        """JTxx/A8xx 2 tricks =100%"""
        self.assertAlmostEqual(self._opt("JTxx", "A8xx", 2), 100, delta=1)

    def test_jtxx_a8xx_lead_8(self):
        """JTxx/A8xx: leading 8 from South for 3 tricks < leading J from North"""
        r = analyze("JTxx", "A8xx", verbose=False)
        all_plays = r[3]["all_plays"]
        # Leading 8 from south
        pct_8 = all_plays[(SOUTH, CHAR_TO_RANK["8"])]
        # Leading J from north
        pct_j = all_plays[(NORTH, CHAR_TO_RANK["J"])]
        self.assertGreater(pct_j, pct_8)

    def test_jtxx_a8xx_small_from_north(self):
        """JTxx/A8xx: leading small from North for 3 tricks is weak"""
        r = analyze("JTxx", "A8xx", verbose=False)
        all_plays = r[3]["all_plays"]
        pct_small = all_plays[(NORTH, min(r_c for _, r_c in all_plays
                                          if _ == NORTH))]
        self.assertLess(pct_small, 20)


    # ==================================================================
    # NEW EXTRACTED PDF CASES (Q, K, A missing ones)
    # ==================================================================
    def test_q_akjt_xxx_4(self):
        """AKJT/xxx 4 tricks ≈28%"""
        self.assertAlmostEqual(self._opt("AKJT", "xxx", 4), 28, delta=5)

    def test_q_akjt_xxxx_4(self):
        """AKJT/xxxx 4 tricks ≈40%"""
        self.assertAlmostEqual(self._opt("AKJT", "xxxx", 4), 40, delta=5)

    def test_a_kqj98_xx_4(self):
        """KQJ98/xx 4 tricks ≈77%"""
        self.assertAlmostEqual(self._opt("KQJ98", "xx", 4), 77, delta=5)

    def test_a_kqj9_xxx_3(self):
        """KQJ9/xxx 3 tricks ≈73%"""
        self.assertAlmostEqual(self._opt("KQJ9", "xxx", 3), 73, delta=5)

    def test_a_kqj9_xxxx_3(self):
        """KQJ9/xxxx 3 tricks ≈82%"""
        self.assertAlmostEqual(self._opt("KQJ9", "xxxx", 3), 82, delta=5)

    def test_a_kqt9_xxx_3(self):
        """KQT9/xxx 3 tricks ≈36%"""
        self.assertAlmostEqual(self._opt("KQT9", "xxx", 3), 36, delta=5)

    def test_a_kqt9_xxxx_3(self):
        """KQT9/xxxx 3 tricks ≈60%"""
        self.assertAlmostEqual(self._opt("KQT9", "xxxx", 3), 60, delta=5)

    def test_k_ajt9_xxx_3(self):
        """AJT9/xxx 3 tricks ≈61%"""
        self.assertAlmostEqual(self._opt("AJT9", "xxx", 3), 61, delta=5)

    def test_k_ajt9_xxxx_3(self):
        """AJT9/xxxx 3 tricks ≈74%"""
        self.assertAlmostEqual(self._opt("AJT9", "xxxx", 3), 74, delta=5)

    def test_k_at98_xxx_2(self):
        """AT98/xxx 2 tricks ≈91%"""
        self.assertAlmostEqual(self._opt("AT98", "xxx", 2), 91, delta=5)

    def test_k_at98_xxxx_2(self):
        """AT98/xxxx 2 tricks ≈92%"""
        self.assertAlmostEqual(self._opt("AT98", "xxxx", 2), 92, delta=5)

    def test_a_qt98_xxxx_2(self):
        """QT98/xxxx 2 tricks ≈50%"""
        self.assertAlmostEqual(self._opt("QT98", "xxxx", 2), 50, delta=5)


# =====================================================================
# Specific play sequence analysis: "small from N → 8 from S when E low"
# =====================================================================
class TestSpecificPlays(unittest.TestCase):
    """Test specific multi-move play sequences for JTxx/A8xx."""

    def test_small_north_then_8_south(self):
        """
        Compute: lead small from North, play 8 from South when E plays low.
        
        For each layout:
        1. N leads 2
        2. E plays optimally (DD)
        3. If E plays low (not K or Q), S plays 8
           If E plays K or Q, S plays low
        4. W plays optimally
        5. Continue with DD for remaining tricks
        
        This tests the specific "finesse the 8" line.
        """
        import main
        main._dd_cache = {}
        north, south, missing = setup_deal("JTxx", "A8xx")
        tm = len(missing)

        # Build layouts
        layouts = []
        for east, west in generate_distributions(missing):
            prob = layout_probability(len(east), tm)
            layouts.append((east, west, prob))
        total_w = sum(p for _, _, p in layouts)

        # For each layout, simulate the specific line
        success_weight = 0.0
        card_2 = CHAR_TO_RANK["2"]  # small from North
        card_8 = CHAR_TO_RANK["8"]

        for east, west, weight in layouts:
            main._dd_cache = {}
            # Step 1: N leads 2
            nn = north - frozenset((card_2,))
            trick = ((NORTH, card_2),)

            # Step 2: E plays optimally
            e_card = _def_best_card(nn, south, east, west, NORTH, trick, EAST)
            if e_card == -1:
                ne = east
            else:
                ne = east - frozenset((e_card,))
            trick2 = trick + ((EAST, e_card),)

            # Step 3: S plays 8 if E played low, else S plays low
            if e_card >= CHAR_TO_RANK["K"]:  # E played K or Q (honor)
                # Play low from S (save the 8)
                s_card = min(south)
            else:
                # Finesse the 8
                s_card = card_8

            ns_ = south - frozenset((s_card,))
            trick3 = trick2 + ((SOUTH, s_card),)

            # Step 4: W plays optimally
            w_card = _def_best_card(nn, ns_, ne, west, NORTH, trick3, WEST)
            if w_card == -1:
                nw = west
            else:
                nw = west - frozenset((w_card,))
            trick4 = trick3 + ((WEST, w_card),)

            # Step 5: Resolve trick, continue with DD
            winner = max(((p, r) for p, r in trick4 if r >= 0),
                         key=lambda x: x[1])[0]
            ns_won = 1 if winner in (NORTH, SOUTH) else 0

            # Remaining tricks via DD (both sides optimal)
            if winner in (NORTH, SOUTH):
                leader = winner
            else:
                # Try both leads, take best (unlimited entries)
                v1 = dd_solve(nn, ns_, ne, nw, NORTH, ())
                v2 = dd_solve(nn, ns_, ne, nw, SOUTH, ())
                leader = NORTH if v1 >= v2 else SOUTH

            remaining = dd_solve(nn, ns_, ne, nw, leader, ())
            total_tricks = ns_won + remaining

            if total_tricks >= 3:
                success_weight += weight

        pct = success_weight / total_w * 100
        # Store for reporting
        self._small_north_8_pct = pct

        # The finesse-8 line should be weaker than leading J from North
        r = analyze("JTxx", "A8xx", verbose=False)
        pct_j = r[3]["all_plays"][(NORTH, CHAR_TO_RANK["J"])]
        print(f"\n  *** JTxx/A8xx specific line analysis ***")
        print(f"  Lead small from N → 8 from S (when E low): {pct:.1f}%")
        print(f"  Lead J from North (best):                  {pct_j:.1f}%")

        self.assertGreater(pct, 0)
        self.assertLess(pct, pct_j)


if __name__ == "__main__":
    unittest.main()
