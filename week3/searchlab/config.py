"""Settings. DISPLAY_THRESHOLD = 0.25 was set a priori (round value); dev queries only confirm it lies between
the unrelated score (0.0) and the lowest relevant score (0.96). It was NOT adjusted after seeing test results."""
DISPLAY_THRESHOLD = 0.25   # semantic: show results only if cosine >= this
TOP_K = 3
