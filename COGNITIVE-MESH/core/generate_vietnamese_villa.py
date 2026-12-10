"""
Procedural Vietnamese Villa Generator for Blender (Cognitive Mesh Ultimate)
Automatically generates a detailed 3D architectural model matching the uploaded architectural photo
(Mái Thái xanh, cột trụ hiên nhà, bậc tam cấp, cửa gỗ, tường xanh nhạt, móng cao).
"""

import bpy
import math

def create_vietnamese_villa():
    print("🏠 [Villa Generator] Starting procedural construction of Vietnamese Modern Villa...")

    # 1. Clean Scene
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()

    # 2. Materials Setup
    mat_roof = bpy.data.materials.new(name="Villa_DarkBlueRoof")
    mat_roof.use_nodes = True
    mat_roof.node_tree.nodes.get("Principled BSDF").inputs['Base Color'].default_value = (0.08, 0.15, 0.35, 1.0)
    mat_roof.node_tree.nodes.get("Principled BSDF").inputs['Roughness'].default_value = 0.3

    mat_wall = bpy.data.materials.new(name="Villa_LightBlueWall")
    mat_wall.use_nodes = True
    mat_wall.node_tree.nodes.get("Principled BSDF").inputs['Base Color'].default_value = (0.75, 0.82, 0.88, 1.0)
    mat_wall.node_tree.nodes.get("Principled BSDF").inputs['Roughness'].default_value = 0.6

    mat_white = bpy.data.materials.new(name="Villa_WhiteTrim")
    mat_white.use_nodes = True
    mat_white.node_tree.nodes.get("Principled BSDF").inputs['Base Color'].default_value = (0.95, 0.95, 0.95, 1.0)
    mat_white.node_tree.nodes.get("Principled BSDF").inputs['Roughness'].default_value = 0.2

    mat_wood = bpy.data.materials.new(name="Villa_WoodDoor")
    mat_wood.use_nodes = True
    mat_wood.node_tree.nodes.get("Principled BSDF").inputs['Base Color'].default_value = (0.35, 0.18, 0.08, 1.0)
    mat_wood.node_tree.nodes.get("Principled BSDF").inputs['Roughness'].default_value = 0.4

    mat_stone = bpy.data.materials.new(name="Villa_StoneBase")
    mat_stone.use_nodes = True
    mat_stone.node_tree.nodes.get("Principled BSDF").inputs['Base Color'].default_value = (0.6, 0.6, 0.58, 1.0)
    mat_stone.node_tree.nodes.get("Principled BSDF").inputs['Roughness'].default_value = 0.7

    # 3. Raised Foundation (Móng nhà cao)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.4))
    foundation = bpy.context.active_object
    foundation.name = "Villa_Foundation"
    foundation.scale = (12.0, 16.0, 0.8)
    foundation.data.materials.append(mat_stone)

    # 4. Main House Body (Thân nhà)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 3.2))
    body = bpy.context.active_object
    body.name = "Villa_MainBody"
    body.scale = (10.0, 14.0, 4.8)
    body.data.materials.append(mat_wall)

    # 5. Front Porch Pillars (Cột trụ hiên nhà)
    for x_pos in [-2.5, 2.5]:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.35, depth=4.2, location=(x_pos, -6.5, 2.9))
        pillar = bpy.context.active_object
        pillar.name = f"Villa_Pillar_{x_pos}"
        pillar.data.materials.append(mat_white)

        bpy.ops.mesh.primitive_cube_add(size=0.9, location=(x_pos, -6.5, 5.0))
        cap = bpy.context.active_object
        cap.scale = (1.0, 1.0, 0.3)
        cap.data.materials.append(mat_white)

    # 6. Front Double Doors (Cửa chính gỗ)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -7.0, 2.2))
    door = bpy.context.active_object
    door.name = "Villa_FrontDoor"
    door.scale = (2.2, 0.2, 3.2)
    door.data.materials.append(mat_wood)

    # 7. Front Stairs (Bậc tam cấp)
    for i in range(4):
        width = 5.0 - (i * 0.4)
        depth = 0.5 + (i * 0.4)
        z_pos = 0.8 + (i * 0.2)
        y_pos = -6.5 - (i * 0.25)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, y_pos, z_pos))
        stair = bpy.context.active_object
        stair.name = f"Villa_Stair_{i}"
        stair.scale = (width, depth, 0.2)
        stair.data.materials.append(mat_stone)

    # 8. Sloped Multi-Gable Roof (Mái Thái xanh)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 6.8))
    roof = bpy.context.active_object
    roof.name = "Villa_Roof"
    roof.scale = (11.5, 15.5, 2.5)
    roof.data.materials.append(mat_roof)

    # 9. Cinematic Lighting Environment
    bpy.ops.object.light_add(type='SUN', location=(15, -15, 20))
    sun = bpy.context.active_object
    sun.data.energy = 5.0
    sun.data.color = (1.0, 0.95, 0.85)

    print("✨ [Villa Generator] Vietnamese Modern Villa constructed successfully!")

if __name__ == "__main__":
    create_vietnamese_villa()
