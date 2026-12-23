# Parameter Manager - Fusion 360 Add-In
# Initial MVP: group existing user parameters, edit expressions, add parameters,
# and persist group assignments in the design's Attributes collection.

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
    return sorted(groups, key=lambda x: (x == _UNCLASSIFIED, x.lower()))


def _find_input(inputs, input_id):
    return inputs.itemById(input_id)


def _selected_name(dropdown):
    if not dropdown or not dropdown.selectedItem:
        return ''
    return dropdown.selectedItem.name


def _populate_dropdown(dropdown, values, selected=''):
    dropdown.listItems.clear()
    if not values:
        values = [_UNCLASSIFIED]
    found = False
    for value in values:
        is_selected = (value == selected)
        dropdown.listItems.add(value, is_selected, '')
        found = found or is_selected
    if not found and dropdown.listItems.count:
        dropdown.listItems.item(0).isSelected = True


def _refresh_parameter_dropdown(inputs, design, group_map):
    dd = _find_input(inputs, 'pm_parameter')
    names = [p.name for p in _all_user_parameters(design)]
    names.sort(key=str.lower)
    current = _selected_name(dd)
    _populate_dropdown(dd, names, current if current in names else (names[0] if names else ''))


def _load_selected_parameter(inputs, design, group_map):
    name = _selected_name(_find_input(inputs, 'pm_parameter'))
    param = design.userParameters.itemByName(name) if name else None
    if not param:
        return
    _find_input(inputs, 'pm_name').value = param.name
    _find_input(inputs, 'pm_expression').value = param.expression
    _find_input(inputs, 'pm_comment').value = param.comment
    group_dd = _find_input(inputs, 'pm_group')
    groups = _groups_for_design(design, group_map)
    _populate_dropdown(group_dd, groups, _group_for_parameter(param, group_map))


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

            info = inputs.addTextBoxCommandInput(
                'pm_info', 'Existing user parameters',
                'Select a parameter below to edit it. Groups are inferred from the text before the first underscore; manual assignments are saved in this design.',
                True, 3, True)

            params = _all_user_parameters(design)
            names = sorted([p.name for p in params], key=str.lower)
            param_dd = inputs.addDropDownCommandInput(
                'pm_parameter', 'Parameter to edit',
                adsk.core.DropDownStyles.TextListDropDownStyle)
            _populate_dropdown(param_dd, names, names[0] if names else '')

            inputs.addStringValueInput('pm_name', 'Parameter name', '')
            inputs.addStringValueInput('pm_expression', 'Expression', '')
            inputs.addStringValueInput('pm_comment', 'Comment', '')

            group_dd = inputs.addDropDownCommandInput(
                'pm_group', 'Assigned group',
                adsk.core.DropDownStyles.TextListDropDownStyle)
            _populate_dropdown(group_dd, _groups_for_design(design, group_map),
                               _group_for_parameter(params[0], group_map) if params else _UNCLASSIFIED)

            inputs.addStringValueInput('pm_new_group', 'Create / use new group (optional)', '')

            inputs.addTextBoxCommandInput(
                'pm_add_title', 'Add a new parameter',
                'Enter a parameter suffix (for example xLength). The final name will be group_suffix.',
                True, 2, True)
            inputs.addStringValueInput('pm_add_group', 'New parameter group', '')
            inputs.addStringValueInput('pm_add_suffix', 'Parameter suffix', '')
            inputs.addStringValueInput('pm_add_expression', 'Initial expression', '0 mm')
            inputs.addStringValueInput('pm_add_unit', 'Unit', 'mm')
            inputs.addStringValueInput('pm_add_comment', 'Comment', '')

            _load_selected_parameter(inputs, design, group_map)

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
            if changed.id != 'pm_parameter':
                return
            design = _active_design()
            if not design:
                return
            group_map = _get_group_map(design)
            _load_selected_parameter(args.inputs, design, group_map)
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

            # Update the selected parameter.
            selected_name = _selected_name(_find_input(inputs, 'pm_parameter'))
            param = params.itemByName(selected_name) if selected_name else None
            if param:
                requested_name = _find_input(inputs, 'pm_name').value.strip()
                expression = _find_input(inputs, 'pm_expression').value.strip()
                comment = _find_input(inputs, 'pm_comment').value
                requested_group = _find_input(inputs, 'pm_new_group').value.strip()
                if requested_group:
                    target_group = requested_group
                else:
                    target_group = _selected_name(_find_input(inputs, 'pm_group')) or _UNCLASSIFIED

                if not requested_name:
                    raise ValueError('Parameter name cannot be empty.')
                if not expression:
                    raise ValueError('Expression cannot be empty.')

                # Rename only when requested. Fusion may reject a rename if the
                # new name is already used; the API handles expression dependencies.
                if requested_name != param.name:
                    if params.itemByName(requested_name):
                        raise ValueError('A parameter named "{}" already exists.'.format(requested_name))
                    param.name = requested_name

                param.expression = expression
                param.comment = comment
                group_map.pop(selected_name, None)
                group_map[requested_name] = target_group

            # Add a new parameter when the suffix field is filled.
            add_group = _find_input(inputs, 'pm_add_group').value.strip()
            add_suffix = _find_input(inputs, 'pm_add_suffix').value.strip()
            if add_suffix:
                if not add_group:
                    add_group = _find_input(inputs, 'pm_new_group').value.strip()
                if not add_group:
                    add_group = _selected_name(_find_input(inputs, 'pm_group')) or _UNCLASSIFIED
                if not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', add_group):
                    raise ValueError('Group names must start with a letter or underscore and contain only letters, numbers, and underscores.')
                if not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', add_suffix):
                    raise ValueError('Parameter suffixes must start with a letter or underscore and contain only letters, numbers, and underscores.')
                full_name = add_group + '_' + add_suffix
                if params.itemByName(full_name):
                    raise ValueError('A parameter named "{}" already exists.'.format(full_name))
                expr = _find_input(inputs, 'pm_add_expression').value.strip()
                unit = _find_input(inputs, 'pm_add_unit').value.strip()
                comment = _find_input(inputs, 'pm_add_comment').value
                if not expr:
                    raise ValueError('Initial expression cannot be empty.')
                value = adsk.core.ValueInput.createByString(expr)
                new_param = params.add(full_name, value, unit, comment)
                if not new_param:
                    raise RuntimeError('Fusion could not create the parameter "{}". Check the expression and unit.'.format(full_name))
                group_map[full_name] = add_group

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
