"""Cold Case: The Blackwood Ridge Disappearance.
Vertical Reel 9:16 layout on the dark cork evidence wall ('wall').
"""
from engine import BigText, Card, Film, PaperDoc, PenMark, Stamp, StringLine

RED = (180, 24, 20)
YELLOW = (220, 180, 40)
WHITE = (245, 245, 240)

def build_film(doc):
    L, E, W = doc.L, doc.E, doc.W
    film = Film(doc.duration, fps=30, look="wall")

    # Item 1: Top Case Header
    film.add(BigText("COLD CASE · 1984", 0, -3200, 520, L(1) - 0.1, rgb=WHITE, shadow=True, grunge=True, type_on=0.5))
    film.add(PenMark("underline", 0, -3000, 3200, 40, t_in=W(1, "Marcus") - 0.1, dur=0.5, width=24, rgb=RED))

    # Item 1: Case Dossier Document (Centered slightly left)
    dossier = PaperDoc(-80, -1650, 2200, 2400, rot=-1.5, t_in=L(1) + 0.1,
                       header=[("SHERIFF'S DEPARTMENT", 100, "cond"), ("MISSING PERSON · FILE #84-1114", 48, "mono")],
                       sentence="Subject Marcus Vance, age 22, last seen at Blackwood Ridge trail head.",
                       sentence_size=58)
    film.add(dossier)
    film.add(Stamp("MISSING", -80, -1950, size=160, rot=-12.0, t_in=W(1, "trace") - 0.1, rgb=RED))

    # Item 2: Search Report & Compass Card
    card_search = Card(60, -150, 2300, 1500, t_in=L(2) - 0.1, rot=1.5,
                       title="SEARCH RADIUS · 60 SQ MILES",
                       lines=["Ground teams deployed with K-9 units.",
                              "Recovered: Abandoned brass compass.",
                              "No clothing or campsite located."],
                       accent=RED, title_size=130, body_size=82)
    film.add(card_search)
    film.add(Stamp("ABANDONED", 60, 180, size=150, rot=7.0, t_in=W(2, "compass") - 0.1, rgb=YELLOW))

    # Red yarn from Dossier to Search Report
    film.add(StringLine((-80, -850), (60, -700), t_in=L(2) + 0.2, dur=0.7, sag=0.08, width=10, persist=True))

    # Item 3: Buried Lockbox Card
    card_box = Card(-60, 1450, 2300, 1500, t_in=L(3) - 0.1, rot=-1.2,
                    title="EXHIBIT A · BURIED LOCKBOX",
                    lines=["Discovered: Three feet beneath soil.",
                           "Heavy-gauge steel ammunition container.",
                           "Sealed with waterproofing compound."],
                    accent=YELLOW, title_size=130, body_size=82)
    film.add(card_box)
    film.add(Stamp("EVIDENCE", -60, 1800, size=150, rot=-5.0, t_in=W(3, "soil") - 0.1, rgb=RED))

    # Red yarn from Search Report to Lockbox
    film.add(StringLine((60, 450), (-60, 900), t_in=L(3) + 0.2, dur=0.7, sag=0.06, width=10, persist=True))

    # Item 4: Micro-Cassette & Note Document
    doc_note = PaperDoc(80, 3000, 2200, 2200, rot=2.0, t_in=L(4) - 0.1,
                        header=[("PHYSICAL EVIDENCE", 100, "cond"), ("MICRO-CASSETTE TAPE · ID #04", 48, "mono")],
                        sentence="Handwritten label on shell: Do not look behind you.",
                        sentence_size=58)
    film.add(doc_note)
    film.add(Stamp("CONFIDENTIAL", 80, 2750, size=160, rot=10.0, t_in=W(4, "behind") - 0.1, rgb=RED))

    # Red yarn from Lockbox to Tape
    film.add(StringLine((-60, 2050), (80, 2250), t_in=L(4) + 0.2, dur=0.7, sag=0.09, width=10, persist=True))

    # Item 5: Forensic Clue Box
    film.add(PenMark("box", 80, 3400, 1900, 420, t_in=W(5, "whispering") - 0.1, dur=0.6, width=18, rgb=RED))

    # Item 6: Final Title & Unsolved Stamp
    film.add(BigText("COLD CASE FILES", 0, 4400, 480, L(6) - 0.1, rgb=WHITE, shadow=True, grunge=True, type_on=0.5))
    film.add(Stamp("UNSOLVED", 0, 4850, size=210, rot=-6.0, t_in=W(6, "officially") - 0.1, rgb=RED))

    # Red yarn from Tape to Cold Case conclusion
    film.add(StringLine((80, 3600), (0, 4200), t_in=L(6) + 0.1, dur=0.6, sag=0.07, width=10, persist=True))

    # Vertical Camera Choreography (moving down the board):
    # Beat 1: Top case header and missing person dossier
    film.shot(0.0, 0, -3100, 0.95)
    film.shot(E(1) + 0.3, -80, -1650, 0.88, rot=-1.0)

    # Beat 2: Glide down to Search Radius & Compass
    film.shot(L(2) + 0.3, 60, -150, 0.90, rot=1.0)
    film.shot(E(2) - 0.1, 60, -100, 0.85, rot=0.5)

    # Beat 3: Glide down to Buried Lockbox
    film.shot(L(3) + 0.3, -60, 1450, 0.90, rot=-1.0)
    film.shot(E(3) - 0.1, -60, 1500, 0.85, rot=-0.5)

    # Beat 4: Glide down to Micro-Cassette Evidence
    film.shot(L(4) + 0.3, 80, 3000, 0.90, rot=1.5)
    film.shot(E(4) - 0.1, 80, 3050, 0.85, rot=1.0)

    # Beat 5: Zoom tight on Forensic Clue
    film.shot(L(5) + 0.3, 80, 3350, 0.95, rot=0.5)
    film.shot(E(5) - 0.1, 80, 3400, 0.90, rot=0.0)

    # Beat 6: Dramatic vertical pull-back revealing the whole vertical evidence wall
    film.shot(L(6) + 0.4, 0, 4550, 0.85, rot=-0.5)
    film.shot(film.duration, 0, 1000, 0.32, radius=18000, strength=0.15)

    return film
