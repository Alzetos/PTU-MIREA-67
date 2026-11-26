lr8_station2_names = ['Process Machine - ProLathe #4', 'Process Machine - ProLathe']
from vcScript import *
import math
import vcMatrix

app = getApplication()
sim = getSimulation()
sm = app.SelectionManager
comp = getComponent()


### RESOURCE LOCATION HANDLING ###
DIR_MAP = {
  'Front': 180.0,
  'Left': 90.0,
  'Back': 0.0,
  'Right': 270.0
}

def direction_changed(dir_p):
  orig_mtx = offset_p.Value # type: vcMatrix
  a = math.degrees(math.atan2(orig_mtx.P.Y, orig_mtx.P.X))
  if a < 0:
    a += 360

  min_diff = 400.0
  for i in (0.0, 90.0, 180.0, 270.0, 360.0):
    d = abs(i - a)
    if d < min_diff:
      min_diff = d
      side_a = i
  diff = DIR_MAP[dir_p.Value] - side_a
  orig_mtx.rotateAbsZ(diff)
  offset_p.Value = orig_mtx

offset_p = comp.getProperty('ResourceOffset')
approach_p = comp.getProperty('ResourceApproach')
approach_p.OnChanged = direction_changed


### AUTO PROPERTIES/HEIGHT HANDLING ###
auto_p = comp.getProperty('AutoProperties')
height_p = comp.getProperty('ConveyorHeight')
listen_props = {}

def height_changed(prop):
  if not auto_p.Value:
    return
  if prop.Value != height_p.Value:
    height_p.Value = prop.Value

def connected(other_ife, retain_offset):
  other_height_p = register(other_ife.Component)
  if other_height_p:
    height_changed(other_height_p)

def disconnected(other_ife):
  unregister(other_ife.Component)

def register(conn_comp):
  other_height_p = conn_comp.getProperty('ConveyorHeight')
  if other_height_p and other_height_p not in listen_props.values():
    if conn_comp not in listen_props:
      listen_props[conn_comp] = []
    listen_props[conn_comp].append(other_height_p)
    other_height_p.OnChanged = height_changed
    return other_height_p
  return None

def unregister(comp=None):
  if comp and comp in listen_props:
    for prop in listen_props[comp]:
      prop.OnChanged = None
    del listen_props[comp]
  elif not comp:
    # clear all
    for prop in (p for props in listen_props.values() for p in props):
      prop.OnChanged = None
    listen_props.clear()

def auto_setting_changed(prop, status_only=False):
  if not status_only:
    if prop.Value:
      for conn_comp in (i.ConnectedComponent for i in ifes if i.ConnectedComponent):
        other_height_p = register(conn_comp)
        if other_height_p:
          height_changed(other_height_p)
          break
    else:
      unregister()
  # val = not prop.Value if len(sm.getSelection(VC_SELECTION_COMPONENT)) <= 1 else True
  # height_p.WritableWhenConnected = val
  # height_p.WritableWhenDisconnected = val
  # height_p.WritableWhenSimulating = val

def selection_changed():
  auto_setting_changed(auto_p, status_only=True)

ifes = comp.findBehavioursByType(VC_ONETOONEINTERFACE) # type: List[vcSimInterface]
for ife in ifes:
  ife.OnConnect = connected
  ife.OnDisconnect = disconnected

auto_p.OnChanged = None
auto_p.OnChanged = auto_setting_changed
auto_setting_changed(auto_p)
sm.OnSelectionChanged = selection_changed

def OnStart():
  if not comp.ShowWhenSimulating:
    comp.NodeVisible = False

def OnReset():
  comp.NodeVisible = True

def OnStop():
  if comp.ShowWhenPaused:
    comp.NodeVisible = True
  else:
    comp.NodeVisible = False

def OnContinue():
  if comp.ShowWhenSimulating:
    comp.NodeVisible = True
  else:
    comp.NodeVisible = False

def OnFinalize():
  prepare_for_save_prop = comp.getProperty('PrepareForSaving')
  if prepare_for_save_prop and prepare_for_save_prop.Value:
    prepare_for_save_prop.Value = False

def ChangeNodeVisibility(arg):
  if sim.IsRunning:
    comp.NodeVisible = arg.Value

show_during_sim_prop = comp.getProperty('ShowWhenSimulating')
if not show_during_sim_prop:
  show_during_sim_prop = comp.createProperty(VC_BOOLEAN, 'ShowWhenSimulating')
  show_during_sim_prop.Value = True
show_during_sim_prop.OnChanged = ChangeNodeVisibility
show_paused_prop = comp.getProperty('ShowWhenPaused')
if not show_paused_prop:
  show_paused_prop = comp.createProperty(VC_BOOLEAN, 'ShowWhenPaused')
  show_paused_prop.Value = True

def doCenter(prop):
  if iface.IsConnected:
    path = iface.ConnectedToSections[0].Fields[0].Path
    sensor = iface.ConnectedFromSections[0].Fields[0].Sensor
    sensor.Distance = path.PathLength/2

iface = comp.findBehaviour('ConveyorInterface')
center = comp.getProperty('Center On Path' )
if not center:
  center = comp.createProperty(VC_BUTTON, 'Center On Path' )
center.OnChanged = doCenter

def toggle_trigger_and_reset(arg):
# First the function checks which constraint was changed
# Then the function checks if it was TriggerAt property or
# ResetAt property. Finally the function inputs an enumeration constant
# in the behaviour node. This works even if the Transport Node is disconnected.

  if arg.Value == 'Leading Edge':
    if arg.Name == 'TriggerAt':
      behaviour_TNode.TriggerAt = VC_PATH_LEADING_EDGE_TRIGGER
    else:
      behaviour_TNode.ResetAt = VC_PATH_LEADING_EDGE_TRIGGER
  
  elif arg.Value == 'Trailing Edge':
    if arg.Name == 'TriggerAt':
      behaviour_TNode.TriggerAt = VC_PATH_TRAILING_EDGE_TRIGGER
    else:
      behaviour_TNode.ResetAt = VC_PATH_TRAILING_EDGE_TRIGGER

  elif arg.Value == 'Origin':
    if arg.Name == 'TriggerAt':
      behaviour_TNode.TriggerAt = VC_PATH_ORIGIN_TRIGGER
    else:
      behaviour_TNode.ResetAt = VC_PATH_ORIGIN_TRIGGER

  elif arg.Value == 'None':
    if arg.Name == 'TriggerAt':
      behaviour_TNode.TriggerAt = VC_PATH_NO_TRIGGER
    else:
      behaviour_TNode.ResetAt = VC_PATH_NO_TRIGGER
  
  else:
    print 'Unknown StepValue, only valid values are strings of: Leading Edge; Trailing Edge; Origin; None;'

# These are for changing the TriggerAt and ResetAt behaviours from HOME tab directly.
# First we check if the property exists
behaviour_TNode = comp.findBehaviour('TransportNode')
if comp.getProperty('TriggerAt') == None:
  trigger_prop = comp.createProperty(VC_STRING,"TriggerAt", VC_PROPERTY_STEP)
  trigger_prop.StepValues = ['Leading Edge', 'Trailing Edge','None','Origin']
else:
  trigger_prop = comp.getProperty('TriggerAt')

if comp.getProperty('ResetAt') == None:
  reset_prop = comp.createProperty(VC_STRING,"ResetAt", VC_PROPERTY_STEP)
  reset_prop.StepValues = ['Leading Edge', 'Trailing Edge','None','Origin']
else:
  reset_prop = comp.getProperty('ResetAt')
# Events for property changes.
trigger_prop.OnChanged = toggle_trigger_and_reset
reset_prop.OnChanged = toggle_trigger_and_reset


# Icon workaround
prepare_for_save_prop = comp.getProperty('PrepareForSaving')
if not prepare_for_save_prop:
  prepare_for_save_prop = comp.createProperty(VC_BOOLEAN, 'PrepareForSaving')
  prepare_for_save_prop.IsVisible = False

def prepare_for_saving(*arg):
  if prepare_for_save_prop.Value:
    offset = vcMatrix.new()
    h = 0.0
  else:
    offset = vcMatrix.new()
    offset.translateAbs(0.0, -500.0, 0.0)
    offset.setWPR(0.0, 0.0, 90.0)
    h = 700.0
  offset_p.Value = offset
  height_p.Value = h

prepare_for_save_prop.OnChanged = prepare_for_saving

LR7_OUTPUT_DIRECTORY = u'C:\\Users\\0\\Desktop\\\u0423\u0447\u0435\u0431\u0430\\3 \u043a\u0443\u0440\u0441\\5 \u0441\u0435\u043c\u0435\u0441\u0442\u0440\\\u041c\u043e\u0434\u0435\u043b\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435\\\u041b\u0430\u0431\u043e\u0440\u0430\u0442\u043e\u0440\u043d\u044b\u0435\\\u041b\u04208_\u0426\u0432\u0438\u0440\u043a\u0443\u043d_\u0432\u0430\u0440\u0438\u0430\u043d\u0442_5\\\u0418\u0437\u043c\u0435\u0440\u0435\u043d\u0438\u044f\\2_\u0441\u0442\u0430\u043d\u043a\u0430'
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
    elif owner in lr8_station2_names:
        key = 'machine2_s'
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
        print('LR8 CSV saved: ' + lr7_export)
    except Exception as e:
        lr7_log('EXPORT_ERROR ' + traceback.format_exc())
        print('LR7 EXPORT ERROR: ' + str(e))

lr7_original_start = OnStart
lr7_original_stop = OnStop

def OnStart():
    global lr7_records, lr7_active, lr7_export, lr7_errors
    global lr7_static_names, lr7_static_objects, lr7_diagfile, lr7_last_flush
    global lr7_container_owners
    global lr8_station2_names
    lr7_original_start()
    lr8_station2_names = [c.Name for c in app.Components if c.Name.startswith('Process Machine - ProLathe') and c.Name not in [lr7_machine_names[0], lr7_machine_names[2]]]
    lr7_records = []
    lr7_active = []
    lr7_errors = []
    lr7_export = os.path.join(LR7_OUTPUT_DIRECTORY,
                             ('LR8_m2_%d_run_' % len(lr8_station2_names)) + lr7_walltime.strftime('%Y%m%d_%H%M%S') + '.csv')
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
    print('LR8 collector v2 ready: operation 2 machines = %d; step 0.1 s' % len(lr8_station2_names))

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


# LR8: retain original LR7 partition and add raw statistics for every machine.
lr8_original_write = lr7_write

def lr7_write():
    lr8_original_write()
    if not lr7_export:
        return
    try:
        with open(lr7_export[:-4] + '_resources.csv', 'wb') as f:
            writer = csv.writer(f, delimiter=';')
            writer.writerow(['simulation_s', 'component', 'statistics', 'operation',
                             'busy_pct', 'idle_pct', 'blocked_pct', 'setup_pct',
                             'failed_pct', 'repair_pct', 'parts_entered', 'parts_exited'])
            for component in lr7_static_objects:
                if component.Name not in lr7_machine_names + lr8_station2_names:
                    continue
                operation = 2 if component.Name in lr8_station2_names else (1 if component.Name == lr7_machine_names[0] else 3)
                stats = component.findBehaviour('Statistics')
                if not stats:
                    lr7_log('RESOURCE_STATISTICS_MISSING ' + component.Name)
                    continue
                values = []
                for key in ['BusyPercentage', 'IdlePercentage', 'BlockedPercentage',
                            'SetupPercentage', 'FailedPercentage', 'RepairPercentage',
                            'PartsEntered', 'PartsExited']:
                    try:
                        values.append(getattr(stats, key))
                    except Exception:
                        values.append('')
                        lr7_log('RESOURCE_PROPERTY_MISSING ' + component.Name + ' ' + key)
                writer.writerow([sim.SimTime, component.Name, stats.Name, operation] + values)
        with open(lr7_export[:-4] + '_configuration.txt', 'wb') as f:
            lines = ['LR8 measurement version 2', 'Simulation seconds: %.3f' % sim.SimTime,
                     'Operation 2 machines: %d' % len(lr8_station2_names),
                     'Operation 2 names: ' + repr(lr8_station2_names),
                     'Cycle endpoint: arrival at Conveyor #2 (same as LR7).',
                     'Machine times: residence, not pure processing.',
                     'Resource busy_pct: raw BusyPercentage, not normalized pie slices.']
            for component in lr7_static_objects:
                for key in ['Interval', 'ConveyorSpeed']:
                    prop = component.getProperty(key)
                    if prop:
                        lines.append('%s | %s = %s' % (component.Name, key, prop.Value))
            f.write(('\n'.join(lines) + '\n').encode('utf-8'))
    except Exception:
        lr7_log('RESOURCE_EXPORT_ERROR ' + traceback.format_exc())
