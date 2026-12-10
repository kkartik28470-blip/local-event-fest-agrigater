document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  document.querySelectorAll("[data-share-url]").forEach(function (button) {
    button.addEventListener("click", async function () {
      const url = button.dataset.shareUrl;
      try {
        if (navigator.share) await navigator.share({ title: document.title, url: url });
        else if (navigator.clipboard) {
          await navigator.clipboard.writeText(url);
          button.innerHTML = '<i class="fa-solid fa-check me-2"></i>Link copied';
          window.setTimeout(function () { button.innerHTML = '<i class="fa-solid fa-arrow-up-from-bracket me-2"></i>Share event'; }, 2200);
        } else {
          window.prompt("Copy this event link:", url);
        }
      } catch (error) {
        if (error.name !== "AbortError") console.error("Could not share event link.", error);
      }
    });
  });

  document.querySelectorAll("[data-geolocate]").forEach(function (button) {
    button.addEventListener("click", function () {
      const cityInput = document.querySelector('input[name="city"]') || document.querySelector('select[name="city"]');
      if (!navigator.geolocation || !cityInput) {
        window.alert("Location is not available in this browser.");
        return;
      }
      button.disabled = true;
      button.setAttribute("aria-busy", "true");
      navigator.geolocation.getCurrentPosition(async function (position) {
        try {
          const point = position.coords;
          const endpoint = new URL("https://nominatim.openstreetmap.org/reverse");
          endpoint.search = new URLSearchParams({ format: "jsonv2", lat: point.latitude, lon: point.longitude, zoom: 10 });
          const response = await fetch(endpoint.toString(), { headers: { Accept: "application/json" } });
          if (!response.ok) throw new Error("Location lookup failed.");
          const result = await response.json();
          const address = result.address || {};
          const city = address.city || address.town || address.village || address.municipality || address.county;
          if (!city) throw new Error("We couldn't identify a nearby city.");
          if (cityInput.tagName === "SELECT" && !Array.from(cityInput.options).some(function (option) { return option.value === city; })) {
            cityInput.add(new Option(city, city));
          }
          cityInput.value = city;
          cityInput.dispatchEvent(new Event("change", { bubbles: true }));
          cityInput.closest("form").requestSubmit();
        } catch (error) {
          console.error(error);
          window.alert("We couldn't find your city. You can choose it from the city field instead.");
        } finally {
          button.disabled = false;
          button.removeAttribute("aria-busy");
        }
      }, function () {
        button.disabled = false;
        button.removeAttribute("aria-busy");
        window.alert("Location access was not granted. You can select a city manually.");
      }, { enableHighAccuracy: false, timeout: 10000, maximumAge: 300000 });
    });
  });
});
