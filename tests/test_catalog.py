#!/usr/bin/env python3
"""Catalog acceptance tests for the expanded learning library."""
import json
import re
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "content" / "catalog.json"


class CatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(CATALOG.read_text(encoding="utf-8"))
        cls.courses = cls.data["courses"]

    def test_has_240_unique_courses(self):
        self.assertEqual(240, len(self.courses))
        ids = [c["id"] for c in self.courses]
        titles = [c["title"].casefold() for c in self.courses]
        self.assertEqual(len(ids), len(set(ids)), "course ids must be unique")
        self.assertEqual(len(titles), len(set(titles)), "course titles must be unique")
        for course_id in ids:
            self.assertRegex(course_id, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

    def test_has_twelve_balanced_tracks(self):
        tracks = self.data["tracks"]
        self.assertEqual(12, len(tracks))
        track_ids = {t["id"] for t in tracks}
        counts = Counter(c["track"] for c in self.courses)
        self.assertEqual(track_ids, set(counts))
        self.assertEqual({20}, set(counts.values()), counts)

    def test_every_course_is_a_complete_learning_experience(self):
        levels = {"Beginner", "Intermediate", "Advanced"}
        formats = {"Build", "Lab", "Challenge", "Deep dive"}
        for c in self.courses:
            with self.subTest(course=c["id"]):
                self.assertIn(c["level"], levels)
                self.assertIn(c["format"], formats)
                self.assertIsInstance(c["minutes"], int)
                self.assertTrue(45 <= c["minutes"] <= 360)
                self.assertGreaterEqual(len(c["summary"]), 70)
                self.assertEqual(3, len(c["outcomes"]))
                self.assertTrue(all(len(x) >= 25 for x in c["outcomes"]))
                self.assertEqual({"title", "brief", "deliverable"}, set(c["project"]))
                self.assertGreaterEqual(len(c["project"]["brief"]), 60)
                self.assertGreaterEqual(len(c["project"]["deliverable"]), 30)

    def test_every_course_has_four_distinct_lessons_with_practice_and_checks(self):
        for c in self.courses:
            with self.subTest(course=c["id"]):
                lessons = c["lessons"]
                self.assertEqual(4, len(lessons))
                self.assertEqual(4, len({l["slug"] for l in lessons}))
                self.assertEqual(4, len({l["title"].casefold() for l in lessons}))
                for lesson in lessons:
                    self.assertRegex(lesson["slug"], r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
                    for field in ("title", "summary", "concept", "practice", "check"):
                        self.assertTrue(lesson[field].strip(), field)
                    self.assertGreaterEqual(len(lesson["concept"]), 100)
                    self.assertGreaterEqual(len(lesson["practice"]), 50)
                    self.assertGreaterEqual(len(lesson["check"]), 30)

    def test_generation_provenance_is_recorded(self):
        provenance = self.data["provenance"]
        self.assertIn("Qwen", provenance["draft_model"])
        self.assertIn("ScaleDown", provenance["structured_model"])
        self.assertIn("Firecrawl", provenance["research_tool"])
        self.assertTrue(provenance["research_sources"])
        self.assertEqual(240, sum(provenance["course_extraction_outcomes"].values()))
        self.assertIn("model_used_meaning", provenance["research_compression"])

    def test_content_is_plain_text_and_uses_no_forbidden_copy(self):
        forbidden = re.compile(r"\b(?:in-person|in person|campus|evening|corporate|team training|tuition|cohort|zollege|mindpress school|austin ai academy)\b", re.I)
        for c in self.courses:
            stack = [c]
            while stack:
                value = stack.pop()
                if isinstance(value, dict):
                    stack.extend(value.values())
                elif isinstance(value, list):
                    stack.extend(value)
                else:
                    self.assertIsInstance(value, (str, int))
                    if isinstance(value, str):
                        self.assertNotRegex(value, r"</?(?:script|iframe|object|embed|style|img|link|meta)\b")
                        self.assertNotRegex(value, forbidden)


if __name__ == "__main__":
    unittest.main()
