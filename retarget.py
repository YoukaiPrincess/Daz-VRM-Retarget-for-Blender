import bpy
import json
import sys
import os


# This allows to import the auto_align module
dir_path = os.path.dirname(os.path.realpath(__file__))
if dir_path not in sys.path:
    sys.path.append(dir_path)

from auto_align import align_metarig_to_bvh

def main():
    # _-* Parse Command-Line Arguments *-_
    try:
        argv = sys.argv[sys.argv.index("--") + 1:]
    except ValueError:
        argv = []

    if len(argv) < 2:
        print("Usage: blender --background --python retarget.py -- <path_to_bvh> <path_to_mapping_json>")
        return

    bvh_path = argv[0]
    mapping_path = argv[1]

    if not os.path.exists(bvh_path):
        print(f"Error: BVH file not found at '{bvh_path}'")
        return

    if not os.path.exists(mapping_path):
        print(f"Error: Mapping JSON file not found at '{mapping_path}'")
        return
        
    with open(mapping_path, 'r') as f:
        bone_mapping = json.load(f)

    # _-* 2. Clean Scene & Import BVH *-_
    # Deselect all objects and delete them to start with a *clean slate*
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.object.select_by_type(type='ARMATURE')
    bpy.ops.object.delete()
    
    print(f"Importing BVH file: {bvh_path}")
    bpy.ops.import_anim.bvh(filepath=bvh_path, axis_forward='-Z', axis_up='Y')
    bvh_armature = bpy.context.active_object
    bvh_armature.name = "BVH_Armature"
    
    # Ensure the timeline is set correctly at star
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = bvh_armature.animation_data.action.frame_range[1]

    # _-* 3. Create and Align Rigify Meta-Rig *-_
    print("Creating Rigify meta-rig...")
    bpy.ops.object.armature_human_metarig_add()
    metarig = bpy.context.active_object
    metarig.name = "MetaRig"
    
    # Align the new meta-rig to the BVH armature
    align_metarig_to_bvh(metarig, bvh_armature)

    # _-* 4. Generate the Final Rigify Rig *-_
    print("Generating final Rigify rig...")
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.objects.active = metarig
    bpy.ops.pose.rigify_generate()
    
    # Select the generated rig
    rigify_rig = bpy.context.active_object
    rigify_rig.name = "RigifyRig"
    
    # Hide the meta-rig, it's no longer needed
    metarig.hide_set(True)

    # _-* 5. Apply Constraints and Retarget Animation *-_
    print("Applying constraints for retargeting...")
    bpy.ops.object.mode_set(mode='POSE')
    
    for bvh_bone, rigify_bone in bone_mapping.items():
        pose_bone = rigify_rig.pose.bones.get(rigify_bone)
        if not pose_bone:
            print(f"Warning: Rigify bone '{rigify_bone}' not found. Skipping.")
            continue
            
        constraint = pose_bone.constraints.new(type='COPY_ROTATION')
        constraint.target = bvh_armature
        constraint.subtarget = bvh_bone
        constraint.target_space = 'WORLD'
        constraint.owner_space = 'WORLD'

    # _-* 6. Bake the Animation *-_
    print("Baking animation...")
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    rigify_rig.select_set(True)
    bpy.context.view_layer.objects.active = rigify_rig

    bpy.ops.nla.bake(
        frame_start=bpy.context.scene.frame_start,
        frame_end=bpy.context.scene.frame_end,
        only_selected=True,
        visual_keying=True,
        clear_constraints=True, # Remove constraints after baking
        bake_types={'POSE'}
    )

    print("Retargeting complete!")

if __name__ == "__main__":
    main()
