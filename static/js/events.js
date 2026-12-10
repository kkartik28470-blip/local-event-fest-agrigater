document.addEventListener("DOMContentLoaded", function () {
  const results = document.getElementById("eventResults");
  const map = document.getElementById("eventsMap");
  document.querySelectorAll(".view-switch button").forEach(function (button) {
    button.addEventListener("click", function () {
      document.querySelectorAll(".view-switch button").forEach(function (item) { item.classList.remove("active"); });
      button.classList.add("active");
      const mode = button.dataset.view;
      results.classList.toggle("d-none", mode === "map");
      map.classList.toggle("d-none", mode !== "map");
      results.classList.toggle("list-view", mode === "list");
      if (mode === "map" && window.EventHubMap) window.EventHubMap.events();
    });
  });
});
