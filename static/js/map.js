(function () {
  let eventMap;
  const defaultCenter = [12.9716, 77.5946];
  function makeMap(element, center, zoom) {
    const map = L.map(element).setView(center, zoom);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);
    return map;
  }
  window.EventHubMap = {
    events: async function () {
      if (!window.L) return;
      const element = document.getElementById("eventsMap");
      if (!element) return;
      if (eventMap) {
        window.setTimeout(function () { eventMap.invalidateSize(); }, 40);
        return;
      }
      eventMap = makeMap(element, defaultCenter, 6);
      const params = new URLSearchParams(new FormData(document.getElementById("eventFilters")));
      params.delete("page");
      const response = await fetch("/api/events?" + params.toString(), { headers: { Accept: "application/json" } });
      if (!response.ok) throw new Error("Unable to load event map.");
      const payload = await response.json();
      const bounds = [];
      payload.events.forEach(function (item) {
        if (!Number.isFinite(item.latitude) || !Number.isFinite(item.longitude)) return;
        const point = [item.latitude, item.longitude];
        bounds.push(point);
        L.marker(point).addTo(eventMap).bindPopup('<a href="' + item.url + '">' + escapeHtml(item.title) + '</a><br>' + escapeHtml(item.venue) + ', ' + escapeHtml(item.city));
      });
      if (bounds.length) eventMap.fitBounds(bounds, { padding: [24, 24], maxZoom: 13 });
      else element.insertAdjacentHTML("beforeend", '<div class="map-empty">No listings have verified map coordinates yet. Add a location to an event to show it here.</div>');
    },
    detail: function () {
      const element = document.getElementById("detailMap");
      if (!element || !window.L) return;
      const center = [Number(element.dataset.lat), Number(element.dataset.lng)];
      const map = makeMap(element, center, 15);
      L.marker(center).addTo(map).bindPopup(escapeHtml(element.dataset.title)).openPopup();
    },
  };
  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, function (char) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char];
    });
  }
})();
