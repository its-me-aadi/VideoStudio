"""One story = one file. Copy this to add a new Short.
Run: python run.py mythology poseidon

Scene tuple order is explained in studio/frames.py.
"""

TITLE = "Poseidon vs Athena: The Contest for Athens"

DESCRIPTION = """Poseidon, the Greek god of the oceans, challenged Athena for the city that would become Athens.

On a bare hill, each god offered one gift. Poseidon struck the rock and raised a salt spring. Athena planted an olive tree.

The people chose Athena. Poseidon answered with a flood, but the open sea remained his forever.

Discover the contest between Poseidon and Athena.

#Poseidon #Athena #GreekMythology #Athens #OlympianGods #Mythology #MythStories"""

TAGS = [
    "poseidon",
    "athena",
    "greek mythology",
    "athens",
    "trident",
    "olympian gods",
    "ocean god",
    "mythology",
    "myth stories",
]

# Scene tuple:
# (narration, sky_top, sky_bottom, sun, sea, tower,
#  figure, big_wings, feathers)

SCENES = [
    # 1. Opening hook
    ("Poseidon, god of the oceans, challenged Athena once.",
     (6, 18, 48), (18, 62, 108), (540, 380, 150), False, False, (540, 900, 0), False, False),

    # 2. Palace under the waves
    ("Under the waves, his palace ruled the storms.",
     (8, 36, 72), (16, 78, 112), (540, 460, 110), False, True, (540, 900, 0), False, False),

    # 3. The trident
    ("His trident could split the earth apart.",
     (8, 22, 52), (28, 64, 102), (540, 700, 170), False, False, (540, 900, 0), False, False),

    # 4. The gods gather
    ("The gods gathered on a bare hill.",
     (62, 108, 158), (176, 148, 96), (800, 280, 100), False, False, None, False, False),

    # 5. One gift each
    ("Each god had to offer one gift.",
     (48, 72, 128), (168, 132, 78), (540, 340, 120), False, False, None, False, True),

    # 6. The salt spring
    ("He struck the rock, and salt water burst free.",
     (12, 28, 58), (36, 78, 112), None, True, False, (340, 900, 0), False, False),

    # 7. Athena's olive
    ("Athena planted an olive tree there.",
     (42, 88, 72), (168, 150, 78), (720, 300, 110), False, False, None, False, False),

    # 8. Athens chooses Athena
    ("They chose her and named it Athens.",
     (36, 58, 118), (176, 128, 68), (540, 300, 120), False, False, None, False, False),

    # 9. The flood
    ("Poseidon flooded the fields of Attica.",
     (12, 24, 48), (28, 52, 72), None, True, False, (540, 820, 0), True, False),

    # 10. Waves over the hills
    ("Huge waves climbed the hills for him.",
     (8, 16, 40), (18, 48, 82), None, True, False, (280, 860, 0), True, False),

    # 11. The olive still stands
    ("The flood fell, but the olive still stood.",
     (36, 64, 88), (132, 124, 86), (700, 620, 150), True, False, None, False, False),

    # 12. The open sea
    ("The open sea remained his kingdom.",
     (8, 36, 78), (16, 86, 128), (540, 420, 140), True, False, (540, 880, 0), False, False),

    # 13. Sailors
    ("Sailors learned to fear his anger.",
     (8, 14, 36), (22, 40, 68), None, True, False, (300, 780, 0), True, True),

    # 14. Ending
    ("Athens was Athena's, the sea Poseidon's.",
     (8, 20, 52), (42, 74, 118), (540, 520, 180), True, False, (540, 860, 0), False, True),
]
