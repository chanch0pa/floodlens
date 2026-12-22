# 2. GEV for rare floods, Gumbel when the fit is not credible

**Decision.** Yearly maxima are fitted with a generalised extreme value distribution. When its shape
parameter leaves ±0.5, a Gumbel distribution is used. A bootstrap with 300 repeats gives the range.

**Why.** Extreme value theory says that maxima of blocks tend to a GEV. With only 28 values the shape is
poorly known, and a wild tail can put the 100-year flood at ten times the largest flow ever seen.
Gumbel is a GEV with shape zero, so the fallback is a careful version of the same idea.

**Consequence.** The range goes into the confidence note. A result based on a wide range loses points.

**Other options.** Log-Pearson III (a standard in the USA, needs a regional skew), peaks over threshold
(more data, but the threshold must be chosen for every river).
