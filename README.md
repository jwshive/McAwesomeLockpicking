# McAwesome Lockpicking

<p align="center">
  <img src="McAwesomeLockpicking/Media/Icon.png" alt="McAwesome Lockpicking icon" width="220">
</p>

**Find a rogue who can open your lockbox in World of Warcraft: Forever.**

Both players need McAwesome Lockpicking and McAwesome Configurator. Rogues choose when to share their Lockpicking rank and position. Browse on-duty rogues in your zone even with empty bags, then select a box to see who can open it.

## Find a pick

1. Left-click the lock icon on the minimap or type `/mclock` to open the finder. Leave **All rogues** selected to search at every skill level, even with empty bags.
2. To filter by skill, use **<** and **>** to select a box from your carried bags. The finder shows the required skill. It supports 19 container types in World of Warcraft: Forever.
3. Click **Search this zone** to find on-duty rogues. Search again after changing zones or switching between a box and **All rogues**.
4. Click a rogue's name to open a whisper, even in **All rogues**. Type your message and press Enter to send it. The list shows the nearest rogues first. **Skill Level** is trained Lockpicking. **Effective Skill Level** adds five points and the game's gear modifier. Hover over a name to highlight its gold dot. Hover over the dot for coordinates and estimated distance. If map artwork is unavailable, the dots appear on a coordinate grid.
5. With a box selected, click **Request + invite rogue** to offer an invitation or **Request + ask for invite** to ask the rogue to invite you. After acceptance, the designated inviter clicks **Send invite**. Group permissions still apply.
6. Meet at the last reported position and trade the box in person. Click **Clear request** to end the meeting early.

## Supported containers

| Lockpicking skill | Containers |
| ---: | --- |
| 1 | Ornate Bronze Lockbox, Battered Junkbox, Small Locked Chest, Tazan's Satchel |
| 25 | Heavy Bronze Lockbox |
| 70 | Iron Lockbox, Worn Junkbox, Sturdy Locked Chest |
| 125 | Strong Iron Lockbox |
| 175 | Steel Lockbox, Sturdy Junkbox, Ironbound Locked Chest |
| 225 | Reinforced Steel Lockbox, Mithril Lockbox, Thorium Lockbox, Eternium Lockbox |
| 250 | Heavy Junkbox, Reinforced Locked Chest |
| 275 | Thaurissan Family Jewels |

## Offer lockpicking

While on duty, you appear at the top of **Available Rogues** as **You**, even before searching or without a box. Your row shows the same two skill values as other rogues.

The finder compares the lock requirement with your **Effective Skill Level**. At **270** trained skill, your effective level is **275**, enough for all 19 supported containers. With +5 from Dark Leather Gloves, your trained skill stays **270** and your effective level rises to **280**.

Open `/mclock` and click **Go on duty** outside combat. If the channel is joining, click again once ready. Closing the window keeps you available. Choose **Accept** or **Decline** when a request arrives. Click **Go off duty** to stop sharing. Reloading also ends duty.

Whispers work with the standard World of Warcraft: Forever chat window. To invite someone who whispers you, right-click their name in the chat message and choose the group invitation option in the game's player menu.

Each click on **Search this zone** sends an addon query and a short chat message with the map and item IDs to McAwesomeLocks. If nobody replies within three seconds, the finder tries private addon whispers to channel members when the roster is available. Check the status at the bottom of the finder if the list stays empty.

Search results stay visible for 30 seconds. During that time, moving rogues update their gold dots about every three seconds. Going off duty removes the rogue's row and dot immediately. Click **Search this zone** again for a fresh list.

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
