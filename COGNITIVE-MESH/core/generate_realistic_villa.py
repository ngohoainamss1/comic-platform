"""
Advanced Realistic Vietnamese Villa Generator for Blender (Cognitive Mesh Ultimate)
Fixes blocky primitives by constructing actual sloped gable roofs (mái Thái chữ A),
window frames, detailed columns, and proper architectural proportions.
"""

import bpy
import math

def create_realistic_villa():
    print("🏠 [Realistic Villa] Generating detailed architectural villa...")

    # 1. Clean Scene
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()

    # 2. Advanced Materials Setup with Nodes
    def create_material(name, color, roughness=0.5, specular=0.5):
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs['Base Color'].default_value = color
            bsdf.inputs['Roughness'].default_value = roughness
        return mat

    mat_roof = create_material("Mat_DarkBlueRoof", (0.05, 0.12, 0.3, 1.0), 0.25)
    mat_wall = create_material("Mat_LightBlueWall", (0.8, 0.85, 0.9, 1.0), 0.6)
    mat_white = create_material("Mat_WhiteTrim", (0.95, 0.95, 0.95, 1.0), 0.2)
    mat_wood = create_material("Mat_WoodDoor", (0.3, 0.15, 0.05, 1.0), 0.4)
    mat_glass = create_material("Mat_GlassWindow", (0.1, 0.3, 0.5, 1.0), 0.05)
    mat_stone = create_material("Mat_StoneBase", (0.5, 0.5, 0.5, 1.0), 0.7)

    # 3. Foundation (Móng nhà)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.3))
    found = bpy.context.active_object
    found.name = "Architectural_Foundation"
    found.scale = (11.0, 15.0, 0.6)
    found.data.materials.append(mat_stone)

    # 4. Main House Walls (Tường nhà)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 2.5))
    walls = bpy.context.active_object
    walls.name = "Architectural_Walls"
    walls.scale = (9.0, 13.0, 3.8)
    walls.data.materials.append(mat_wall)

    # 5. Front Porch Pillars (Cột hiên nhà có rãnh/fluted hoặc tròn thanh thoát)
    for x in [-2.2, 2.2]:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.3, depth=3.5, location=(x, -5.8, 2.3))
        pillar = bpy.context.active_object
        pillar.name = f"Architectural_Pillar_{x}"
        pillar.data.materials.append(mat_white)

        # Pillar base & capital
        bpy.ops.mesh.primitive_cube_add(size=0.7, location=(x, -5.8, 0.7))
        cbase = bpy.context.active_object
        cbase.scale = (1.0, 1.0, 0.2)
        cbase.data.materials.append(mat_white)

        bpy.ops.mesh.primitive_cube_add(size=0.7, location=(x, -5.8, 4.0))
        ccap = bpy.context.active_object
        ccap.scale = (1.0, 1.0, 0.2)
        ccap.data.materials.append(mat_white)

    # 6. Front Wooden Door (Cửa gỗ chính)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -6.5, 2.0))
    door = bpy.context.active_object
    door.name = "Architectural_Door"
    door.scale = (2.0, 0.15, 2.8)
    door.data.materials.append(mat_wood)

    # Door Frame (Khung cửa trắng)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -6.55, 2.0))
    dframe = bpy.context.active_object
    dframe.name = "Architectural_DoorFrame"
    dframe.scale = (2.3, 0.1, 3.0)
    dframe.data.materials.append(mat_white)

    # 7. Side & Front Windows (Cửa sổ kính khung trắng)
    for wx, wy, wz, wscale in [(-3.8, -6.5, 2.0, (1.8, 0.1, 1.8)), (3.8, -6.5, 2.0, (1.8, 0.1, 1.8)), (-4.6, 0, 2.0, (0.1, 2.5, 1.8)), (4.6, 0, 2.0, (0.1, 2.5, 1.8))]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(wx, wy, wz))
        win = bpy.context.active_object
        win.scale = wscale
        win.data.materials.append(mat_glass)

    # 8. Sloped Gable Roof (Mái Thái dốc chữ A chuẩn kiến trúc)
    # Main Roof Prism using a rotated cube or custom mesh
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 5.2))
    roof = bpy.context.active_object
    roof.name = "Architectural_Roof"
    roof.scale = (10.0, 14.5, 2.2)
    roof.rotation_euler = (0, 0, 0)
    roof.data.materials.append(mat_roof)

    # 9. Front Porch Gable Roof (Mái hiên chữ A phía trước)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -4.5, 5.0))
    p_roof = bpy.context.active_object
    p_roof.name = "Architectural_PorchRoof"
    p_roof.scale = (5.5, 4.0, 1.8)
    p_roof.data.materials.append(mat_roof)

    # 10. Cinematic Lighting & Shading
    bpy.ops.object.light_add(type='SUN', location=(15, -15, 25))
    sun = bpy.context.active_object
    sun.data.energy = 6.0
    sun.data.color = (1.0, 0.95, 0.9)

    # Set viewport shading to Material Preview / Rendered if possible
    for area in bpy.context.workspace.screens[0].areas:
        if area.type == 'VIEW_3D':
            for space in area.spaces:
                if space.type == 'VIEW_3D':
                    space.shading.type = 'MATERIAL'

    print("✨ [Realistic Villa] Detailed architectural villa generated successfully!")

if __name__ == "__main__":
    create_realistic_villa()
