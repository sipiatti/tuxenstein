"""Pastel Antarctic penguin palette and layout constants."""
WIDTH, HEIGHT = 1280, 720
VIEW_HEIGHT = 592          # 3D viewport height above HUD
HUD_HEIGHT = HEIGHT - VIEW_HEIGHT  # 128 px HUD bar
FPS = 60

# Internal raycaster resolution (scaled to WIDTH x VIEW_HEIGHT)
RENDER_W = 320
RENDER_H = 148

# Tuxo family pastel palette
BG_TOP = (242, 249, 255)
BG_BOTTOM = (218, 236, 255)
TEXT = (58, 52, 98)
TEXT_SOFT = (112, 108, 152)
WHITE = (255, 255, 255)
CARD = (255, 255, 255)
CARD_BORDER = (205, 224, 246)
SHADOW = (176, 198, 228)
GOOD = (52, 174, 118)
WARN = (236, 86, 112)
GOLD = (244, 186, 52)
ICE_BLUE = (110, 184, 248)
DEEP_ICE = (42, 68, 104)

# HUD bar colors (cool pastel slate-ice)
HUD_BG = (232, 243, 255)
HUD_BORDER = (164, 196, 232)
HUD_WELL = (255, 255, 255)
HUD_WELL_BORDER = (188, 212, 238)

# Button colour pairs (face, shadow/edge)
BTN_PINK = ((255, 143, 171), (214, 92, 128))
BTN_BLUE = ((116, 185, 255), (66, 132, 214))
BTN_MINT = ((107, 214, 160), (52, 160, 110))
BTN_YELLOW = ((255, 209, 102), (222, 160, 40))
BTN_PURPLE = ((178, 145, 255), (128, 96, 214))
BTN_ORANGE = ((255, 170, 110), (222, 120, 60))
BTN_GREY = ((214, 206, 232), (170, 158, 200))

TITLE_COLORS = [
    (74, 154, 246),
    (112, 196, 238),
    (96, 204, 168),
    (158, 132, 244),
    (246, 128, 164),
    (244, 176, 82),
    (82, 168, 242),
]
