(function () {
  "use strict";

  function completedCount(course, progress) {
    return course.lessons.filter(function (lesson) {
      return progress[course.id + "/" + lesson.slug];
    }).length;
  }

  function selectAccountCourses(courses, progress) {
    var started = courses.filter(function (course) {
      return completedCount(course, progress) > 0;
    });
    return started.length ? started : courses.slice(0, 3);
  }

  var api = { completedCount: completedCount, selectAccountCourses: selectAccountCourses };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof window !== "undefined") window.ACAAccount = api;
})();
