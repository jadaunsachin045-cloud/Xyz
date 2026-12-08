from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
import numpy as np
import imageio.v2 as imageio
import argparse, math, os, random

def pixel_voxel_look(image, pixel_size=8):
    """Create a chunky pixel-art look with subtle block shading."""
    w, h = image.size
    small = image.resize((max(1, w // pixel_size), max(1, h // pixel_size)), Image.Resampling.BILINEAR)
    pix = small.resize((w, h), Image.Resampling.NEAREST).convert("RGB")

    # Add gentle directional shading to make blocks feel dimensional.
    arr = np.asarray(pix).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    block_x = (xx % pixel_size) / max(1, pixel_size - 1)
    block_y = (yy % pixel_size) / max(1, pixel_size - 1)
    shade = 1.07 - 0.10 * block_x - 0.07 * block_y
    arr *= shade[..., None]
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    out = Image.fromarray(arr)

    # Fine grid lines emphasize the voxel/pixel surface.
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    line = (30, 12, 35, 32)
    for x in range(0, w, pixel_size):
        d.line((x, 0, x, h), fill=line, width=1)
    for y in range(0, h, pixel_size):
        d.line((0, y, w, y), fill=line, width=1)
    return Image.alpha_composite(out.convert("RGBA"), overlay)

def heart_points(cx, cy, size):
    pts = []
    for i in range(100):
        t = 2 * math.pi * i / 99
        x = 16 * math.sin(t)**3
        y = 13*math.cos(t) - 5*math.cos(2*t) - 2*math.cos(3*t) - math.cos(4*t)
        pts.append((cx + x * size / 18, cy - y * size / 18))
    return pts

def make_frame(base, frame_no, total, pixel_size, rng_seed):
    w, h = base.size
    t = frame_no / max(1, total - 1)

    # Slow cinematic zoom-in, then a tiny ease-out.
    zoom = 1.0 + 0.075 * (0.5 - 0.5 * math.cos(math.pi * t))
    nw, nh = int(w * zoom), int(h * zoom)
    zoomed = base.resize((nw, nh), Image.Resampling.LANCZOS)
    left = max(0, (nw - w) // 2)
    top = max(0, (nh - h) // 2)
    frame = zoomed.crop((left, top, left + w, top + h))

    # Warm pink cinematic glow.
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    pulse = 0.5 + 0.5 * math.sin(t * math.pi * 4)
    gd.ellipse((w*0.58, h*0.10, w*1.02, h*0.52),
               fill=(255, 70, 145, int(22 + 22*pulse)))
    glow = glow.filter(ImageFilter.GaussianBlur(max(8, w//35)))
    frame = Image.alpha_composite(frame, glow)

    # Floating pixel hearts, consistently seeded for a smooth loop.
    hearts = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hearts)
    for j in range(7):
        phase = (t + j / 7) % 1.0
        x = int(w * (0.70 + 0.22 * math.sin(j*2.1 + t*2.8)))
        y = int(h * (0.18 + phase * 0.70))
        size = max(10, int(min(w, h) * (0.018 + 0.008 * (j % 3))))
        alpha = int(150 * (0.55 + 0.45 * math.sin(math.pi * phase)))
        pts = heart_points(x, y, size)
        hd.polygon(pts, fill=(255, 42, 78, alpha))
        hd.line(pts, fill=(255, 190, 200, min(255, alpha+55)), width=max(1, size//9))
    hearts = hearts.filter(ImageFilter.GaussianBlur(0.35))
    frame = Image.alpha_composite(frame, hearts)

    # Subtle vignette for depth.
    yy, xx = np.mgrid[0:h, 0:w]
    dx = (xx - w/2) / (w/2)
    dy = (yy - h/2) / (h/2)
    vignette = np.clip(1 - 0.18*(dx*dx + dy*dy), 0.72, 1.0)
    arr = np.asarray(frame.convert("RGB")).astype(np.float32)
    arr *= vignette[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

def main():
    parser = argparse.ArgumentParser(description="Turn a photo into an animated 3D-pixel-style MP4.")
    parser.add_argument("--input", default="input_photo.jpg", help="Input photo path")
    parser.add_argument("--output", default="pixel_animation.mp4", help="Output MP4 path")
    parser.add_argument("--seconds", type=float, default=8, help="Video duration")
    parser.add_argument("--fps", type=int, default=24, help="Frames per second")
    parser.add_argument("--pixel-size", type=int, default=8, help="Pixel block size; larger = chunkier")
    parser.add_argument("--width", type=int, default=720, help="Output width")
    args = parser.parse_args()

    if not os.path.exists(args.input):
        raise SystemExit(f"Input photo not found: {args.input}")

    source = Image.open(args.input).convert("RGB")
    # Portrait-friendly 9:16 canvas, crop to fill.
    out_w = max(360, args.width)
    out_h = int(out_w * 16 / 9)
    ratio = max(out_w/source.width, out_h/source.height)
    resized = source.resize((int(source.width*ratio), int(source.height*ratio)), Image.Resampling.LANCZOS)
    x = (resized.width-out_w)//2
    y = (resized.height-out_h)//2
    source = resized.crop((x, y, x+out_w, y+out_h))

    base = pixel_voxel_look(source, max(3, args.pixel_size))
    total = max(1, int(args.seconds * args.fps))
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    writer = imageio.get_writer(args.output, fps=args.fps, codec="libx264",
                                quality=8, macro_block_size=16,
                                ffmpeg_params=["-pix_fmt", "yuv420p"])
    try:
        for i in range(total):
            frame = make_frame(base, i, total, args.pixel_size, 1234)
            writer.append_data(np.asarray(frame))
            if (i+1) % args.fps == 0:
                print(f"Rendered {i+1}/{total} frames")
    finally:
        writer.close()
    print(f"Done! Saved video: {args.output}")

if __name__ == "__main__":
    main()
