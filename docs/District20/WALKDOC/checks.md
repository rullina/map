# Walkthrough check evidence

Base `92171e2e7e972a722d7db0bbd7ddc585fe150211`.

- District19 evidence passed 24 cells, 38 borders, 164 exits, 8 street presets, 20 local links, 35 frame notes and 9 capture hashes. Its existing Node replay also passed.
- The District20 fixture put the seven Q32/Q33 reference exits first to exercise route row remapping. It passed 25 cells, 39 borders, 171 exits and 342 one-way references. Q32 exposed 14 references. Two builds and read-only checks agreed, including after CRLF conversion of the fixture CSV.
- The Node replay found Q32 on the map, filtered its 14 references, confirmed the Kirova guide still used the original exit and restored a District20 review with an inspection decision. It rejected District19 format, stale route and inspection hashes, a changed crossing bearing and an owner decision on a street stop.
- Source validation rejected historic District19 route data, missing or mismatched border rows, duplicate border rows, reported border issues, a displaced crossing and missing, modified or stale HTML.
- Fixture HTML SHA-256 `0bc96d930ed5cc9bef91b1654f7a6f18cf3d88e7884df4d440757456109379ab`. This is a fixture hash. The integration replay reports the accepted hash.
