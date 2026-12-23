# Parameter Manager - Fusion 360 Add-In
# Group-first workflow: select a group, then edit parameters in that group
# or add a new parameter to the selected group.

import adsk.core
import adsk.fusion
import traceback
import json
import re

_app = None
_ui = None
_handlers = []
_CMD_ID = 'ParameterManager_Open'
_CMD_NAME = 'Parameter Manager'
_WORKSPACE_ID = 'FusionSolidEnvironment'
_PANEL_ID = 'SolidScriptsAddinsPanel'
_ATTR_GROUP = 'ParameterManager'
_ATTR_KEY = 'groupMap'
_UNCLASSIFIED = 'Unclassified'
_NO_PARAM = '(No parameters in this group)'


def _active_design():
    product = _app.activeProduct
    return adsk.fusion.Design.cast(product)


def _get_group_map(design):
    attr = design.attributes.itemByName(_ATTR_GROUP, _ATTR_KEY)
    if not attr:
        return {}
    try:
        data = json.loads(attr.value)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_group_map(design, group_map):
    old = design.attributes.itemByName(_ATTR_GROUP, _ATTR_KEY)
    if old:
        old.deleteMe()
    design.attributes.add(_ATTR_GROUP, _ATTR_KEY,
                          json.dumps(group_map, ensure_ascii=False))


def _all_user_parameters(design):
    return [design.userParameters.item(i)
            for i in range(design.userParameters.count)]


def _group_for_parameter(param, group_map):
    if param.name in group_map:
        return group_map[param.name]
    if '_' in param.name:
        return param.name.split('_', 1)[0]
    return _UNCLASSIFIED


def _groups_for_design(design, group_map):
    groups = set(group_map.values())
    for param in _all_user_parameters(design):
        groups.add(_group_for_parameter(param, group_map))
    groups.discard('')
    if not groups:
        groups.add(_UNCLASSIFIED)
    return sorted(groups, key=lambda x: (x == _UNCLASSIFIED, x.lower()))


def _parameters_in_group(design, group_map, group_name):
    params = [p for p in _all_user_parameters(design)
              if _group_for_parameter(p, group_map) == group_name]
    params.sort(key=lambda p: p.name.lower())
    return params


def _find_input(inputs, input_id):
    return inputs.itemById(input_id)


def _update_parameter_editor_state(inputs):
    new_group = _find_input(inputs, 'pm_new_group').value.strip()
    add_name = _find_input(inputs, 'pm_add_suffix').value.strip()
    enabled = not new_group and not add_name
    for input_id in ('pm_edit_title', 'pm_parameter', 'pm_name', 'pm_expression', 'pm_comment'):
        command_input = _find_input(inputs, input_id)
        if command_input:
            command_input.isEnabled = enabled


def _selected_name(dropdown):
    if not dropdown or not dropdown.selectedItem:
        return ''
    return dropdown.selectedItem.name


def _populate_dropdown(dropdown, values, selected='', fallback=''):
    dropdown.listItems.clear()
    if not values:
        values = [fallback] if fallback else [_UNCLASSIFIED]
    found = False
    for value in values:
        is_selected = (value == selected)
        dropdown.listItems.add(value, is_selected, '')
        found = found or is_selected
    if not found and dropdown.listItems.count:
        dropdown.listItems.item(0).isSelected = True


def _refresh_parameter_dropdown_for_group(inputs, design, group_map):
    group_name = _selected_name(_find_input(inputs, 'pm_group'))
    param_dd = _find_input(inputs, 'pm_parameter')
    names = [p.name for p in _parameters_in_group(design, group_map, group_name)]
    current = _selected_name(param_dd)
    _populate_dropdown(
        param_dd, names,
        current if current in names else (names[0] if names else ''),
        fallback=_NO_PARAM
    )


def _load_selected_parameter(inputs, design):
    name = _selected_name(_find_input(inputs, 'pm_parameter'))
    param = design.userParameters.itemByName(name) if (name and name != _NO_PARAM) else None
    if not param:
        _find_input(inputs, 'pm_name').value = ''
        _find_input(inputs, 'pm_expression').value = ''
        _find_input(inputs, 'pm_comment').value = ''
        return
    _find_input(inputs, 'pm_name').value = param.name
    _find_input(inputs, 'pm_expression').value = param.expression
    _find_input(inputs, 'pm_comment').value = param.comment


def _add_handlers(event, handler):
    event.add(handler)
    _handlers.append(handler)


class CommandCreatedHandler(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        try:
            design = _active_design()
            if not design:
                _ui.messageBox('Open a Fusion design before using Parameter Manager.')
                return

            group_map = _get_group_map(design)
            cmd = args.command
            inputs = cmd.commandInputs

            inputs.addTextBoxCommandInput(
                'pm_info', 'Parameter Manager',
                '1. Select a group (or type a new group name).\n2. Edit an existing parameter, or add a new one. Entering a new group or parameter name disables editing.',
                2, True)

            # Step 1: Select or create group
            groups = _groups_for_design(design, group_map)
            group_dd = inputs.addDropDownCommandInput(
                'pm_group', '1. Group',
                adsk.core.DropDownStyles.TextListDropDownStyle)
            _populate_dropdown(group_dd, groups, groups[0])

            inputs.addStringValueInput('pm_new_group', 'New group name (for new parameter)', '')

            # Step 2: Edit existing parameter in selected group
            inputs.addTextBoxCommandInput(
                'pm_edit_title', '2. Edit parameter',
                'Select a parameter in the chosen group to edit its name, expression, or comment.',
                2, True)

            param_dd = inputs.addDropDownCommandInput(
                'pm_parameter', 'Parameter to edit',
                adsk.core.DropDownStyles.TextListDropDownStyle)

            inputs.addStringValueInput('pm_name', 'Parameter name', '')
            inputs.addStringValueInput('pm_expression', 'Expression', '')
            inputs.addStringValueInput('pm_comment', 'Comment', '')

            # Step 3: Add new parameter to selected/new group
            inputs.addTextBoxCommandInput(
                'pm_add_title', '3. Add new parameter',
                'Enter a parameter name (e.g. xLength). It will be assigned to the selected group without adding the group name to its name.',
                2, True)
            inputs.addStringValueInput('pm_add_suffix', 'Parameter name', '')
            inputs.addStringValueInput('pm_add_expression', 'Initial expression', '0 mm')
            inputs.addStringValueInput('pm_add_unit', 'Unit', 'mm')
            inputs.addStringValueInput('pm_add_comment', 'Comment', '')

            _refresh_parameter_dropdown_for_group(inputs, design, group_map)
            _load_selected_parameter(inputs, design)
            _update_parameter_editor_state(inputs)

            on_input = InputChangedHandler()
            _add_handlers(cmd.inputChanged, on_input)
            on_execute = ExecuteHandler()
            _add_handlers(cmd.execute, on_execute)
        except:
            _ui.messageBox('Parameter Manager error:\n{}'.format(traceback.format_exc()))


class InputChangedHandler(adsk.core.InputChangedEventHandler):
    def notify(self, args):
        try:
            changed = args.input
            if changed.id in ('pm_new_group', 'pm_add_suffix'):
                _update_parameter_editor_state(args.inputs)
                return
            if changed.id not in ('pm_group', 'pm_parameter'):
                return
            design = _active_design()
            if not design:
                return
            if changed.id == 'pm_group':
                group_map = _get_group_map(design)
                _refresh_parameter_dropdown_for_group(args.inputs, design, group_map)
            _load_selected_parameter(args.inputs, design)
        except:
            _ui.messageBox('Could not load parameter details:\n{}'.format(traceback.format_exc()))


class ExecuteHandler(adsk.core.CommandEventHandler):
    def notify(self, args):
        try:
            design = _active_design()
            if not design:
                return
            inputs = args.command.commandInputs
            group_map = _get_group_map(design)
            params = design.userParameters

            selected_group = _selected_name(_find_input(inputs, 'pm_group')) or _UNCLASSIFIED
            new_group = _find_input(inputs, 'pm_new_group').value.strip()
            target_group = new_group if new_group else selected_group

            add_name = _find_input(inputs, 'pm_add_suffix').value.strip()

            # Adding a parameter and editing an existing one are separate actions.
            selected_name = _selected_name(_find_input(inputs, 'pm_parameter'))
            param = params.itemByName(selected_name) if (selected_name and selected_name != _NO_PARAM) else None
            if param and not add_name and not new_group:
                requested_name = _find_input(inputs, 'pm_name').value.strip()
                expression = _find_input(inputs, 'pm_expression').value.strip()
                comment = _find_input(inputs, 'pm_comment').value

                if requested_name and expression:
                    if requested_name != param.name:
                        if params.itemByName(requested_name):
                            raise ValueError('A parameter named "{}" already exists.'.format(requested_name))
                        param.name = requested_name

                    param.expression = expression
                    param.comment = comment
                    group_map.pop(selected_name, None)
                    group_map[requested_name] = target_group

            # Add a new parameter when its name is filled.
            if add_name:
                if not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', target_group):
                    raise ValueError('Group names must start with a letter or underscore and contain only letters, numbers, and underscores.')
                if not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', add_name):
                    raise ValueError('Parameter names must start with a letter or underscore and contain only letters, numbers, and underscores.')
                if params.itemByName(add_name):
                    raise ValueError('A parameter named "{}" already exists.'.format(add_name))
                expr = _find_input(inputs, 'pm_add_expression').value.strip()
                unit = _find_input(inputs, 'pm_add_unit').value.strip()
                comment = _find_input(inputs, 'pm_add_comment').value
                if not expr:
                    raise ValueError('Initial expression cannot be empty.')
                value = adsk.core.ValueInput.createByString(expr)
                new_param = params.add(add_name, value, unit, comment)
                if not new_param:
                    raise RuntimeError('Fusion could not create the parameter "{}". Check the expression and unit.'.format(add_name))
                group_map[add_name] = target_group

            _save_group_map(design, group_map)
            _ui.messageBox('Parameter Manager: changes applied.')
        except:
            _ui.messageBox('Parameter Manager could not apply the changes:\n{}'.format(traceback.format_exc()))


def run(context):
    global _app, _ui
    try:
        _app = adsk.core.Application.get()
        _ui = _app.userInterface

        cmd_defs = _ui.commandDefinitions
        existing = cmd_defs.itemById(_CMD_ID)
        if existing:
            existing.deleteMe()

        cmd_def = cmd_defs.addButtonDefinition(
            _CMD_ID, _CMD_NAME,
            'Manage user parameters in named groups.',
            '')
        on_created = CommandCreatedHandler()
        _add_handlers(cmd_def.commandCreated, on_created)

        workspace = _ui.workspaces.itemById(_WORKSPACE_ID)
        panel = workspace.toolbarPanels.itemById(_PANEL_ID)
        control = panel.controls.itemById(_CMD_ID)
        if not control:
            panel.controls.addCommand(cmd_def)
    except:
        if _ui:
            _ui.messageBox('Failed to start Parameter Manager:\n{}'.format(traceback.format_exc()))


def stop(context):
    try:
        if _ui:
            workspace = _ui.workspaces.itemById(_WORKSPACE_ID)
            panel = workspace.toolbarPanels.itemById(_PANEL_ID)
            control = panel.controls.itemById(_CMD_ID)
            if control:
                control.deleteMe()
            cmd_def = _ui.commandDefinitions.itemById(_CMD_ID)
            if cmd_def:
                cmd_def.deleteMe()
        _handlers.clear()
    except:
        if _ui:
            _ui.messageBox('Failed to stop Parameter Manager:\n{}'.format(traceback.format_exc()))