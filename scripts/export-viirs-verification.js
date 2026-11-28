// Run in the Earth Engine Code Editor with an authorized Cloud project.
// Export original-grid pixels for an independent comparison with the local COGs.
// Temporary download URLs belong in a local cache, not in a published manifest.
var grid = [0.0041666667, 0, 68.08958531805001,
            0, -0.0041666667, 37.08124969665];
var width = 7039;
var height = 7279;
var block = 1900;
var jobs = [];
for (var year = 2013; year <= 2025; year++) {
  var collection = year <= 2021 ? 'NOAA/VIIRS/DNB/ANNUAL_V21/' : 'NOAA/VIIRS/DNB/ANNUAL_V22/';
  for (var row = 0; row < height; row += block) {
    for (var col = 0; col < width; col += block) {
      jobs.push({year: year, asset: collection + year + '0101', row: row, col: col,
                 width: Math.min(block, width-col), height: Math.min(block, height-row)});
    }
  }
}
var next = 0;
var finished = 0;
var failed = false;
var records = [];
var progress = ui.Label('Preparing ' + jobs.length + ' original-grid tiles.');
print(progress);
function issue() {
  if (failed || next >= jobs.length) return;
  var job = jobs[next++];
  var transform = [grid[0], 0, grid[2] + job.col*grid[0],
                   0, grid[4], grid[5] + job.row*grid[4]];
  var image = ee.Image(job.asset).select(['average_masked', 'cf_cvg']).toFloat().unmask(-9999, false);
  image.getDownloadURL({name: 'viirs_' + job.year + '_' + job.row + '_' + job.col,
    crs: 'EPSG:4326', crs_transform: transform,
    dimensions: [job.width, job.height], filePerBand: false,
    format: 'ZIPPED_GEO_TIFF'}, function(url, error) {
      if (error || !url) {
        failed = true;
        print('EXPORT_ERROR', job, error);
        return;
      }
      job.url = url;
      job.transform = transform;
      records.push(ee.Feature(null, job));
      finished++;
      progress.setValue('Prepared ' + finished + ' / ' + jobs.length + ' tiles.');
      if (finished === jobs.length) {
        ee.FeatureCollection(records).getDownloadURL('geojson', null,
          'viirs-verification-tiles', function(link, err) {
            if (err) print('MANIFEST_ERROR', err);
            else print('MANIFEST_DOWNLOAD', link);
          });
      } else issue();
    });
}
// Keep request concurrency bounded.
issue();
issue();
