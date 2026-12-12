# Interpolation math is hand-written

The CPE 3108 brief requires the interpolation method to be "implemented in your own code", so Linear and Lagrange interpolation are written by hand in the core with no numerical libraries. numpy/scipy may appear only in tests, as an independent check of results — never in the program itself. Do not "simplify" the core by replacing it with `numpy.interp` or `scipy.interpolate`.
