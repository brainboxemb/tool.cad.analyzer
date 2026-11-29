# Shared nested assembly

A root design contains a Module component that owns a Block component and its 6 x 4 x 2 mm solid. Move the child by parameter spacing, rotate the parent by 90 degrees and translate its origin. Copy the parent, then edit spacing. Expected world origins and placement counts are independent of engine output. The same nested occurrence ID must occur in two different paths after copying. No flattening into duplicated component definitions. Native transform orientation is checked using a noncommuting rotation and translation, not just an identity or translation.

This tests saved designs, not joints, pending moves, configuration changes or live editing.