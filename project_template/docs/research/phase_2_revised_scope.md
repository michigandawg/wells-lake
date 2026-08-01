# Revised Phase 2 execution scope

## Objective

Build a reproducible multisensor screening pipeline and produce three ranked candidates for detailed investigation. Satellite evidence identifies candidates only. It does not prove an archaeological site, city, culture, or civilization.

## Mandatory rule

Every reported candidate must be at least 160.934 kilometres from the modern shoreline after accounting for shoreline and measurement uncertainty.

Use a conservative 165 kilometre regional screening buffer. Recheck every finalist against the best available high resolution modern shoreline data and report the source, version, method, measured distance, and uncertainty.

No other landscape feature is a universal eligibility gate.

## Preserve Phase 1

1. Inventory the current Phase 1 files and record checksums before changing the project.

2. Commit completed Phase 1 artifacts before generating new outputs.

3. Do not overwrite the Phase 1 report, data inventory, acquisition plan, negative results, or raw data.

4. Record corrections as new versioned files with an explanation.

## Four hypothesis classes

Generate candidate areas independently for all four hypothesis classes:

1. Palaeoriver confluence or distributary junction

2. Palaeolake outlet, stable shoreline, or inland delta head

3. Aquifer discharge, spring cluster, wetland, or oasis system

4. Escarpment gap or resource corridor connecting water, grazing, cultivable land, trade, or mineral resources

Confluence evidence may raise a score but its absence must not make an otherwise qualifying inland candidate ineligible.

## Chronological separation

Do not merge hydrological features merely because their modern geometries intersect. Assign every channel, lake, wetland, or spring to a supported time slice or to `chronology_unresolved`.

Only treat two water features as a contemporaneous system when age evidence supports overlap. Store the age range, evidence type, source, and uncertainty.

## Environmental evidence funnel

Calculate and retain separate features for palaeowater reliability, height above reconstructed flood exposure, access to cultivable land, groundwater plausibility, defensibility, route centrality, resource access, and persistence within one supported time slice.

Modern population is not a direct predictor. Use interpretable preindustrial settlement requirements rather than modern highways, railways, fossil fuel infrastructure, or political boundaries.

## Anthropogenic evidence funnel

Search independently for repeated geometry, mounds, roads, canals, embankments, enclosures, field systems, quarry networks, altered surface texture, aligned multisensor anomalies, and a hierarchy of central and smaller connected nodes.

Keep the environmental and anthropogenic scores separate in every intermediate output. Report a combined score only after both are visible.

## False positive and control requirements

Build matched controls for dunes, interdune boundaries, yardangs, salt polygons, fractures, drainage artifacts, modern animal enclosures, agricultural grids, vehicle tracks, seismic survey lines, petroleum infrastructure, recent settlements, and processing seams.

Use CORONA, HEXAGON, Landsat, and Sentinel time series to determine whether a feature predates modern disturbance. Downweight evidence that occurs at comparable rates in matched geological controls.

## Sensor sequence

1. Use Earth Engine for regional DEM, Sentinel, Landsat, ASTER, and JAXA PALSAR mosaic screening.

2. Use ASF and Earthdata catalogue searches to inventory NISAR GCOV provisional and relevant PALSAR products without downloading them.

3. Use NISAR Level 2 GCOV as the first analysis ready NISAR confirmation layer for bounded candidate areas.

4. Use complex or exceptionally large radar products only when a documented question justifies them.

5. Use CORONA and HEXAGON imagery to test historical persistence and remove recent disturbances.

6. Download only small candidate areas after writing a metadata and byte size manifest.

## Evidence independence

Every evidence item records its source, acquisition, transformation, resolution, time slice, reliability, support, contradiction, provenance, checksum, and independence group.

Derived products from the same acquisition share an independence group. They cannot be counted as multiple independent confirmations.

A top tier candidate needs positive evidence in both funnels, at least three independent evidence groups, a matched control, an explicit falsification test, and the mandatory inland eligibility result.

## Sensitivity analysis

Run the ranking across defensible variations in feature weights. Report the minimum and maximum rank for every candidate. Mark a candidate unstable when its rank changes by more than one position.

Do not hide conflicting evidence or discard candidates merely because they contradict the initial confluence hypothesis.

## Required deliverables

1. Source, license, authorization, resolution, date, coverage, and checksum inventory

2. Metadata only ASF and NISAR search inventory with estimated download sizes

3. Time separated palaeohydrology layers

4. Candidate layers for all four hypotheses

5. Environmental and anthropogenic evidence tables

6. False positive library and matched negative controls

7. Sensitivity analysis

8. Three ranked candidates satisfying the inland rule

9. Contradictions, uncertainty, and the next falsifying observation for each finalist

10. Rejected candidate register with explicit rejection reasons

11. Private exact coordinate registry

12. Public report with generalized locations that do not enable looting

## Phase 2 report

Write the final report to `docs/research/phase_2_report.md`. Include methods, source versions, code commit, eligibility calculations, evidence tables, sensitivity results, limitations, and next scans.

Do not state that Phase 2 discovered a city or civilization. The strongest permitted conclusion is that a location is a prioritized candidate for further remote sensing, geophysics, and legally authorized field investigation.
