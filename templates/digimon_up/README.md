# DIGIMON UP templates

The bot navigates purely by image matching, so it needs one cropped PNG per
button/screen listed in `config/digimon_up.yaml`. This folder starts empty on
purpose — crops must come from **your** emulator, at the **same resolution the
bot runs at** (1080x1920 portrait).

## How to capture

1. Start the emulator, install DIGIMON UP, play to the screen you need.
2. Take a raw screenshot over ADB (do NOT use the emulator's screenshot key —
   it may scale the image):

       adb exec-out screencap -p > screen.png

3. Open `screen.png` in any editor and crop **tightly** around the
   button/text/banner. Small distinctive crops (60–200 px on a side) match
   more reliably than big ones. Avoid areas with animation behind them.
4. Save as `<template_name>.png` in this folder, matching the names in the
   config.

## Needed templates

| File | What to crop |
|---|---|
| `title_tap_to_start.png` | "Tap to Start" text on the title screen |
| `btn_language_confirm.png` | confirm button on the language dialog |
| `btn_tos_agree.png` | agree/accept button on the ToS screen |
| `btn_info_confirm.png` | confirm on the customer info screen |
| `btn_skip.png` | the SKIP button shown during intro cutscenes |
| `partner_choice.png` | the card frame of the partner you'll always pick |
| `btn_confirm.png` | the generic yellow/blue confirm button |
| `tutorial_arrow.png` | the pulsing tutorial pointer/highlight |
| `btn_summon_menu.png` | the Summon button on the home screen |
| `banner_special_summon.png` | the Special Summon banner header |
| `btn_summon_x10.png` | the 10-pull button |
| `summon_result_marker.png` | any element unique to the result screen |
| `btn_menu.png` | the Menu button on the home screen |
| `btn_menu_other.png` | the "Other" tab/entry inside Menu |
| `btn_delete_account.png` | the Delete Account entry |
| `btn_delete_confirm.png` | first delete confirmation button |
| `btn_delete_confirm_final.png` | second confirmation, if the game asks twice |
| `btn_close.png` | generic X on news/event popups |
| `btn_ok.png` | generic OK on info dialogs |
| `target_featured_ssr.png` | the featured Digimon's card art or name on the summon **result** screen — this is your reroll target |

Tip: after your first manual reroll, you'll have every screen on hand — do one
full run by hand with `adb exec-out screencap -p > NN.png` at each screen, then
crop everything in one sitting.
