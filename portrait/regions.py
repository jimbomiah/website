"""Which part of the picture is which (hand-placed for this illustration)."""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import label, binary_opening
NAMES = ['hair', 'sky', 'skin', 'eye', 'mouth', 'pin']
def region_map(rgb):
    N = rgb.shape[0]
    R = Image.new('L', (N, N), 0); d = ImageDraw.Draw(R)
    d.polygon([(530,175),(640,150),(740,185),(800,290),(850,440),(860,560),(835,740),(800,805),(690,815),(680,1000),(395,1000),
               (365,740),(350,670),(255,610),(240,565),(300,540),(400,560),(430,440),(470,330),(515,250)], fill=2)
    for box in [(462,328,640,425),(728,325,842,398)]: d.ellipse(box, fill=3)
    d.polygon([(625,575),(700,520),(790,495),(825,530),(825,660),(790,700),(720,680),(650,625)], fill=4)
    d.polygon([(105,252),(267,352),(108,437)], fill=5)
    reg = np.array(R)
    blue = rgb[..., 2] > rgb[..., 0] + .08
    # Bare paper counts as sky too, but only where it reaches the picture's edge; highlights in the hair do not.
    lab, n = label(binary_opening(blue | (rgb.min(2) > .84), iterations=1) & (reg == 0))
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    reg[(blue | np.isin(lab, edge[edge > 0])) & (reg == 0)] = 1
    return reg
