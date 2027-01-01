"""Keep the unit of observation visible in the brief, including its summary."""

import json
import unittest
from pathlib import Path

from pipeline.prepare_market_brief import build_current_snapshot, finding_headline_and_summary


class LocalMedianTests(unittest.TestCase):
    def setUp(self):
        fixture = Path(__file__).parent / "fixtures" / "fact-packet-2026-09-17.json"
        self.packet = json.loads(fixture.read_text())
        self.facts = {item["id"]: item for item in self.packet["facts"]}

    def test_snapshot_and_summary_distinguish_city_shares_from_zip_counts(self):
        # A large median can qualify even when coverage is too low for a breadth claim.
        self.facts["redfin-orange-county-price_drop_share"].update(
            change=0.0634, change_display="+6.3 percentage points", material=True, score=99,
            breadth_count=38, breadth_share=38 / 41, breadth_direction="increased",
        )
        self.facts["realtor-orange-county-active_listing_count"].update(
            change=0.206, change_display="+20.6%", material=True, score=98,
            calculable_count=52, reference_count=86, coverage_ratio=52 / 86,
            breadth_count=38, breadth_share=38 / 52, breadth_direction="increased",
        )
        snapshot, _ = build_current_snapshot(self.packet)
        sections = {s["question_id"]: s for s in snapshot["sections"]}
        drops = sections["price_drop_share-orange-county"]["answer"]
        listings = sections["active_listing_count-orange-county"]["answer"]
        inventory = sections["active_listing_count-orange-county"]
        self.assertIn("ZIP codes with comparable data", inventory["question"])
        self.assertNotIn("broad", inventory["question"])
        self.assertNotIn("broad_local_shift", [rule["id"] for rule in inventory["qualifications"]])
        for answer in (drops, listings):
            self.assertIn("unweighted median year-over-year change", answer)
            self.assertIn("Orange County", answer)
        self.assertIn("share of active listings with price drops", drops)
        self.assertIn("+6.3 percentage points", drops)
        self.assertIn("38 of 41 covered cities and communities", drops)
        self.assertIn("52 of 86 Orange County ZIP codes", listings)
        self.assertIn("active listings", listings)
        self.assertIn("+20.6%", listings)
        self.assertNotIn("38 of 52", listings)
        _, summary = finding_headline_and_summary(snapshot["sections"])
        self.assertIn(drops, summary)
        self.assertIn(listings, summary)

    def test_local_turns_and_county_comparisons_preserve_the_statistic(self):
        self.facts["realtor-orange-county-active_listing_count"].update(
            change=-0.07, change_display="-7.0%", previous_change=0.05, previous_change_display="+5.0%",
        )
        _, pool = build_current_snapshot(self.packet)
        answers = {s["question_id"]: s["answer"] for s in pool}
        turn = answers["active_listing_count-orange-county"]
        self.assertIn("unweighted median", turn)
        self.assertIn("-7.0%", turn)
        self.assertIn("+5.0%", turn)
        comparison = answers["county_sale_prices"]
        self.assertIn("Los Angeles County", comparison)
        self.assertIn("Orange County", comparison)
        self.assertIn("unweighted median", comparison)
        self.assertNotIn("unweighted median", answers["days_pending-los-angeles-metro"])
        self.assertNotIn("unweighted median", answers["permits_metro_ytd-los-angeles-metro"])
