import csv
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from pipeline.update_permits import (
    build_dataset, checked_months, clean_name, compare_combined, current_reference, discover_annual_files,
    discover_monthly_files, main, open_monthly_years, parse_bps, reference_from_dataset,
)


def encoded_bps_row(*, modern=False, name="Alhambra", place_fips="00884"):
    width = 41 if modern else 35
    header_a = [""] * width
    header_b = [""] * width
    name_index = 16 if modern else 10
    header_a[name_index] = "Place"
    header_b[name_index] = "Name"
    if modern:
        header_a[5] = "FIPS Place"
        header_b[5] = "Code"
        header_a[15] = "Number of"
        header_b[15] = "Months Rep"
    else:
        header_a[8] = "Number of"
        header_b[8] = "Months Rep"
    row = [""] * width
    row[0] = "2025" if modern else "8099"
    row[1] = "06" if modern else "6"
    row[2] = "002000"
    row[3] = "037"
    row[5] = place_fips if modern else ""
    row[8 if not modern else 15] = "12"
    row[name_index] = name
    for index, value in zip([name_index + 2, name_index + 5, name_index + 8, name_index + 11], [4, 2, 3, 11]):
        row[index] = str(value)
    if not modern:
        for index, value in zip([name_index + 14, name_index + 17, name_index + 20, name_index + 23], [4, 2, 3, 10]):
            row[index] = str(value)
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerows([header_a, header_b, row])
    return stream.getvalue().encode("latin-1")


def monthly_file(records):
    # Same schema with and without the extra combined-file footnote.
    a = ["Survey", "State", "6-Digit", "County", "", "FIPS Place"] + [""] * 9 + ["Source", "Place"]
    b = ["Date", "Code", "ID", "Code", "", "Code"] + [""] * 9 + ["Code", "Name"]
    for label in ("1-unit", "2-units", "3-4 units", "5+ units"):
        a.extend(["", label, ""])
        b.extend(["Bldgs", "Units", "Value"])
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerows([a, b])
    for month, county, fips, code, components in records:
        row = [f"2026{month:02d}", "06", "001000", county, "", fips] + [""] * 9 + [code, "Place"]
        for value in components:
            row.extend(["", value, ""])
        writer.writerow([*row, "Coverage note"])
    return stream.getvalue().encode()


class PermitPipelineTest(unittest.TestCase):
    def test_discovery_keeps_monthly_revisions_and_annual_totals_distinct(self):
        root = "https://example.test/revised/"
        listings = {
            root: '<a href="Combined%20Regions/">',
            root + "West/": '<a href="we2611r.txt">',
            root + "Combined%20Regions/": '<a href="pl2612c.txt"><a href="pl2701r.txt">',
            "annual/": '<a href="we2025a.txt">',
            "combined/": '<a href="pl2612c.txt"><a href="pl2026a.txt">',
        }
        with patch("pipeline.update_permits.fetch_text", side_effect=listings.__getitem__):
            self.assertEqual(discover_annual_files("annual/", "combined/"),
                             {2025: (0, "annual/we2025a.txt"), 2026: (0, "combined/pl2026a.txt")})
            self.assertEqual(discover_monthly_files(root + "West/"),
                             {2026: (11, root + "West/we2611r.txt"), 2027: (1, root + "Combined%20Regions/pl2701r.txt")})

    def test_open_years_cannot_drop_a_previously_published_month_or_year(self):
        for files in ({2026: (10, "a")}, {2027: (1, "b")}, {2026: (11, "a"), 2027: (1, "b")}):
            with self.subTest(files=files), self.assertRaises(ValueError):
                open_monthly_years(files, 2025, {"latest_observation": "2026-11"})
        self.assertEqual(open_monthly_years({2026: (12, "a"), 2027: (1, "b")}, 2025, None), [2026, 2027])

    def test_month_grid_retains_county_keys_zeros_and_imputation_and_rejects_gaps(self):
        reference = [{"county_fips": c, "bps_id": "001000", "fips_place": None} for c in ("037", "059")]
        la = (1, "037", "99990", "3", [0, 0, 0, 0])
        oc = (1, "059", "99990", "5", [2, 4, 6, 8])
        rows = checked_months(monthly_file([la, oc]), 2026, range(1, 2), reference)
        self.assertEqual([r["total_units"] for r in rows], [0, 20])
        self.assertEqual([r["source_code"] for r in rows], ["3", "5"])
        self.assertEqual(rows[1]["small_multifamily"], 10)
        for records in ([la], [la, la], [la, (2, *oc[1:])], [la, (*oc[:3], "", oc[4])],
                        [la, (*oc[:4], [2, "", 6, 8])], [la, (1, "059", "99991", "5", oc[4])]):
            with self.subTest(records=records), self.assertRaises(ValueError):
                checked_months(monthly_file(records), 2026, range(1, 2), reference)

    def test_overlap_compares_each_vintage_before_reporting_late_revisions(self):
        config = {"combined_directory": "national/", "monthly_directory": "monthly/", "annual_directory": "annual/",
                  "counties": {"037": {"name": "Los Angeles County", "expected_jurisdictions": 1}}}
        annual = encoded_bps_row(modern=True).replace(b"002000", b"001000")
        jan = (1, "037", "00884", "5", [0, 2, 4, 0])
        feb = (2, "037", "00884", "3", [0, 0, 0, 0])
        corrected = (1, "037", "00884", "3", [1, 2, 4, 0])
        files = {"national/pl2601c.txt": (monthly_file([jan]), {}), "national/pl2602c.txt": (monthly_file([feb]), {}),
                 "jan": (monthly_file([jan]), {}), "feb": (monthly_file([corrected, feb]), {})}
        with patch("pipeline.update_permits.listing", return_value='href="pl2601c.txt" href="pl2602c.txt"'), \
             patch("pipeline.update_permits.discover_annual_files", return_value={2025: (0, "annual")}), \
             patch("pipeline.update_permits.fetch_bytes", return_value=(annual, {})), \
             patch("pipeline.update_permits.revised_files", return_value={(2026, 1): "jan", (2026, 2): "feb"}), \
             patch("pipeline.update_permits.download_many", return_value=files), \
             patch("pipeline.update_permits.publish") as publish, redirect_stdout(io.StringIO()) as log:
            compare_combined(config, 2026, None)
            report = json.loads(log.getvalue().splitlines()[-1])
            self.assertEqual((report["initial_units"], report["revised_units"]), (6, 7))
            self.assertEqual((report["changed_components"], report["changed_codes"]), (1, 1))
            # Same total and same 2–4 sum can mask a change in the underlying components.
            for mismatch in ((*jan[:4], [0, 4, 2, 0]), (*jan[:3], "3", jan[4])):
                files["jan"] = (monthly_file([mismatch]), {})
                with self.assertRaisesRegex(ValueError, "mismatch at matching vintage"):
                    compare_combined(config, 2026, None)
            publish.assert_not_called()

    def test_same_year_revision_rebuilds_history_and_open_year_reference_inputs(self):
        config = {
            "annual_directory": "annual", "monthly_directory": "monthly", "combined_directory": "combined", "annual_start_year": 2025,
            "monthly_start_year": 2025, "acs_year": 2024, "counties": {"037": {}},
            "provider": "Census", "data_page": "url", "socds_page": "url",
            "methodology_page": "url", "documentation_page": "url",
            "keep_history_releases": 2, "keep_provisional_releases": 2,
            "max_history_bytes": 1000000, "max_provisional_bytes": 1000000,
        }
        with patch("sys.argv", ["update_permits.py", "--force-history"]), \
             patch("pipeline.update_permits.load_config", return_value=config), \
             patch("pipeline.update_permits.discover_annual_files", return_value={2025: (12, "annual-2025")}), \
             patch("pipeline.update_permits.discover_monthly_files", return_value={2025: (12, "monthly-2025"), 2026: (7, "monthly-2026")}), \
             patch("pipeline.update_permits.load_manifest", return_value={"release": "old", "latest_final_year": 2025, "sources": []}), \
             patch("pipeline.update_permits.fetch_bytes", return_value=(b"", {})), \
             patch("pipeline.update_permits.current_reference", return_value=[{"jurisdiction_type": "incorporated_city"}]), \
             patch("pipeline.update_permits.acs_housing_stock", return_value=({}, [])), \
             patch("pipeline.update_permits.download_many", side_effect=lambda urls, cache: {url: (b"", {}) for url in urls}) as download, \
             patch("pipeline.update_permits.parse_bps", return_value=[]), \
             patch("pipeline.update_permits.checked_months", return_value=[]), \
             patch("pipeline.update_permits.build_dataset", return_value={"dates": ["2025-12"], "regions": []}), \
             patch("pipeline.update_permits.sources_unchanged", return_value=True) as unchanged, \
             patch("pipeline.update_permits.publish") as publish:
            main()
            self.assertEqual(download.call_args_list[0].args[0], ["annual-2025", "monthly-2025"])
            self.assertEqual(download.call_args_list[1].args[0], ["monthly-2026"])
            self.assertEqual([call.args[0] for call in publish.call_args_list], ["history", "provisional"])
            unchanged.assert_not_called()

    def test_legacy_parser_combines_structure_types_and_flags_imputation(self):
        rows = parse_bps(encoded_bps_row(), 1980, {"037"})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "Alhambra")
        self.assertEqual(rows[0]["total_units"], 20)
        self.assertEqual(rows[0]["small_multifamily"], 5)
        self.assertEqual(rows[0]["reported_units"], 19)
        self.assertEqual(rows[0]["months_reported"], 12)

    def test_current_reference_uses_census_place_fips_and_name_alias(self):
        config = {"counties": {"037": {"name": "Los Angeles County", "expected_jurisdictions": 1}}}
        reference = current_reference(encoded_bps_row(modern=True), 2025, config)
        self.assertEqual(reference[0]["id"], "place:0600884")
        self.assertEqual(reference[0]["match_keys"], ["place:00884", "name:037:alhambra"])

    def test_final_annual_reference_rejects_a_wrong_year_or_monthly_product(self):
        config = {"counties": {"037": {"name": "Los Angeles County", "expected_jurisdictions": 1}}}
        with self.assertRaisesRegex(ValueError, "annual date"):
            current_reference(encoded_bps_row(modern=True), 2026, config)
        with self.assertRaisesRegex(ValueError, "final annual"):
            current_reference(monthly_file([(1, "037", "00884", "3", [0, 0, 0, 0])]), 2026, config)

    def test_historical_name_alias_avoids_reused_bps_identifier(self):
        reference = [{
            "id": "place:0600884",
            "bps_id": "999999",
            "name": "Alhambra",
            "county": "Los Angeles County",
            "county_fips": "037",
            "fips_place": "00884",
            "jurisdiction_type": "incorporated_city",
            "match_keys": ["place:00884", "name:037:alhambra"],
        }]
        row = parse_bps(encoded_bps_row(), 1980, {"037"})[0]
        dataset = build_dataset([row], reference, "Annual", "Final", {"place:0600884": 1000}, 2024)
        self.assertEqual(dataset["regions"][0]["series"]["total_units"], [20])
        self.assertEqual(dataset["regions"][0]["series"]["units_per_1000_stock"], [20.0])
        self.assertEqual(dataset["regions"][0]["quality"]["imputed"], [0])

    def test_unincorporated_legacy_labels_are_canonicalized(self):
        self.assertEqual(clean_name("LOS ANGELES COUNTY UNINC"), "Los Angeles County Unincorporated Area")
        self.assertEqual(clean_name("ORANGE BAL OF CO"), "Orange County Unincorporated Area")

    def test_validated_release_reconstructs_reference_without_source_download(self):
        dataset = {"regions": [{
            "id": "place:0600884",
            "bps_id": "002000",
            "name": "Alhambra",
            "county": "Los Angeles County",
            "county_fips": "037",
            "fips_place": "00884",
            "jurisdiction_type": "incorporated_city",
        }]}
        reference = reference_from_dataset(dataset)
        self.assertEqual(reference[0]["match_keys"], ["place:00884", "name:037:alhambra"])


if __name__ == "__main__":
    unittest.main()
