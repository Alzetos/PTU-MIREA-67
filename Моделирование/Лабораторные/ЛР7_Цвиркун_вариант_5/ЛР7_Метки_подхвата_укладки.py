# Measurement-only wrappers. Preserve original pick/place actions and parameters.
lr7_original_pick = pick
lr7_original_place = place

def lr7_set_handling(component, stage):
    prop = component.getProperty('LR7_HandlingStage')
    if not prop:
        prop = component.createProperty(VC_INTEGER, 'LR7_HandlingStage')
    prop.Value = stage

def pick(component, pick_time, assisted=False, block_process=False):
    lr7_set_handling(component, 1)
    try:
        return lr7_original_pick(component, pick_time, assisted, block_process)
    finally:
        lr7_set_handling(component, 0)

def place(component, dest_container, dest_prod_wpm, place_time,
          assisted=False, unload_assisting=None):
    lr7_set_handling(component, 2)
    try:
        return lr7_original_place(component, dest_container, dest_prod_wpm,
                                  place_time, assisted, unload_assisting)
    finally:
        lr7_set_handling(component, 0)
