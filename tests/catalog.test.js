#!/usr/bin/env node
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const { filterCourseCards, matchesCourse, filtersActive } = require("../static/js/catalog.js");
const appSource = fs.readFileSync(require.resolve("../static/js/app.js"), "utf8");

const courses = [
  { dataset: { track: "python-automation", level: "Beginner", format: "Build", search: "python file automation organize folders" }, hidden: false },
  { dataset: { track: "data-analytics", level: "Intermediate", format: "Lab", search: "sql querying city service requests" }, hidden: false },
  { dataset: { track: "web-development", level: "Advanced", format: "Challenge", search: "web accessibility audit keyboard navigation" }, hidden: false },
];

function element(tagName) {
  return {
    tagName,
    textContent: "",
    className: "",
    children: [],
    attributes: {},
    parentNode: null,
    setAttribute(name, value) { this.attributes[name] = String(value); },
    getAttribute(name) { return Object.hasOwn(this.attributes, name) ? this.attributes[name] : null; },
    hasAttribute(name) { return Object.hasOwn(this.attributes, name); },
    appendChild(child) { child.parentNode = this; this.children.push(child); return child; },
    remove() {
      if (!this.parentNode) return;
      this.parentNode.children = this.parentNode.children.filter(child => child !== this);
      this.parentNode = null;
    },
  };
}

function lessonRow(id, number) {
  const classes = new Set();
  const numberElement = element("span");
  numberElement.textContent = String(number);
  const link = element("a");
  const row = {
    classList: {
      add(name) { classes.add(name); },
      toggle(name, force) { if (force) classes.add(name); else classes.delete(name); },
    },
    getAttribute(name) { return name === "data-lesson-row" ? id : null; },
    querySelector(selector) {
      if (selector === ".n") return numberElement;
      if (selector === "a") return link;
      if (selector === "[data-lesson-status]") {
        return link.children.find(child => child.hasAttribute("data-lesson-status")) || null;
      }
      return null;
    },
  };
  return { row, classes, numberElement, link };
}

function runAppWithProgress(rows, progress) {
  const body = element("body");
  const document = {
    body,
    querySelector() { return null; },
    querySelectorAll(selector) {
      return selector === "[data-lesson-row]" ? rows.map(item => item.row) : [];
    },
    createElement: element,
  };
  const auth = {
    current() { return null; },
    loadProgress() { return { then(callback) { callback(progress); } }; },
  };
  vm.runInNewContext(appSource, {
    window: {
      ACA_CONFIG: { base: "", firstLesson: "/learn/python/first-program/", auth: { provider: "test" } },
      ACA_COURSES: [],
    },
    ACA: { ready: { then(callback) { callback(); } }, auth },
    document,
    location: { search: "", pathname: "/courses/" },
    URLSearchParams,
  });
}

test("completed lesson rows show a checkmark and accessible Completed text", () => {
  const item = lessonRow("python/first-program", 1);
  runAppWithProgress([item], { "python/first-program": true });
  assert.equal(item.classes.has("done"), true);
  assert.equal(item.numberElement.textContent, "✓");
  const status = item.link.children.find(child => child.hasAttribute("data-lesson-status"));
  assert.ok(status, "completed row should contain completion status text");
  assert.equal(status.textContent, "Completed");
  assert.equal(status.className, "sr-only");
});

test("incomplete lesson rows remove the checkmark and Completed text", () => {
  const item = lessonRow("python/first-program", 1);
  runAppWithProgress([item], { "python/first-program": true });
  runAppWithProgress([item], { "python/first-program": false });
  assert.equal(item.classes.has("done"), false);
  assert.equal(item.numberElement.textContent, "1");
  assert.equal(item.link.children.some(child => child.hasAttribute("data-lesson-status")), false);
});

test("search matches every word across title and summary", () => {
  assert.equal(matchesCourse(courses[0], "python folders"), true);
  assert.equal(matchesCourse(courses[0], "python missing"), false);
});

test("combined filters hide nonmatching cards and return the visible count", () => {
  const count = filterCourseCards(courses, { query: "", track: "data-analytics", level: "Intermediate", format: "Lab" });
  assert.equal(count, 1);
  assert.deepEqual(courses.map(c => c.hidden), [true, false, true]);
});

test("empty filters show the whole library", () => {
  const count = filterCourseCards(courses, { query: "", track: "", level: "", format: "" });
  assert.equal(count, 3);
  assert.deepEqual(courses.map(c => c.hidden), [false, false, false]);
});

test("reset is needed only when a search or filter is active", () => {
  assert.equal(filtersActive({ query: "", track: "", level: "", format: "" }), false);
  assert.equal(filtersActive({ query: "sql", track: "", level: "", format: "" }), true);
  assert.equal(filtersActive({ query: "", track: "data-analytics", level: "", format: "" }), true);
});
