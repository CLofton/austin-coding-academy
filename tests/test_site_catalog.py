#!/usr/bin/env python3
"""Build-level tests for the searchable course library."""
import json
import html
import re
import shutil
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
import build


class SiteCatalogTest(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads((ROOT / "content" / "catalog.json").read_text())
        self.generated = self.catalog["courses"]

    def test_build_rejects_duplicate_course_ids_across_flagships_and_guides(self):
        duplicate = dict(build.GUIDE_COURSES[0], id=build.FLAGSHIP_COURSES[0]["id"])
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(build, "OUT", Path(tmp)), \
             patch.object(build, "COURSES", [build.FLAGSHIP_COURSES[0], duplicate]), \
             patch.object(build, "GUIDE_COURSES", []), \
             patch.object(build, "write"):
            with self.assertRaisesRegex(ValueError, "Duplicate course ID.*python"):
                build.build()

    def test_build_rejects_javascript_and_other_invalid_track_references(self):
        invalid_urls = (
            "javascript:alert(1)",
            "http://example.com/reference",
            "/relative/reference",
            "//example.com/reference",
            "https:///missing-host",
        )
        for url in invalid_urls:
            with self.subTest(url=url):
                track = dict(build.CATALOG["tracks"][0])
                track["reference"] = {"title": "Invalid reference", "url": url}
                catalog = dict(build.CATALOG, tracks=[track])
                with tempfile.TemporaryDirectory() as tmp, \
                     patch.object(build, "OUT", Path(tmp)), \
                     patch.object(build, "CATALOG", catalog), \
                     patch.object(build, "COURSES", []), \
                     patch.object(build, "GUIDE_COURSES", []), \
                     patch.object(build, "write"):
                    with self.assertRaisesRegex(ValueError, "Track reference.*HTTPS"):
                        build.build()

    def test_generated_courses_join_the_three_flagships(self):
        ids = {c["id"] for c in build.COURSES}
        self.assertIn(self.generated[0]["id"], ids)
        self.assertEqual(len(self.generated) + 3, len(build.COURSES))
        guide = next(c for c in build.COURSES if c["id"] == self.generated[0]["id"])
        self.assertEqual("guide", guide["kind"])
        self.assertEqual(4, len(guide["lessons"]))

    def test_guide_cards_have_one_link_and_noninteractive_explore_text(self):
        body = build.guide_course_cards()
        cards = re.findall(r'<li class="card" data-course-card\b.*?</li>', body, re.S)
        self.assertEqual(len(self.generated), len(cards))
        for card in cards:
            self.assertEqual(1, card.count("<a "), card)
            self.assertIn('<span class="go">Explore course</span>', card)

    def test_catalog_page_has_accessible_search_filters_and_result_count(self):
        body = build.catalog_page()
        self.assertIn('id="course-search"', body)
        self.assertIn('id="track-filter"', body)
        self.assertIn('id="level-filter"', body)
        self.assertIn('id="format-filter"', body)
        self.assertIn('id="filter-toggle"', body)
        self.assertIn('id="advanced-filters"', body)
        self.assertIn('id="catalog-count"', body)
        self.assertIn('aria-live="polite"', body)
        self.assertIn('data-course-card', body)
        self.assertIn(str(len(self.generated)), body)

    def test_guide_pages_contain_project_outcomes_practice_and_references(self):
        tmp = Path(tempfile.mkdtemp())
        old_out = build.OUT
        try:
            build.OUT = tmp
            guide = next(c for c in build.COURSES if c["id"] == self.generated[0]["id"])
            build.course_page(guide)
            build.lesson_page(guide, 0)
            course_html = (tmp / "learn" / guide["id"] / "index.html").read_text()
            lesson_html = (tmp / "learn" / guide["id"] / guide["lessons"][0]["slug"] / "index.html").read_text()
            self.assertIn("What you will be able to do", course_html)
            self.assertIn("Guided project", course_html)
            self.assertIn("Keep exploring", course_html)
            self.assertIn("The idea", lesson_html)
            self.assertIn("Your turn", lesson_html)
            self.assertIn("Check your work", lesson_html)
            self.assertIn(html.escape(guide["lessons"][0]["concept"]), lesson_html)
        finally:
            build.OUT = old_out
            shutil.rmtree(tmp)

    def test_courses_page_loads_the_catalog_script(self):
        tmp = Path(tempfile.mkdtemp())
        old_out = build.OUT
        try:
            build.OUT = tmp
            build.build()
            html = (tmp / "courses" / "index.html").read_text()
            self.assertIn('/js/catalog.js"></script>', html)
        finally:
            build.OUT = old_out
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
