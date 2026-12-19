# Changelog

All notable changes to Tallyweave are listed here, newest first. This project follows Semantic Versioning.
Internal changes (refactors, tests, build) are not listed.

## 2.3.1 - 2027-01-25

### Fixed

- A card with an empty title no longer stops the board from loading. (TW-103)

## 2.3.0 - 2027-01-11

### Added

- You can pin a card to the top of its column. (TW-091)
- Boards can have a description, shown under the board name. (TW-094)

### Fixed

- Moving a card between boards keeps its comments. (TW-096)

## 2.2.0 - 2026-11-02

### Breaking

- Servers need Node.js 20 or later. If you run Node.js 18, upgrade it before installing 2.2.0. (TW-080)

### Added

- You can archive a board; archived boards are hidden from the board list but can be restored. (TW-082)
