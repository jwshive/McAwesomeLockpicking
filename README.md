# McAwesome Lockpicking

<p align="center">
  <img src="McAwesomeLockpicking/Media/Icon.png" alt="McAwesome Lockpicking icon" width="220">
</p>

**Find a rogue who can open your lockbox in World of Warcraft: Forever.**

Both players need McAwesome Lockpicking and McAwesome Configurator. Rogues choose when to share their Lockpicking rank and position. The finder lists responding rogues on your current zone map who report enough skill for your selected box.

## Find a pick

1. Left-click the lock icon on the minimap or type `/mclock` to open the finder. Use **<** and **>** to select a box. The finder counts matching containers in your carried bags and shows the required skill. It supports 23 container types. Bank contents stay outside the search.
2. Click **Search this zone**. On first use, wait for the McAwesomeLocks channel to join, then click again if prompted.
3. Pick a rogue from the nearest-first list. **Rogue** shows the character's full name when available. **Skill Level** shows their effective Lockpicking skill. Hover over a name to highlight its gold dot. Hover over the dot for the name, coordinates and estimated distance. If map artwork is unavailable, the dots appear on a coordinate grid.
4. Click **Request + invite rogue** to offer an invitation or **Request + ask for invite** to ask the rogue to invite you. After acceptance, the designated inviter clicks **Send invite**. Group permissions still apply.
5. Meet at the last reported position and trade the box in person. Click **Clear request** to end the meeting early.

## Offer lockpicking

While on duty, you appear at the top of **Available rogues** as **You**. Your row shows your name and effective skill. The finder counts the game's skill modifier once. For example, with 270 trained skill and a +5 bonus from Dark Leather Gloves, you see **275 (270+5)** and qualify for a 275 lock. You can see yourself before searching or without a box. Selecting a box above your effective skill hides your row.

Open `/mclock` and click **Go on duty** outside combat. If the channel is joining, click again once ready. Closing the window keeps you available. Choose **Accept** or **Decline** when a request arrives. Click **Go off duty** to stop sharing. Reloading also ends duty.

Searches send a short chat line containing the map and item IDs to the shared McAwesomeLocks channel. Replies, movement updates and requests use addon whispers. New rogues can respond for 45 seconds. With the updated addon on both sides, listed rogues report movement about every three seconds while the finder stays open. A live listing expires after 20 seconds without updates. Closing the finder or changing boxes ends the search.

The customer shares their location when requesting a pick. The meeting dot shows the last position reported during the request. Unanswered requests expire after 30 seconds and accepted meetings after 90 seconds.

## Zone maps

The finder shows roads and landmarks in unexplored areas by default on supported zone maps, including Elwynn Forest. This affects only the finder. Your exploration progress stays the same. Where full terrain is unavailable, the finder uses the artwork the game provides.

The [overlay placement data](McAwesomeLockpicking/MapOverlays.lua) comes from OpenMap contributors under the MIT license. The game supplies the map textures.

## Configuration

Right-click the minimap icon, use `/mclock options` or click **Settings** in the finder to open the Lockpicking tab in McAwesome Configurator. Drag the icon around the minimap or turn off **Show minimap button**. Drag the window to move it, lock its position or adjust its scale. Escape closes the finder.

**Hide while in combat** defaults to off. When enabled, the finder and minimap button hide during combat. The finder returns if it was open, and the button returns if enabled.

In Configurator's main tab, choose **Import from character** and select your character and realm. **Import all installed McAwesome addons** transfers the finder position, scale, lock, combat visibility and minimap button placement and visibility. Bag contents, duty status, search results and requests stay with the current character.

## Installation

The CurseForge app installs the required McAwesome Configurator dependency automatically. For a manual ZIP installation, install Configurator separately and extract both addon folders into `_forever_/Interface/AddOns`. Restart WoW Forever or use `/reload` after updating.

For a source installation, copy the `McAwesomeLockpicking` folder into `_forever_/Interface/AddOns` alongside McAwesome Configurator.

## Validation

Run `python -m pytest -q McAwesomeLockpicking/tests` with Python, pytest and Lupa. The manual release workflow requires a public version and the Actions secrets `CURSEFORGE_PROJECT_ID`, `CURSEFORGE_API_TOKEN` and `DISCORD_RELEASE_WEBHOOK_URL`. The CurseForge project ID is `1904781`.
