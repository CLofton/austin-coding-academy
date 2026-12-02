#!/usr/bin/env node
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { selectAccountCourses } = require("../static/js/account.js");

const courses = [
  { id: "python", lessons: [{ slug: "one" }] },
  { id: "build-with-ai", lessons: [{ slug: "two" }] },
  { id: "keep-ai-safe", lessons: [{ slug: "three" }] },
  { id: "semantic-html", lessons: [{ slug: "four" }] },
];

test("new learners see only the flagship paths", () => {
  assert.deepEqual(selectAccountCourses(courses, {}).map(c => c.id), ["python", "build-with-ai", "keep-ai-safe"]);
});

test("returning learners see only courses with completed lessons", () => {
  const selected = selectAccountCourses(courses, { "semantic-html/four": true, "python/one": true });
  assert.deepEqual(selected.map(c => c.id), ["python", "semantic-html"]);
});
