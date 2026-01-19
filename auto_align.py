import bpy
from mathutils import Vector

# This map defines which BVH bones 'head' or 'tail' should be used to position
# Format: { metarig_bone: (bvh_bone_for_head, bvh_bone_for_tail) }
ALIGNMENT_MAP = {
    # Legs
    "thigh.L": ("LeftUpLeg", "LeftLeg"),
    "shin.L": ("LeftLeg", "LeftLeg"),  # Tail is special case, handled below
    "thigh.R": ("RightUpLeg", "RightLeg"),
    "shin.R": ("RightLeg", "RightLeg"),  # Tail is special case

    # Spine (only one bone in BVH, this is a WIP after all)
    "spine": ("Spine", "Chest"),

    # Arms
    "shoulder.L": ("LeftShoulder", "LeftArm"),
    "upper_arm.L": ("LeftArm", "LeftForeArm"),
    "forearm.L": ("LeftForeArm", "LeftForeArm"), # Tail is special case
    "shoulder.R": ("RightShoulder", "RightArm"),
    "upper_arm.R": ("RightArm", "RightForeArm"),
    "forearm.R": ("RightForeArm", "RightForeArm"), # Tail is special case
}

def get_bone_endpoints_world(armature_obj, bone_name):
    """Gets the world-space head and tail position of a bone from its rest state."""
    if not armature_obj or not armature_obj.data.bones:
        return None, None
        
    bone = armature_obj.data.bones.get(bone_name)
    if not bone:
        return None, None
        
    head_world = armature_obj.matrix_world @ bone.head_local
    tail_world = armature_obj.matrix_world @ bone.tail_local
    return head_world, tail_world

def align_metarig_to_bvh(metarig_obj, bvh_obj):
    """
    Automatically aligns the Rigify meta-rig into a BVH armature's rest pose.
    Assumes the active object is the meta-rig and Blender is in OBJECT mode.
    """
    bpy.context.view_layer.objects.active = metarig_obj
    bpy.ops.object.mode_set(mode='EDIT')
    
    metarig_edit_bones = metarig_obj.data.edit_bones
    metarig_matrix_inv = metarig_obj.matrix_world.inverted()
    
    print("Starting automatic alignment of meta-rig...")

    for metarig_name, (bvh_head_name, bvh_tail_name) in ALIGNMENT_MAP.items():
        metarig_bone = metarig_edit_bones.get(metarig_name)
        if not metarig_bone:
            print(f"Warning: Meta-rig bone '{metarig_name}' not found. Skipping.")
            continue

        # Get the position for the meta-rig bone's head from the start of the corresponding BVH bone
        bvh_head_pos, _ = get_bone_endpoints_world(bvh_obj, bvh_head_name)
        
        # The tail of the meta-rig bone is at the head of the *next* BVH bone in the chain
        bvh_tail_pos, _ = get_bone_endpoints_world(bvh_obj, bvh_tail_name)

        if bvh_head_pos:
            metarig_bone.head = metarig_matrix_inv @ bvh_head_pos
        else:
            print(f"Warning: Could not find BVH bone '{bvh_head_name}' for head of '{metarig_name}'.")

        if bvh_tail_pos:
            metarig_bone.tail = metarig_matrix_inv @ bvh_tail_pos
        else:
            print(f"Warning: Could not find BVH bone '{bvh_tail_name}' for tail of '{metarig_name}'.")

    # --- Handle Ends of Chains ---
    # For bones like the shin and forearm, their tail should be at the *tail* of the corresponding BVH bone.
    ends_of_chains = {
        "shin.L": "LeftLeg",
        "shin.R": "RightLeg",
        "forearm.L": "LeftForeArm",
        "forearm.R": "RightForeArm"
    }
    for metarig_name, bvh_name in ends_of_chains.items():
        metarig_bone = metarig_edit_bones.get(metarig_name)
        if metarig_bone:
            _, bvh_tail_pos = get_bone_endpoints_world(bvh_obj, bvh_name)
            if bvh_tail_pos:
                metarig_bone.tail = metarig_matrix_inv @ bvh_tail_pos

    # --- Special Handling for the Spine ---
    # Rigify's spine has multiple bones, so we need to align the start and end of the chain.
    spine_start_bone = metarig_edit_bones.get("spine")
    spine_end_bone = metarig_edit_bones.get("spine.003") # Top of the chest area
    
    bvh_spine_head, _ = get_bone_endpoints_world(bvh_obj, "Spine")
    _, bvh_chest_tail = get_bone_endpoints_world(bvh_obj, "Chest")
    
    if spine_start_bone and bvh_spine_head:
        spine_start_bone.head = metarig_matrix_inv @ bvh_spine_head

    if spine_end_bone and bvh_chest_tail:
        spine_end_bone.tail = metarig_matrix_inv @ bvh_chest_tail
        # Also align the base of the neck to this point
        neck_bone = metarig_edit_bones.get("neck")
        if neck_bone:
            neck_bone.head = metarig_matrix_inv @ bvh_chest_tail

    bpy.ops.object.mode_set(mode='OBJECT')
    print("Meta-rig alignment complete.")
