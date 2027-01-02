# Lockpick Finder for World of Warcraft: Forever

## 1.2.1

### Changed

- Renamed McAwesome Lockpicking to **Lockpick Finder** in the addon list, finder window, minimap tooltip and settings. Existing settings and the `/mclock` command carry over.

## 1.2.0

Both players need 1.2.0 for the updated search replies.

### Added

- **Skill Level** shows trained Lockpicking. **Effective Skill Level** adds five points and the game's gear modifier. Both values update when a rogue changes gear.
- Click **Search this zone** in **All rogues** to find on-duty rogues even with empty bags. Select a box before searching to filter by skill and enable pick requests.
- Each manual search shows results for 30 seconds. Moving rogues update their dots during that window, and going off duty removes a listing immediately.
- Click a rogue's name to open a whisper, even without a lockbox. Right-click a sender's name in chat to invite them through the game's player menu.

### Fixed

- Searches and pick requests use the effective skill shown in the finder. A rogue with 270 trained skill and no gear bonus qualifies for a 275 lock.
- The **Available Rogues** list shows names without a checking indicator. The finder recognizes alternate spellings of a player's name during the same search.
- Clicking a rogue's name now tries the next available WoW chat function if the first one fails.
- If a channel search gets no reply within three seconds, the finder tries private addon whispers to members of McAwesomeLocks. This also covers broadcasts the game accepts but never delivers.
- **Search this zone** sends a channel chat query even if the addon broadcast reports success. On-duty rogues answer matching searches quietly.
- The finder now recognizes 19 containers with known sources in World of Warcraft: Forever. Removed Deprecated Test Strongbox and [DNT] Super Strong Lockbox, plus Dark Iron Lockbox and Puzzle Box, which lack confirmed player sources.

## 1.1.0

### Added

- The finder now shows fully revealed terrain by default on supported zone maps, including unexplored areas. Gold dots stay aligned with the zone map. Other maps use the terrain available from the game.

### Changed

- Available rogues now have **Rogue** and **Skill Level** columns. The list shows first and last names when available. Hover over a gold dot for coordinates and approximate distance.

### Fixed

- Match rogues using their trained Lockpicking rank plus the skill modifier reported by the game. The finder counts equipped bonuses once and refreshes eligibility when gear changes.
- The **You** row shows the effective skill and its breakdown when a modifier is active.

## 1.0.0

### First public release

- Choose a lockbox from your bags and see the Lockpicking skill it requires. The finder recognizes 23 container types.
- Find on-duty rogues on your zone map who can open the box. Gold dots and coordinates update as they move.
- Request a pick in one click and choose who sends the group invitation. After acceptance, use the meeting dot to find each other.
- Rogues can go on duty, accept or decline requests, and go off duty to stop sharing their location.
- Open the finder from the minimap or with `/mclock`. McAwesome Configurator handles display settings and character imports.

Both players need McAwesome Lockpicking and McAwesome Configurator for World of Warcraft: Forever.

## 0.3.1

### Changed

- Shortened the finder window title to McAwesome Lockpicking.

## 0.3.0

### Added

- Available rogues update their gold dots, coordinates and distance as they move while the finder is open.

### Fixed

- An empty availability list now shows an empty map. Your dot appears only when you qualify for the list.

## 0.2.1

### Changed

- Gold dots mark your position and each listed rogue. Hover over a dot to see the player or over a name to highlight the dot.
- A coordinate grid keeps the dots visible while zone artwork loads.

## 0.2.0

### Added

- Left-click the minimap lock to toggle the finder, right-click for settings or drag it to a new position. Configurator saves the position and visibility.
- Eligible on-duty rogues now see their own rank and position under **Available Rogues** before searching.

## 0.1.0

### Added

- Select from 23 supported container types and see the required Lockpicking skill.
- Find on-duty rogues on the same zone map and match numbered pins to nearby players.
- Request a pick with either invitation direction and keep the meeting pin after search results expire.
- Configure window placement, scale, locking and combat visibility through McAwesome Configurator and import these preferences from another character.
