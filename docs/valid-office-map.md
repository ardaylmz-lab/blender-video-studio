# Valid office map

One reusable set for every Valid video: `studio/office_map.py`. Nobody is in it.
Plan with tags: `docs/valid_office_plan.png`. Machine-readable tags: `studio/data/valid_office_map.json`.

## Source and accuracy
Built from three phone videos of the office (`references/office/`: two at night, one daylight walkthrough of 23.6 s, 708 frames; contact sheets in `references/frames/office_walk/`).
No measurements were available, so every dimension is estimated by eye: expect about ±0.5 m on positions and room size. The layout order along each wall follows the video.
Wall art: the four framed prints are the real ones, cropped from Arda's close-up video frames (`studio/data/office_art/`, 450-500 px wide, some glare and a faint reflection of the person filming). The small dots print by the window has no usable close-up and is blank. Override any frame with `art={tag: image}`.
Not reproduced on purpose: whiteboard handwriting, desk clutter, people.
Not visible in the videos, so guessed or absent: the north-east corner behind the pods, the kitchen interior beyond the fridge, the room behind the glass door, exact ceiling height.

## Coordinates
Metres. Origin at the inside south-west corner. X runs east along the window wall, Y runs north along the long white brick wall, Z up.
Main room x 0–10, y 0–11.5. Entry lounge x 10–14, y 0–4.2. Ceiling 3.5 m. Desk tops at 0.74 m.

## Use in a film script
```python
from studio import office_map
OFFICE = office_map.build(art={"FRAME_TWA": "path/to/art.png"})   # builds the whole room, returns the tags
desk = OFFICE["DESK_C1"]                     # {"pos": [x, y, surface_z], "size": [...], "cams": [...]}
hero = character.winner(tuple(desk["pos"]))  # stand a character on that desk top
c = OFFICE["DESKS_C"]["cams"][0]             # a tested camera for that zone: pos, look, lens
```
Every zone has one to three suggested cameras; every desk has a low hero camera at desk height.
Render the plan and the zone views again with `projects/_office_map/render_map.py`.

## Tags

### Zones

| Tag | Position (x, y, z) m | What it is |
|---|---|---|
| `ENTRY` | 12.8, 3.4, 0 | Entry door (room 510), opens onto the Valid booth and the lounge windows |
| `LOUNGE` | 10.9, 1.7, 0 | Sling chair, marble coffee table, white spindle chair, bicycle, by the windows |
| `MEETING` | 6.3, 2.3, 0 | Round white meeting table with five dark chairs, next to the windows |
| `WINDOW_DESK` | 2.3, 1.3, 0 | Single desk under the windows in the south-west corner, two silver displays |
| `ARMCHAIRS` | 0.9, 3.0, 0 | Two tufted leather armchairs (black, navy) under the pair of frames, mic stand in front |
| `GALLERY_WALL` | 0.6, 6.6, 0 | Open stretch of white brick: pier, single frame, glass whiteboard |
| `DESKS_A` | 2.35, 9.4, 0 | Team cluster of four sit-stand desks with monitors in the north-west corner, TV on the brick wall behind |
| `KITCHEN` | 3.1, 11.2, 0 | Opening in the north wall to the kitchenette, fridge visible inside |
| `MIRROR_CORNER` | 8.7, 10.8, 0 | Leaning mirror, wooden blanket ladder and tan leather pouf beside the glass door |
| `DESKS_D` | 6.0, 10.1, 0 | Two empty desks pushed together under the main whiteboard |
| `DESKS_C` | 7.58, 6.4, 0 | Two clear white desks side by side, best empty hero surface: brick wall or TV wall as background |
| `TV_LOUNGE` | 8.2, 7.4, 0 | Grey sofa facing the sage wall: large TV, white sideboard, floor lamp, snack shelf |
| `PODS` | 9.35, 9.6, 0 | Two dark charcoal phone pods with glass doors against the east wall |
| `OVERVIEW` | 5.0, 5.75, 0 | Whole room |

### Desks

| Tag | Position (x, y, z) m | What it is |
|---|---|---|
| `DESK_WINDOW` | 2.3, 1.1, 0.74 | Desk top 1.5 x 0.75 m, user sits on the north side facing the window |
| `DESK_A1` | 1.6, 9.0, 0.74 | Team desk A1, 1.5 x 0.75 m, user faces N |
| `DESK_A2` | 3.1, 9.0, 0.74 | Team desk A2, 1.5 x 0.75 m, user faces N |
| `DESK_A3` | 1.6, 9.78, 0.74 | Team desk A3, 1.5 x 0.75 m, user faces S |
| `DESK_A4` | 3.1, 9.78, 0.74 | Team desk A4, 1.5 x 0.75 m, user faces S |
| `DESK_D1` | 6.0, 9.7, 0.74 | Empty desk D1 in front of the main whiteboard |
| `DESK_D2` | 6.0, 10.45, 0.74 | Empty desk D2 in front of the main whiteboard |
| `DESK_C1` | 7.2, 6.4, 0.74 | Empty desk C1 in the middle of the room, long side runs north-south |
| `DESK_C2` | 7.96, 6.4, 0.74 | Empty desk C2 in the middle of the room, long side runs north-south |

### Other surfaces

| Tag | Position (x, y, z) m | What it is |
|---|---|---|
| `COFFEE_TABLE` | 10.9, 2.0, 0.42 | Low round marble table top, 0.9 m across |
| `MEETING_TABLE` | 6.3, 2.3, 0.74 | Round table top, 1.3 m across |
| `SIDEBOARD` | 9.76, 6.3, 0.75 | White sideboard top under the TV, 1.6 x 0.42 m |

### Walls and boards

| Tag | Position (x, y, z) m | What it is |
|---|---|---|
| `FRAME_LOUNGE` | 9.25, 0.0, 1.75 | Framed print on the wall, faces N |
| `FRAME_DOTS` | 3.9, 0.0, 1.65 | Framed print on the wall, faces N |
| `FRAME_PAIR_L` | 0.0, 2.55, 1.75 | Framed print on the wall, faces E |
| `FRAME_PAIR_R` | 0.0, 3.3, 1.75 | Framed print on the wall, faces E |
| `FRAME_TWA` | 0.0, 5.9, 1.75 | Framed print on the wall, faces E |
| `GLASSBOARD` | 0.0, 7.4, 1.45 | Frameless glass whiteboard on the brick wall |
| `WHITEBOARD_MAIN` | 5.4, 11.5, 1.5 | Large whiteboard on the north wall |
| `GLASS_DOOR` | 7.75, 11.5, 1.05 | White door with a full glass lite in the north wall |

### Landmarks

| Tag | Position (x, y, z) m | What it is |
|---|---|---|
| `BOOTH_VALID` | 12.9, 1.15, 0 | White phone booth with the 'Valid.' header band |
| `COLUMN_1` | 5.2, 3.9, 0 | White column with fire extinguisher, between meeting table and desks |
| `COLUMN_2` | 5.2, 8.2, 0 | White column beside the sofa |
