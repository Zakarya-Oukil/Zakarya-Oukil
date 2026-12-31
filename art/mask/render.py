"""My half mask in polished metal, worn on my own portrait:   blender -b --factory-startup -P render.py -- OUT.png [WIDTH] [SAMPLES] [PHOTOS]

scene.json is the geometry of zakaryaoukil.com: the mask, and the modelled head, body and glasses the photo is laid over. The photo keeps the light it was taken in;
what is added is what the mask does to it: its shadow, and two lamps from behind, red on one side and blue on the other.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ARG = sys.argv[sys.argv.index("--") + 1:]
OUT, WIDTH, SAMPLES = ARG[0], int(ARG[1]) if len(ARG) > 1 else 600, int(ARG[2]) if len(ARG) > 2 else 64
PHOTOS = Path(ARG[3]) if len(ARG) > 3 else HERE
K = .01  # a pixel of the photo is a centimetre
data = json.loads((HERE / "scene.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def material(name, **v):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    for k, x in v.items():
        b.inputs[k.replace("_", " ")].default_value = (*x, 1) if isinstance(x, tuple) and len(x) == 3 else x
    return m


def brushed(m, amount=.05, stretch=(1, 14, 1), size=9):
    """Polished by hand: the shine is not the same everywhere."""
    t = m.node_tree
    b, n = t.nodes["Principled BSDF"], t.nodes.new("ShaderNodeTexNoise")
    c, mp, add = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeMapping"), t.nodes.new("ShaderNodeMath")
    mp.inputs["Scale"].default_value = stretch
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = size, 6
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value, add.inputs[2].default_value = amount, b.inputs["Roughness"].default_value - amount / 2
    t.links.new(c.outputs["Object"], mp.inputs["Vector"])
    t.links.new(mp.outputs["Vector"], n.inputs["Vector"])
    t.links.new(n.outputs["Fac"], add.inputs[0])
    t.links.new(add.outputs["Value"], b.inputs["Roughness"])
    return m


ICE, PALE = (.05, .42, 1), (.22, .72, 1)
MATS = [material("seal", Base_Color=(.012, .013, .016), Roughness=.45, Coat_Weight=.3),
        brushed(material("body", Base_Color=(.42, .46, .53), Metallic=1.0, Roughness=.15, Coat_Weight=.6, Coat_Roughness=.03)),
        brushed(material("keel", Base_Color=(.20, .22, .26), Metallic=1.0, Roughness=.18, Coat_Weight=.5, Coat_Roughness=.05)),
        material("pit", Base_Color=(.002, .002, .003), Roughness=.5),
        material("ice", Base_Color=(0, 0, 0), Emission_Color=ICE, Emission_Strength=2.6),
        brushed(material("steel", Base_Color=(.80, .84, .90), Metallic=1.0, Roughness=.12, Coat_Weight=.3), .04, (6, 6, 6)),
        material("dark", Base_Color=(.004, .005, .007), Roughness=.12, Coat_Weight=1.0),
        material("pale", Base_Color=(0, 0, 0), Emission_Color=PALE, Emission_Strength=1.7),
        material("ice2", Base_Color=(0, 0, 0), Emission_Color=ICE, Emission_Strength=3.4),
        material("pale2", Base_Color=(0, 0, 0), Emission_Color=PALE, Emission_Strength=2.0)]


def mesh(name, p, faces, mat, smooth=38, uv=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(p[i] * K, p[i + 1] * K, p[i + 2] * K) for i in range(0, len(p), 3)], [], faces)
    me.materials.append(mat)
    if uv:
        layer = me.uv_layers.new()
        for loop in me.loops:
            layer.data[loop.index].uv = uv[loop.vertex_index * 2:loop.vertex_index * 2 + 2]
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    if not uv:
        bpy.ops.mesh.remove_doubles(threshold=.0004)
        bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(smooth)) if not uv else bpy.ops.object.shade_smooth()
    o.select_set(False)
    return o


for k, mat in enumerate(MATS):  # everything of one material is one object
    p, faces = [], []
    for m in data["meshes"]:
        if m["m"] == k:
            first, i = len(p) // 3, m["i"]
            faces += [tuple(v + first for v in i[j:j + 3]) for j in range(0, len(i), 3)]
            p += m["p"]
    mesh(mat.name, p, faces, mat)
print("built", flush=True)


def photo(name, glow):
    """The layer as it was photographed, darker where something is close in front of it, and open to the two lamps."""
    m = material(name, Roughness=.52, Specular_IOR_Level=.25)
    t = m.node_tree
    b, img = t.nodes["Principled BSDF"], t.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(str(PHOTOS / f"{name}.png"))
    img.extension = "CLIP"
    t.links.new(img.outputs["Color"], b.inputs["Base Color"])
    ao, mul = t.nodes.new("ShaderNodeAmbientOcclusion"), t.nodes.new("ShaderNodeMath")
    ao.inputs["Distance"].default_value, ao.samples = .42, 24
    mul.operation, mul.inputs[1].default_value = "MULTIPLY", glow
    pw = t.nodes.new("ShaderNodeMath")
    pw.operation, pw.inputs[1].default_value = "POWER", 1.9
    t.links.new(ao.outputs["AO"], pw.inputs[0])
    t.links.new(pw.outputs["Value"], mul.inputs[0])
    t.links.new(img.outputs["Color"], b.inputs["Emission Color"])
    t.links.new(mul.outputs["Value"], b.inputs["Emission Strength"])
    if name == "glasses":  # only the frame; the lenses are clear
        ramp = t.nodes.new("ShaderNodeMapRange")
        ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = .42, .62
        t.links.new(img.outputs["Alpha"], ramp.inputs["Value"])
        t.links.new(ramp.outputs["Result"], b.inputs["Alpha"])
    else:
        t.links.new(img.outputs["Alpha"], b.inputs["Alpha"])
    return m


for z, (name, glow) in enumerate((("body", .55), ("head", 1.16), ("glasses", .95))):
    g = data["layers"][name]
    mesh(name, g["p"], [tuple(g["i"][j:j + 3]) for j in range(0, len(g["i"]), 3)], photo(name, glow), uv=g["uv"]).visible_shadow = name != "glasses"  # they must not darken the eyes behind them


only = bpy.data.collections.new("mask")  # what the studio lamps shine on: the metal, and nothing of the photo
for o in sc.objects:
    if o.name not in data["layers"]:
        only.objects.link(o)


def lamp(name, at, to, size, watts, colour, metal=False):
    l = bpy.data.lights.new(name, "AREA")
    l.shape, l.size, l.size_y, l.energy, l.color = "RECTANGLE", size[0], size[1], watts, colour
    o = bpy.data.objects.new(name, l)
    sc.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    if metal:
        o.light_linking.receiver_collection = only


face, mask = (0, .5, .9), (0, .3, 1.2)
lamp("key", (-2.0, 4.6, 6.2), face, (3.0, 1.6), 70, (.86, .93, 1))
lamp("red", (-5.4, 1.6, -.6), (-.4, .4, .6), (1.0, 5.5), 520, (1, .045, .05))
lamp("red front", (-5.0, .2, 3.4), face, (.7, 4.5), 48, (1, .10, .10))
lamp("blue", (5.4, 1.6, -.6), (.4, .4, .6), (1.0, 5.5), 640, (.05, .40, 1))
lamp("blue front", (5.0, .2, 3.4), face, (.8, 4.8), 80, (.14, .50, 1))
# a studio for the metal alone: a long softbox above, a window to each side, a low one that draws the jaw
lamp("sky", (0, 5.2, 4.4), mask, (6.5, 1.3), 420, (.88, .94, 1), True)
lamp("window left", (-4.2, 1.9, 5.4), mask, (.55, 4.2), 210, (1, .42, .40), True)
lamp("window right", (4.2, 1.9, 5.4), mask, (.9, 4.6), 330, (.45, .72, 1), True)
lamp("floor", (.6, -4.4, 5.4), mask, (5.0, .8), 160, (.40, .66, 1), True)
lamp("front", (0, .9, 9.5), mask, (2.2, 4.2), 210, (.80, .90, 1), True)
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (.034, .044, .064, 1)

cam = bpy.data.cameras.new("cam")
o = bpy.data.objects.new("cam", cam)
sc.collection.objects.link(o)
sc.camera = o
o.location = (0, 1.10, 17)
cam.sensor_fit, cam.sensor_width, cam.lens = "HORIZONTAL", 36, 36 * 17 / 6
cam.shift_x, cam.shift_y = -21 / 600, (25 - 110) / 600
sc.render.engine = "CYCLES"
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "OPTIX"
    pr.get_devices()
    for d in pr.devices:
        d.use = d.type == "OPTIX"
    sc.cycles.device = "GPU"
except Exception as e:  # noqa: BLE001 - the processor can do it too
    print("on the processor:", e)
sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.transparent_max_bounces, sc.cycles.max_bounces = SAMPLES, True, 24, 8
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = WIDTH, round(WIDTH * 680 / 600)
sc.view_settings.view_transform = "Khronos PBR Neutral"
sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
sc.render.filepath = str(Path(OUT).resolve())
bpy.ops.render.render(write_still=True)
print("WROTE", OUT)
