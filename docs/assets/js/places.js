(() => {
  const get = id => document.getElementById(id);
  const files = new Map(JSON.parse(get("place-files").textContent).map(file => [file.name, file]));
  const region = get("region");
  const kind = get("kind");
  const confident = get("confident");
  const label = key => key === "atm" ? "ATM" : key.replaceAll("_", " ").replace(/^./, c => c.toUpperCase());

  function download(id, name, title) {
    const link = get(id);
    const file = files.get(name);
    link.parentElement.hidden = !file;
    if (!file) return;
    link.href = file.download_url;
    link.textContent = title;
    link.nextElementSibling.textContent = file.format + " · " + file.size;
  }

  function init({regions, categories}) {
    const entries = Object.entries(regions).sort((a, b) => a[1].name.localeCompare(b[1].name));
    for (const [code, item] of entries) {
      region.add(new Option(item.name.replaceAll(",", ", "), code));
    }
    for (const key of Object.keys(categories).sort()) kind.add(new Option(label(key), key));

    function update() {
      const state = region.value;
      const category = kind.value;
      const column = confident.checked ? 1 : 0;
      let total = 0;
      for (const [code, item] of entries) {
        if (state && code !== state) continue;
        if (category) total += item.counts[category]?.[column] || 0;
        else for (const pair of Object.values(item.counts)) total += pair[column];
      }
      get("count").textContent = total.toLocaleString("en-US");
      get("count-label").textContent = total === 1 ? "matching record" : "matching records";
      download("region-link", "places-" + state + ".zip", region.selectedOptions[0].text + " · all categories");
      const archive = categories[category];
      const group = archive && archive !== category ? " · " + archive.toUpperCase() + " bundle" : "";
      download("kind-link", "categories-" + archive + ".zip", label(category) + " · all India" + group);
      const hints = [];
      if (category) hints.push("Open " + category + ".geojson inside the category ZIP.");
      if (state && category) hints.push("In that file, filter state_lgd " +
        (state === "00" ? "for null values." : "to the text value “" + state + "”."));
      if (confident.checked) hints.push("Apply confidence ≥ 0.8 after download to reproduce this count.");
      get("filter-help").textContent = hints.join(" ") ||
        "Choose a state for GeoParquet or a category for GeoJSON. Some archives contain several categories.";
    }

    for (const input of [region, kind, confident]) input.addEventListener("change", update);
    update();
    get("places-status").hidden = true;
    get("picker").hidden = false;
  }

  fetch("counts.json").then(response => {
    if (!response.ok) throw new Error("Counts unavailable");
    return response.json();
  }).then(init).catch(() => {
    get("places-status").firstChild.textContent = "Counts could not load. Get the CSV below or visit the ";
  });
})();
