import os
import shutil
import subprocess
import sys

from AppKit import (
    NSBezierPath,
    NSBitmapImageFileTypePNG,
    NSBitmapImageRep,
    NSColor,
    NSDeviceRGBColorSpace,
    NSGradient,
    NSGraphicsContext,
    NSMakeRect,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
SIZE = 1024


def rgb(hex_value):
    r, g, b = (int(hex_value[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return NSColor.colorWithSRGBRed_green_blue_alpha_(r, g, b, 1.0)


def render():
    rep = NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(
        None, SIZE, SIZE, 8, 4, True, False, NSDeviceRGBColorSpace, 0, 0
    )
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.setCurrentContext_(NSGraphicsContext.graphicsContextWithBitmapImageRep_(rep))

    inset = 100
    body = NSMakeRect(inset, inset, SIZE - inset * 2, SIZE - inset * 2)
    shape = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(body, 185, 185)
    NSGradient.alloc().initWithStartingColor_endingColor_(rgb("FF9F43"), rgb("E8364F")).drawInBezierPath_angle_(shape, -90)

    white = NSColor.whiteColor()
    white.set()

    screen = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(NSMakeRect(292, 372, 420, 290), 36, 36)
    screen.setLineWidth_(46)
    screen.stroke()

    NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(NSMakeRect(222, 300, 580, 52), 26, 26).fill()

    for x1, y1, x2, y2 in ((712, 712, 770, 790), (752, 662, 842, 690), (652, 742, 660, 830)):
        line = NSBezierPath.bezierPath()
        line.moveToPoint_((x1, y1))
        line.lineToPoint_((x2, y2))
        line.setLineWidth_(34)
        line.setLineCapStyle_(1)
        line.stroke()

    NSGraphicsContext.restoreGraphicsState()
    return rep


def main():
    os.makedirs(ASSETS, exist_ok=True)
    png = os.path.join(ASSETS, "icon.png")
    render().representationUsingType_properties_(NSBitmapImageFileTypePNG, None).writeToFile_atomically_(png, True)

    iconset = os.path.join(ASSETS, "AppIcon.iconset")
    shutil.rmtree(iconset, ignore_errors=True)
    os.makedirs(iconset)
    for size in (16, 32, 128, 256, 512):
        for scale in (1, 2):
            name = f"icon_{size}x{size}{'@2x' if scale == 2 else ''}.png"
            subprocess.run(
                ["sips", "-z", str(size * scale), str(size * scale), png, "--out", os.path.join(iconset, name)],
                check=True,
                stdout=subprocess.DEVNULL,
            )
    subprocess.run(["iconutil", "-c", "icns", iconset, "-o", os.path.join(ASSETS, "AppIcon.icns")], check=True)
    shutil.rmtree(iconset)
    print("icons written to", ASSETS)


if __name__ == "__main__":
    sys.exit(main())
