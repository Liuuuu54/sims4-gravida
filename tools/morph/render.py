"""Small software renderer for comparing body shapes as clay models."""
import numpy as np
from PIL import Image, ImageDraw

VIEWS = {'front': 0, 'three-quarter': 50, 'side': 90}


def render(mesh, positions, angle, size=(320, 360), y_range=(0.78, 1.38), center=0.06):
    scale = 2
    width, height = size[0] * scale, size[1] * scale
    turn = np.radians(angle)
    # The body faces +Z. Rotate around Y, then look along -Z.
    rotation = np.array([[np.cos(turn), 0, -np.sin(turn)], [0, 1, 0],
                         [np.sin(turn), 0, np.cos(turn)]])
    points = positions @ rotation.T
    corners = points[mesh.faces]
    normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    smooth = np.zeros_like(points)
    for corner in range(3):
        np.add.at(smooth, mesh.faces[:, corner], normals)
    smooth = mesh.average(smooth)
    smooth /= np.linalg.norm(smooth, axis=1, keepdims=True) + 1e-12
    shade = smooth[mesh.faces].mean(axis=1)
    light = np.array([-0.45, 0.45, 0.77])
    brightness = 0.32 + 0.68 * np.clip(shade @ light, 0, 1)
    zoom = height / (y_range[1] - y_range[0])
    screen = np.stack([width / 2 + (corners[:, :, 0] + center * np.sin(turn)) * zoom,
                       height - (corners[:, :, 1] - y_range[0]) * zoom], axis=2)
    image = Image.new('RGB', (width, height), (245, 246, 248))
    draw = ImageDraw.Draw(image)
    for face in np.argsort(corners[:, :, 2].mean(axis=1)):
        if normals[face, 2] <= 0:
            continue
        color = tuple(int(c * brightness[face]) for c in (208, 196, 188))
        draw.polygon([tuple(p) for p in screen[face]], fill=color, outline=color)
    return image.resize(size, Image.LANCZOS)


def sheet(mesh, shapes, path):
    """Write one row per labelled shape and one column per view."""
    columns = len(VIEWS)
    canvas = Image.new('RGB', (320 * columns, 384 * len(shapes)), 'white')
    draw = ImageDraw.Draw(canvas)
    for row, (label, positions) in enumerate(shapes):
        for column, (view, angle) in enumerate(VIEWS.items()):
            canvas.paste(render(mesh, positions, angle), (320 * column, 384 * row + 24))
            draw.text((320 * column + 8, 384 * row + 6), label + ' / ' + view, fill='black')
    canvas.save(path)
