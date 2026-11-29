# Rectangular hole-pattern qualification

Three independent native command inputs produce a 60 x 20 x 4 mm plate with three diameter 8 mm through holes along X, at -16, 0 and 16 mm. The three strategies deliberately do not share feature IDs or revision lineage. They use independent XY-plane hole sketches, not face attachments.

- individual.json: separate sketch and cut for each hole.
- feature-pattern.json: one seed cut and an associative native feature pattern.
- sketch-pattern.json: associative sketch pattern and one cut.

Expected measurements and feature counts are separate in expected.json. Volume and bounding box checks are sanity checks, not a proof of geometric equivalence. A separate exact verification mechanism would be needed before applying a rewrite.

The initial rule is intentionally narrow: at least three consecutive simple, single-circle, equally spaced through cuts in the same plane and with the same explicit targets and extent. It proposes investigating a native pattern; it does not assert rewrite safety. No hint on native-pattern alternatives or unknown/mixed geometry.
