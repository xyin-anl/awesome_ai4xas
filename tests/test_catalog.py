from __future__ import annotations

import copy
import unittest

from scripts import catalog as c


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = c.load_json(c.CATALOG_PATH)

    def two_entries(self) -> dict:
        """The catalog cut to two methods that each have a paper link and an evaluation."""
        catalog = copy.deepcopy(self.catalog)
        catalog["resources"] = [
            item
            for item in catalog["resources"]
            if item["category"] == "read" and item["paper_links"] and item["evaluations"]
        ][:2]
        for item in catalog["resources"]:
            item["related"] = []
        return catalog

    def test_committed_catalog_and_readme(self) -> None:
        """End to end: the README is what the catalog renders to, and the catalog passes every rule."""
        readme = c.README_PATH.read_text(encoding="utf-8")
        self.assertTrue(c.render_readme(self.catalog, readme) == readme, "README.md is stale: run `render`")
        errors = c.check_catalog(self.catalog)
        self.assertFalse(errors, f"{len(errors)} catalog failures:\n" + "\n".join(errors))

    def test_measured_ni_does_not_make_simulated_fe_measured(self) -> None:
        """Failure caught: a reader looking for Fe is told that a method was tested, or scored, on measured Fe, or an
        abstract-only entry reads as if its paper had no score."""
        catalog = self.two_entries()
        item = catalog["resources"][0]
        template = item["evaluations"][0]

        def tested(*tests: tuple) -> str:
            item["evaluations"] = [
                {**template, "origin": test[0], "absorber_edge": test[1], "technique": test[2],
                 "scored": (test[3] if len(test) > 3 else False) if test[:3:2] == ("measured", "XAS") else None}
                for test in tests
            ]
            row = next(line for line in c.render_blocks(catalog)["read"].splitlines() if f"**{item['name']}**" in line)
            return row.split(" | ")[5]

        item["name"] = "Fe and Ni model"
        item["absorber_edges"] = [{"element": "Fe", "edge": "K"}, {"element": "Ni", "edge": "K"}]
        simulated_fe = ("simulated", "Fe K", "XAS")
        item["source_access"] = "full_text"
        self.assertEqual(tested(simulated_fe, ("measured", "Ni K", "XAS")), "measured (Ni K-edge), not scored")
        # An abstract cannot show that the paper has no score.
        item["source_access"] = "abstract_only"
        self.assertEqual(tested(simulated_fe, ("measured", "Ni K", "XAS")), "measured (Ni K-edge), no score in the abstract")
        item["source_access"] = "full_text"
        self.assertEqual(c.measured_on(item), [("Ni", "K")])
        # Synthetic mixtures of measured spectra are not a test on measured spectra.
        self.assertEqual(tested(simulated_fe, ("mixed", "Fe K", "XAS")), "mixed (Fe K-edge)")
        self.assertEqual(c.measured_on(item), [])
        # A measured test that names no absorber must not borrow the entry's own list.
        self.assertEqual(tested(simulated_fe, ("measured", "several K", "XAS")), "measured (several K), not scored")
        self.assertEqual(c.measured_on(item), [])
        # A scored Ni test does not make an unscored Fe test scored.
        self.assertEqual(tested(("measured", "Fe K", "XAS", False), ("measured", "Ni K", "XAS", True)),
                         "measured (Fe, Ni K-edges), scored on Ni K-edge")
        self.assertEqual(c.scored_on(item), [("Ni", "K")])
        self.assertEqual(tested(simulated_fe, ("perturbed_simulation", "Fe K", "XAS")), "simulated only")
        # Nor does a measured test on another technique count as measured X-ray absorption.
        self.assertEqual(tested(simulated_fe, ("measured", "Fe K", "EELS")), "simulated only")
        self.assertEqual(c.measured_on(item), [])

    def test_element_search_matches_whole_symbols(self) -> None:
        """Failure caught: a search for Co returns chromium, copper or any word that starts with "Co"."""
        for text in ("Co K", "Ni, Co", "Fe/Co L2,3", "Co3O4"):
            self.assertTrue(c.mentions_symbol(text, "Co"), text)
        for text in ("Cr K", "Cu K", "Cobalt oxides", "LiCoO2", "CO adsorption", "Coordination number"):
            self.assertFalse(c.mentions_symbol(text, "Co"), text)
        self.assertEqual(c.parse_absorber_edge("C, N, O K; W L3"), [("C", "K"), ("N", "K"), ("O", "K"), ("W", "L3")])

    def test_joint_edge_is_not_printed_twice(self) -> None:
        """Failure caught: "Sm, Sm M4,5-edges" when an entry lists M4, M5 and the joint M4,5 edge."""
        self.assertEqual(c.format_edges([("Sm", "M4"), ("Sm", "M5"), ("Sm", "M4,5")]), "Sm M4,5-edge")
        self.assertEqual(c.format_edges([("Ni", "L2,3"), ("Ni", "L3"), ("Co", "L2,3")]), "Ni, Co L2,3-edges")
        self.assertEqual(c.format_edges([("Co", "L2"), ("Co", "L3"), ("Co", "L")]), "Co L2,3-edge")
        self.assertEqual(c.format_edges([("U", "M2"), ("U", "M3"), ("U", "M2,3")]), "U M2,3-edge")

    def test_same_paper_in_two_entries_is_rejected(self) -> None:
        """Failure caught: one paper listed twice because its DOI was written in two ways."""
        catalog = self.two_entries()
        first, second = catalog["resources"]
        first["paper_links"] = [{"label": "Journal", "url": "https://doi.org/10.1000/ABC.1", "role": "paper"}]
        second["paper_links"] = [{"label": "HTML", "url": "https://example.org/doi/full/10.1000/abc.1", "role": "paper"}]
        self.assertTrue(any("same paper" in error and "10.1000/abc.1" in error for error in c.check_catalog(catalog)))

    def test_evaluation_without_where_is_rejected(self) -> None:
        """Failure caught: a result that no reader can trace to a table, figure or section."""
        for missing in ("absent", None, " "):
            catalog = self.two_entries()
            evaluation = catalog["resources"][0]["evaluations"][0]
            if missing == "absent":
                del evaluation["where"]
            else:
                evaluation["where"] = missing
            name = catalog["resources"][0]["id"]
            self.assertTrue(any(e.startswith(name) and "where" in e for e in c.check_catalog(catalog)), missing)

    def test_group_work_must_name_an_author(self) -> None:
        """Failure caught: someone else's paper featured as the group's because a member's name was set on it."""
        catalog = self.two_entries()
        item = catalog["resources"][0]
        item["group_work"] = {"members": ["Xiangyu Yin"], "note": None}
        self.assertTrue(any(e.startswith(item["id"]) and "group_work" in e for e in c.check_catalog(catalog)))
        item["group_work"]["members"] = [item["authors"][0]]
        self.assertFalse([e for e in c.check_catalog(catalog) if "group_work" in e])


if __name__ == "__main__":
    unittest.main()
