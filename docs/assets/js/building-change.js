(() => {
  const get = id => document.getElementById(id);
  const district = get("district");
  const measure = get("measure");
  const year = get("year");
  const format = new Intl.NumberFormat("en-US");

  function init({years, regions, files}) {
    const labels = Object.entries(regions).map(([id, row]) =>
      [id, row.name + ", " + row.state + " (" + id.split(":")[1] + ")"]);
    labels.sort((a, b) => a[1].localeCompare(b[1]));
    for (const [id, name] of labels) district.add(new Option(name, id));
    district.value = "district-census2011:521";
    for (const y of years.slice().reverse()) year.add(new Option(y, y));

    function render() {
      const region = regions[district.value];
      const values = region.series.map(row => row[Number(measure.value)]);
      const peak = Math.max(...values);
      get("series-title").textContent = region.name + " · " + measure.selectedOptions[0].text;
      const body = get("chart");
      body.replaceChildren();
      years.forEach((y, i) => {
        const tr = body.insertRow();
        const th = document.createElement("th");
        th.scope = "row";
        th.textContent = y;
        tr.append(th);
        const bar = document.createElement("span");
        bar.style.width = (100 * values[i] / peak) + "%";
        const cell = tr.insertCell();
        cell.setAttribute("aria-hidden", "true");
        cell.append(bar);
        tr.insertCell().textContent = format.format(values[i]);
      });
    }

    function downloads() {
      for (const file of files) {
        if (file.year !== Number(year.value)) continue;
        const anchor = get("raster-" + file.metric);
        anchor.href = file.url;
        anchor.nextElementSibling.textContent = file.year + " · GeoTIFF · " +
          (file.size_bytes / 1e6).toFixed(1) + " MB";
      }
    }

    district.addEventListener("change", render);
    measure.addEventListener("change", render);
    year.addEventListener("change", downloads);
    render();
    downloads();
    get("series-status").hidden = true;
    get("district-view").hidden = false;
    get("source-view").hidden = false;
  }

  fetch("series.json").then(response => {
    if (!response.ok) throw new Error("Series unavailable");
    return response.json();
  }).then(init).catch(() => {
    get("series-status").textContent = "The chart could not load. Get the complete CSV files below.";
  });
})();
