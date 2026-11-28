# Roadmap for RaceSim 24

## v1.0 - **Public Release** ✅
- Initial release with core gameplay functionality.

---

## v1.1 - **JavaScript Cleanup** ✅
- Consolidate and organize JavaScript into `main.js`.
  - Move inline scripts from:
    - `setup.html`
    - `end.html`

---

## v1.1.1 - **Revival Fixes** ✅
- Make the game playable from start to finish again (November 2026).
- Fix dirty air, crashes, AI push levels, and the race running past the final lap.
- Details in `changelog.md`.

---

## v1.2 - **Frontend Cleanup**
- Improve and finalize UI for:
  - `404.html`
  - `end.html`
- ✅ `about.html` was removed and folded into `home.html`.

---

## v1.3 - **Backend Cleanup**
- Reintroduce the **Player Car Number** feature for better customization.

---

## v1.4 - **Lap Controls**
- Add advanced lap-switching options:
  - **Go Back** to previous laps.
  - ✅ **Skip to Final Lap** button.
  - ✅ **Advance Lap x10** button for faster progression.

---

## v1.5 - **Stability Update**
- Refactor and optimize CI/CD pipelines.
  - ✅ Tests run on GitHub Actions.
  - Image build and deploy are not set up on GitHub.
- Finalize Docker configurations for seamless deployment.

---

## v1.6 - **Map Redesign**
- Revamp the race map to improve visuals and functionality.

---

## v1.7 - ~~**Save/Load Feature**~~ (dropped)
- Dropped in November 2026: a race takes minutes, so saving it isn't needed. Save, Load, and Export to CSV were removed from the dashboard.

---

## v1.8 - **QoL and Miscellaneous Improvements**
- Code Organization and Optimization:
  - Refactor and modularize JavaScript:
    - Split `main.js` into smaller, page-specific files (`home.js`, `setup.js`, etc.).
    - Implement a build system (e.g., Webpack, Rollup) to compile and bundle files for improved performance in production.
  - Optimize CSS for consistency and maintainability.
- Enhanced Debugging:
  - Add detailed console logs for easier troubleshooting.
  - Include error-handling mechanisms for smoother user experience when API calls fail.
  - Display user-friendly error messages for common issues (e.g., missing inputs, connection errors).
- UI/UX Polish:
  - Improve mobile responsiveness across all pages.
- General Cleanup:
  - Remove unused assets, dead code, and redundant comments.
  - Streamline project structure.

---

## v1.9 - **Mobile Design**
- Full functionality and responsiveness across all device types.

---

## v2.0 - **TBD**
