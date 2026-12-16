I put a custom sync repository above extra in pacman.conf. Both publish chromium. In yay's search menu the first choice for chromium sometimes comes from extra, even though pacman would choose the custom package. A same-name AUR result also appears among the sync results.

With separate sources enabled, exact names should come first and follow my configured repository priority, with the AUR after the sync repos. This should work when I reverse the menu display or reorder the repos. Partial-name searches and the mode that mixes sources should keep their usual ranking.
