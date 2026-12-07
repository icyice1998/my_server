"""Origin of the Tommy gun: B9 whiteboard, native 9:16."""
from pen import RED, GRAY
from drawings import *

MUSIC = "bgm-cipher"


def author(S):
    hook, idea, lock, sales, outro = S

    # Hook: title, the gun, "too late"
    s = hook
    s.write("THE TOMMY GUN", 540, 330, 84, s.cue(0), align="center", speed=2600)
    s.draw(gun(100, 560, 1.52), s.cue(0, 0.9), speed=3600)
    s.write("built for WW1", 540, 1010, 66, s.cue(1), align="center", speed=2400)
    s.draw(clock(540, 1270, 140), s.cue(2), speed=3600)
    s.write("TOO LATE", 540, 1560, 96, s.cue(2, 0.6), align="center", color=RED, speed=2800)
    s.sfx.append(("tick", s.start + s.cue(2, 0.3)))

    # 1. The idea: Thompson and the trench broom
    s = idea
    num_badge(1, s, s.cue(0))
    s.write("1916", 540, 330, 96, s.cue(0, 0.3), align="center", speed=2400)
    s.draw(stick(270, 1030, 1.5, "point", hat="officer"), s.cue(1), speed=2600)
    s.write("John T. Thompson", 290, 1110, 50, s.cue(1, 1.2), align="center", speed=2600)
    s.draw(broom(700, 520, 1.25), s.cue(3), gid="broom", speed=2400)
    s.write("\"trench broom\"", 800, 470, 56, s.cue(3, 0.6), align="center", color=RED, speed=2800)
    s.draw(trench(1310, depth=170), s.cue(4), speed=3000)
    s.drag("broom", -230, 390, s.cue(5), dur=0.9)        # broom swept into the trench
    s.draw(arrow((260, 1540), (840, 1540), bend=-0.12), s.cue(5, 1.6), color=RED, speed=2200)

    # 2. The Blish lock and the 1918 prototype
    s = lock
    num_badge(2, s, s.cue(0))
    s.draw(gun(140, 470, 1.4), s.cue(0, 0.2), speed=3200)
    s.draw(gear(820, 900, 30), s.cue(0, 0.3), gid="lock", speed=2000)
    s.drag("lock", (140 + 230 * 1.4) - 820, (470 + 33 * 1.4) - 900, s.cue(1, -0.4), dur=0.9)  # lock into receiver
    s.write("Blish lock", 360, 840, 60, s.cue(1, 0.3), align="center", color=RED, speed=2600)
    s.draw(arrow((360, 780), (450, 555), bend=0.15, head=18), s.cue(1, 0.5), color=RED, speed=2400)
    s.draw(calendar(110, 1100, 320, 280), s.cue(3), speed=3000)
    s.write("1918", 270, 1310, 92, s.cue(4, -0.2), align="center", speed=2600)
    s.draw(rect(520, 1140, 450, 190), s.cue(5), color=RED, speed=3000)
    s.write("WAR OVER", 745, 1262, 64, s.cue(5, 0.2), align="center", color=RED, speed=3000)
    s.sfx.append(("bell", s.start + s.cue(5, 0.3)))

    # 3. Colt's 15,000 and who bought them
    s = sales
    num_badge(3, s, s.cue(0))
    s.draw(factory(90, 640, 1.3), s.cue(0, 0.2), speed=3000)
    s.write("COLT", 260, 560, 64, s.cue(0, 1.0), align="center", speed=2600)
    s.write("15,000", 790, 700, 104, s.cue(1), align="center", speed=2800)
    s.write("in 1921", 790, 820, 66, s.cue(1, 0.5), align="center", color=GRAY, speed=2800)
    s.draw(stick(190, 1560, 1.1, "shrug", hat="helmet", face="flat"), s.cue(2), speed=3200)
    s.draw(xmark(190, 1400, 140), s.cue(2, 0.7), color=RED, speed=2600)
    s.draw(stick(540, 1560, 1.1, "stand", hat="police", face="smile"), s.cue(3), speed=3400)
    s.draw(stick(880, 1560, 1.1, "stand", hat="fedora", face="flat", flip=True), s.cue(4), speed=3400)
    s.draw(circle(880, 1080, 56), s.cue(4, 1.0), speed=2400)
    s.write("$", 880, 1110, 64, s.cue(4, 1.0), align="center", speed=2400)

    # Outro: WWII
    s = outro
    s.write("WWII", 540, 500, 190, s.cue(0), align="center", speed=2800)
    s.draw(line((300, 560), (780, 560)), s.cue(0, 0.9), color=RED, speed=1800)
    s.draw(stick(400, 1480, 1.6, "hold", hat="helmet", face="smile"), s.cue(1), speed=3400)
    s.draw(gun(330, 1225, 0.62, drum=True), s.cue(1, 0.9), speed=3200)
    s.draw(arrow((660, 1520), (1000, 1520), bend=-0.1), s.cue(1, 1.4), color=RED, speed=2200)
