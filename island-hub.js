(() => {
  // Island cards navigate directly to the app now. The old preview dialog
  // showed only the name / tagline / platform already printed on the card,
  // so it cost every visitor an extra click. Filters are the only JS
  // behaviour left on the hub; everything else is plain links.
  const filters = document.querySelector(".map-filters");
  const index = document.querySelector(".map-index");
  if (!filters) return;
  filters.hidden = false;
  filters.querySelectorAll("[data-filter]").forEach(button => {
    button.addEventListener("click", () => {
      const selected = button.dataset.filter;
      filters.querySelectorAll("[data-filter]").forEach(option => {
        option.setAttribute("aria-pressed", String(option === button));
      });
      document.querySelectorAll("[data-region]").forEach(region => {
        region.hidden = selected !== "all" && region.dataset.region !== selected;
      });
      document.querySelectorAll("[data-index-region]").forEach(group => {
        group.hidden = selected !== "all" && group.dataset.indexRegion !== selected;
      });
      if (index) index.open = false;
    });
  });
})();
