# 🎨 Blender Python (bpy) Expert Guidelines & Best Practices

For all tasks involving Blender automation, 3D modeling, and procedural generation via Python (`bpy`):

1. **API Compatibility (Blender 5.x+)**:
   - Be mindful of modern Blender API structures. 
   - For glowing/emission materials, prefer using dedicated `ShaderNodeEmission` connected directly to `ShaderNodeOutputMaterial` rather than setting emission inputs on `ShaderNodeBsdfPrincipled` directly, to prevent `KeyError` across different minor versions.
   - Always verify active context when performing `bpy.ops` operations.

2. **Material Construction**:
   - Always set `mat.use_nodes = True`.
   - Clear existing nodes (`nodes.clear()`) before building custom procedural material node trees.
   - Configure Base Color, Roughness, Metallic, and IOR explicitly on Principled BSDF nodes.

3. **Scene Management & Cleanup**:
   - Prefix custom-generated objects with distinct prefixes (e.g., `XmasTree_`, `Asset_`, `Prop_`) so they can be easily tracked, selected, or cleaned up.
   - Always clean up previous test/generated objects before running new procedural generation scripts to prevent clutter and overlap.

4. **Procedural & Organic Placement**:
   - Use trigonometric functions (`math.sin`, `math.cos`) combined with loops and `random` variations to place ornaments, foliage tiers, and fairy lights organically.
   - Avoid rigid, uniform grids for natural elements (trees, rocks, debris).

5. **Lighting & Rendering**:
   - Ensure adequate lighting (Key light, Fill light, Rim light, or strong ambient/world lighting) before rendering.
   - Configure render resolution (`resolution_x`, `resolution_y`) and file format (`PNG`) explicitly before calling `bpy.ops.render.render(write_still=True)`.
