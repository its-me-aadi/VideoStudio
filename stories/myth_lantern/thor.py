"""One story = one file. Copy this to add a new Short.
Run: python run.py mythology thor

Scene tuple order is explained in studio/frames.py.
"""

TITLE = "Thor vs The World Serpent: The Final Battle"

DESCRIPTION = """Thor, the mighty Norse god of thunder, was destined to face his greatest enemy: Jormungandr, the World Serpent.

A monster so enormous that it wrapped itself around the entire world. An ancient prophecy. A final battle that shook the heavens.

But even after Thor defeated the serpent, its deadly venom would claim a terrible price.

Discover the legendary battle of Thor and the World Serpent.

#Thor #NorseMythology #Jormungandr #WorldSerpent #Ragnarok #Mythology #MythStories"""

TAGS = [
    "thor",
    "norse mythology",
    "jormungandr",
    "world serpent",
    "ragnarok",
    "mjolnir",
    "norse gods",
    "mythology",
    "myth stories",
]

# Scene tuple:
# (narration, sky_top, sky_bottom, sun, sea, tower,
#  figure, big_wings, feathers)

SCENES = [
    # 1. Opening hook
    ("Thor, the god of thunder, was destined to face a monster that surrounded the world.",
     (8, 12, 35), (45, 65, 100), (540, 430, 170), False, False, (540, 900, 0), False, False),

    # 2. The mighty god of Asgard
    ("In the realm of Asgard lived Thor, the mightiest warrior among the gods.",
     (45, 55, 100), (155, 105, 95), (800, 320, 120), False, True, (540, 900, 0), False, False),

    # 3. Mjolnir
    ("In his hand he carried Mjolnir, a hammer powerful enough to summon storms.",
     (20, 30, 65), (85, 100, 135), (540, 650, 180), False, False, (540, 900, 0), False, False),

    # 4. The World Serpent
    ("But deep beneath the ocean lurked Jormungandr, the terrifying World Serpent.",
     (5, 20, 45), (20, 65, 85), None, True, False, None, False, False),

    # 5. The serpent around Midgard
    ("So enormous was the serpent that it coiled around Midgard, encircling the entire world.",
     (5, 20, 40), (25, 70, 85), None, True, False, None, False, False),

    # 6. The prophecy
    ("An ancient prophecy foretold that Thor and the serpent would meet again at Ragnarok.",
     (35, 10, 35), (115, 45, 55), (540, 450, 180), False, False, None, False, True),

    # 7. Thor prepares
    ("When the final battle approached, Thor marched toward his greatest challenge.",
     (15, 25, 55), (90, 85, 105), (540, 500, 140), False, False, (540, 900, 0), False, False),

    # 8. The stormy sea
    ("He ventured out across the stormy sea, searching for the creature beneath the waves.",
     (10, 20, 45), (30, 65, 95), None, True, False, (300, 950, 0), False, False),

    # 9. The serpent rises
    ("Suddenly, the ocean erupted as the World Serpent rose from the depths.",
     (5, 15, 35), (35, 65, 85), (800, 400, 140), True, False, None, False, False),

    # 10. Thor attacks
    ("Thor raised Mjolnir and unleashed a thunderous strike against the beast.",
     (10, 15, 45), (65, 75, 115), (540, 420, 190), True, False, (270, 950, 0), False, False),

    # 11. The final confrontation
    ("Lightning split the sky as god and serpent clashed in a battle of legends.",
     (8, 12, 35), (65, 45, 85), (540, 450, 200), False, False, (250, 950, 0), False, False),

    # 12. The serpent falls
    ("At last, Thor struck down Jormungandr, defeating the monster at the edge of the sea.",
     (15, 25, 55), (80, 95, 115), (720, 650, 170), True, False, (300, 900, 0), False, False),

    # 13. The deadly venom
    ("But the serpent's venom poisoned Thor. After taking nine steps, the god of thunder fell.",
     (20, 35, 40), (70, 80, 75), (540, 700, 150), False, False, (540, 900, 0), False, True),

    # 14. Ending
    ("Thor had defeated his greatest enemy, but even a god could not escape his fate. That was the price of Ragnarok.",
     (8, 12, 35), (65, 75, 115), (540, 550, 190), False, False, (540, 850, 0), False, True),
]
