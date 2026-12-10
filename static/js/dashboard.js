document.addEventListener("DOMContentLoaded", function () {
  const target = document.getElementById("categoryChart");
  if (!target || !window.Chart) return;
  const rows = window.categoryData || [];
  new Chart(target, {
    type: "bar",
    data: {
      labels: rows.map(function (row) { return row[0]; }),
      datasets: [{ label: "Events", data: rows.map(function (row) { return row[1]; }), backgroundColor: "#826ce1", borderRadius: 7, maxBarThickness: 36 }],
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "#f0eff5" } }, x: { grid: { display: false } } },
    },
  });
});
