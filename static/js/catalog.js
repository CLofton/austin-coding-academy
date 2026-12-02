(function () {
  "use strict";

  function normalize(value) {
    return String(value || "").toLocaleLowerCase().trim().replace(/\s+/g, " ");
  }

  function matchesCourse(card, query) {
    var words = normalize(query).split(" ").filter(Boolean);
    var haystack = normalize(card.dataset.search);
    return words.every(function (word) { return haystack.includes(word); });
  }

  function filtersActive(filters) {
    return Boolean(normalize(filters.query) || filters.track || filters.level || filters.format);
  }

  function filterCourseCards(cards, filters) {
    var visible = 0;
    cards.forEach(function (card) {
      var show = matchesCourse(card, filters.query) &&
        (!filters.track || card.dataset.track === filters.track) &&
        (!filters.level || card.dataset.level === filters.level) &&
        (!filters.format || card.dataset.format === filters.format);
      card.hidden = !show;
      if (show) visible += 1;
    });
    return visible;
  }

  function init() {
    var search = document.getElementById("course-search");
    if (!search) return;
    var track = document.getElementById("track-filter");
    var level = document.getElementById("level-filter");
    var format = document.getElementById("format-filter");
    var clear = document.getElementById("clear-filters");
    var toggle = document.getElementById("filter-toggle");
    var advanced = document.getElementById("advanced-filters");
    var count = document.getElementById("catalog-count");
    var empty = document.getElementById("no-results");
    var cards = Array.prototype.slice.call(document.querySelectorAll("[data-course-card]"));

    function update() {
      var filters = {
        query: search.value, track: track.value, level: level.value, format: format.value
      };
      var visible = filterCourseCards(cards, filters);
      count.textContent = visible + (visible === 1 ? " course guide" : " course guides");
      empty.hidden = visible !== 0;
      clear.hidden = !filtersActive(filters);
      toggle.textContent = (track.value || level.value || format.value) ? "Filters (active)" : "Filters";
    }

    search.addEventListener("input", update);
    [track, level, format].forEach(function (select) { select.addEventListener("change", update); });
    toggle.addEventListener("click", function () {
      var open = advanced.classList.toggle("open");
      toggle.setAttribute("aria-expanded", String(open));
    });
    clear.addEventListener("click", function () {
      search.value = "";
      track.value = "";
      level.value = "";
      format.value = "";
      advanced.classList.remove("open");
      toggle.setAttribute("aria-expanded", "false");
      update();
      search.focus();
    });
    update();
  }

  var api = { matchesCourse: matchesCourse, filterCourseCards: filterCourseCards, filtersActive: filtersActive, init: init };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof window !== "undefined") window.ACACatalog = api;
  if (typeof document !== "undefined") {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
    else init();
  }
})();
