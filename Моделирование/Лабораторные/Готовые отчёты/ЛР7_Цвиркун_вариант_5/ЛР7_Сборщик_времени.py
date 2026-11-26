# Append once to Feeder Process -> PropertyHandling in Visual Components 4.9.
LR7_OUTPUT_DIRECTORY = u'C:\\Users\\0\\Desktop\\\u0423\u0447\u0435\u0431\u0430\\3 \u043a\u0443\u0440\u0441\\5 \u0441\u0435\u043c\u0435\u0441\u0442\u0440\\\u041c\u043e\u0434\u0435\u043b\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435\\\u041b\u0430\u0431\u043e\u0440\u0430\u0442\u043e\u0440\u043d\u044b\u0435\\\u041b\u04207_\u0426\u0432\u0438\u0440\u043a\u0443\u043d_\u0432\u0430\u0440\u0438\u0430\u043d\u0442_5\\\u0418\u0437\u043c\u0435\u0440\u0435\u043d\u0438\u044f'
# LR7 measurement helper for Visual Components 4.9 (Python 2.7).
# All durations use simulation seconds. Machine residence is not pure machining.
import csv
import os
import time as lr7_walltime
import traceback

lr7_step = 0.1
lr7_records = []
lr7_active = []
lr7_export = None
lr7_errors = []
lr7_static_names = []
lr7_static_objects = []
lr7_diagfile = None
lr7_last_flush = -1.0
lr7_container_owners = []

def lr7_log(message):
    try:
        if lr7_diagfile:
            with open(lr7_diagfile, 'ab') as f:
                text = ('%.3f ' % sim.SimTime) + message + '\n'
                f.write(text.encode('utf-8'))
    except Exception:
        pass
lr7_machine_names = ['Process Machine - ProLathe #3',
                     'Process Machine - ProLathe',
                     'Process Machine - ProLathe #2']
lr7_keys = ['machine1_s', 'machine2_s', 'machine3_s',
            'conveyor_motion_s', 'human_motion_s', 'waiting_other_s',
            'handling_s', 'unclassified_s']

def lr7_handling(c):
    prop = c.getProperty('LR7_HandlingStage')
    return int(prop.Value) if prop else 0

def lr7_position(c):
    if c.Parent and c.Parent.Component:
        c.Parent.Component.update()
    c.update()
    p = c.WorldPositionMatrix.P
    return (p.X, p.Y, p.Z)

def lr7_owner(c):
    container = c.Container
    if container:
        for known, owner in lr7_container_owners:
            if container == known:
                return owner
        parent_comp = container.Component
        if parent_comp:
            return parent_comp.Name
    parent = c.Parent
    for unused in range(20):
        if not parent:
            break
        parent_comp = parent.Component
        if parent_comp and parent_comp != c:
            return parent_comp.Name
        parent = parent.Parent
    return ''

def lr7_sample(r, now):
    dt = now - r['last']
    if dt <= 0:
        return
    c = r['component']
    pos = lr7_position(c)
    next_owner = lr7_owner(c)
    next_handling = lr7_handling(c)
    distance2 = sum((pos[i]-r['position'][i])**2 for i in range(3))
    owner = r['owner']
    if r['handling']:
        key = 'handling_s'
    elif owner in lr7_machine_names:
        key = lr7_keys[lr7_machine_names.index(owner)]
    elif distance2 > 0.0001 and owner.startswith('Conveyor'):
        key = 'conveyor_motion_s'
    elif distance2 > 0.0001 and owner.startswith('Human ('):
        key = 'human_motion_s'
    elif owner:
        key = 'waiting_other_s'
    else:
        key = 'unclassified_s'
    r[key] += dt
    r['position'] = pos
    r['owner'] = next_owner
    r['handling'] = next_handling
    r['last'] = now

def lr7_created(product):
    c = product.Component
    lr7_register(c)

def lr7_register(c):
    for existing in lr7_records:
        if existing['component'] == c:
            return
    r = dict((key, 0.0) for key in lr7_keys)
    r.update({'component': c, 'id': len(lr7_records)+1,
              'born': sim.SimTime, 'last': sim.SimTime,
              'end': None, 'position': lr7_position(c),
              'owner': lr7_owner(c), 'handling': lr7_handling(c), 'error': ''})
    lr7_records.append(r)
    lr7_active.append(r)
    lr7_log('REGISTER part=%s name=%s owner=%s' % (r['id'], c.Name, r['owner']))

def lr7_scan():
    # Independent fallback: observe newly appearing components directly.
    for c in app.Components:
        if c not in lr7_static_objects:
            try:
                lr7_register(c)
            except Exception:
                lr7_log('REGISTER_ERROR ' + traceback.format_exc())

def lr7_sink_flow(stats, event_time, incoming, node):
    if not incoming:
        return
    c = node.Component
    for r in list(lr7_active):
        if r['component'] == c:
            try:
                lr7_sample(r, event_time)
                r['end'] = event_time
            except Exception as e:
                r['error'] = str(e)
                lr7_errors.append(str(e))
            lr7_active.remove(r)
            break

def lr7_write():
    if not lr7_export:
        return
    try:
        headers = ['part_id','status','created_s','observed_until_s','cycle_s'] + lr7_keys + ['balance_error_s','error']
        with open(lr7_export, 'wb') as f:
            writer = csv.writer(f, delimiter=';')
            writer.writerow(headers)
            for r in lr7_records:
                end = r['end'] if r['end'] is not None else r['last']
                cycle = end-r['born']
                row = [r['id'], 'complete' if r['end'] is not None else 'incomplete',
                       '%.3f'%r['born'], '%.3f'%end, '%.3f'%cycle]
                row += ['%.3f'%r[key] for key in lr7_keys]
                row += ['%.6f'%(cycle-sum(r[key] for key in lr7_keys)),r['error']]
                writer.writerow(row)
        lr7_log('CSV rows=%d active=%d' % (len(lr7_records), len(lr7_active)))
        print('LR7 CSV saved')
    except Exception as e:
        lr7_log('EXPORT_ERROR ' + traceback.format_exc())
        print('LR7 EXPORT ERROR: ' + str(e))

lr7_original_start = OnStart
lr7_original_stop = OnStop

def OnStart():
    global lr7_records, lr7_active, lr7_export, lr7_errors
    global lr7_static_names, lr7_static_objects, lr7_diagfile, lr7_last_flush
    global lr7_container_owners
    lr7_original_start()
    lr7_records = []
    lr7_active = []
    lr7_errors = []
    lr7_export = os.path.join(LR7_OUTPUT_DIRECTORY,
                             'LR7_run_' + lr7_walltime.strftime('%Y%m%d_%H%M%S') + '.csv')
    lr7_diagfile = lr7_export[:-4] + '_diagnostic.txt'
    lr7_last_flush = -1.0
    lr7_static_objects = list(app.Components)
    lr7_static_names = [c.Name for c in lr7_static_objects]
    lr7_container_owners = []
    for owner_comp in lr7_static_objects:
        for behavior in owner_comp.Behaviours:
            lr7_container_owners.append((behavior, owner_comp.Name))
    lr7_log('START version=5 components=%d' % len(lr7_static_names))
    lr7_write()
    print('LR7 starting event registration')
    try:
        comp.findBehaviour('ProductCreator').OnProductCreated = lr7_created
        # Completion is measured uniformly at the final output conveyor.
    except Exception:
        lr7_log('OPTIONAL_EVENT_ERROR ' + traceback.format_exc())
    print('LR7 collector ready, simulation step 0.1 s')

def OnRun():
    global lr7_last_flush
    lr7_log('RUN loop entered')
    while True:
        delay(lr7_step)
        try:
            lr7_scan()
        except Exception:
            lr7_log('SCAN_ERROR ' + traceback.format_exc())
        for r in list(lr7_active):
            try:
                lr7_sample(r, sim.SimTime)
                if r['owner'] == 'Conveyor #2':
                    # Explicit endpoint: arrival at the final output conveyor.
                    r['end'] = sim.SimTime
                    lr7_active.remove(r)
                    lr7_log('COMPLETE_OUTPUT part=%s' % r['id'])
            except Exception as e:
                r['error'] = str(e)
                lr7_errors.append(str(e))
                lr7_active.remove(r)
                lr7_log('SAMPLE_ERROR ' + traceback.format_exc())
                print('LR7 MEASUREMENT ERROR: ' + str(e))
        if sim.SimTime - lr7_last_flush >= 60.0:
            lr7_log('HEARTBEAT records=%d active=%d components=%d' %
                    (len(lr7_records), len(lr7_active), len(app.Components)))
            lr7_write()
            lr7_last_flush = sim.SimTime

def OnStop():
    lr7_original_stop()
    for r in list(lr7_active):
        try:
            lr7_sample(r, sim.SimTime)
        except Exception as e:
            r['error'] = str(e)
    lr7_write()
