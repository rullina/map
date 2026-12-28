# Q22 · Ground evidence

## Frame and native terrain

Q22 occupies X [−1969, −1669), Z [−806, −506) metres. North and west own shared features. Surface closure includes all four borders. Q01 origin 58.043420 N, 65.274283 E. X = (longitude − 65.274283) × 58918.784086. Z = (58.043420 − latitude) × 111319.490793. H = 44 + Y.

[Input](input.json) contains the grid, codes, Mapzen tile hash, OSM versions, edits, controls and uncut local paths. Local Terrarium 12/2790/1232 gives floor((256R + G + B/256 − 32768 − 44) × 65535/70). All 361 Q01 reference codes match exactly. Use Y = code × 70/65535. Vertical datum and acquisition period remain unresolved. Y spans 14.99977 to 30.22731 m here.

Q01 node (0,0) at (−1394.2440508806262, −530.8935812133077), spacing (20.26774951076321, 20.274579256360077) m. The block spans i = −30…−12 and j = −15…2 inclusive. Rows increase south. Use NE–SW diagonals, planes NW/NE/SW and SE/SW/NE. Native triangle edges, material boundaries and ditch line share one planar network at 0.0000001 m precision. The constrained triangulation samples original planes. Render and walk use identical float32 positions. No surface lift, road flattening or hydraulic adjustment.

## Roads

[Source register](sources.csv) · [Way widths](roads.csv) · [Junctions](junctions.csv) · [Width observations](survey_road_evidence.csv) · [Image picks](road_width_picks.csv) · [Junction checks](registration.csv) · [Road grades](road_profile.csv)

The frozen buffered OSM extract supplies axes. A24 dated 2024-09-20 uses level 18 from tile (178578,78885), about 0.316 m/px. B21 dated 2021-04-15 uses Wayback 41468 level 17 from (89289,39442), about 0.632 m/px. Pixel origins are the NW mosaic corners. Provider accuracy field 5 m. The two views support junction placement. A24 residuals range 0.714–1.590 m across five junctions. Preserve the mapped frame. Precision in the mesh tests measures numerical continuity only.

Seven apparent widths span 4.60–7.21 m with picking uncertainty 2.52–3.80 m. The three west approaches and east Kuybysheva lack two clear running edges. Q21 R02 and R04 give 6.087 and 5.772 m farther north. Retain the inherited 6 m convention on 9 January, Michurina, Chapaeva, Pushkina and western Kalinina. East Kalinina 4.5 m, Kuybysheva 5.8 m, Kalinina path 1.7 m. These are provisional profiles. Michurina looks gray in G19-M and G19-D. Its unpaved tag remains unresolved. Gravel, sand and grass palette keys encode provisional surface classes. No individual ground cover, yard or plant is inferred.

[Approach screening](approaches.csv) found 51 road, bridge, ditch or water ways in the extract. The nearest excluded feature is river axis 117493320 at 33.455 m. Mapped bank limits are unknown.

Buffer all nine nearby axes at half width before clipping, with flat ends and mitred joins. The NE footway 129101945 lies 0.91537 m outside at closest approach. Its provisional 1.7 m band misses by 0.06537 m. Revisit if width changes. Chapaeva 46033697 reaches the north edge by width alone at 257.236–259.375 m. Higher priority asphalt covers that 2.139 m contact. [Raw bands](survey_road_edge_bands.csv) and [rendered sections](edge_mesh.csv) remain distinct. Shoulder convention 0.65 m outside loose roads, masked by footprint controls. No claims of measured shoulder thickness or construction. Stations in road_profile.csv follow clipped source order. The separate stripe station runs from north to east.

## Dated marking

[Fit](paint_fit.csv) · [Extents](markings.csv). June 2019 Google views G19-N, G19-MID and G19-R at 1220 × 700, level pitch, headings 107°, 107° and 287°. A white stripe breaks across the junction. Estimate its east-side start from corresponding rows 380, 503 and 451. Project camera positions onto way 135291613. Fit distance = K / (row − horizon), with opposing horizons summing to 700. Common camera height, approximately planar grade and matching zoom are assumptions. The fit gives K ≈ 1204 m·px and start station 26.94 m. Apparent width ratios of 8/375 and 4/230 times 6 m give 0.128 and 0.104 m. Use mean 0.116 m centered on the mapped axis. Existence confidence high for 2019, size and absolute placement low. The 1.164 m² stripe is part of the ground partition.

The reverse frame crops at row 699, station 36.96 m. This limits corroboration. The forward frame suggests continuation along the remaining 5.35 m to Q07. The Q07 edge is asphalt only. Withhold that continuation for joint date and placement review. The west-facing G19-J view also shows paint toward the school. Registration near Q21 is uncertain. Q21's four sampled stripes lie farther west. No repeating dashes or sign symbol extrapolated. A24 and B21 do not resolve current line ends. The east camera sQ9tS9wL1XIlR8LpXx18Hw stayed black. Adjacent cameras yielded the dated views. Mirrors YM26 from July 2026 shows Bazhova outside this tile. Earlier public photo and panorama gaps remain in the source register.

## Drainage

OSM barrier=ditch 186249229, version 3 dated 2015-06-23. G19-D shows an open grass-lined ditch and plank crossing near Michurina. The mapped axis meets footway 186249227 at station 91.322 m. Confidence medium for alignment, low for exact plank position. No reliable depth, bank width, structure or culvert dimensions. G19-J also shows a covered verge opening. No supported link between those locations.

[Profile](drainage.csv) gives native ground at 5 m spacing plus triangle knots and crossing. [Welded edges](ditch_edges.csv) follow 141.747 m from Y 20.7394 to 18.1166 m. Ground rises locally by 0.1953 m from station 28.678 to 42.129 m. Preserve this measured terrain reversal. Flow, invert and drainage capacity require independent levels. The candidate supplies continuous alignment only.

## Checks and limitations

[Coverage](coverage.csv) tests full strips, including overlaps at junctions. The total axis outside colored bands from float rounding is below 0.00000008 m. [Materials](materials.csv) records every area residual. [Edge comparison](edge_comparison.csv) records every paired interval and both endpoint differences, including 12 Q23 material discrepancies. Stations increase from west or north. [Neighbor inputs](neighbor_inputs.csv) and [control hashes](control_files.csv) pin this comparison.

All 24,775 native intersection probes are within 0.000640 mm. The 280 survey road stations agree within 0.000373 mm. All 1,362 border samples agree with the decoded edge curves. Elevation precision is limited by the original DEM. The 0.0611 mm world float32 rounding bound is a separate placement check. The smallest projected triangle after world conversion is 0.0006383 m² near (−1900.91, −693.09). Inspect physics cooking there. Offline success leaves runtime traversal and visual acceptance open.
