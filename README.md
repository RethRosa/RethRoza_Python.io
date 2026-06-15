# The Cursed LAB

A playable Python/Pygame prototype based on the Voss Mansion horror concept.

## Run

```powershell
python main.py
```

## Controls

- WASD or Arrow Keys: move
- Shift: run
- E: interact, or dismiss the current tutorial popup
- F: attack
- I: toggle inventory
- Up/Down while inventory is open: select item
- U or Enter while inventory is open: use selected item
- H: use a Medical Kit
- B: use a spare Battery
- Final Chamber: defeat the final enemy wave, then choose `1` to help Sam or `2` to complete the experiment
- V during the final choice: review Sam's Notes, Voss Journal, and Lab Journal
- E after choosing Sam: free Sam, then escort Sam to the front gate
- E after choosing the experiment: perform each experiment step at the machine
- Space or Enter: advance dialogue
- R: restart after an ending or death

## Asset Slots

The game currently uses procedural placeholder visuals and gracefully skips missing audio. You can add files later:

- `assets/images/` for room backgrounds, characters, and item art
- `assets/images/alex.png` for Dr. Alex Mercer
- `assets/images/sam.png` for Sam
- `assets/images/dr_voss.png` for Dr. Voss
- `assets/sounds/music/exploration.ogg`
- `assets/sounds/music/chase.ogg`
- `assets/sounds/music/good_ending.ogg`
- `assets/sounds/music/bad_ending.ogg`
- `assets/sounds/sfx/item_pickup.wav`
- `assets/sounds/sfx/door_open.wav`
- `assets/sounds/sfx/door_locked.wav`
- `assets/sounds/sfx/enemy_attack.wav`
- `assets/sounds/sfx/ghost_whisper.wav`
- `assets/sounds/sfx/flashlight_flicker.wav`
- `assets/sounds/sfx/notification.wav`
- `assets/sounds/sfx/warning.wav`
- `assets/sounds/sfx/heartbeat.wav`

## Structure

- `src/game.py` - main loop, HUD, interactions, endings
- `src/tutorial.py` - queued tutorial popup system
- `src/player.py` - movement, collision, HP, flashlight state
- `src/enemy.py` - reusable enemies, HP, drops, chase/patrol/boss behavior
- `src/inventory.py` - item and inventory classes
- `src/level.py` - room layout, doors, pickups, enemies
- `src/audio_manager.py` - music and sound effect hooks
- `src/settings.py` - shared constants

## Balance Notes

- Flashlight starts with a larger charge and drains much more slowly.
- Enemies attack on cooldown instead of damaging every frame.
- Alex has brief invincibility after taking damage.
- Later levels include extra healing/battery pickups so the final rooms are beatable without perfect play.
# RethRoza_Python.io
