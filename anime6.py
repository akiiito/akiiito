"""
anime6.py ― 第6話からのアニメ調パイプライン（EEVEE）
  工程：モデル化 → ベースカラー → テクスチャ → シェーディング → ライト
  シーンは今までどおり（W.mat / T.toon / imat / emat）で作り、最後に capture() → apply(stage) で
  全マテリアルを、その工程の見た目に組みかえる。工程ごとに同じ絵を描けるので、比較もできる。

  model  : 灰色のねんど（形だけ）
  base   : ベースカラーのベタ塗り（光なし）
  tex    : テクスチャをのせたベタ塗り（光なし）
  shade  : セル塗り（影3段・ふちの光・つや）＋輪郭線。ライトは白い仮ライト1灯
  light  : セル塗り＋本番のライト（蛍光灯・レジ画面・ふちの光・夜の青）。光のにじみは後処理
"""
import bpy, math
from mathutils import Matrix

STAGES = ["model", "base", "tex", "shade", "light"]
SPEC = {}                       # マテリアル名 → 描き方
NO_LINE = set()                 # 輪郭線をつけないオブジェクト名
DYN_SCALE = set()               # 大きさを動かすので、スケールを焼きこまないオブジェクト名


def lin(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c[:3])


def srgb(c):
    return tuple(12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055 for x in c[:3])


def set_spec(m, **k):
    """手で描き方を決める（base/shade は sRGB、tex は画像パス）"""
    s = SPEC.setdefault(m.name, {})
    s.update(k)
    return m


# ---------------------------------------------------------------- 元のノードから描き方を読みとる
def _derive(m):
    if not m.use_nodes or m.node_tree is None:
        return {"kind": "solid", "base": srgb(m.diffuse_color)}
    nt = m.node_tree; N = {n.type: n for n in nt.nodes}
    imgs = [n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image]
    if "BSDF_TRANSPARENT" in N and "BSDF_GLOSSY" in N:
        return {"kind": "glass"}
    if "BSDF_TRANSPARENT" in N and "EMISSION" in N and not imgs and any(n.type == "MATH" for n in nt.nodes):
        return {"kind": "fx"}
    if "VALTORGB" in N and "EMISSION" in N and not imgs:                  # T.toon（キャラの服・肌・髪）
        el = N["VALTORGB"].color_ramp.elements
        return {"kind": "solid", "base": srgb(el[-1].color), "shade": srgb(el[0].color)}
    if imgs and "EMISSION" in N and "BSDF_PRINCIPLED" not in N:           # 顔などのデカール／星空
        tr = "BSDF_TRANSPARENT" in N
        return {"kind": "decal" if tr else "emit_tex", "tex": imgs[0].image, "strength": N["EMISSION"].inputs[1].default_value}
    if "EMISSION" in N and "BSDF_PRINCIPLED" not in N:                    # 光る板
        e = N["EMISSION"]
        return {"kind": "emit", "base": srgb(e.inputs[0].default_value), "strength": e.inputs[1].default_value}
    if "BSDF_PRINCIPLED" in N:
        b = N["BSDF_PRINCIPLED"]
        tw = b.inputs["Transmission Weight"].default_value if "Transmission Weight" in b.inputs else 0.0
        if tw > 0.5:
            return {"kind": "glass"}
        d = {"kind": "solid", "base": srgb(b.inputs["Base Color"].default_value),
             "gloss": 0.35 if b.inputs["Metallic"].default_value > 0.5 else 0.0}
        if imgs:
            d["tex"] = imgs[0].image
            es = b.inputs["Emission Strength"].default_value
            if es > 0 and b.inputs["Emission Color"].is_linked: d["emit"] = es
        return d
    return {"kind": "solid", "base": (0.7, 0.7, 0.7)}


def capture():
    for m in bpy.data.materials:
        if m.name in ("ANIME_LINE",):
            continue
        d = _derive(m)
        d.update(SPEC.get(m.name, {}))
        SPEC[m.name] = d


# ---------------------------------------------------------------- ノード組み立て
class B:
    def __init__(self, m):
        m.use_nodes = True; self.nt = m.node_tree; self.nt.nodes.clear()
        self.out = self.nt.nodes.new("ShaderNodeOutputMaterial")

    def n(self, t, **inp):
        x = self.nt.nodes.new(t)
        for k, v in inp.items():
            x.inputs[k].default_value = v
        return x

    def L(self, a, b):
        self.nt.links.new(a, b)

    def rgb(self, c):
        x = self.n("ShaderNodeRGB"); x.outputs[0].default_value = (*c, 1); return x.outputs[0]

    def mix(self, mode, a, b, fac=1.0):
        x = self.nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = mode; x.clamp_result = False
        x.inputs["Factor"].default_value = fac
        for sock, v in ((x.inputs[6], a), (x.inputs[7], b)):
            if isinstance(v, tuple): sock.default_value = (*v, 1)
            else: self.L(v, sock)
        return x.outputs[2]

    def step(self, val, pos, lo=0.0, hi=1.0):
        r = self.n("ShaderNodeValToRGB"); r.color_ramp.interpolation = "CONSTANT"
        e = r.color_ramp.elements; e[0].position = 0.0; e[0].color = (lo, lo, lo, 1); e[1].position = pos; e[1].color = (hi, hi, hi, 1)
        self.L(val, r.inputs[0]); return r.outputs[0]

    def finish(self, col, alpha=None, strength=1.0):
        em = self.n("ShaderNodeEmission"); em.inputs[1].default_value = strength
        self.L(col, em.inputs[0]) if not isinstance(col, tuple) else None
        if isinstance(col, tuple): em.inputs[0].default_value = (*col, 1)
        sh = em.outputs[0]
        if alpha is not None:
            tr = self.n("ShaderNodeBsdfTransparent"); mx = self.n("ShaderNodeMixShader")
            self.L(alpha, mx.inputs[0]); self.L(tr.outputs[0], mx.inputs[1]); self.L(sh, mx.inputs[2]); sh = mx.outputs[0]
        self.L(sh, self.out.inputs["Surface"])


def _img(b, d):
    tx = b.n("ShaderNodeTexImage"); tx.image = d["tex"]
    if d["kind"] == "decal": tx.extension = "CLIP"
    return tx


def _mean(img):
    """テクスチャの平均色（ベースカラー工程で使う）"""
    try:
        px = img.pixels[:]
        n = len(px) // 4; st = max(1, n // 4000)
        r = g = bb = w = 0.0
        for i in range(0, n, st):
            a = px[i * 4 + 3]; r += px[i * 4] * a; g += px[i * 4 + 1] * a; bb += px[i * 4 + 2] * a; w += a
        return srgb((r / w, g / w, bb / w)) if w else (0.7, 0.7, 0.7)
    except Exception:
        return (0.7, 0.7, 0.7)


def build(m, stage):
    d = SPEC.get(m.name)
    if d is None or d["kind"] == "fx":
        return
    k = d["kind"]
    if k == "glass":
        b = B(m)
        if stage == "model":
            p = b.n("ShaderNodeBsdfPrincipled"); p.inputs["Base Color"].default_value = (0.8, 0.85, 0.9, 1); p.inputs["Alpha"].default_value = 0.25
            b.L(p.outputs[0], b.out.inputs[0])
        else:                                                 # ガラス：うすい水色＋ふちだけ白く
            lw = b.n("ShaderNodeLayerWeight", Blend=0.3); f = b.step(lw.outputs["Facing"], 0.8, 0.06, 0.35)
            tr = b.n("ShaderNodeBsdfTransparent"); em = b.n("ShaderNodeEmission"); em.inputs[0].default_value = (*lin((0.75, 0.9, 1.0)), 1)
            mx = b.n("ShaderNodeMixShader"); b.L(f, mx.inputs[0]); b.L(tr.outputs[0], mx.inputs[1]); b.L(em.outputs[0], mx.inputs[2])
            b.L(mx.outputs[0], b.out.inputs[0])
        _blend(m)
        return
    b = B(m)
    if stage == "model":
        if k == "decal":
            tr = b.n("ShaderNodeBsdfTransparent"); b.L(tr.outputs[0], b.out.inputs[0]); _blend(m); return
        p = b.n("ShaderNodeBsdfPrincipled"); p.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1); p.inputs["Roughness"].default_value = 0.55
        b.L(p.outputs[0], b.out.inputs[0]); return
    # ---- 色（ベース or テクスチャ）
    alpha = None
    if k in ("emit", "emit_tex"):
        if k == "emit_tex" and stage != "base":
            tx = _img(b, d); b.finish(tx.outputs[0], None, d.get("strength", 1.0))
        else:
            c = d.get("base") or (_mean(d["tex"]) if "tex" in d else (1, 1, 1))
            b.finish(lin(c), None, d.get("strength", 1.0) if stage != "base" else 1.0)
        return
    if k == "decal":
        if stage == "base":
            tr = b.n("ShaderNodeBsdfTransparent"); b.L(tr.outputs[0], b.out.inputs[0]); _blend(m); return
        tx = _img(b, d); col = tx.outputs[0]; alpha = tx.outputs[1]
        b.finish(col, alpha) if (stage == "tex" or d.get("flat")) else _cel(b, d, col, None, alpha, stage, decal=True)
        _blend(m); return
    if "tex" in d and stage != "base":
        tx = _img(b, d); col = tx.outputs[0]
        if d.get("alpha"): alpha = tx.outputs[1]
    else:
        col = b.rgb(lin(d["base"] if "tex" not in d else _mean(d["tex"])))
    if stage in ("base", "tex"):
        b.finish(col, alpha)
    else:
        _cel(b, d, col, d.get("shade"), alpha, stage)
    if alpha is not None: _blend(m)


def _cel(b, d, col, shade, alpha, stage, decal=False):
    """セル塗り：影2段＋明るい面＋ふちの光＋つや。光の色も少しだけ拾う"""
    df = b.n("ShaderNodeBsdfDiffuse"); df.inputs[0].default_value = (1, 1, 1, 1)
    s2r = b.n("ShaderNodeShaderToRGB"); b.L(df.outputs[0], s2r.inputs[0])
    bw = b.n("ShaderNodeRGBToBW"); b.L(s2r.outputs[0], bw.inputs[0]); lum = bw.outputs[0]
    # 影の色：指定がなければ、ベースを暗く・青むらさき寄りに（アニメの影色）
    if shade is not None:
        sh_col = b.rgb(lin(shade))
    else:
        sh_col = b.mix("MULTIPLY", col, lin((0.74, 0.71, 0.86)))
    deep = b.mix("MULTIPLY", sh_col, lin((0.78, 0.76, 0.9)))
    f1 = b.step(lum, d.get("t1", 0.16)); f0 = b.step(lum, d.get("t0", 0.035))
    c = b.mix("MIX", deep, sh_col); b.L(f0, c.node.inputs["Factor"])
    c2 = b.mix("MIX", c, col); b.L(f1, c2.node.inputs["Factor"])
    # 明るい面（ハイライト側を少しだけ明るく）
    f2 = b.step(lum, d.get("t2", 0.85), 0.0, 0.1)
    c3 = b.mix("ADD", c2, col); b.L(f2, c3.node.inputs["Factor"])
    # 光の色：明るさで割った色みを、半分だけかける
    vm = b.n("ShaderNodeVectorMath"); vm.operation = "DIVIDE"; b.L(s2r.outputs[0], vm.inputs[0])
    mx_ = b.n("ShaderNodeMath"); mx_.operation = "MAXIMUM"; mx_.inputs[1].default_value = 0.02; b.L(lum, mx_.inputs[0])
    cv = b.n("ShaderNodeCombineXYZ"); [b.L(mx_.outputs[0], cv.inputs[i]) for i in range(3)]; b.L(cv.outputs[0], vm.inputs[1])
    hue = b.mix("MIX", (1.0, 1.0, 1.0), vm.outputs[0], d.get("hue", 0.45 if stage == "light" else 0.0))
    c4 = b.mix("MULTIPLY", c3, hue)
    out = c4
    if not decal:
        # ふちの光（光の当たっている側だけ）
        rim = d.get("rim", 0.35)
        if rim > 0:
            lw = b.n("ShaderNodeLayerWeight", Blend=0.42); fr = b.step(lw.outputs["Facing"], 0.72)
            rm = b.n("ShaderNodeMath"); rm.operation = "MULTIPLY"; b.L(fr, rm.inputs[0]); b.L(f1, rm.inputs[1])
            rm2 = b.n("ShaderNodeMath"); rm2.operation = "MULTIPLY"; rm2.inputs[1].default_value = rim; b.L(rm.outputs[0], rm2.inputs[0])
            out = b.mix("ADD", out, hue); b.L(rm2.outputs[0], out.node.inputs["Factor"])
        # つや（髪・内臓・金属）：くっきりした白い線
        g = d.get("gloss", 0.0)
        if g > 0:
            gl = b.n("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = d.get("rough", 0.22)
            s2 = b.n("ShaderNodeShaderToRGB"); b.L(gl.outputs[0], s2.inputs[0])
            bw2 = b.n("ShaderNodeRGBToBW"); b.L(s2.outputs[0], bw2.inputs[0])
            gs = b.step(bw2.outputs[0], d.get("gpos", 0.5), 0.0, g)
            out = b.mix("ADD", out, (1.0, 1.0, 1.0)); b.L(gs, out.node.inputs["Factor"])
    e = d.get("emit", 0.0)
    if e:
        out = b.mix("ADD", out, col, e)
    b.finish(out, alpha)


def _blend(m):
    for a, v in (("blend_method", "BLEND"), ("surface_render_method", "BLENDED")):
        try: setattr(m, a, v)
        except Exception: pass
    try: m.use_backface_culling = False
    except Exception: pass


# ---------------------------------------------------------------- 輪郭線（裏返した殻）
def line_mat():
    m = bpy.data.materials.get("ANIME_LINE")
    if m: return m
    m = bpy.data.materials.new("ANIME_LINE"); b = B(m); b.finish(lin((0.12, 0.07, 0.1)))
    m.use_backface_culling = True
    try: m.use_backface_culling_shadow = True
    except Exception: pass
    return m


def bake_scale(objs):
    """スケールをメッシュに焼きこむ（輪郭線の太さがそろうように）"""
    for o in objs:
        if o.type != "MESH" or o.name in DYN_SCALE or o.data.users > 1: continue
        s = o.scale
        if abs(s[0] - 1) + abs(s[1] - 1) + abs(s[2] - 1) < 1e-4: continue
        o.data.transform(Matrix.Diagonal((s[0], s[1], s[2], 1.0)))
        for md in o.modifiers:
            if md.type == "BEVEL": md.width *= 1.0
        o.scale = (1, 1, 1)


def add_lines(objs, width=0.006, by_name=None):
    lm = line_mat()
    for o in objs:
        if o.type != "MESH" or o.name in NO_LINE or any(md.name == "line" for md in o.modifiers): continue
        if any(ms.material and SPEC.get(ms.material.name, {}).get("kind") in ("decal", "emit", "emit_tex", "fx", "glass") for ms in o.material_slots):
            continue
        w = (by_name(o) if by_name else None) or width
        sc = max(o.matrix_world.to_scale()) or 1.0
        md = o.modifiers.new("line", "SOLIDIFY"); md.thickness = -w / sc; md.offset = 1.0
        md.use_flip_normals = True; md.use_rim = False; md.material_offset = len(o.material_slots)
        o.data.materials.append(lm)


def remove_lines(objs):
    for o in objs:
        for md in list(o.modifiers):
            if md.name == "line": o.modifiers.remove(md)


def apply(stage, line_objs=None, line_width=0.006, by_name=None):
    for m in list(bpy.data.materials):
        if m.name != "ANIME_LINE": build(m, stage)
    if line_objs is not None:
        if stage in ("shade", "light"): add_lines(line_objs, line_width, by_name)
        else: remove_lines(line_objs)


def eevee(sc, samples=16):
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = samples
    try: sc.eevee.use_shadows = True; sc.eevee.shadow_ray_count = 1; sc.eevee.shadow_step_count = 6
    except Exception: pass
    try: sc.eevee.use_raytracing = False
    except Exception: pass
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0.0
    sc.render.film_transparent = False
    sc.render.filter_size = 1.2
