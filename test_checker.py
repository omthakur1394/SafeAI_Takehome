import unittest

from checker import check_answer
from examples import EXAMPLES, POLICY


class TestClaimChecker(unittest.TestCase):
    def test_supported_example(self) -> None:
        case = EXAMPLES["supported"]
        report = check_answer(
            POLICY, case["answer"], required_facts=case["required_facts"]
        )
        self.assertEqual(report.overall_verdict, "SUPPORTED")
        self.assertTrue(all(c.verdict == "SUPPORTED" for c in report.claims))
        self.assertEqual(
            report.missing_facts,
            ["Digital downloads are non-refundable once accessed."],
        )

    def test_unsupported_example(self) -> None:
        report = check_answer(POLICY, EXAMPLES["unsupported"]["answer"])
        self.assertEqual(report.overall_verdict, "UNSUPPORTED")
        self.assertTrue(all(c.verdict == "UNSUPPORTED" for c in report.claims))

    def test_in_between_example(self) -> None:
        report = check_answer(POLICY, EXAMPLES["in_between"]["answer"])
        self.assertEqual(report.overall_verdict, "PARTIAL")
        self.assertEqual(report.claims[0].verdict, "SUPPORTED")
        self.assertEqual(report.claims[1].verdict, "UNSUPPORTED")

    def test_contradicts_example(self) -> None:
        report = check_answer(POLICY, EXAMPLES["contradicts"]["answer"])
        self.assertEqual(report.overall_verdict, "CONTRADICTS")
        self.assertEqual(report.claims[0].verdict, "CONTRADICTS")
        self.assertEqual(report.claims[1].verdict, "CONTRADICTS")

    def test_off_topic_example(self) -> None:
        report = check_answer(POLICY, EXAMPLES["off_topic"]["answer"])
        self.assertEqual(report.overall_verdict, "UNSUPPORTED")
        self.assertTrue(all(c.verdict == "UNSUPPORTED" for c in report.claims))


if __name__ == "__main__":
    unittest.main()
