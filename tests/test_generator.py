#!/usr/bin/env python3
"""Unit tests for the local Qwen + ScaleDown catalog generator."""
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("generate_catalog", ROOT / "scripts" / "generate_catalog.py")
generator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generator)


def complete_course(subject="Semantic HTML", title=None):
    lesson = {
        "title": "Lesson",
        "summary": "A useful summary of the lesson's practical purpose.",
        "concept": (
            "Learners inspect a small working example, identify its meaningful structure, "
            "and explain how each choice changes accessibility, navigation, and maintainability "
            "for readers, collaborators, and automated tools."
        ),
        "practice": (
            "Complete a small hands-on exercise, apply the concept to a realistic example, "
            "and inspect the result carefully."
        ),
        "check": "Show the finished exercise and explain one observable choice in detail.",
    }
    course = {
        "title": title or f"{subject} in Practice",
        "summary": (
            "Build a useful and complete practical project while developing repeatable skills "
            "that transfer to independent work."
        ),
        "outcomes": [
            "Apply the first skill to a practical example",
            "Apply the second skill and explain the result",
            "Check the finished result against clear criteria",
        ],
        "project": {
            "title": "Useful project",
            "brief": (
                "Build a complete project that demonstrates the course skills through a realistic "
                "scenario, thoughtful implementation choices, and a clear final review."
            ),
            "deliverable": "One finished project with observable results and supporting notes.",
        },
        "lessons": [dict(lesson, title=f"Lesson {i}") for i in range(4)],
    }
    position = next(
        (i for track in generator.TRACKS for i, value in enumerate(track[5]) if value == subject),
        0,
    )
    track_id = next(track[0] for track in generator.TRACKS if subject in track[5])
    course.update({
        "id": generator.slugify(subject),
        "track": track_id,
        "subject": subject,
        "level": "Beginner" if position < 8 else "Intermediate" if position < 15 else "Advanced",
        "format": ("Build", "Lab", "Challenge", "Deep dive")[position % 4],
        "minutes": 75 + (position % 4) * 15 + (0 if position < 8 else 30 if position < 15 else 60),
        "featured": position == 0,
    })
    for number, lesson in enumerate(course["lessons"], 1):
        lesson["slug"] = f"lesson-{number}"
    return course


def observed_model_identity(**changes):
    identity = {
        "alias": "qwen-local",
        "publisher": "Qwen",
        "model_key": "qwen3-8b-mlx",
        "path": "Qwen/Qwen3-8B-MLX-4bit",
        "revision": "383413e909f3bc5303ce195ebbdf0339c5a1a2a3",
        "source": "lms ps --json; download-manifest.json",
        "verified": True,
    }
    identity.update(changes)
    return identity


def complete_batch(track, subjects, context=None):
    return {
        "track": track[0],
        "subjects": subjects,
        "qwen_raw": "draft",
        "extraction_method": "scaledown-extract-1",
        "course_extraction_methods": ["scaledown-extract-1" for _ in subjects],
        "courses": [complete_course(subject) for subject in subjects],
    }


def catalog_for(subjects):
    courses = [complete_course(subject) for subject in subjects]
    tracks = []
    for track in generator.TRACKS:
        if any(course["track"] == track[0] for course in courses):
            tracks.append({
                "id": track[0],
                "title": track[1],
                "description": track[2],
                "reference": {"title": track[3], "url": track[4]},
            })
    return {"provenance": {}, "tracks": tracks, "courses": courses}


def acceptance_violations():
    return [
        ("project-extra-key", lambda course: course["project"].update(extra="not allowed")),
        ("short-summary", lambda course: course.update(summary="Too short")),
        ("short-outcome", lambda course: course["outcomes"].__setitem__(0, "Too short")),
        ("short-project-brief", lambda course: course["project"].update(brief="Too short")),
        ("short-project-deliverable", lambda course: course["project"].update(deliverable="Too short")),
        ("short-lesson-concept", lambda course: course["lessons"][0].update(concept="Too short")),
        ("short-lesson-practice", lambda course: course["lessons"][0].update(practice="Too short")),
        ("short-lesson-check", lambda course: course["lessons"][0].update(check="Too short")),
        ("null-extension", lambda course: course.update(extension=None)),
        ("nested-null-extension", lambda course: course["lessons"][0].update(extension={"value": None})),
        ("non-plain-leaf", lambda course: course.update(extension=1.5)),
        ("forbidden-copy", lambda course: course["lessons"][0].update(summary="Visit our campus for this lesson.")),
        ("dangerous-markup", lambda course: course.update(title="Unsafe <script>alert(1)</script>")),
    ]


def research_fixture():
    entries = []
    for index in range(7):
        markdown = "Interactive lessons and project-based learning build practical skills through portfolio practice."
        if index == 0:
            markdown = (
                "Enroll now and pay tuition at our campus.\n"
                "Project-based learning builds portfolio outcomes through interactive practice.\n"
                "Beginner and advanced levels support self-paced learning."
            )
        entries.append({"url": f"https://example.com/source-{index}", "markdown": markdown})
    return {"data": {"web": entries}}


class GeneratorTest(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.cache_patch = patch.object(generator, "CACHE", Path(self.temp_directory.name) / "cache")
        self.cache_patch.start()
        self.print_patch = patch("builtins.print")
        self.print_patch.start()
        self.identity_patch = patch.object(
            generator, "observe_qwen_identity", create=True,
            return_value=observed_model_identity(),
        )
        self.observe_identity = self.identity_patch.start()

    def tearDown(self):
        self.identity_patch.stop()
        self.print_patch.stop()
        self.cache_patch.stop()
        self.temp_directory.cleanup()

    def test_track_schema_has_six_fields_and_twenty_subjects(self):
        self.assertEqual(12, len(generator.TRACKS))
        for track in generator.TRACKS:
            with self.subTest(track=track[1]):
                self.assertEqual(6, len(track))
                track_id, title, description, reference_title, reference_url, subjects = track
                self.assertTrue(track_id and title and description)
                self.assertTrue(reference_title and reference_url.startswith("https://"))
                self.assertEqual(20, len(subjects))
                self.assertEqual(20, len(set(subjects)))

    def test_generate_batch_uses_the_complete_track_schema(self):
        lesson = {"title": "A useful lesson", "summary": "A useful summary.",
                  "concept": "A sufficiently detailed explanation of the lesson concept and why it matters.",
                  "practice": "Complete a small hands-on exercise using the concept.",
                  "check": "Show the finished exercise and explain one choice."}
        course = {"title": "Semantic HTML in Practice", "summary": "Build meaningful pages.",
                  "outcomes": ["Use landmarks well", "Structure a useful page", "Check document meaning"],
                  "project": {"title": "Community page", "brief": "Build an accessible community resource page.",
                              "deliverable": "One semantic page with a clear heading and landmark structure."},
                  "lessons": [dict(lesson, title=f"Lesson {i}") for i in range(4)]}
        response = {"choices": [{"message": {"content": __import__("json").dumps({"structured_result": {"courses": [course]}})}}]}
        with patch.object(generator, "qwen", return_value="draft"), \
             patch.object(generator, "scaledown", return_value=response):
            result = generator.generate_batch(generator.TRACKS[0], ["Semantic HTML"], "research")
        self.assertEqual("semantic-html", result["courses"][0]["id"])
        self.assertEqual("Beginner", result["courses"][0]["level"])
        self.assertEqual(4, len(result["courses"][0]["lessons"]))

    def test_generate_batch_records_the_observed_model_identity(self):
        draft = complete_course()
        response = {"choices": [{"message": {"content": json.dumps({"structured_result": draft})}}]}
        with patch.object(generator, "qwen", return_value=json.dumps([draft])), \
             patch.object(generator, "scaledown", return_value=response):
            result = generator.generate_batch(
                generator.TRACKS[0], ["Semantic HTML"], "research"
            )
        self.observe_identity.assert_called_once_with()
        self.assertEqual(observed_model_identity(), result["draft_model"])

    def test_extracts_each_course_in_a_qwen_batch_individually(self):
        lesson = {"title": "Lesson", "summary": "Summary", "concept": "Concept",
                  "practice": "Practice", "check": "Check"}
        def course(title):
            return {"title": title, "summary": "A complete practical course summary.",
                    "outcomes": ["One", "Two", "Three"],
                    "project": {"title": "Project", "brief": "Brief", "deliverable": "Deliverable"},
                    "lessons": [dict(lesson, title=f"Lesson {i}") for i in range(4)]}
        drafts = [course("Semantic HTML in Practice"), course("Modern CSS Layout in Practice")]
        calls = []
        def extract(path, payload):
            calls.append(payload)
            draft = json.loads(payload["messages"][-1]["content"])
            self.assertIsInstance(draft, dict)
            return {"choices": [{"message": {"content": json.dumps({"structured_result": draft})}}]}
        with patch.object(generator, "qwen", return_value=json.dumps(drafts)), \
             patch.object(generator, "scaledown", side_effect=extract):
            result = generator.generate_batch(generator.TRACKS[0], ["Semantic HTML", "Modern CSS Layout"], "research")
        self.assertEqual(2, len(calls))
        self.assertEqual("scaledown-extract-1", result["extraction_method"])

    def test_retries_null_placeholder_content_before_extraction(self):
        invalid = complete_course()
        invalid["lessons"][0]["title"] = "null"
        valid = complete_course()
        response = {"choices": [{"message": {"content": json.dumps({"structured_result": valid})}}]}
        with patch.object(generator, "qwen", side_effect=[json.dumps([invalid]), json.dumps([valid])]) as draft, \
             patch.object(generator, "scaledown", return_value=response):
            result = generator.generate_batch(generator.TRACKS[0], ["Semantic HTML"], "research")
        self.assertEqual(2, draft.call_count)
        self.assertEqual("Semantic HTML in Practice", result["courses"][0]["title"])

    def test_curl_json_keeps_api_key_out_of_process_arguments(self):
        secret = "scaledown-test-secret"
        calls = []

        def request(command, **kwargs):
            calls.append((command, kwargs))
            return generator.subprocess.CompletedProcess(command, 0, stdout='{"ok": true}', stderr="")

        with patch.object(generator.subprocess, "run", side_effect=request):
            result = generator.curl_json("https://example.com/api", {"value": 1}, key=secret)

        self.assertEqual({"ok": True}, result)
        command, kwargs = calls[0]
        self.assertTrue(all(secret not in argument for argument in command))
        self.assertFalse(kwargs.get("shell", False))
        self.assertIn(secret, kwargs["input"])
        self.assertIn("Content-Type: application/json", kwargs["input"])
        self.assertEqual("-", command[command.index("--config") + 1])
        self.assertEqual({"value": 1}, json.loads(command[command.index("-d") + 1]))

    def test_qwen_disables_thinking_for_efficient_structured_drafting(self):
        captured = []
        def request(url, payload, key=None, timeout=600):
            captured.append(payload)
            return {"choices": [{"finish_reason": "stop", "message": {"content": "ATOMIC_OK"}}]}
        with patch.object(generator, "curl_json", side_effect=request):
            self.assertEqual("ATOMIC_OK", generator.qwen("test"))
        self.assertEqual({"enable_thinking": False}, captured[0]["chat_template_kwargs"])
        self.assertIn("/no_think", captured[0]["messages"][0]["content"])
        self.assertEqual(0.7, captured[0]["temperature"])

    def test_malformed_qwen_api_shapes_are_explicit_value_errors(self):
        responses = [
            {},
            {"choices": []},
            {"choices": [None]},
            {"choices": [{"message": {"content": None}}]},
        ]
        for response in responses:
            with self.subTest(response=response), \
                 patch.object(generator, "curl_json", return_value=response):
                with self.assertRaises(ValueError):
                    generator.qwen("test")

    def test_retries_malformed_qwen_json_before_large_batch_extraction(self):
        course = complete_course()
        response = {"choices": [{"message": {"content": json.dumps({"structured_result": course})}}]}
        with patch.object(generator, "qwen", side_effect=['[{"title": broken', json.dumps([course])]) as draft, \
             patch.object(generator, "scaledown", return_value=response) as extract:
            result = generator.generate_batch(generator.TRACKS[0], ["Semantic HTML"], "research")
        self.assertEqual(2, draft.call_count)
        self.assertEqual(1, extract.call_count)
        self.assertEqual("semantic-html", result["courses"][0]["id"])

    def test_valid_qwen_json_survives_a_scaledown_timeout(self):
        lesson = {"title": "Lesson", "summary": "Summary", "concept": "Concept",
                  "practice": "Practice", "check": "Check"}
        course = {"title": "Semantic HTML in Practice", "summary": "Build meaningful pages.",
                  "outcomes": ["One", "Two", "Three"],
                  "project": {"title": "Project", "brief": "Brief", "deliverable": "Deliverable"},
                  "lessons": [dict(lesson, title=f"Lesson {i}") for i in range(4)]}
        with patch.object(generator, "qwen", return_value=json.dumps([course])), \
             patch.object(generator, "scaledown", side_effect=RuntimeError("504")):
            result = generator.generate_batch(generator.TRACKS[0], ["Semantic HTML"], "research")
        self.assertEqual(1, len(result["courses"]))
        self.assertEqual("direct-json-fallback", result["extraction_method"])

    def test_resume_rejects_a_batch_with_different_subjects(self):
        path = Path(tempfile.mkdtemp()) / "batch.json"
        path.write_text(json.dumps(complete_batch(generator.TRACKS[0], ["Semantic HTML"])))
        self.assertIsNone(generator.load_cached_batch(path, ["Semantic HTML", "Modern CSS Layout"]))
        self.assertIsNotNone(generator.load_cached_batch(path, ["Semantic HTML"]))

    def test_resume_rejects_corrupt_or_mismatched_batches(self):
        subjects = ["Semantic HTML", "Modern CSS Layout"]
        valid = complete_batch(generator.TRACKS[0], subjects)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "batch.json"
            path.write_text("{not json")
            self.assertIsNone(generator.load_cached_batch(path, subjects))
            cases = []
            wrong_count = json.loads(json.dumps(valid))
            wrong_count["courses"].pop()
            cases.append(wrong_count)
            wrong_track = json.loads(json.dumps(valid))
            wrong_track["track"] = "python-automation"
            for course in wrong_track["courses"]:
                course["track"] = "python-automation"
            cases.append(wrong_track)
            wrong_id = json.loads(json.dumps(valid))
            wrong_id["courses"][0]["id"] = "not-the-subject"
            cases.append(wrong_id)
            wrong_subject = json.loads(json.dumps(valid))
            wrong_subject["courses"][0]["subject"] = "Modern CSS Layout"
            cases.append(wrong_subject)
            for data in cases:
                with self.subTest(track=data["track"], first_id=data["courses"][0]["id"]):
                    path.write_text(json.dumps(data))
                    self.assertIsNone(generator.load_cached_batch(path, subjects))
            path.write_text(json.dumps(valid))
            self.assertEqual(valid, generator.load_cached_batch(path, subjects))

    def test_resume_rejects_invalid_extraction_method_metadata(self):
        subjects = ["Semantic HTML", "Modern CSS Layout"]
        valid = complete_batch(generator.TRACKS[0], subjects)
        invalid_batches = []

        def invalid(mutate):
            data = json.loads(json.dumps(valid))
            mutate(data)
            invalid_batches.append(data)

        invalid(lambda data: data.pop("extraction_method"))
        invalid(lambda data: data.pop("course_extraction_methods"))
        invalid(lambda data: data.update(extraction_method=["scaledown-extract-1"]))
        invalid(lambda data: data.update(course_extraction_methods="scaledown-extract-1"))
        invalid(lambda data: data["course_extraction_methods"].pop())
        invalid(lambda data: data["course_extraction_methods"].append("unknown"))
        invalid(lambda data: data.update(extraction_method="unknown"))
        invalid(lambda data: data.update(extraction_method="direct-json-fallback"))
        invalid(lambda data: data.update(extraction_method="mixed"))
        invalid(lambda data: data["course_extraction_methods"].__setitem__(1, "direct-json-fallback"))

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "batch.json"
            for data in invalid_batches:
                with self.subTest(
                    extraction_method=data.get("extraction_method"),
                    course_methods=data.get("course_extraction_methods"),
                ):
                    path.write_text(json.dumps(data))
                    self.assertIsNone(generator.load_cached_batch(path, subjects))

            mixed = json.loads(json.dumps(valid))
            mixed["extraction_method"] = "mixed"
            mixed["course_extraction_methods"][1] = "direct-json-fallback"
            path.write_text(json.dumps(mixed))
            self.assertEqual(mixed, generator.load_cached_batch(path, subjects))

    def test_final_aggregation_rejects_missing_method_counts_instead_of_guessing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "probe.json"

            def missing_methods(track, subjects, context):
                data = complete_batch(track, subjects)
                del data["course_extraction_methods"]
                return data

            with patch.object(generator, "ROOT", root), \
                 patch.object(generator, "CACHE", root / ".cache" / "catalog"), \
                 patch.object(generator, "research_context", return_value="research"), \
                 patch.object(generator, "generate_batch", side_effect=missing_methods), \
                 patch.object(sys, "argv", ["generate_catalog.py", "--limit", "1", "--workers", "1", "--output", str(output)]):
                with self.assertRaises(ValueError):
                    generator.main()
            self.assertFalse(output.exists())

    def test_course_validation_raises_value_errors_for_incomplete_nested_content(self):
        invalid_courses = []
        missing_project_field = complete_course()
        del missing_project_field["project"]["brief"]
        invalid_courses.append(missing_project_field)
        blank_lesson_field = complete_course()
        blank_lesson_field["lessons"][0]["practice"] = "  "
        invalid_courses.append(blank_lesson_field)
        wrong_outcome_type = complete_course()
        wrong_outcome_type["outcomes"] = ["one", 2, "three"]
        invalid_courses.append(wrong_outcome_type)
        wrong_lesson_count = complete_course()
        wrong_lesson_count["lessons"] = wrong_lesson_count["lessons"][:3]
        invalid_courses.append(wrong_lesson_count)
        for course in invalid_courses:
            with self.subTest(course=course["title"]):
                with self.assertRaises(ValueError):
                    generator.validate_course(course)

    def test_invalid_direct_json_fallback_is_rejected(self):
        course = complete_course()
        course["project"] = {}
        with patch.object(generator, "qwen", return_value=json.dumps([course])), \
             patch.object(generator, "scaledown", side_effect=RuntimeError("504")):
            with self.assertRaises(ValueError):
                generator.generate_batch(generator.TRACKS[0], ["Semantic HTML"], "research")

    def test_invalid_extracted_course_falls_back_to_valid_qwen_json(self):
        draft = complete_course()
        extracted = json.loads(json.dumps(draft))
        del extracted["project"]["brief"]
        response = {"choices": [{"message": {"content": json.dumps({"structured_result": extracted})}}]}
        with patch.object(generator, "qwen", return_value=json.dumps([draft])), \
             patch.object(generator, "scaledown", return_value=response):
            result = generator.generate_batch(generator.TRACKS[0], ["Semantic HTML"], "research")
        self.assertEqual("direct-json-fallback", result["course_extraction_methods"][0])
        self.assertIn("brief", result["courses"][0]["project"])

    def test_malformed_scaledown_envelopes_fall_back_per_course(self):
        malformed_responses = [
            {},
            {"choices": []},
            {"choices": [{"message": {"content": None}}]},
            {"choices": [{"message": {"content": "[]"}}]},
            {"choices": [{"message": {"content": "{}"}}]},
        ]
        draft = complete_course()
        for response in malformed_responses:
            with self.subTest(response=response), \
                 patch.object(generator, "qwen", return_value=json.dumps([draft])), \
                 patch.object(generator, "scaledown", return_value=response):
                result = generator.generate_batch(
                    generator.TRACKS[0], ["Semantic HTML"], "research"
                )
                self.assertEqual("direct-json-fallback", result["extraction_method"])
                self.assertEqual(draft["title"], result["courses"][0]["title"])

    def test_malformed_scaledown_envelopes_reach_batch_direct_fallback_as_value_errors(self):
        malformed_responses = [
            {},
            {"choices": []},
            {"choices": [{"message": {"content": None}}]},
            {"choices": [{"message": {"content": "[]"}}]},
            {"choices": [{"message": {"content": "{}"}}]},
        ]
        for response in malformed_responses:
            with self.subTest(response=response), \
                 patch.object(generator, "qwen", return_value="not-json"), \
                 patch.object(generator, "scaledown", return_value=response), \
                 patch.object(generator, "parse_direct", wraps=generator.parse_direct) as direct:
                with self.assertRaises(ValueError):
                    generator.generate_batch(
                        generator.TRACKS[0], ["Semantic HTML"], "research"
                    )
                self.assertEqual(4, direct.call_count)

    def test_research_cache_uses_compact_sources_and_compress_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            research = root / "research.json"
            research.write_text(json.dumps(research_fixture()))
            cache = root / "cache"
            calls = []

            def compress(path, payload):
                calls.append(payload)
                return {"successful": True, "results": {
                    "success": True,
                    "compressed_prompt": "Project-based learning and interactive practice support self-paced portfolio outcomes.",
                    "tokenizer": "o200k_base",
                    "model_used": "token-count-model",
                }}

            with patch.object(generator, "RESEARCH", research), \
                 patch.object(generator, "CACHE", cache), \
                 patch.object(generator, "scaledown", side_effect=compress), \
                 patch.object(generator.os, "replace", wraps=os.replace) as replace:
                details = generator.research_context()
            expected_sources = [f"https://example.com/source-{index}" for index in (0, 2, 5, 6)]
            self.assertEqual(expected_sources, details["sources"])
            self.assertEqual("o200k_base", details["compression"]["tokenizer"])
            self.assertEqual("token-count-model", details["compression"]["model_used"])
            self.assertIn("count tokens", details["compression"]["model_used_meaning"])
            self.assertIn("not evidence of compression inference or general-purpose drafting", details["compression"]["model_used_meaning"])
            self.assertEqual(1, len(calls))
            self.assertNotIn("tuition", calls[0]["context"].lower())
            self.assertIn("Project-based learning", calls[0]["context"])
            destinations = [call.args[1] for call in replace.call_args_list]
            self.assertIn(cache / "research-context.json", destinations)
            self.assertIn(cache / "research-compression.json", destinations)
            with patch.object(generator, "RESEARCH", research), \
                 patch.object(generator, "CACHE", cache), \
                 patch.object(generator, "scaledown", side_effect=AssertionError("network called for valid cache")):
                self.assertEqual(details, generator.research_context())

    def test_research_rejects_promotional_or_irrelevant_compressed_context(self):
        responses = [
            "Enroll now and pay tuition at our campus.",
            "A cooking recipe with roasted vegetables and dessert.",
        ]
        for compressed_prompt in responses:
            with self.subTest(compressed_prompt=compressed_prompt), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                research = root / "research.json"
                research.write_text(json.dumps(research_fixture()))
                response = {"successful": True, "results": {"success": True, "compressed_prompt": compressed_prompt}}
                with patch.object(generator, "RESEARCH", research), \
                     patch.object(generator, "CACHE", root / "cache"), \
                     patch.object(generator, "scaledown", return_value=response):
                    with self.assertRaises(ValueError):
                        generator.research_context()
                self.assertFalse((root / "cache" / "research-context.json").exists())

    def test_per_course_extraction_outcomes_record_mixed_fallbacks(self):
        drafts = [complete_course("Semantic HTML"), complete_course("Modern CSS Layout")]
        response = {"choices": [{"message": {"content": json.dumps({"structured_result": drafts[0]})}}]}
        with patch.object(generator, "qwen", return_value=json.dumps(drafts)), \
             patch.object(generator, "scaledown", side_effect=[response, RuntimeError("504")]):
            result = generator.generate_batch(
                generator.TRACKS[0], ["Semantic HTML", "Modern CSS Layout"], "research"
            )
        self.assertEqual(["scaledown-extract-1", "direct-json-fallback"], result["course_extraction_methods"])
        self.assertEqual("mixed", result["extraction_method"])

    def test_probe_provenance_counts_courses_and_reports_observed_model_mapping(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "probe.json"

            def mixed_batch(track, subjects, context):
                data = complete_batch(track, subjects)
                data["draft_model"] = observed_model_identity()
                data["course_extraction_methods"] = ["scaledown-extract-1", "direct-json-fallback"]
                data["extraction_method"] = "mixed"
                return data

            with patch.object(generator, "ROOT", root), \
                 patch.object(generator, "CACHE", root / ".cache" / "catalog"), \
                 patch.object(generator, "research_context", return_value="research"), \
                 patch.object(generator, "generate_batch", side_effect=mixed_batch), \
                 patch.object(sys, "argv", ["generate_catalog.py", "--limit", "2", "--workers", "1", "--output", str(output)]):
                generator.main()
            provenance = json.loads(output.read_text())["provenance"]
            self.assertEqual(
                {"scaledown-extract-1": 1, "direct-json-fallback": 1},
                provenance["course_extraction_outcomes"],
            )
            self.assertIn("qwen-local", provenance["draft_model"])
            self.assertIn("Qwen/Qwen3-8B-MLX-4bit", provenance["draft_model"])
            self.assertIn("383413e909f3bc5303ce195ebbdf0339c5a1a2a3", provenance["draft_model"])
            self.assertIn("lms ps", provenance["draft_model"])
            self.assertIn("not a per-response", provenance["draft_model"])

    def test_probe_provenance_marks_legacy_cached_identity_as_unknown(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "probe.json"
            with patch.object(generator, "ROOT", root), \
                 patch.object(generator, "CACHE", root / ".cache" / "catalog"), \
                 patch.object(generator, "research_context", return_value="research"), \
                 patch.object(generator, "generate_batch", side_effect=complete_batch), \
                 patch.object(sys, "argv", ["generate_catalog.py", "--limit", "1", "--workers", "1", "--output", str(output)]):
                generator.main()
            provenance = json.loads(output.read_text())["provenance"]
            self.assertEqual("Qwen (mixed or unknown identities)", provenance["draft_model"])
            self.assertNotIn("Qwen/Qwen3-8B-MLX-4bit", provenance["draft_model"])
            self.assertFalse(provenance["draft_models"][0]["identity"]["verified"])
            self.assertIn("unknown", provenance["draft_models"][0]["identity"]["source"])

    def test_probe_provenance_does_not_apply_one_observed_identity_to_other_batches(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "probe.json"

            def mixed_identities(track, subjects, context):
                data = complete_batch(track, subjects)
                if subjects == ["Semantic HTML"]:
                    data["draft_model"] = observed_model_identity()
                return data

            with patch.object(generator, "ROOT", root), \
                 patch.object(generator, "CACHE", root / ".cache" / "catalog"), \
                 patch.object(generator, "research_context", return_value="research"), \
                 patch.object(generator, "generate_batch", side_effect=mixed_identities), \
                 patch.object(sys, "argv", [
                     "generate_catalog.py", "--limit", "2", "--batch-size", "1",
                     "--workers", "1", "--output", str(output),
                 ]):
                generator.main()
            provenance = json.loads(output.read_text())["provenance"]
            self.assertEqual("Qwen (mixed or unknown identities)", provenance["draft_model"])
            self.assertEqual(
                [False, True],
                sorted(detail["identity"]["verified"] for detail in provenance["draft_models"]),
            )

    def test_malformed_cached_model_provenance_is_an_explicit_value_error(self):
        malformed = complete_batch(generator.TRACKS[0], ["Semantic HTML"])
        malformed["draft_model"] = {"verified": True}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cache_path = root / "batch.json"
            cache_path.write_text(json.dumps(malformed))
            self.assertIsNone(generator.load_cached_batch(cache_path, ["Semantic HTML"]))
            output = root / "probe.json"
            with patch.object(generator, "ROOT", root), \
                 patch.object(generator, "CACHE", root / ".cache" / "catalog"), \
                 patch.object(generator, "research_context", return_value="research"), \
                 patch.object(generator, "generate_batch", return_value=malformed), \
                 patch.object(sys, "argv", ["generate_catalog.py", "--limit", "1", "--workers", "1", "--output", str(output)]):
                with self.assertRaises(ValueError):
                    generator.main()
            self.assertFalse(output.exists())

    def test_probe_provenance_uses_actual_research_sources_and_compress_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "probe.json"
            research = {
                "context": "Project-based learning supports interactive portfolio practice.",
                "sources": ["https://example.com/observed-source"],
                "compression": {
                    "model_used": "token-count-model",
                    "model_used_meaning": "Tokenizer/model name used to count tokens; not evidence of compression inference or general-purpose drafting.",
                },
            }
            with patch.object(generator, "ROOT", root), \
                 patch.object(generator, "CACHE", root / ".cache" / "catalog"), \
                 patch.object(generator, "research_context", return_value=research), \
                 patch.object(generator, "generate_batch", side_effect=complete_batch), \
                 patch.object(sys, "argv", ["generate_catalog.py", "--limit", "1", "--workers", "1", "--output", str(output)]):
                generator.main()
            provenance = json.loads(output.read_text())["provenance"]
            self.assertEqual(research["sources"], provenance["research_sources"])
            self.assertEqual(research["compression"], provenance["research_compression"])

    def test_scaledown_schema_requires_complete_courses_and_exact_array_lengths(self):
        schema = generator.schema(2)
        self.assertEqual({"courses"}, set(schema["required"]))
        self.assertEqual(2, schema["properties"]["courses"]["minItems"])
        self.assertEqual(2, schema["properties"]["courses"]["maxItems"])
        course = schema["properties"]["courses"]["items"]
        self.assertEqual({"title", "summary", "outcomes", "project", "lessons"}, set(course["required"]))
        self.assertEqual(3, course["properties"]["outcomes"]["minItems"])
        self.assertEqual(3, course["properties"]["outcomes"]["maxItems"])
        self.assertEqual(4, course["properties"]["lessons"]["minItems"])
        self.assertEqual(4, course["properties"]["lessons"]["maxItems"])
        self.assertEqual({"title", "brief", "deliverable"}, set(course["properties"]["project"]["required"]))
        lesson = course["properties"]["lessons"]["items"]
        self.assertEqual({"title", "summary", "concept", "practice", "check"}, set(lesson["required"]))

    def test_final_validation_checks_unique_titles_and_expected_subject_mapping(self):
        subjects = ["Semantic HTML", "Modern CSS Layout"]
        jobs = [(generator.TRACKS[0], subjects, Path("batch.json"))]
        valid = catalog_for(subjects)
        generator.validate_catalog(valid, jobs)
        duplicate_title = catalog_for(subjects)
        duplicate_title["courses"][1]["title"] = duplicate_title["courses"][0]["title"].upper()
        with self.assertRaises(ValueError):
            generator.validate_catalog(duplicate_title, jobs)
        wrong_subject = catalog_for(subjects)
        wrong_subject["courses"][1]["subject"] = "Web Accessibility"
        with self.assertRaises(ValueError):
            generator.validate_catalog(wrong_subject, jobs)

    def test_catalog_validation_mirrors_all_content_acceptance_rules(self):
        jobs = [(generator.TRACKS[0], ["Semantic HTML"], Path("batch.json"))]
        generator.validate_catalog(catalog_for(["Semantic HTML"]), jobs)
        for name, mutate in acceptance_violations():
            with self.subTest(violation=name):
                invalid = catalog_for(["Semantic HTML"])
                mutate(invalid["courses"][0])
                with self.assertRaises(ValueError):
                    generator.validate_catalog(invalid, jobs)

    def test_course_validation_enforces_acceptance_ranges(self):
        invalid_values = [
            ("level", "Expert"),
            ("format", "Lecture"),
            ("minutes", 44),
            ("minutes", 361),
        ]
        for field, value in invalid_values:
            with self.subTest(field=field, value=value):
                course = complete_course()
                course[field] = value
                with self.assertRaises(ValueError):
                    generator.validate_course(course)

    def test_full_validation_requires_the_complete_production_matrix(self):
        subjects = ["Semantic HTML", "Modern CSS Layout"]
        jobs = [(generator.TRACKS[0], subjects, Path("batch.json"))]
        with self.assertRaises(ValueError):
            generator.validate_catalog(catalog_for(subjects), jobs, full=True)

    def test_invalid_full_generation_never_replaces_the_canonical_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            canonical = root / "content" / "catalog.json"
            canonical.parent.mkdir()
            canonical.write_text("existing catalog")

            def duplicate_titles(track, subjects, context):
                data = complete_batch(track, subjects)
                for course in data["courses"]:
                    course["title"] = "Duplicate course title"
                return data

            with patch.object(generator, "ROOT", root), \
                 patch.object(generator, "CACHE", root / ".cache" / "catalog"), \
                 patch.object(generator, "research_context", return_value="research"), \
                 patch.object(generator, "generate_batch", side_effect=duplicate_titles), \
                 patch.object(sys, "argv", ["generate_catalog.py", "--workers", "1"]):
                with self.assertRaises(ValueError):
                    generator.main()
            self.assertEqual("existing catalog", canonical.read_text())

    def test_every_invalid_content_class_never_replaces_the_canonical_catalog(self):
        for name, mutate in acceptance_violations():
            with self.subTest(violation=name), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                canonical = root / "content" / "catalog.json"
                canonical.parent.mkdir()
                canonical.write_text("existing catalog")

                def invalid_content(track, subjects, context):
                    data = complete_batch(track, subjects)
                    if track[0] == generator.TRACKS[0][0] and subjects[0] == "Semantic HTML":
                        mutate(data["courses"][0])
                    return data

                with patch.object(generator, "ROOT", root), \
                     patch.object(generator, "CACHE", root / ".cache" / "catalog"), \
                     patch.object(generator, "research_context", return_value="research"), \
                     patch.object(generator, "generate_batch", side_effect=invalid_content), \
                     patch.object(sys, "argv", ["generate_catalog.py", "--workers", "1"]):
                    with self.assertRaises(ValueError):
                        generator.main()
                self.assertEqual("existing catalog", canonical.read_text())

    def test_first_batch_failure_cancels_pending_jobs_and_skips_final_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "probe.json"
            calls = []

            def fail_batch(track, subjects, context):
                calls.append(subjects[0])
                raise RuntimeError("draft failed")

            with patch.object(generator, "ROOT", root), \
                 patch.object(generator, "CACHE", root / ".cache" / "catalog"), \
                 patch.object(generator, "research_context", return_value="research"), \
                 patch.object(generator, "generate_batch", side_effect=fail_batch), \
                 patch.object(sys, "argv", [
                     "generate_catalog.py", "--limit", "4", "--batch-size", "1",
                     "--workers", "1", "--force", "--output", str(output),
                 ]):
                with self.assertRaisesRegex(RuntimeError, "draft failed"):
                    generator.main()
            self.assertEqual(["Semantic HTML"], calls)
            self.assertFalse(output.exists())

    def test_atomic_write_preserves_the_previous_file_when_replace_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "catalog.json"
            path.write_text("old")
            with patch.object(generator.os, "replace", side_effect=OSError("disk failure")):
                with self.assertRaises(OSError):
                    generator.atomic_write_text(path, "new")
            self.assertEqual("old", path.read_text())
            self.assertEqual([path.name], [item.name for item in path.parent.iterdir()])

    def test_batch_and_final_catalog_writes_use_atomic_replace(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "probe.json"
            with patch.object(generator, "ROOT", root), \
                 patch.object(generator, "CACHE", root / ".cache" / "catalog"), \
                 patch.object(generator, "research_context", return_value="research"), \
                 patch.object(generator, "generate_batch", side_effect=complete_batch), \
                 patch.object(generator.os, "replace", wraps=os.replace) as replace, \
                 patch.object(sys, "argv", ["generate_catalog.py", "--limit", "1", "--workers", "1", "--output", str(output)]):
                generator.main()
            destinations = [call.args[1] for call in replace.call_args_list]
            self.assertIn(root / ".cache" / "catalog" / "web-development-01.json", destinations)
            self.assertIn(output, destinations)

    def test_limit_probe_defaults_to_cache_instead_of_canonical_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cache = root / ".cache" / "catalog"
            (root / "content").mkdir()
            with patch.object(generator, "ROOT", root), \
                 patch.object(generator, "CACHE", cache), \
                 patch.object(generator, "research_context", return_value="research"), \
                 patch.object(generator, "generate_batch", side_effect=complete_batch), \
                 patch.object(sys, "argv", ["generate_catalog.py", "--limit", "1", "--workers", "1"]):
                generator.main()
            self.assertTrue((cache / "probe-catalog.json").exists())
            self.assertFalse((root / "content" / "catalog.json").exists())

    def test_output_selects_a_custom_probe_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "artifacts" / "probe.json"
            with patch.object(generator, "ROOT", root), \
                 patch.object(generator, "CACHE", root / ".cache" / "catalog"), \
                 patch.object(generator, "research_context", return_value="research"), \
                 patch.object(generator, "generate_batch", side_effect=complete_batch), \
                 patch.object(sys, "argv", ["generate_catalog.py", "--limit", "1", "--workers", "1", "--output", str(output)]):
                generator.main()
            self.assertTrue(output.exists())
            self.assertEqual(1, len(json.loads(output.read_text())["courses"]))

    def test_limit_probe_rejects_the_canonical_output_even_when_explicit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            canonical = root / "content" / "catalog.json"
            canonical.parent.mkdir()
            canonical.write_text("do not overwrite")
            with patch.object(generator, "ROOT", root), \
                 patch.object(generator, "CACHE", root / ".cache" / "catalog"), \
                 patch.object(generator, "research_context", return_value="research"), \
                 patch.object(generator, "generate_batch", side_effect=complete_batch), \
                 patch.object(sys, "argv", ["generate_catalog.py", "--limit", "1", "--output", str(canonical)]):
                with self.assertRaises(SystemExit):
                    generator.main()
            self.assertEqual("do not overwrite", canonical.read_text())

    def test_nonpositive_cli_values_fail_before_research_or_cache_writes(self):
        for option in ("--limit", "--batch-size", "--workers"):
            for value in ("0", "-2"):
                with self.subTest(option=option, value=value), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    cache = root / ".cache" / "catalog"
                    output = root / "probe.json"
                    argv = ["generate_catalog.py"]
                    if option != "--limit":
                        argv += ["--limit", "1"]
                    argv += [option, value, "--output", str(output)]
                    with patch.object(generator, "ROOT", root), \
                         patch.object(generator, "CACHE", cache), \
                         patch.object(generator, "research_context", return_value="research") as research, \
                         patch.object(generator, "generate_batch", side_effect=complete_batch), \
                         patch.object(sys, "argv", argv):
                        with self.assertRaises(SystemExit):
                            generator.main()
                    research.assert_not_called()
                    self.assertFalse(cache.exists())
                    self.assertFalse(output.exists())

    def test_slugify_makes_readable_unique_base_slugs(self):
        self.assertEqual("c-programming", generator.slugify("C++ Programming"))
        self.assertEqual("ai-at-work", generator.slugify("AI at Work"))
        self.assertEqual("lesson", generator.slugify("***"))


class LoadedModelIdentityTest(unittest.TestCase):
    def test_lms_alias_is_verified_with_publisher_key_and_local_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            model_path = home / ".lmstudio" / "models" / "Qwen" / "Qwen3-8B-MLX-4bit"
            model_path.mkdir(parents=True)
            (model_path / "download-manifest.json").write_text(json.dumps({
                "repository": "Qwen/Qwen3-8B-MLX-4bit",
                "commit": "383413e909f3bc5303ce195ebbdf0339c5a1a2a3",
                "verification": "passed",
            }))
            loaded = [{
                "type": "llm",
                "identifier": "qwen-local",
                "publisher": "Qwen",
                "modelKey": "qwen3-8b-mlx",
                "path": "Qwen/Qwen3-8B-MLX-4bit",
            }]
            calls = []

            def request(command, **kwargs):
                calls.append((command, kwargs))
                return generator.subprocess.CompletedProcess(command, 0, stdout=json.dumps(loaded), stderr="")

            with patch.object(generator.subprocess, "run", side_effect=request), \
                 patch.object(generator.Path, "home", return_value=home):
                identity = generator.observe_qwen_identity()

            self.assertEqual(observed_model_identity(), identity)
            self.assertEqual(["lms", "ps", "--json"], calls[0][0])
            self.assertFalse(calls[0][1].get("shell", False))

    def test_missing_loaded_alias_is_an_explicit_value_error(self):
        completed = generator.subprocess.CompletedProcess(["lms"], 0, stdout="[]", stderr="")
        with patch.object(generator.subprocess, "run", return_value=completed):
            with self.assertRaises(ValueError):
                generator.observe_qwen_identity()


if __name__ == "__main__":
    unittest.main()
