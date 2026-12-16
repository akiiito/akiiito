"""
game/export_store_glb.py ― アニメの店（kb6_store）とレイ・シンを、ブラウザ用の glb に書き出す
  /tmp/bvenv/bin/python game/export_store_glb.py → game/kb_night/store.glb
  材質はアニメ用のノードから「描き方」（AN._derive＋SPEC）を読み、glTF の Principled にのせかえる。
  描き方の種類（solid/decal/emit/emit_tex/glass）は材質の extras["kind"] に入れて、ゲーム側で塗り方を変える。
"""
import os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import bpy
import s2_world as W, s3_toon as T, blk_hair as H
import anime6 as AN, kb6_store as ST
A = lambda n: os.path.join(HERE, "s3_assets", n)
sc = W.reset(4, res=(256, 256))
S = ST.build(A)
UNI = {"blazer": (0.22, 0.62, 0.38), "skirt": (0.16, 0.17, 0.22), "ribbon": (0.97, 0.97, 0.97)}
def recolor(root, cmap):
    for o in [root] + list(root.children_recursive):
        if o.type != "MESH": continue
        for m in o.data.materials:
            if not m: continue
            key = m.name.split("_")[-1]
            if key in cmap: AN.set_spec(m, base=cmap[key], shade=None)
rei, _ = T.girl("rei", (1.6, 3.25, 0), hair=(0.09, 0.09, 0.15), face="toki", ponytail=True, expr="cold"); recolor(rei, UNI)
rei.rotation_euler = (0, 0, 3.14159)
shin = T.boy("shin", (2.62, 3.3, 0), hair=(0.42, 0.27, 0.16), face="yota")[0]; recolor(shin, UNI); shin.rotation_euler = (0, 0, 3.14159)
AN.capture()
def principled(m, d):
    nt = m.node_tree if m.use_nodes else None
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs[0])
    kind = d.get("kind", "solid"); m["kind"] = kind
    b.inputs["Roughness"].default_value = 0.9
    if "shade" in d and d["shade"]: m["shade"] = list(d["shade"])
    img = d.get("tex")
    if isinstance(img, str): img = bpy.data.images.load(img, check_existing=True)
    if img is not None:
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img
        nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
        if kind == "decal": nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"]); m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    elif "base" in d:
        b.inputs["Base Color"].default_value = (*AN.lin(d["base"]), 1)
    if kind == "glass":
        b.inputs["Base Color"].default_value = (0.6, 0.7, 0.8, 1); b.inputs["Alpha"].default_value = 0.18
    if kind in ("emit", "emit_tex"): m["unlit"] = 1
for m in list(bpy.data.materials):
    if m.name == "ANIME_LINE": continue
    d = AN.SPEC.get(m.name) or AN._derive(m)
    principled(m, d)
for o in bpy.data.objects:                                               # ゲームでは要らないもの
    if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)
out = os.path.join(HERE, "game", "kb_night", "store.glb"); os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_apply=True, export_extras=True, export_image_format="AUTO",
                          export_yup=True, export_lights=False, export_cameras=False)
print("wrote", out, os.path.getsize(out) // 1024, "KB")
names = sorted({o.name for o in bpy.data.objects if o.type == "MESH"})
open(os.path.join(HERE, "game", "kb_night", "names.txt"), "w").write("\n".join(names))
