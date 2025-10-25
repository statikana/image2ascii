from functools import partial
import io
from math import ceil, floor
import os, subprocess
from PIL import Image, ImageFont, ImageDraw
import numpy as np
import cv2


FORMATS = ["png"]

def main() -> None:
    print("Supported Formats:", ", ".join(FORMATS))
    file = input("Enter file path, or blank to search for one:")


    if file:
        src = f"{file}.png"
    else:
        possible = list(filter(lambda f: any(f.endswith(fmt) for fmt in FORMATS), os.listdir("./")))
        if not possible:
            raise FileNotFoundError("No valid images found in the directory")
        src = possible[-1]
    
    original_im = Image.open(src)
    dim = original_im.height, original_im.width
    original_im.close()

    sens = float(input("Enter sesitivity (1-100, =30):") or 30)
    smooth = float(input("Enter smoothing (1-1000, =1):") or 1)
    options = [
        "magick",
        src,
        f"-canny {smooth}x{smooth}+{sens**.5}%+{sens}%",
        f"png:-"    
    ]

    result = subprocess.run(
        " ".join(options),
        stdout=subprocess.PIPE,
    )

    img = np.array(Image.open(io.BytesIO(result.stdout)).convert("1"), dtype=np.float32)

    bitmaps = {chr(i): char_bitmap(chr(i)) for i in range(32,127)}
    char_converter = partial(match_char, bitmaps=bitmaps)

    factor = float(input("Enter quality (Large sizes may make viewing difficult) (Any#, or empty for 1-1)") or dim[0])

    drow = floor(dim[0] / factor) or 1
    dcol = floor(dim[1] / factor * .8) or 1
    
    rows = list(better_range(0, dim[0], dim[0] / factor, drow))
    cols = list(better_range(0, dim[1], dim[1] / factor * .8, dcol))
    progress_bar(0, len(rows), length=30)
    with open("out.txt", "w") as f:
        for rown, row in enumerate(rows):
            if rown % 5 == 0:
                progress_bar(rown, len(rows), length=30)
            for col in cols:
                tile = img[row:row+drow, col:col+dcol]
                char = char_converter(tile)
                f.write(char)
            f.write("\n")

def better_range(start: float, stop: float, step: float, buff=0, do_round: bool = True):
    this = start
    while this < (stop - buff):
        if do_round:
            yield round(this)
        else:
            yield this
        this += step


def char_bitmap(char: str, size=(16,16)):
    font = ImageFont.truetype("DejaVuSansMono.ttf", size[1])
    img = Image.new("L", size, color=0)
    draw = ImageDraw.Draw(img)
    _, w, _, h = font.getbbox(char)
    draw.text(((size[0]-w)//2, (size[1]-h)//2), char, fill=255, font=font)
    return np.array(img) / 255.0

def match_char(tile: np.ndarray, bitmaps: dict[str, np.ndarray]) -> str:
    if np.sum(tile) == 0:
        return " "
    if np.all(tile == 1):
        return "@"
    try:
        tile = np.array(cv2.resize(tile, (16, 16), interpolation=cv2.INTER_LINEAR))
    except:
        print(tile)
        raise
    best_char, best_score = "", float("inf")

    for testchar, testarray in bitmaps.items():
        score = np.mean(np.abs(testarray - tile) ** 5)
        if score < best_score:
            best_char = testchar
            best_score = score

    return best_char


def progress_bar(iteration, total, prefix = '', suffix = '', decimals = 1, length = 100, fill = '█', printEnd = "\r") -> None:
    percent = ("{0:." + str(decimals) + "f}").format(100 * (iteration / float(total)))
    filledLength = int(length * iteration // total)
    bar = fill * filledLength + '-' * (length - filledLength)
    print(f'\r{prefix} |{bar}| {percent}% {suffix}', end = printEnd)
    # Print New Line on Complete
    if iteration == total: 
        print()

main()

