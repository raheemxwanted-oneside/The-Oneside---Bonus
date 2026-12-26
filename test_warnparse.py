import unittest

from bot.parsing import resolve_price, split_fix_flag, split_target_args
from bot.warnparse import parse_warning_card

U, S, R = 111111111111111111, 222222222222222222, 333333333333333333


class WarningCardTests(unittest.TestCase):
    def test_active_warning(self):
        p = parse_warning_card(
            "⚠️ Warning 1/3", f"<@{U}> was warned by <@{S}>.",
            [("Reason", "eneter rp"), ("Strikes", "🟥⬜⬜"), ("Status", "Expires <t:1:R>"), ("Case", "`W-00002`")],
            f"<@{U}>",
        )
        self.assertEqual((p.user_id, p.issued_by, p.strike_no, p.strike_max), (U, S, 1, 3))
        self.assertEqual((p.case_id, p.reason, p.removed), ("W-00002", "eneter rp", False))

    def test_removed_warning(self):
        p = parse_warning_card(
            "⚠️ Warning 1/3", f"<@{U}> was warned by <@{S}>.",
            [("Reason", "asdAFF"), ("Strikes", "x"), ("Status", "✅ Removed by staff • <t:1:R>"),
             ("Case", "`W-00001`"), ("Removed by", f"<@{R}>"), ("Removal reason", "asdafAs")],
        )
        self.assertTrue(p.removed)
        self.assertEqual((p.removed_by, p.removal_reason, p.case_id), (R, "asdafAs", "W-00001"))

    def test_removed_detected_from_extra_field_alone(self):
        p = parse_warning_card("Warning 2/3", f"<@{U}> was warned by <@{S}>.", [("Removal reason", "mistake")])
        self.assertTrue(p.removed)

    def test_second_strike_and_nickname_mentions(self):
        p = parse_warning_card("Warning 2/3", f"<@!{U}> was warned by <@!{S}>.", [])
        self.assertEqual((p.user_id, p.strike_no), (U, 2))

    def test_falls_back_to_message_content_mention(self):
        p = parse_warning_card("Warning 1/3", "no mentions here", [], f"<@{U}>")
        self.assertEqual(p.user_id, U)

    def test_not_a_warning_card(self):
        self.assertIsNone(parse_warning_card("Ban notice", f"<@{U}> was banned", []))
        self.assertIsNone(parse_warning_card(None, None, []))
        self.assertIsNone(parse_warning_card("Warning 1/3", "nobody tagged", []))


class FixedPriceTests(unittest.TestCase):
    def test_split_fix_flag(self):
        self.assertEqual(split_fix_flag("xyz 50000 fix"), ("xyz 50000", True))
        self.assertEqual(split_fix_flag("xyz 50000 FIXED"), ("xyz 50000", True))
        self.assertEqual(split_fix_flag("xyz 50000"), ("xyz 50000", False))
        self.assertEqual(split_fix_flag("prefix"), ("prefix", False))
        self.assertEqual(split_fix_flag("fix"), ("fix", False))

    def test_fix_then_target_args(self):
        rest, fixed = split_fix_flag("alpha team 50k fix")
        self.assertEqual(split_target_args(rest), ("alpha team", [50_000], True))
        self.assertTrue(fixed)

    def test_fixed_ignores_message_price(self):
        self.assertEqual(resolve_price(100_000, 50_000, 1, fixed=True), (50_000, "fixed"))

    def test_not_fixed_message_price_still_wins(self):
        self.assertEqual(resolve_price(100_000, 50_000, 1), (100_000, "message"))


if __name__ == "__main__":
    unittest.main()
