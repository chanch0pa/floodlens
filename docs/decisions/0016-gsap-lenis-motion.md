# 16. Motion for the app, GSAP and Lenis for the story pages

**Decision.** The interface uses Motion with one curve and two springs from `ui/motion.ts`. The story
pages also use GSAP (ScrollTrigger, SplitText) and Lenis. These two never load on the map screens.

**Licence.** GSAP 3.15 is not under an open source licence. Its
[Standard License](https://gsap.com/standard-license/) allows free use in any project, also commercial,
including SplitText, except in tools that let people build animations without code and compete with
Webflow. FloodLens is not such a tool. GSAP is installed from npm and not copied into this repository. A
fork with other needs can remove `src/story/scroll.ts`, nothing in the app depends on it.

**Fewer animations.** The system setting and a switch in the app turn off smooth scrolling, pinned
sections, split headlines and the 3D model. The content stays the same.
