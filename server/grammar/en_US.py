grammar: dict[str, list[str]] = {
    # ── Room descriptions ─────────────────────────────────────────────────────
    "room": ["#mood# #space#. #detail#"],
    "mood": [
        "Damp and cold,",
        "Dimly lit,",
        "Reeking of rot,",
        "Eerily silent,",
        "Shrouded in shadow,",
        "Thick with stale air,",
    ],
    "space": [
        "a low stone chamber lined with #wall#",
        "a vaulted hall with #ceiling# overhead",
        "a collapsed corridor opening onto #floor_feature#",
        "a narrow passage carved from raw rock",
        "a wide cavern dimly reflecting torchlight",
    ],
    "wall": [
        "rusted iron sconces",
        "faded battle murals",
        "chains bolted into the stone",
        "crude shelves of crumbling wood",
        "gouges left by something large",
    ],
    "ceiling": [
        "crumbling arches",
        "hanging stalactites",
        "blackened timber beams",
        "webs thick enough to block the light",
    ],
    "floor_feature": [
        "a shattered stone altar",
        "scattered bones and rusted armor",
        "a dry basin carved in the shape of a skull",
        "a ruined iron door hanging from one hinge",
    ],
    "detail": [
        "#enemy_present#",
        "Silence presses in around you.",
        "#atmosphere#",
        "You hear something shift in the dark.",
        "A faint draft carries the smell of blood.",
    ],
    "enemy_present": [
        "A #enemy# lurks near the far wall.",
        "Two #enemy#s block the exit.",
        "Three #enemy#s rise from the shadows.",
        "A #enemy# turns to face you.",
    ],
    "enemy": [
        "skeleton", "goblin", "giant rat", "dark cultist",
        "wraith", "zombie", "orc scout", "kobold",
    ],
    "atmosphere": [
        "Somewhere, water drips steadily.",
        "The air smells faintly of sulfur.",
        "Torchlight flickers from an unseen source.",
        "The walls are slick with moisture.",
    ],
    # ── Combat ───────────────────────────────────────────────────────────────
    "combat_hit": [
        "Your strike finds its mark. #damage_flavor#",
        "You connect cleanly. #damage_flavor#",
        "A solid blow. #damage_flavor#",
    ],
    "combat_miss": [
        "Your attack glances off harmlessly.",
        "The enemy sidesteps your strike.",
        "You swing wide — the blow lands on air.",
        "A near miss. The enemy barely flinches.",
    ],
    "damage_flavor": [
        "The enemy staggers.",
        "Blood appears where none was before.",
        "Bone cracks under the impact.",
        "The creature recoils.",
    ],
    # ── Loot ─────────────────────────────────────────────────────────────────
    "loot_found": [
        "You find #loot_item# among the debris.",
        "Beneath the dust: #loot_item#.",
        "Half-hidden in the rubble — #loot_item#.",
    ],
    "loot_item": [
        "a cracked health potion",
        "a scroll of uncertain origin",
        "a handful of gold coins",
        "a rusted dagger still sharp at the edge",
        "a tarnished ring",
    ],
    # ── Rest ─────────────────────────────────────────────────────────────────
    "rest": [
        "You press your back against the cold stone and close your eyes. The silence holds.",
        "A brief rest. Your breathing steadies.",
        "You sit among the ruins and let the pain subside.",
    ],
    # ── Floor transition ─────────────────────────────────────────────────────
    "floor_descend": [
        "You descend deeper. The air grows heavier.",
        "The stairs lead down into a darkness that swallows sound.",
        "Another level. The walls press closer here.",
    ],
}
