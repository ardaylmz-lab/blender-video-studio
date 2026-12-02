"""Role-based materials. Colours are sRGB hex -> linear. Textures are box-projected in object space at true scale."""
import os
import bpy
from .core import ROOT


def hex_lin(h):
    h = h.lstrip("#")
    def c(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(c(int(h[i:i + 2], 16)) for i in (0, 2, 4)) + (1.0,)


def _bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def principled(name, color, rough=0.5, metallic=0.0, coat=0.0, coat_rough=0.05, emission=None, emission_strength=0.0,
               rough_var=0.0, var_scale=40.0, sheen=0.0):
    """Flat-colour PBR. rough_var adds procedural roughness variation so surfaces never read as uniform plastic."""
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    b = _bsdf(m)
    b.inputs["Base Color"].default_value = hex_lin(color) if isinstance(color, str) else color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = coat_rough
    b.inputs["Sheen Weight"].default_value = sheen
    if emission is not None:
        b.inputs["Emission Color"].default_value = hex_lin(emission) if isinstance(emission, str) else emission
        b.inputs["Emission Strength"].default_value = emission_strength
    if rough_var > 0:
        nt = m.node_tree
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = var_scale
        noise.inputs["Detail"].default_value = 6
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.3
        mr.inputs["From Max"].default_value = 0.7
        mr.inputs["To Min"].default_value = max(0.0, rough - rough_var)
        mr.inputs["To Max"].default_value = min(1.0, rough + rough_var)
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    return m


def _img(path, colorspace):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def pbr_texture(name, asset_id, size_m=1.0, res="2k", rotation_z=0.0, tint=None, rough_mul=1.0, coat=0.0,
                normal_strength=1.0, value=1.0, saturation=1.0, wash=0.0, wash_color="#FFFFFF"):
    """PBR from a cached Poly Haven texture set, box-projected so it needs no UVs. size_m = real size of one tile."""
    d = os.path.join(ROOT, "assets_cache", "texture", asset_id)
    for f in (f"diff_{res}.jpg", f"rough_{res}.jpg", f"nor_gl_{res}.jpg"):
        if not os.path.exists(os.path.join(d, f)):
            raise FileNotFoundError(f"missing texture {asset_id}/{f}: run scripts/fetch_assets.py texture:{asset_id}:{res}")
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    nt = m.node_tree
    b = _bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    s = 1.0 / size_m
    mp.inputs["Scale"].default_value = (s, s, s)
    mp.inputs["Rotation"].default_value = (0, 0, rotation_z)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    def tex(file, cs):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = _img(os.path.join(d, file), cs)
        n.projection = "BOX"
        n.projection_blend = 0.15
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n

    diff = tex(f"diff_{res}.jpg", "sRGB")
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Value"].default_value = value
    hsv.inputs["Saturation"].default_value = saturation
    nt.links.new(diff.outputs["Color"], hsv.inputs["Color"])
    out = hsv.outputs["Color"]
    if wash > 0:   # lift dark detail toward a paint colour: painted brick, whitewashed wood
        wm = nt.nodes.new("ShaderNodeMix")
        wm.data_type = "RGBA"
        wm.inputs["Factor"].default_value = wash
        wm.inputs["B"].default_value = hex_lin(wash_color)
        nt.links.new(out, wm.inputs["A"])
        out = wm.outputs["Result"]
    if tint is not None:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs["B"].default_value = hex_lin(tint) if isinstance(tint, str) else tint
        nt.links.new(out, mix.inputs["A"])
        out = mix.outputs["Result"]
    nt.links.new(out, b.inputs["Base Color"])
    rough = tex(f"rough_{res}.jpg", "Non-Color")
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.use_clamp = True
    mul.inputs[1].default_value = rough_mul
    nt.links.new(rough.outputs["Color"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], b.inputs["Roughness"])
    nor = tex(f"nor_gl_{res}.jpg", "Non-Color")
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = normal_strength
    nt.links.new(nor.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.08
    return m


def screen_emissive(name, image_path, strength=1.6):
    """Display panel: image drives emission, black glossy glass underneath for glare."""
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    nt = m.node_tree
    b = _bsdf(m)
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = _img(image_path, "sRGB")
    t.extension = "EXTEND"
    b.inputs["Base Color"].default_value = (0.005, 0.005, 0.005, 1)
    b.inputs["Roughness"].default_value = 0.12
    nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = strength
    return m


def image_flat(name, image_path, rough=0.6):
    """Printed artwork: image drives base colour only (UV mapped)."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = _bsdf(m)
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = _img(image_path, "sRGB")
    t.extension = "EXTEND"
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    return m
