from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw

from histoqc.SaveModule import binaryMask2Geojson


def rasterize(feature_collection, width, height, scale):
    """Draw the features at the size of the mask, each on its own, so that a hole only cuts into its own polygon."""
    drawn = np.zeros((height, width), dtype=bool)
    for feature in feature_collection["features"]:
        img = Image.new("1", (width, height))
        draw = ImageDraw.Draw(img)
        outer, *holes = [[(round(x / scale), round(y / scale)) for x, y in ring]
                         for ring in feature["geometry"]["coordinates"]]
        draw.polygon(outer, fill=1, outline=1)
        for hole in holes:
            # the ring of a hole runs on the mask pixels around it, so keep the outline
            draw.polygon(hole, fill=0, outline=1)
        drawn |= np.array(img)
    return drawn


def test_geojson_keeps_tissue_inside_holes():
    mask = np.zeros((80, 100), dtype=bool)
    mask[5:75, 5:95] = True     # tissue
    mask[15:65, 15:60] = False  # hole in it
    mask[25:55, 25:50] = True   # tissue in the hole
    mask[35:45, 32:42] = False  # hole in the inner tissue
    mask[15:30, 70:85] = False  # second hole
    slide = {"filename": "test.svs", "warnings": [], "os_handle": SimpleNamespace(dimensions=(1600, 1280))}

    geojson = binaryMask2Geojson(slide, mask)

    assert sorted(len(f["geometry"]["coordinates"]) for f in geojson["features"]) == [2, 3]
    np.testing.assert_array_equal(rasterize(geojson, 100, 80, scale=16), mask)
