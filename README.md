# 3D Pixel Photo Animation

This project turns a still photo into a vertical MP4 with a chunky pixel/voxel look,
slow cinematic zoom, warm glow, floating pixel hearts, and subtle depth shading.

## Run locally

1. Install Python 3.10+.
2. Open a terminal in this folder.
3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Create the video:

   ```bash
   python app.py
   ```

The default input is `input_photo.jpg` and the output is `pixel_animation.mp4`.

## Use another photo

Replace `input_photo.jpg`, or run:

```bash
python app.py --input my_photo.jpg --output my_video.mp4
```

## Customize

```bash
python app.py --seconds 10 --fps 24 --pixel-size 10 --width 720
```

- `--seconds`: video length
- `--fps`: frames per second
- `--pixel-size`: size of pixel blocks (larger looks chunkier)
- `--width`: output width; video is rendered in 9:16 portrait format

## Note

This is a stylized 2D pixel/voxel animation effect, not a fully rigged 3D character
animation. It preserves the source photo's composition while adding motion and effects.
