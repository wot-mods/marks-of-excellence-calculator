# Changelog

All notable changes to Marks of Excellence Calculator are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.1.0] - 2026-12-19

### Added
- The battle card shows your damage and your highest assist.
- New setting: the garage card shows its thresholds as tiles or as a list.

### Changed
- Both cards are narrower: garage 320 px instead of 400 px, battle 236 px instead of 300 px.
- The battle card uses the garage's bar from 0 to 100 % with the marks; the forecast change is coloured and marked with an arrow.
- Transparency only affects the card's background: text gets brighter, bars, buttons and tiles stay readable.
- Either Ctrl key now moves the card, not only the left one.

### Fixed
- After a game crash or restart, the battle card picks up the running battle again, with your garage values, the thresholds and the damage dealt before.

## [1.0.2] - 2026-12-11

### Fixed
- The live forecast no longer subtracts damage to allies, which could only lower it by mistake.

## [1.0.1] - 2026-12-11

### Changed
- "Reset all" in the settings asks for confirmation first.
- Settings are now saved in `display.json` instead of `positions.json`. An existing `positions.json` is taken over, so nothing set before is lost.

### Added
- The help names the folder with your saved settings, for a backup.

## [1.0.0] - 2026-12-10

First release.
