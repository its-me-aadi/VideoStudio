"""One story = one file. Copy this to add a new Short.
Run: python run.py mythology medusa
Scene tuple order is explained in studio/frames.py.
"""
TITLE = "Medusa Was Never the Monster"

DESCRIPTION = """They called her a monster. But nobody tells you how Medusa became one.

A beautiful priestess, a cursed transformation, and a gaze that turned anyone to stone. Discover the tragic story of Medusa from Greek mythology.

Was Medusa really the villain?

#Mythology #GreekMythology #Medusa #Perseus #MythStories #Storytime"""

TAGS = ["mythology", "greek mythology", "medusa", "perseus", "myth stories", "storytime"]

SCENES = [
    ("They called her a monster. But Medusa was not born one.",
     (20, 15, 40), (100, 50, 90), (540, 420, 180), True, False, (540, 700, -10), False, False),

    ("She was once a beautiful priestess, serving the goddess Athena.",
     (40, 30, 70), (180, 130, 150), (540, 350, 130), False, True, None, False, False),

    ("But after a terrible incident inside Athena's temple, the goddess cursed her.",
     (80, 30, 50), (180, 80, 100), (540, 400, 180), True, False, (540, 700, 0), False, False),

    ("Her beautiful hair became living snakes. And anyone who looked into her eyes turned to stone.",
     (20, 20, 50), (100, 90, 130), (540, 430, 220), True, False, (540, 750, -15), False, False),

    ("Years later, the hero Perseus was sent to kill her. He used a polished shield to avoid her deadly gaze.",
     (30, 50, 90), (150, 170, 210), (540, 400, 180), False, False, None, True, False),

    ("He defeated Medusa while she slept. But from her blood, something extraordinary was born: Pegasus, the winged horse.",
     (100, 50, 90), (240, 170, 150), (540, 420, 220), True, False, (700, 850, 100), False, True),

    ("So tell me... was Medusa really the monster, or was she just another victim?",
     (20, 15, 40), (180, 120, 160), (540, 700, 150), True, False, None, False, False),
]