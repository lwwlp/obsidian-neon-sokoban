"""Run with Blender's Python (bpy) to regenerate transparent game sprites."""
import bpy
import math
from mathutils import Vector
from pathlib import Path

OUT = Path(__file__).resolve().parent / "assets"
OUT.mkdir(exist_ok=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def material(name, color, metal=0.0, rough=.35, emission=0):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Metallic"].default_value=metal
    p.inputs["Roughness"].default_value=rough
    p.inputs["Emission Color"].default_value=(*color,1)
    p.inputs["Emission Strength"].default_value=emission
    return m

dark=material("Graphite ceramic",(.025,.042,.056),.8,.29)
steel=material("Titanium bevel",(.19,.29,.34),.85,.24)
paint=material("Blue enamel",(.055,.17,.22),.65,.24)
amber=material("Amber emitter",(1,.25,.025),.35,.23,3)
gold=material("Brass frame",(.48,.19,.035),.8,.28)
cyan=material("Ion optics",(.025,.72,1),.3,.2,4)
green=material("Stable core",(.025,1,.24),.35,.22,3)

def finish(obj,mat,bevel=0):
    obj.data.materials.append(mat)
    if bevel:
        mod=obj.modifiers.new("Machined edges","BEVEL")
        mod.width=bevel
        mod.segments=3
        obj.modifiers.new("Corner normals","WEIGHTED_NORMAL")
    return obj

def cube(loc,scale,mat,bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object
    o.dimensions=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,mat,bevel)

def sphere(loc,scale,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=loc)
    o=bpy.context.object
    o.scale=scale
    bpy.ops.object.shade_smooth()
    return finish(o,mat)

def cylinder(loc,r,depth,mat,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=r,depth=depth,location=loc,rotation=rot)
    return finish(bpy.context.object,mat,.018)

def beam(a,b,width,depth,mat):
    a,b=Vector(a),Vector(b)
    o=cube((a+b)/2,(width,depth,(b-a).length),mat,.018)
    o.rotation_euler=(b-a).to_track_quat("Z","Y").to_euler()
    return o

def clear_models():
    for o in list(bpy.context.scene.objects):
        if o.type not in {"CAMERA","LIGHT"}:
            bpy.data.objects.remove(o,do_unlink=True)

def aim(obj,point):
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat("-Z","Y").to_euler()

scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.resolution_x=384
scene.render.resolution_y=384
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGBA"
scene.render.film_transparent=True
scene.view_settings.view_transform="AgX"
scene.world.color=(.18,.18,.18)
bpy.ops.object.camera_add(location=(0,-6,6.1))
cam=bpy.context.object
cam.data.type="ORTHO"
cam.data.ortho_scale=2.05
scene.camera=cam
aim(cam,(0,0,.48))
def area(loc,color,power,size):
    bpy.ops.object.light_add(type="AREA",location=loc)
    o=bpy.context.object
    o.data.color=color
    o.data.energy=power
    o.data.shape="DISK"
    o.data.size=size
    aim(o,(0,0,.4))
area((-3,-4,6),(.66,.83,1),420,4)
area((3,1,4),(.05,.65,1),300,3)
area((0,-3,2),(1,.63,.3),65,2)

def crate(core):
    cube((0,0,.47),(.86,.86,.88),dark,.10)
    for z in (.12,.82):
        cube((0,0,z),(.94,.94,.13),gold,.045)
    for x in (-.38,.38):
        for y in (-.38,.38):
            cube((x,y,.47),(.13,.13,.72),steel,.03)
    cube((0,-.449,.48),(.61,.035,.52),gold,.045)
    cube((0,-.474,.48),(.49,.035,.40),dark,.035)
    for sign in (-1,1):
        beam((-.23,-.505,.48-sign*.18),(.23,-.505,.48+sign*.18),.065,.045,gold)
    cube((0,-.53,.48),(.13,.035,.13),core,.025)
    cube((0,0,.905),(.57,.57,.035),dark,.04)
    cube((0,0,.932),(.36,.36,.035),core,.055)
    for sign in (-1,1):
        beam((-.25,-sign*.25,.955),(.25,sign*.25,.955),.052,.035,gold)
    cube((0,-.49,.12),(.39,.035,.045),core,.015)
    for x in (-.31,.31):
        cylinder((x,-.474,.78),.036,.035,steel,(math.pi/2,0,0))
        cylinder((x,-.474,.16),.036,.035,steel,(math.pi/2,0,0))
    for side in (-1,1):
        for y in (-.19,0,.19):
            cube((side*.436,y,.48),(.025,.07,.35),core,.012)

def render(name):
    scene.render.filepath=str(OUT / (name+".png"))
    bpy.ops.render.render(write_still=True)

clear_models()
crate(amber)
render("crate")
clear_models()
crate(green)
render("crate_green")
clear_models()
shell=material("Ceramic pearl armor",(.55,.68,.74),.62,.26)
for x in (-.19,.19):
    cube((x,-.055,.10),(.25,.43,.18),dark,.075)
    cube((x,-.16,.19),(.22,.25,.13),steel,.05)
    cylinder((x,0,.32),.095,.22,dark)
    sphere((x,-.03,.36),(.11,.12,.12),steel)
sphere((0,0,.55),(.29,.23,.26),paint)
cube((0,-.205,.56),(.28,.065,.17),shell,.045)
cube((0,-.245,.56),(.16,.028,.065),cyan,.02)
cylinder((0,0,.76),.13,.12,dark)
sphere((0,0,1.02),(.35,.29,.30),shell)
cube((0,0,1.28),(.11,.32,.035),paint,.018)
sphere((0,-.228,1.00),(.29,.12,.19),dark)
for x in (-.115,.115):
    cube((x,-.327,1.015),(.095,.045,.125),cyan,.038)
for sign in (-1,1):
    x=sign*.36
    cylinder((x,0,1.01),.13,.085,paint,(0,math.pi/2,0))
    sphere((sign*.415,0,1.01),(.035,.08,.08),cyan)
    sphere((x,0,.60),(.13,.15,.15),shell)
    beam((x,0,.56),(sign*.43,-.05,.39),.12,.12,steel)
    sphere((sign*.43,-.07,.36),(.11,.12,.12),dark)
    cube((sign*.43,-.15,.37),(.15,.10,.12),steel,.04)
from mathutils import Matrix
robot_objects=[o for o in scene.objects if o.type not in {"CAMERA","LIGHT"}]
bpy.context.view_layer.update()
original={o:o.matrix_world.copy() for o in robot_objects}
for direction,angle in (("down",0),("right",90),("up",180),("left",-90)):
    for o in robot_objects:
        o.matrix_world=Matrix.Rotation(math.radians(angle),4,"Z") @ original[o]
    bpy.context.view_layer.update()
    render("robot_"+direction)
for o in robot_objects:
    o.matrix_world=original[o]
bpy.context.view_layer.update()
for offset, core in ((-2,amber),(2,green)):
    before=set(bpy.data.objects)
    crate(core)
    for obj in set(bpy.data.objects)-before:
        obj.location.x += offset
cam.data.ortho_scale=7
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "neon_assets.blend"))
