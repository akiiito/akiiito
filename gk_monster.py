"""gk_monster.py ― アフターストーリーの化け物（ユイだったもの／あの日の火事＝16:44そのもの）
焼け焦げた黒い皮膚の割れ目が赤く光る。縦に裂けた口と歯、顔と胴に十数個の目、異様に長い腕と鉤爪、垂れる黒い粘液。
胸の奥には、焼けた16:44の時計（心臓）。"""
import math, random
import bpy
from mathutils import Vector, Euler
import s2_world as W


def _node_mat_charred(name, ember=(1.0, 0.2, 0.03), base=(0.011, 0.008, 0.007), sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = 0.38
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (0.6, 0.2, 0.3)
    b.inputs["Coat Weight"].default_value = 0.35; b.inputs["Coat Roughness"].default_value = 0.15     # ぬめり
    co = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 15.0
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 6
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = "LINEAR_LIGHT"; mix.inputs["Fac"].default_value = 0.08
    nt.links.new(co.outputs["Object"], mix.inputs["Color1"]); nt.links.new(nz.outputs["Color"], mix.inputs["Color2"])
    nt.links.new(mix.outputs["Color"], vo.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.0; rp.color_ramp.elements[0].color = (1, 1, 1, 1)
    rp.color_ramp.elements[1].position = 0.03; rp.color_ramp.elements[1].color = (0, 0, 0, 1)
    nt.links.new(vo.outputs["Distance"], rp.inputs["Fac"])
    # 割れ目が光るのは「焼けただれた傷」の部分だけ（まだら）
    nm = nt.nodes.new("ShaderNodeTexNoise"); nm.inputs["Scale"].default_value = 2.2; nm.inputs["Detail"].default_value = 3
    nt.links.new(co.outputs["Object"], nm.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.5; mr.inputs["From Max"].default_value = 0.62
    nt.links.new(nm.outputs["Fac"], mr.inputs["Value"])
    mk = nt.nodes.new("ShaderNodeMath"); mk.operation = "MULTIPLY"
    nt.links.new(rp.outputs["Color"], mk.inputs[0]); nt.links.new(mr.outputs["Result"], mk.inputs[1])
    em = nt.nodes.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.name = "EMB"; em.inputs[1].default_value = 2.5
    nt.links.new(mk.outputs["Value"], em.inputs[0])
    nt.links.new(em.outputs["Value"], b.inputs["Emission Strength"])
    b.inputs["Emission Color"].default_value = (*ember, 1)
    # でこぼこ（焼けただれた皮膚）
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6
    nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 22.0; nz2.inputs["Detail"].default_value = 8
    nt.links.new(co.outputs["Object"], nz2.inputs["Vector"]); nt.links.new(nz2.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def _sphere(name, loc, r, scale, m, parent, seg=32, ring=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=r, location=loc); o = bpy.context.object
    o.name = name; o.scale = scale; o.data.materials.append(m); o.parent = parent
    for p in o.data.polygons: p.use_smooth = True
    return o


def _cone(name, loc, r1, r2, depth, m, parent, rot=(0, 0, 0), verts=12):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot); o = bpy.context.object
    o.name = name; o.data.materials.append(m); o.parent = parent
    for p in o.data.polygons: p.use_smooth = True
    return o


def _lumpy(o, strength=0.05, scale=0.35, seed=0):
    tx = bpy.data.textures.new(o.name + "_tx", "CLOUDS"); tx.noise_scale = scale; tx.noise_depth = 3
    sd = o.modifiers.new("sub", "SUBSURF"); sd.levels = 1; sd.render_levels = 2
    d = o.modifiers.new("disp", "DISPLACE"); d.texture = tx; d.strength = strength; d.texture_coords = "OBJECT"
    return o


def _empty(name, parent, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e); e.parent = parent; e.location = loc; return e


class Monster:
    PALETTES = {
        # 焼け焦げた黒（学園シリーズ）
        "charred": dict(base=(0.011, 0.008, 0.007), ember=(1.0, 0.2, 0.03), sss=0.0, flesh=((0.12, 0.004, 0.006), (0.5, 0.01, 0.01)),
                        iris=((0.6, 0.02, 0.01), (1.0, 0.25, 0.02)), hair=(0.035, 0.026, 0.022), core=(1.0, 0.4, 0.1), ooze=(0.004, 0.003, 0.003)),
        # 青白い死人の肌に、紫に光る血管（異形狩り）
        "pale": dict(base=(0.2, 0.205, 0.245), ember=(0.55, 0.08, 1.0), sss=0.15, flesh=((0.09, 0.0, 0.03), (0.35, 0.0, 0.25)),
                     iris=((0.7, 0.6, 0.02), (1.0, 0.8, 0.05)), hair=(0.02, 0.018, 0.025), core=(0.6, 0.15, 1.0), ooze=(0.02, 0.0, 0.03)),
    }

    def __init__(self, seed=13, palette="charred"):
        rnd = random.Random(seed); self.rnd = rnd; P = self.PALETTES[palette]; self.palette = palette
        self.root = _empty("mon", None)
        self.charred = _node_mat_charred("mon_char", P["ember"], P["base"], P["sss"])
        self.flesh = W.mat("mon_flesh", P["flesh"][0], 0.12, sss=0.3, emit=P["flesh"][1], estr=0.25)
        self.teeth = W.mat("mon_teeth", (0.62, 0.55, 0.38), 0.3)
        self.white = W.mat("mon_eyewhite", (0.72, 0.5, 0.42), 0.15, emit=(0.6, 0.25, 0.2), estr=0.12)
        self.iris = W.mat("mon_iris", P["iris"][0], 0.2, emit=P["iris"][1], estr=4.0)
        self.pupil = W.mat("mon_pupil", (0.0, 0.0, 0.0), 0.1)
        self.ooze = W.mat("mon_ooze", P["ooze"], 0.08, spec=0.8)
        self.hairm = W.mat("mon_hair", P["hair"], 0.4)
        self.skirtm = W.mat("mon_skirt", (0.03, 0.035, 0.08), 0.8)
        self.sockm = W.mat("mon_sock", (0.02, 0.02, 0.05), 0.8)
        self.parts = []
        R = self.root
        # ---- 脚（ユイの紺ソックスのまま、細すぎる）とスカートの残り
        for s in (-1, 1):
            W.cyl("mon_leg", (0.08 * s, 0, 0.45), 0.045, 0.9, self.charred).parent = R
            W.cyl("mon_sock", (0.08 * s, 0, 0.2), 0.05, 0.4, self.sockm).parent = R
        _cone("mon_skirt", (0, 0, 0.98), 0.34, 0.2, 0.34, self.skirtm, R, verts=16)
        # ---- 胴（ねじれて長い）
        self.torso = _lumpy(_sphere("mon_torso", (0, 0, 1.72), 0.3, (1.05, 0.78, 2.05), self.charred, R), 0.13, 0.22)
        self.ribs = []
        # 腹にもう一つの口（横に裂けて、歯がびっしり）
        self.belly = _sphere("mon_belly", (0, 0.2, 1.32), 0.12, (1.6, 0.45, 0.32), self.flesh, R)
        self.belly_teeth = []
        for k in range(14):
            x = -0.17 + k * 0.026
            for s in (-1, 1):
                t_ = _cone("mon_btooth", (x, 0.25, 1.32 + 0.03 * s), 0.008, 0.0, rnd.uniform(0.025, 0.05), self.teeth, R, rot=(0 if s < 0 else math.pi, 0, 0), verts=5)
                self.belly_teeth.append((t_, s))
        # ---- 胸の奥の「焼けた16:44」（心臓）と、それを隠すふた
        self.core_light = bpy.data.lights.new("mon_core", "POINT"); self.core_light.energy = 0; self.core_light.color = P["core"]
        lo = bpy.data.objects.new("mon_core", self.core_light); bpy.context.collection.objects.link(lo); lo.parent = R; lo.location = (0, 0.42, 1.78)
        self.core_lo = lo
        self.flaps = []
        for s in (-1, 1):
            f = _lumpy(_sphere("mon_flap", (0.12 * s, 0.17, 1.78), 0.16, (0.85, 0.35, 1.5), self.charred, R), 0.03, 0.2)
            self.flaps.append((f, s))
        self.wound = _sphere("mon_wound", (0, 0.13, 1.78), 0.17, (1.0, 0.3, 1.35), self.flesh, R)
        # ---- 首と頭
        W.cyl("mon_neck", (0, 0.02, 2.38), 0.075, 0.42, self.charred).parent = R
        self.head = _empty("mon_headpivot", R, (0, 0.02, 2.55))
        hd = _lumpy(_sphere("mon_head", (0, 0, 0.12), 0.24, (1.0, 0.95, 1.2), self.charred, self.head), 0.045, 0.25)
        # 縦に裂けた口（ユイの顔が裂けた跡）：赤い肉と、両側にびっしり並ぶ歯
        self.mouth = _sphere("mon_mouth", (0, 0.17, 0.06), 0.13, (0.5, 0.45, 1.6), self.flesh, self.head)
        self.teeth_l, self.teeth_r = [], []
        for k in range(16):
            z = -0.12 + k * 0.024
            for s, lst in ((-1, self.teeth_l), (1, self.teeth_r)):
                ln = rnd.uniform(0.025, 0.06)
                t_ = _cone("mon_tooth", (0.05 * s, 0.215, z), 0.009, 0.0, ln, self.teeth, self.head, rot=(rnd.uniform(-0.3, 0.3), -s * math.pi / 2, 0), verts=5)
                lst.append((t_, s, z))
        # 長い黒髪（ユイの髪）が垂れ下がる
        self.hair = []
        for k in range(70):
            a = rnd.uniform(-1.9, 1.9) if k >= 6 else rnd.choice([-1, 1]) * rnd.uniform(2.2, 2.6); rr = 0.22
            x, y = rr * math.sin(a), -rr * math.cos(a) * 0.9
            ln = rnd.uniform(0.7, 1.35)
            piv = _empty("mon_hairpiv", self.head, (x, y, 0.22 + rnd.uniform(-0.05, 0.05)))
            W.cyl("mon_hair", (0, 0, -ln / 2), rnd.uniform(0.003, 0.007), ln, self.hairm, verts=6).parent = piv
            piv.rotation_euler = (rnd.uniform(-0.15, 0.15), rnd.uniform(-0.15, 0.15), 0)
            self.hair.append((piv, piv.rotation_euler.copy(), rnd.uniform(0, 6)))
        # ---- 目：顔に7つ、胴に6つ、腕に2つずつ
        self.eyes = []
        spots = [(self.head, Vector((-0.12, 0.17, 0.2)), 0.05), (self.head, Vector((0.12, 0.17, 0.2)), 0.055), (self.head, Vector((-0.17, 0.12, 0.05)), 0.035),
                 (self.head, Vector((0.16, 0.14, 0.0)), 0.03), (self.head, Vector((0.0, 0.2, 0.3)), 0.04), (self.head, Vector((-0.1, 0.18, -0.1)), 0.028),
                 (self.head, Vector((0.11, 0.18, -0.12)), 0.03),
                 (R, Vector((-0.2, 0.2, 2.05)), 0.06), (R, Vector((0.22, 0.18, 1.95)), 0.045), (R, Vector((-0.24, 0.16, 1.45)), 0.04),
                 (R, Vector((0.25, 0.15, 1.5)), 0.065), (R, Vector((0.05, 0.22, 2.12)), 0.035), (R, Vector((-0.12, 0.2, 1.28)), 0.03)]
        for par, p, r in spots: self._eye(par, p, r)
        # ---- 腕：肩 → ひじ → 手首 → 4本の鉤爪
        self.arms = {}
        for s in (-1, 1):
            sh = _empty("mon_sh", R, (0.36 * s, 0, 2.08))
            W.cyl("mon_up", (0, 0, -0.42), 0.06, 0.84, self.charred).parent = sh
            _sphere("mon_shj", (0, 0, 0), 0.09, (1, 1, 1), self.charred, sh)
            el = _empty("mon_el", sh, (0, 0, -0.84))
            _sphere("mon_elj", (0, 0, 0), 0.065, (1, 1, 1), self.charred, el)
            fa = W.cyl("mon_fore", (0, 0, -0.45), 0.05, 0.9, self.charred); fa.parent = el
            wr = _empty("mon_wr", el, (0, 0, -0.9))
            _sphere("mon_hand", (0, 0, -0.05), 0.07, (1.0, 0.6, 1.2), self.charred, wr)
            claws = []
            for k in range(4):
                c_ = _cone("mon_claw", (0.04 * (k - 1.5), 0.0, -0.25), 0.017, 0.0, 0.36, self.teeth, wr, rot=(math.pi + 0.15, 0.12 * (k - 1.5), 0), verts=6)
                claws.append(c_)
            self._eye(sh, Vector((0.0, 0.06, -0.3)), 0.03); self._eye(el, Vector((0.0, 0.05, -0.4)), 0.035)
            self.arms[s] = dict(sh=sh, el=el, wr=wr, fore=[fa, wr])
        # ---- 垂れる黒い粘液
        self.drips = []
        for k in range(16):
            par, base = rnd.choice([(self.head, Vector((rnd.uniform(-0.06, 0.06), 0.24, -0.15))), (R, Vector((rnd.uniform(-0.28, 0.28), 0.2, rnd.uniform(1.3, 2.1))))])
            d = _sphere("mon_drip", base, 0.022, (1, 1, 3), self.ooze, par, seg=12, ring=8)
            self.drips.append((d, base.copy(), rnd.uniform(0, 1), rnd.uniform(0.5, 1.1)))
        # ---- 火の粉
        self.embers = []
        em_m = W.mat("mon_ember", (1, 0.4, 0.1) if palette == "charred" else (0.2, 0.0, 0.6), 0.5, emit=(1.0, 0.42, 0.08) if palette == "charred" else (0.35, 0.0, 1.0), estr=25.0 if palette == "charred" else 2.0)
        for k in range(36):
            e = _sphere("mon_emb", (0, 0, 0), 0.008, (1, 1, 1), em_m, None, seg=8, ring=6)
            self.embers.append((e, rnd.uniform(-0.6, 0.6), rnd.uniform(-0.4, 0.4), rnd.uniform(0, 1), rnd.uniform(0.4, 1.0)))
        self.all = [o for o in bpy.data.objects if o.name.startswith("mon")]

    def _eye(self, par, p, r):
        p = p - p.normalized() * 0.0 + Vector((0, -r * 0.35, 0))
        lid = _sphere("mon_lid", p + Vector((0, -r * 0.1, 0)), r * 1.22, (1, 0.75, 1), self.charred, par, seg=16, ring=10)
        ball = _sphere("mon_eye", p, r, (1, 1, 1), self.white, par, seg=20, ring=12)
        ir = _sphere("mon_iris", (0, 0, 0), r * 0.62, (1, 1, 0.35), self.iris, ball, seg=16, ring=8)
        pu = _sphere("mon_pupil", (0, 0, 0), r * 0.25, (0.4, 1, 0.45), self.pupil, ball, seg=12, ring=8)
        self.eyes.append((ball, ir, pu, r, self.rnd.uniform(0, 10)))

    # ------------------------------------------------------------ 毎フレーム
    def show(self, on):
        for o in self.all + [e[0] for e in self.embers]:
            if o.type == "MESH": o.hide_render = not on

    def set_arm(self, s, sh, el, wr=(0, 0, 0)):
        a = self.arms[s]; a["sh"].rotation_euler = Euler(sh); a["el"].rotation_euler = Euler(el); a["wr"].rotation_euler = Euler(wr)

    def cut_forearm(self, s, cut):
        el = self.arms[s]["el"]
        for o in el.children_recursive:
            if o.type == "MESH" and not o.name.startswith("mon_elj"): o.hide_render = cut

    def pose(self, t, cam_loc, ember=8.0, mouth=0.4, core=0.0, burn=0.0, twitch=1.0, head_tilt=0.0):
        rnd = random.Random(int(t * 24) * 31 + 7)
        # 皮膚の割れ目の光
        self.charred.node_tree.nodes["EMB"].inputs[1].default_value = ember
        # 口（縦に開く）
        m = self.mouth; m.scale = (0.3 + 0.35 * mouth, 0.35, 1.0 + 0.8 * mouth)
        for lst in (self.teeth_l, self.teeth_r):
            for t_, s, z in lst: t_.location.x = s * (0.03 + 0.06 * mouth) * max(0.2, 1 - ((z - 0.06) / 0.2) ** 2)
        self.belly.scale = (1.6, 0.45, 0.25 + 0.5 * mouth)
        for t_, s in self.belly_teeth: t_.location.z = 1.32 + s * (0.025 + 0.04 * mouth)
        # 頭：ぎこちない痙攣
        jt = twitch * (0.12 if rnd.random() < 0.18 else 0.02)
        self.head.rotation_euler = (0.15 + rnd.uniform(-jt, jt), rnd.uniform(-jt, jt), head_tilt + 0.25 * math.sin(t * 1.3) + rnd.uniform(-jt, jt))
        # 髪がゆれる
        for piv, r0, ph in self.hair:
            piv.rotation_euler = (r0.x + 0.08 * math.sin(t * 2.1 + ph), r0.y + 0.08 * math.sin(t * 1.7 + ph * 1.3), 0)
        # 胸のふたが開く
        for f, s in self.flaps:
            f.location.x = s * (0.12 + 0.2 * core); f.rotation_euler = (0, 0, s * 0.9 * core)
        self.core_light.energy = 60 * core + 300 * burn
        # 粘液が垂れて、ちぎれて、また垂れる
        for d, base, ph, sp in self.drips:
            u = (t * sp + ph) % 1.0
            d.scale = (1, 1, 2 + 9 * u); d.location = base + Vector((0, 0, -0.022 * (2 + 9 * u) * 0.9))
        # 目：全部こちらを見る（ときどきまばたき）
        bpy.context.view_layer.update()
        for ball, ir, pu, r, ph in self.eyes:
            loc = ball.matrix_world.inverted() @ cam_loc
            d = loc.normalized()
            ir.location = d * r * 0.8; pu.location = d * r * 0.97
            ir.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); pu.rotation_euler = ir.rotation_euler
            bl = ((t * 0.7 + ph) % 3.0) < 0.08
            ball.scale = (1, 1, 0.12 if bl else 1)
        # 火の粉
        c = self.root.matrix_world.translation
        for e, x, y, ph, sp in self.embers:
            u = (t * 0.35 * sp + ph) % 1.0
            e.location = c + Vector((x + 0.1 * math.sin(t * 3 + ph * 9), y, 0.3 + u * 2.8 * (1 + burn)))
            e.scale = (1 + 2 * burn,) * 3
