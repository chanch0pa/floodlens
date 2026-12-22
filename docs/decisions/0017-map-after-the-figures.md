# 17. The map starts after the figures

**Decision.** Figures and the warning text load first. The map library, flood zones and building outlines
load when the browser is free.

**Why.** Compiling the shaders of the map blocks the browser for up to half a second, and the map data
are 2.5 MB. With everything at once the run page scored 59 for performance in Lighthouse, now 85. More
important, the warning can be read earlier, and it can be read when the map cannot start at all.

On phones the landing page is already in the HTML, and the 3D model waits for the first touch. That took
the score there from 67 to 96.
