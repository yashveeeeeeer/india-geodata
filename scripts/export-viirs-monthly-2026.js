// Run in the Earth Engine Code Editor with an authorized project.
// The native grid covers every supported edition in prepare-nightlights-editions.py.
var collectionId = 'NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG';
var collection = ee.ImageCollection(collectionId).filterDate('2026-01-01', '2027-01-01').sort('system:time_start');
var grid = [0.0041666667, 0, 68.08958339805, 0, -0.0041666667, 37.081250296650005];
var width = 7039, height = 7279, block = 1900;
var jobs = [], records = [], next = 0, finished = 0, failed = false;
var progress = ui.Label('Checking published 2026 months.');
print(progress);
collection.aggregate_array('system:index').evaluate(function(ids, error) {
  if (error || !ids.length) { print('INVENTORY_ERROR', error); return; }
  print('AVAILABLE_MONTHS', ids);
  var loaded = 0;
  ids.forEach(function(id) {
    ee.Image(collectionId + '/' + id).getInfo(function(info, err) {
      if (err) { failed = true; print('METADATA_ERROR', err); return; }
      for (var row = 0; row < height; row += block) {
        for (var col = 0; col < width; col += block) {
          jobs.push({month: id.slice(0,4) + '-' + id.slice(4,6), asset: info.id,
            source_version: String(info.version), source_transform: info.bands[0].crs_transform,
            source_crs: info.bands[0].crs, source_dimensions: info.bands[0].dimensions,
            time_start: info.properties['system:time_start'], time_end: info.properties['system:time_end'],
            row: row, col: col, width: Math.min(block,width-col), height: Math.min(block,height-row)});
        }
      }
      loaded++;
      if (loaded === ids.length && !failed) { issue(); issue(); }
    });
  });
});
function issue() {
  if (failed || next >= jobs.length) return;
  var job = jobs[next++];
  job.transform = [grid[0], 0, grid[2]+job.col*grid[0], 0, grid[4], grid[5]+job.row*grid[4]];
  var raster = ee.Image(job.asset).select(['avg_rad','cf_cvg']).toFloat().unmask(-9999, false);
  raster.getDownloadURL({name: 'viirs_' + job.month + '_' + job.row + '_' + job.col,
    crs: 'EPSG:4326', crs_transform: job.transform, dimensions: [job.width,job.height],
    filePerBand: false, format: 'ZIPPED_GEO_TIFF'}, function(url, error) {
      if (error || !url) { failed = true; print('EXPORT_ERROR', job.month, error); return; }
      job.url = url;
      records.push(ee.Feature(null, job));
      finished++;
      progress.setValue('Prepared ' + finished + ' / ' + jobs.length + ' monthly tiles.');
      if (finished === jobs.length) {
        ee.FeatureCollection(records).getDownloadURL('geojson', null, 'viirs-monthly-2026-tiles', function(link, err) {
          if (err) print('MANIFEST_ERROR', err);
          else print('MANIFEST_DOWNLOAD', link);
        });
      } else issue();
    });
}
