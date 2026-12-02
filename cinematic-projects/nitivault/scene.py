"""NitiVault: Chanakya Niti - The 4 Silent Laws of Power.
Vertical 9:16 Reel on the 'slate' look.
"""
from engine import BigText, Card, Film, PaperDoc, PenMark, Route, Stamp

GOLD = (212, 175, 55)
CRIMSON = (168, 26, 22)
WHITE = (245, 245, 245)

def build_film(doc):
    L, E, W = doc.L, doc.E, doc.W
    film = Film(doc.duration, fps=30, look="slate")

    # Item 1: Top Title & Underline
    film.add(BigText("THE 4 SILENT LAWS", 0, -3200, 520, L(1) - 0.1, rgb=GOLD, shadow=True, grunge=True, type_on=0.5))
    film.add(PenMark("underline", 0, -3000, 3400, 40, t_in=W(1, "secret") - 0.1, dur=0.5, width=24, rgb=CRIMSON))

    # Item 2: Ancient Royal Decree Document
    decree = PaperDoc(-40, -1700, 2200, 2400, rot=-1.5, t_in=L(2) - 0.1, 
                      header=[("ARTHASHASTRA", 100, "cond"), ("CHRONICLES OF CHANAKYA · TREATISE ON STATECRAFT", 48, "mono")],
                      sentence="The supreme warrior strikes in complete silence before dawn.",
                      sentence_size=58)
    film.add(decree)
    film.add(Stamp("ARTHASHASTRA", -40, -2000, size=160, rot=-10.0, t_in=W(2, "adversary") - 0.1, rgb=CRIMSON))

    # Item 3: Law 1 - Silence / Concealed Intent
    card1 = Card(40, -200, 2300, 1500, t_in=L(3) - 0.1, rot=1.5,
                 title="LAW I · CONCEALED INTENT",
                 lines=["Never reveal intentions before execution.",
                        "Speak of tactical moves only in hindsight.",
                        "Silence prevents premature counter-measures."],
                 accent=CRIMSON, title_size=130, body_size=82)
    film.add(card1)
    film.add(Stamp("CONFIDENTIAL", 40, 100, size=150, rot=8.0, t_in=W(3, "completion") - 0.1, rgb=GOLD))

    # Connect Decree to Law 1
    film.add(Route((-40, -800), (40, -650), t_in=L(3) + 0.1, dur=0.5, bend=0.15, width=14, rgb=GOLD))

    # Item 4: Law 2 - Perception / The Serpent's Wrath
    card2 = Card(-40, 1400, 2300, 1500, t_in=L(4) - 0.1, rot=-1.2,
                 title="LAW II · PERCEIVED POWER",
                 lines=["Even a venom-less serpent must raise its hood.",
                        "The appearance of lethality deters conflict.",
                        "Deterrence is the cheapest shield of an empire."],
                 accent=GOLD, title_size=130, body_size=82)
    film.add(card2)
    film.add(Stamp("DETERRENCE", -40, 1700, size=150, rot=-6.0, t_in=W(4, "conflict") - 0.1, rgb=CRIMSON))

    # Connect Law 1 to Law 2
    film.add(Route((40, 600), (-40, 850), t_in=L(4) + 0.1, dur=0.5, bend=-0.15, width=14, rgb=CRIMSON))

    # Item 5: Law 3 - The Scrutiny of Allies
    card3 = Card(40, 3000, 2300, 1500, t_in=L(5) - 0.1, rot=1.8,
                 title="LAW III · STRATEGIC SCRUTINY",
                 lines=["Scrutinize every ally in times of adversity.",
                        "Test counselors in secrecy before trusting council.",
                        "Flattery conceals weakness; hardship reveals fidelity."],
                 accent=CRIMSON, title_size=130, body_size=82)
    film.add(card3)
    film.add(Stamp("VERIFIED", 40, 3300, size=150, rot=9.0, t_in=W(5, "distress") - 0.1, rgb=GOLD))

    # Connect Law 2 to Law 3
    film.add(Route((-40, 2200), (40, 2450), t_in=L(5) + 0.1, dur=0.5, bend=0.15, width=14, rgb=GOLD))

    # Item 6: Closing & Pull-Back to Full Board
    film.add(BigText("NITI VAULT", 0, 4400, 480, L(6) - 0.1, rgb=GOLD, shadow=True, grunge=True, type_on=0.5))
    film.add(PenMark("box", 0, 4400, 2600, 700, t_in=W(6, "vault") - 0.1, dur=0.6, width=18, rgb=CRIMSON))

    # Camera moves down the vertical wall:
    # Beat 1: On Title
    film.shot(0.0, 0, -3100, 0.95)
    film.shot(E(1) + 0.3, -40, -1700, 0.88, rot=-1.0)

    # Beat 2: Zoom to the ancient royal decree
    film.shot(L(2) + 0.3, -40, -1700, 0.90, rot=-1.0)
    film.shot(E(2) - 0.1, -40, -1650, 0.85, rot=-0.5)

    # Beat 3: Glide down to Law 1
    film.shot(L(3) + 0.3, 40, -200, 0.90, rot=1.0)
    film.shot(E(3) - 0.1, 40, -150, 0.85, rot=0.5)

    # Beat 4: Glide down to Law 2
    film.shot(L(4) + 0.3, -40, 1400, 0.90, rot=-1.0)
    film.shot(E(4) - 0.1, -40, 1450, 0.85, rot=-0.5)

    # Beat 5: Glide down to Law 3
    film.shot(L(5) + 0.3, 40, 3000, 0.90, rot=1.2)
    film.shot(E(5) - 0.1, 40, 3050, 0.85, rot=0.8)

    # Beat 6: Dramatic pull-back revealing the full vertical strategic board and NitiVault logo
    film.shot(L(6) + 0.4, 0, 4450, 0.85, rot=0.0)
    film.shot(film.duration, 0, 1000, 0.32, radius=18000, strength=0.15)

    return film
