# Parameter Manager - Fusion 360 Add-In
# Group-first workflow: select a group, then edit parameters in that group
# or add a new parameter to the selected group.

import adsk.core
import adsk.fusion
import traceback
import json
import os
import re
import tempfile
import threading
import time

_app = None
_ui = None
_handlers = []
_DEBUG_LOG_PATH = os.path.join(
    tempfile.gettempdir(), 'ParameterManager-debug.log')
_CMD_ID = 'ParameterManager_Open'
_CMD_NAME = 'Parameter Manager'
_REOPEN_EVENT_ID = 'ParameterManager_Reopen'
_WORKSPACE_ID = 'FusionSolidEnvironment'
_PANEL_NAME = 'Configure'
_ATTR_GROUP = 'ParameterManager'
_ATTR_KEY = 'groupMap'
_ATTR_ALIAS_KEY = 'parameterAliasMap'
_UNCLASSIFIED = 'Unclassified'
_NO_PARAM = '(No parameters in this group)'
_GROUP_ACTION_NONE = 'No group action'
_GROUP_ACTION_RENAME = 'Rename selected group'
_GROUP_ACTION_DELETE = 'Delete selected group'
_language = 'en'
_TRANSLATIONS = {
    'ja': {
        'Parameter Manager': 'パラメータマネージャー',
        'Configure': 'コンフィギュレーション',
        'Manage user parameters in named groups.': 'ユーザーパラメータをグループごとに管理します。',
        'Close': '閉じる',
        '1. Select a group (or type a new group name).\n2. Edit an existing parameter, or add a new one. The other section is disabled while editing or adding. After applying, the dialog reopens automatically.':
            '1. グループを選択します（新規作成する場合は下の欄に入力）。\n2. 既存パラメータの編集、または新規追加を行います。片方を編集中はもう一方が無効になり、確定後にダイアログが再表示されます。',
        '1. Group': '1. グループ選択',
        'New group name (for new parameter)': '新規追加用のグループ名（任意）',
        '2. Edit parameter': '2. 既存パラメータの編集',
        'Select a parameter in the chosen group to edit its name, expression, or comment.':
            '選択したグループ内のパラメータを選び、表示名・式・コメントを編集します。',
        'Parameter to edit': '編集対象',
        'Parameter name': '表示名',
        'Expression': '式',
        'Comment': 'コメント',
        '3. Add new parameter': '3. パラメータの新規追加',
        'Enter a display name (e.g. zPosition). Fusion stores it as <group>_<name>; Parameter Manager shows the display name. This section is disabled while editing an existing parameter.':
            '追加する表示名（例: zPosition）を入力します。Fusionには <グループ>_<表示名> で保存されます。既存パラメータの編集中は無効になります。',
        'Initial expression': '初期式',
        'Unit': '単位',
        '4. Manage selected group': '4. グループ操作',
        'Rename or delete the group selected in step 1.':
            '手順1で選んだグループの名前変更または削除を行います（削除時は「未分類」へ移動）。',
        'Group action': '操作内容',
        'New group name': '変更後のグループ名',
        'Unclassified': '未分類',
        '(No parameters in this group)': 'このグループにパラメータはありません',
        'No group action': '変更しない',
        'Rename selected group': 'グループ名を変更',
        'Delete selected group': 'グループを削除',
        'Open a Fusion design before using Parameter Manager.':
            '先にFusionのデザインを開いてから実行してください。',
        'Changes were applied, but Parameter Manager could not reopen automatically. It has now been opened manually.':
            '変更は反映されましたが、自動再表示に失敗したため手動で開きました。',
        'Parameter Manager could not confirm the previous close. Your unapplied edits have been restored; review them before applying.':
            '前回の終了状態を確認できなかったため、未反映の入力内容を復元しました。内容を確認してから確定してください。',
        'Parameter Manager error:\n{}': 'エラーが発生しました:\n{}',
        'Could not load parameter details:\n{}': 'パラメータ情報の読み込みに失敗しました:\n{}',
        'The Unclassified group cannot be renamed.': '「未分類」グループは名前を変更できません。',
        'Group names must start with a letter or underscore and contain only letters, numbers, and underscores.':
            'グループ名は英字または「_」で始め、英数字と「_」のみ使用してください。',
        'The new group name is the same as the current name.': '変更後のグループ名が現在の名前と同じです。',
        'A group named "{}" already exists.': 'グループ「{}」は既に存在します。',
        'Cannot rename the group because Fusion parameter "{}" already exists.':
            'Fusionパラメータ「{}」が既に存在するため、グループ名を変更できません。',
        'The Unclassified group cannot be deleted.': '「未分類」グループは削除できません。',
        'Cannot delete this group because "{}" would duplicate a name in Unclassified.':
            '「{}」が「未分類」と重複するため、グループを削除できません。',
        'Select a valid group action.': '有効なグループ操作を選択してください。',
        'Enter a parameter name to add a new parameter.': '追加するパラメータの表示名を入力してください。',
        'A parameter named "{}" already exists in group "{}".':
            'グループ「{}」には「{}」が既に存在します。',
        'A Fusion parameter named "{}" already exists.':
            'Fusionパラメータ「{}」は既に存在します。',
        'Fusion did not accept the parameter name "{}".':
            'Fusionでパラメータ名「{}」を設定できませんでした。',
        'Parameter names must start with a letter or underscore and contain only letters, numbers, and underscores.':
            'パラメータ名は英字または「_」で始め、英数字と「_」のみ使用してください。',
        'A Fusion parameter named "{}" already exists. Choose a different name or group.':
            'Fusionパラメータ「{}」が既に存在します。名前またはグループを変更してください。',
        'Initial expression cannot be empty.': '初期式を入力してください。',
        'Fusion could not create the parameter "{}". Check the expression and unit.':
            'パラメータ「{}」を作成できませんでした。式と単位を確認してください。',
        'The parameter changes were rolled back after the Apply failed.\n\n{}':
            '反映に失敗したため、パラメータの変更を元に戻しました。\n\n{}',
        'The model changes were rolled back after the Apply failed.\n\n{}':
            '反映に失敗したため、モデルの変更を元に戻しました。\n\n{}',
        'The Fusion model may have been partially changed. Rollback could not restore all values; the editor will not be restored to avoid selecting a different parameter.\n\n{}\n\n{}':
            'モデルが一部変更された可能性があります。ロールバックを完了できなかったため、誤選択を防ぐ目的で入力内容は復元しません。\n\n{}\n\n{}',
        'The Fusion model may have been partially changed. The editor will not be restored to avoid selecting a different parameter. Verify the model before retrying.\n\n{}':
            'モデルが一部変更された可能性があります。誤選択を防ぐ目的で入力内容は復元しません。再実行前にモデルを確認してください。\n\n{}',
        'Parameter Manager could not apply the changes:\n{}':
            '変更を反映できませんでした:\n{}',
        'Close without applying your changes?\nSelect No to return to editing.':
            '変更を反映せずに閉じますか？\n編集に戻る場合は「いいえ」を選択してください。',
        'Your unapplied edits have been restored; review them before applying.':
            '未反映の入力内容を復元しました。内容を確認してから確定してください。',
        'Parameter Manager could not return to editing. Your unapplied edits are preserved; reopen it manually to restore them.':
            '編集画面に戻れませんでした。入力内容は保持されているため、手動で開き直して復元してください。',
        'Parameter Manager could not return to editing. Your unapplied edits are preserved; reopen it manually to restore them.\n{}':
            '編集画面に戻れませんでした。入力内容は保持されているため、手動で開き直して復元してください。\n{}',
        'Changes were applied, but Parameter Manager could not reopen. Reopen it manually; the previous selection will be restored.':
            '変更は反映されましたが、再表示に失敗しました。手動で開き直すと前回の選択状態が復元されます。',
        'Changes were applied, but Parameter Manager could not reopen. Reopen it manually; the previous selection will be restored.\n{}':
            '変更は反映されましたが、再表示に失敗しました。手動で開き直すと前回の選択状態が復元されます。\n{}',
        'Failed to start Parameter Manager:\n{}': '起動に失敗しました:\n{}',
        'Failed to stop Parameter Manager:\n{}': '終了に失敗しました:\n{}',
    },
}
_reopen_after_execute = False
_next_selection = None
_reopen_timer = None
_pending_close_snapshot = None
_restore_input_snapshot = None
_pending_reopen_error = None
_failed_apply_may_have_mutated = False
_RESTORE_STRING_INPUT_IDS = (
    'pm_new_group', 'pm_name', 'pm_expression', 'pm_comment',
    'pm_add_suffix', 'pm_add_expression', 'pm_add_unit',
    'pm_add_comment', 'pm_group_rename')


def _tr(text):
    return _TRANSLATIONS.get(_language, {}).get(text, text)


def _selected_group(dropdown):
    selected = _selected_name(dropdown)
    return _UNCLASSIFIED if selected == _tr(_UNCLASSIFIED) else selected


def _selected_group_action(dropdown):
    selected = _selected_name(dropdown)
    for action in (
            _GROUP_ACTION_NONE, _GROUP_ACTION_RENAME, _GROUP_ACTION_DELETE):
        if selected == _tr(action):
            return action
    return selected


def _debug_log(message):
    timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
    with open(_DEBUG_LOG_PATH, 'a', encoding='utf-8') as log_file:
        log_file.write('[{}] {}\n'.format(timestamp, message))


def _detect_language():
    try:
        fusion_language = _app.preferences.generalPreferences.userLanguage
        if fusion_language == adsk.core.UserLanguages.JapaneseLanguage:
            return 'ja'
    except Exception:
        _debug_log(
            'Could not detect Fusion UI language; using English.\n{}'
            .format(traceback.format_exc()))
    return 'en'


def _toolbar_panel_by_name(workspace, panel_name):
    panels = workspace.toolbarPanels
    for index in range(panels.count):
        panel = panels.item(index)
        if panel and panel.name.strip().lower() in (
                panel_name.lower(), _tr(panel_name).lower()):
            return panel
    return None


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


def _get_parameter_alias_map(design):
    attr = design.attributes.itemByName(_ATTR_GROUP, _ATTR_ALIAS_KEY)
    if not attr:
        return {}
    try:
        data = json.loads(attr.value)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_group_map(design, group_map, alias_map):
    old = design.attributes.itemByName(_ATTR_GROUP, _ATTR_KEY)
    if old:
        old.deleteMe()
    design.attributes.add(_ATTR_GROUP, _ATTR_KEY,
                          json.dumps(group_map, ensure_ascii=False))
    old_aliases = design.attributes.itemByName(_ATTR_GROUP, _ATTR_ALIAS_KEY)
    if old_aliases:
        old_aliases.deleteMe()
    design.attributes.add(_ATTR_GROUP, _ATTR_ALIAS_KEY,
                          json.dumps(alias_map, ensure_ascii=False))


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


def _parameter_display_name(param, alias_map):
    return alias_map.get(param.name, param.name)


def _parameters_in_group(design, group_map, group_name, alias_map=None):
    alias_map = alias_map or {}
    params = [p for p in _all_user_parameters(design)
              if _group_for_parameter(p, group_map) == group_name]
    params.sort(key=lambda p: _parameter_display_name(p, alias_map).lower())
    return params


def _validate_parameter_name(name):
    if not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', name):
        raise ValueError(_tr(
            'Parameter names must start with a letter or underscore and contain only letters, numbers, and underscores.'))


def _rename_group(
        design, old_group, new_group, group_map, alias_map,
        on_mutation=None, rollback_actions=None):
    if old_group == _UNCLASSIFIED:
        raise ValueError(_tr('The Unclassified group cannot be renamed.'))
    if not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', new_group):
        raise ValueError(_tr(
            'Group names must start with a letter or underscore and contain only letters, numbers, and underscores.'))
    if new_group == old_group:
        raise ValueError(_tr('The new group name is the same as the current name.'))
    if new_group in _groups_for_design(design, group_map):
        raise ValueError(_tr('A group named "{}" already exists.').format(new_group))

    params = design.userParameters
    group_params = _parameters_in_group(design, group_map, old_group, alias_map)
    rename_pairs = []
    planned_names = set()
    for param in group_params:
        old_name = param.name
        if old_name in alias_map:
            new_name = '{}_{}'.format(new_group, alias_map[old_name])
            if new_name in planned_names or params.itemByName(new_name):
                raise ValueError(
                    _tr('Cannot rename the group because Fusion parameter "{}" already exists.')
                    .format(new_name))
            planned_names.add(new_name)
            rename_pairs.append((param, old_name, new_name))

    if rename_pairs and on_mutation:
        on_mutation()
    for param, old_name, new_name in rename_pairs:
        if rollback_actions is not None:
            rollback_actions.append((param, 'name', old_name))
        param.name = new_name
        group_map.pop(old_name, None)
        alias_map[new_name] = alias_map.pop(old_name)
        group_map[new_name] = new_group

    for param in group_params:
        group_map[param.name] = new_group

    for name, assigned_group in list(group_map.items()):
        if assigned_group == old_group and not params.itemByName(name):
            group_map.pop(name, None)


def _delete_group(design, group_name, group_map, alias_map):
    if group_name == _UNCLASSIFIED:
        raise ValueError(_tr('The Unclassified group cannot be deleted.'))

    group_params = _parameters_in_group(design, group_map, group_name, alias_map)
    unclassified_names = {
        _parameter_display_name(param, alias_map)
        for param in _parameters_in_group(
            design, group_map, _UNCLASSIFIED, alias_map)
    }
    for param in group_params:
        display_name = _parameter_display_name(param, alias_map)
        if display_name in unclassified_names:
            raise ValueError(
                _tr('Cannot delete this group because "{}" would duplicate a name in Unclassified.')
                .format(display_name))
        unclassified_names.add(display_name)

    params = design.userParameters
    for param in group_params:
        group_map[param.name] = _UNCLASSIFIED
    for name, assigned_group in list(group_map.items()):
        if assigned_group == group_name and not params.itemByName(name):
            group_map.pop(name, None)


def _find_input(inputs, input_id):
    return inputs.itemById(input_id)


def _edit_parameter_values(inputs):
    return tuple(_find_input(inputs, input_id).value
                 for input_id in ('pm_name', 'pm_expression', 'pm_comment'))


def _new_parameter_input_active(inputs):
    new_group = _find_input(inputs, 'pm_new_group').value.strip()
    add_values = tuple(_find_input(inputs, input_id).value.strip()
                       for input_id in (
                           'pm_add_suffix', 'pm_add_expression',
                           'pm_add_unit', 'pm_add_comment'))
    return bool(new_group) or add_values != ('', '0 mm', 'mm', '')


def _has_unapplied_changes(inputs, edit_baseline):
    return (
        _edit_parameter_values(inputs) != edit_baseline
        or _new_parameter_input_active(inputs)
        or _selected_group_action(_find_input(inputs, 'pm_group_action'))
        != _GROUP_ACTION_NONE
    )


def _snapshot_command_inputs(inputs):
    snapshot = {
        'pm_group': _selected_group(_find_input(inputs, 'pm_group')),
        'pm_parameter': _selected_name(_find_input(inputs, 'pm_parameter')),
        'pm_group_action': _selected_group_action(
            _find_input(inputs, 'pm_group_action')),
    }
    for input_id in _RESTORE_STRING_INPUT_IDS:
        snapshot[input_id] = _find_input(inputs, input_id).value
    return snapshot


def _update_parameter_editor_state(inputs, edit_baseline):
    adding = _new_parameter_input_active(inputs)
    editing = _edit_parameter_values(inputs) != edit_baseline
    group_action = _selected_group_action(_find_input(inputs, 'pm_group_action'))
    managing_group = group_action != _GROUP_ACTION_NONE

    for input_id in ('pm_edit_title', 'pm_parameter', 'pm_name', 'pm_expression', 'pm_comment'):
        command_input = _find_input(inputs, input_id)
        if command_input:
            command_input.isEnabled = not adding and not managing_group
    for input_id in (
            'pm_add_title', 'pm_add_suffix', 'pm_add_expression',
            'pm_add_unit', 'pm_add_comment'):
        command_input = _find_input(inputs, input_id)
        if command_input:
            command_input.isEnabled = not editing and not managing_group
    _find_input(inputs, 'pm_new_group').isEnabled = not managing_group
    _find_input(inputs, 'pm_group_rename').isEnabled = (
        group_action == _GROUP_ACTION_RENAME)


def _selected_name(dropdown):
    if not dropdown or not dropdown.selectedItem:
        return ''
    return dropdown.selectedItem.name


def _populate_dropdown(
        dropdown, values, selected='', fallback='', translate_values=()):
    dropdown.listItems.clear()
    if not values:
        values = [fallback] if fallback else [_UNCLASSIFIED]
    found = False
    for value in values:
        is_selected = (value == selected)
        label = _tr(value) if value in translate_values else value
        dropdown.listItems.add(label, is_selected, '')
        found = found or is_selected
    if not found and dropdown.listItems.count:
        dropdown.listItems.item(0).isSelected = True


def _refresh_parameter_dropdown_for_group(
        inputs, design, group_map, alias_map, selected=None):
    group_name = _selected_group(_find_input(inputs, 'pm_group'))
    param_dd = _find_input(inputs, 'pm_parameter')
    names = [_parameter_display_name(p, alias_map)
             for p in _parameters_in_group(design, group_map, group_name, alias_map)]
    current = _selected_name(param_dd) if selected is None else selected
    _populate_dropdown(
        param_dd, names,
        current if current in names else (names[0] if names else ''),
        fallback=_NO_PARAM, translate_values=(_NO_PARAM,)
    )


def _selected_parameter(inputs, design, group_map, alias_map):
    group_name = _selected_group(_find_input(inputs, 'pm_group'))
    display_name = _selected_name(_find_input(inputs, 'pm_parameter'))
    if not display_name or display_name == _tr(_NO_PARAM):
        return None
    return next(
        (param for param in _parameters_in_group(
            design, group_map, group_name, alias_map)
         if _parameter_display_name(param, alias_map) == display_name),
        None
    )


def _load_selected_parameter(inputs, design, group_map, alias_map):
    param = _selected_parameter(inputs, design, group_map, alias_map)
    if not param:
        _find_input(inputs, 'pm_name').value = ''
        _find_input(inputs, 'pm_expression').value = ''
        _find_input(inputs, 'pm_comment').value = ''
        return
    _find_input(inputs, 'pm_name').value = _parameter_display_name(param, alias_map)
    _find_input(inputs, 'pm_expression').value = param.expression
    _find_input(inputs, 'pm_comment').value = param.comment


def _add_handlers(event, handler, command_handlers=None):
    event.add(handler)
    _handlers.append(handler)
    if command_handlers is not None:
        command_handlers.append(handler)


class CommandCreatedHandler(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        global _next_selection, _restore_input_snapshot
        global _pending_reopen_error, _pending_close_snapshot
        global _reopen_after_execute
        try:
            design = _active_design()
            if not design:
                _ui.messageBox(_tr(
                    'Open a Fusion design before using Parameter Manager.'))
                return

            recovery_error = _pending_reopen_error
            restore_snapshot = _restore_input_snapshot
            if recovery_error == 'apply':
                _ui.messageBox(
                    _tr('Changes were applied, but Parameter Manager could not reopen automatically. It has now been opened manually.'))
            elif recovery_error == 'close':
                restore_snapshot = _pending_close_snapshot
                _ui.messageBox(
                    _tr('Parameter Manager could not confirm the previous close. Your unapplied edits have been restored; review them before applying.'))

            group_map = _get_group_map(design)
            alias_map = _get_parameter_alias_map(design)
            cmd = args.command
            cmd.isExecutedWhenPreEmpted = False
            cmd.cancelButtonText = _tr('Close')
            inputs = cmd.commandInputs

            inputs.addTextBoxCommandInput(
                'pm_info', _tr('Parameter Manager'),
                _tr('1. Select a group (or type a new group name).\n2. Edit an existing parameter, or add a new one. The other section is disabled while editing or adding. After applying, the dialog reopens automatically.'),
                2, True)

            # Step 1: Select or create group
            groups = _groups_for_design(design, group_map)
            preferred_group, preferred_parameter = _next_selection or ('', '')
            if restore_snapshot:
                preferred_group = restore_snapshot.get('pm_group', preferred_group)
                preferred_parameter = restore_snapshot.get(
                    'pm_parameter', preferred_parameter)
            group_dd = inputs.addDropDownCommandInput(
                'pm_group', _tr('1. Group'),
                adsk.core.DropDownStyles.TextListDropDownStyle)
            _populate_dropdown(
                group_dd, groups,
                preferred_group if preferred_group in groups else groups[0],
                translate_values=(_UNCLASSIFIED,))

            inputs.addStringValueInput(
                'pm_new_group', _tr('New group name (for new parameter)'), '')

            # Step 2: Edit existing parameter in selected group
            inputs.addTextBoxCommandInput(
                'pm_edit_title', _tr('2. Edit parameter'),
                _tr('Select a parameter in the chosen group to edit its name, expression, or comment.'),
                2, True)

            param_dd = inputs.addDropDownCommandInput(
                'pm_parameter', _tr('Parameter to edit'),
                adsk.core.DropDownStyles.TextListDropDownStyle)

            inputs.addStringValueInput('pm_name', _tr('Parameter name'), '')
            inputs.addStringValueInput('pm_expression', _tr('Expression'), '')
            inputs.addStringValueInput('pm_comment', _tr('Comment'), '')

            # Step 3: Add new parameter to selected/new group
            inputs.addTextBoxCommandInput(
                'pm_add_title', _tr('3. Add new parameter'),
                _tr('Enter a display name (e.g. zPosition). Fusion stores it as <group>_<name>; Parameter Manager shows the display name. This section is disabled while editing an existing parameter.'),
                2, True)
            inputs.addStringValueInput(
                'pm_add_suffix', _tr('Parameter name'), '')
            inputs.addStringValueInput(
                'pm_add_expression', _tr('Initial expression'), '0 mm')
            inputs.addStringValueInput('pm_add_unit', _tr('Unit'), 'mm')
            inputs.addStringValueInput('pm_add_comment', _tr('Comment'), '')

            inputs.addTextBoxCommandInput(
                'pm_group_manage_title', _tr('4. Manage selected group'),
                _tr('Rename or delete the group selected in step 1.'),
                1, True)
            group_action = inputs.addDropDownCommandInput(
                'pm_group_action', _tr('Group action'),
                adsk.core.DropDownStyles.TextListDropDownStyle)
            _populate_dropdown(
                group_action,
                [_GROUP_ACTION_NONE, _GROUP_ACTION_RENAME,
                 _GROUP_ACTION_DELETE],
                _GROUP_ACTION_NONE,
                translate_values=(
                    _GROUP_ACTION_NONE, _GROUP_ACTION_RENAME,
                    _GROUP_ACTION_DELETE))
            inputs.addStringValueInput(
                'pm_group_rename', _tr('New group name'), '')

            _refresh_parameter_dropdown_for_group(
                inputs, design, group_map, alias_map, preferred_parameter)
            _load_selected_parameter(inputs, design, group_map, alias_map)

            if restore_snapshot:
                for input_id in _RESTORE_STRING_INPUT_IDS:
                    if input_id not in (
                            'pm_name', 'pm_expression', 'pm_comment'):
                        _find_input(inputs, input_id).value = restore_snapshot[input_id]
                _populate_dropdown(
                    group_action,
                    [_GROUP_ACTION_NONE, _GROUP_ACTION_RENAME,
                     _GROUP_ACTION_DELETE],
                    restore_snapshot['pm_group_action'],
                    translate_values=(
                        _GROUP_ACTION_NONE, _GROUP_ACTION_RENAME,
                        _GROUP_ACTION_DELETE))

            on_input = InputChangedHandler()
            on_input.reset_edit_baseline(inputs)
            if restore_snapshot:
                for input_id in ('pm_name', 'pm_expression', 'pm_comment'):
                    _find_input(inputs, input_id).value = restore_snapshot[input_id]
                _update_parameter_editor_state(inputs, on_input._edit_baseline)
            on_execute = ExecuteHandler()
            on_destroy = CommandDestroyedHandler()
            on_destroy.set_edit_baseline(on_input._edit_baseline)
            command_handlers = []
            on_destroy.set_command_handlers(command_handlers)
            _add_handlers(cmd.inputChanged, on_input, command_handlers)
            _add_handlers(cmd.execute, on_execute, command_handlers)
            _add_handlers(cmd.destroy, on_destroy, command_handlers)
            _debug_log(
                'Command opened; handlers total={}, command handlers={}'
                .format(len(_handlers), len(command_handlers)))
            if recovery_error == 'apply':
                _reopen_after_execute = False
            elif recovery_error == 'close':
                _pending_close_snapshot = None
            if recovery_error:
                _pending_reopen_error = None
            _restore_input_snapshot = None
            _next_selection = None
        except:
            _ui.messageBox(_tr('Parameter Manager error:\n{}').format(
                traceback.format_exc()))


class InputChangedHandler(adsk.core.InputChangedEventHandler):
    def reset_edit_baseline(self, inputs):
        self._edit_baseline = _edit_parameter_values(inputs)
        _update_parameter_editor_state(inputs, self._edit_baseline)

    def notify(self, args):
        try:
            changed = args.input
            if changed.id in (
                    'pm_new_group', 'pm_add_suffix', 'pm_add_expression',
                    'pm_add_unit', 'pm_add_comment',
                    'pm_name', 'pm_expression', 'pm_comment',
                    'pm_group_action', 'pm_group_rename'):
                _update_parameter_editor_state(args.inputs, self._edit_baseline)
                return
            if changed.id not in ('pm_group', 'pm_parameter'):
                return
            design = _active_design()
            if not design:
                return
            group_map = _get_group_map(design)
            alias_map = _get_parameter_alias_map(design)
            if changed.id == 'pm_group':
                _refresh_parameter_dropdown_for_group(
                    args.inputs, design, group_map, alias_map)
            _load_selected_parameter(args.inputs, design, group_map, alias_map)
            self.reset_edit_baseline(args.inputs)
        except:
            _ui.messageBox(_tr('Could not load parameter details:\n{}').format(
                traceback.format_exc()))


class ExecuteHandler(adsk.core.CommandEventHandler):
    def notify(self, args):
        global _reopen_after_execute, _next_selection
        global _failed_apply_may_have_mutated
        mutation_started = False
        parameter_edit_started = False
        untracked_model_mutation = False
        rollback_actions = []
        metadata_save_started = False
        original_group_map = None
        original_alias_map = None

        def mark_model_mutation():
            nonlocal mutation_started
            mutation_started = True

        _failed_apply_may_have_mutated = False
        try:
            design = _active_design()
            if not design:
                return
            inputs = args.command.commandInputs
            group_map = _get_group_map(design)
            alias_map = _get_parameter_alias_map(design)
            original_group_map = dict(group_map)
            original_alias_map = dict(alias_map)
            params = design.userParameters

            selected_group = _selected_group(_find_input(inputs, 'pm_group')) or _UNCLASSIFIED
            selected_parameter = _selected_name(_find_input(inputs, 'pm_parameter'))
            group_action = _selected_group_action(
                _find_input(inputs, 'pm_group_action'))
            if group_action == _GROUP_ACTION_RENAME:
                new_group_name = _find_input(inputs, 'pm_group_rename').value.strip()
                _rename_group(
                    design, selected_group, new_group_name, group_map,
                    alias_map, mark_model_mutation, rollback_actions)
                mark_model_mutation()
                metadata_save_started = True
                _save_group_map(design, group_map, alias_map)
                _next_selection = (
                    new_group_name, selected_parameter)
                _reopen_after_execute = True
                return
            if group_action == _GROUP_ACTION_DELETE:
                _delete_group(design, selected_group, group_map, alias_map)
                mark_model_mutation()
                metadata_save_started = True
                _save_group_map(design, group_map, alias_map)
                _next_selection = (_UNCLASSIFIED, '')
                _reopen_after_execute = True
                return
            if group_action != _GROUP_ACTION_NONE:
                raise ValueError(_tr('Select a valid group action.'))

            new_group = _find_input(inputs, 'pm_new_group').value.strip()
            target_group = new_group if new_group else selected_group

            add_name = _find_input(inputs, 'pm_add_suffix').value.strip()
            adding = _new_parameter_input_active(inputs)
            if adding and not add_name:
                raise ValueError(_tr(
                    'Enter a parameter name to add a new parameter.'))

            # Adding a parameter and editing an existing one are separate actions.
            param = _selected_parameter(inputs, design, group_map, alias_map)
            if param and not adding:
                requested_name = _find_input(inputs, 'pm_name').value.strip()
                expression = _find_input(inputs, 'pm_expression').value.strip()
                comment = _find_input(inputs, 'pm_comment').value

                if requested_name and expression:
                    if requested_name != _parameter_display_name(param, alias_map):
                        _validate_parameter_name(requested_name)
                    old_name = param.name
                    has_alias = old_name in alias_map
                    new_name = ('{}_{}'.format(target_group, requested_name)
                                if has_alias else requested_name)

                    for existing in _parameters_in_group(
                            design, group_map, target_group, alias_map):
                        if (existing.name != old_name
                                and _parameter_display_name(existing, alias_map) == requested_name):
                            raise ValueError(
                                _tr('A parameter named "{}" already exists in group "{}".')
                                .format(requested_name, target_group))

                    if new_name != old_name and params.itemByName(new_name):
                        raise ValueError(
                            _tr('A Fusion parameter named "{}" already exists.').format(new_name))

                    old_expression = param.expression
                    old_comment = param.comment
                    parameter_edit_started = True
                    if new_name != old_name:
                        rollback_actions.append((param, 'name', old_name))
                        mark_model_mutation()
                        param.name = new_name
                        if param.name != new_name:
                            raise ValueError(_tr(
                                'Fusion did not accept the parameter name "{}".')
                                .format(new_name))

                    rollback_actions.append(
                        (param, 'expression', old_expression))
                    mark_model_mutation()
                    param.expression = expression

                    rollback_actions.append((param, 'comment', old_comment))
                    mark_model_mutation()
                    param.comment = comment
                    group_map.pop(old_name, None)
                    alias_map.pop(old_name, None)
                    group_map[new_name] = target_group
                    if has_alias:
                        alias_map[new_name] = requested_name
                    selected_parameter = _parameter_display_name(param, alias_map)


            # Add a new parameter when its name is filled.
            if add_name:
                if not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', target_group):
                    raise ValueError(_tr(
                        'Group names must start with a letter or underscore and contain only letters, numbers, and underscores.'))
                _validate_parameter_name(add_name)
                if any(_parameter_display_name(param, alias_map) == add_name
                       for param in _parameters_in_group(
                           design, group_map, target_group, alias_map)):
                    raise ValueError(
                        _tr('A parameter named "{}" already exists in group "{}".')
                        .format(add_name, target_group))
                fusion_name = '{}_{}'.format(target_group, add_name)
                if params.itemByName(fusion_name):
                    raise ValueError(
                        _tr('A Fusion parameter named "{}" already exists. Choose a different name or group.')
                        .format(fusion_name))
                expr = _find_input(inputs, 'pm_add_expression').value.strip()
                unit = _find_input(inputs, 'pm_add_unit').value.strip()
                comment = _find_input(inputs, 'pm_add_comment').value
                if not expr:
                    raise ValueError(_tr('Initial expression cannot be empty.'))
                value = adsk.core.ValueInput.createByString(expr)
                untracked_model_mutation = True
                mark_model_mutation()
                new_param = params.add(fusion_name, value, unit, comment)
                if not new_param:
                    raise RuntimeError(_tr(
                        'Fusion could not create the parameter "{}". Check the expression and unit.')
                        .format(fusion_name))
                group_map[fusion_name] = target_group
                alias_map[fusion_name] = add_name
                selected_parameter = add_name
                selected_group = target_group

            mark_model_mutation()
            metadata_save_started = True
            _save_group_map(design, group_map, alias_map)
            _next_selection = (selected_group, selected_parameter)
            _reopen_after_execute = True
        except:
            error_message = traceback.format_exc()
            rollback_errors = []
            for param, attribute, original_value in reversed(rollback_actions):
                try:
                    setattr(param, attribute, original_value)
                except Exception as rollback_error:
                    rollback_errors.append(
                        '{} rollback failed: {}\n{}'.format(
                            attribute, rollback_error, traceback.format_exc()))
            if (metadata_save_started
                    and original_group_map is not None
                    and original_alias_map is not None
                    and not rollback_errors):
                try:
                    _save_group_map(
                        design, original_group_map, original_alias_map)
                except Exception:
                    rollback_errors.append(
                        'Group metadata rollback failed:\n{}'.format(
                            traceback.format_exc()))

            if rollback_errors:
                _failed_apply_may_have_mutated = True
                error_message = (
                    _tr('The Fusion model may have been partially changed. Rollback could not restore all values; the editor will not be restored to avoid selecting a different parameter.\n\n{}\n\n{}')
                    .format(error_message, '\n'.join(rollback_errors)))
            elif parameter_edit_started:
                mutation_started = False
                _failed_apply_may_have_mutated = False
                error_message = (
                    _tr('The parameter changes were rolled back after the Apply failed.\n\n{}')
                    .format(error_message))
            elif ((rollback_actions or metadata_save_started)
                  and not untracked_model_mutation):
                mutation_started = False
                _failed_apply_may_have_mutated = False
                error_message = (
                    _tr('The model changes were rolled back after the Apply failed.\n\n{}')
                    .format(error_message))
            elif mutation_started:
                _failed_apply_may_have_mutated = True
                error_message = (
                    _tr('The Fusion model may have been partially changed. The editor will not be restored to avoid selecting a different parameter. Verify the model before retrying.\n\n{}')
                    .format(error_message))
            _ui.messageBox(
                _tr('Parameter Manager could not apply the changes:\n{}')
                .format(error_message))


def _fire_reopen_event(app):
    global _reopen_after_execute, _next_selection, _reopen_timer
    global _pending_close_snapshot, _pending_reopen_error
    last_error = 'Fusion did not accept the custom event.'
    for _ in range(20):
        if not _reopen_after_execute and _pending_close_snapshot is None:
            _reopen_timer = None
            return
        try:
            if app.fireCustomEvent(_REOPEN_EVENT_ID):
                _reopen_timer = None
                return
        except Exception:
            last_error = traceback.format_exc()
        time.sleep(0.1)

    if _reopen_after_execute:
        _pending_reopen_error = 'apply'
    elif _pending_close_snapshot is not None:
        _pending_reopen_error = 'close'
    _reopen_timer = None
    _debug_log(
        'Could not dispatch the recovery event; pending operation={} '
        'was preserved. Reopen Parameter Manager manually. {}'.format(
            _pending_reopen_error, last_error))


class CommandDestroyedHandler(adsk.core.CommandEventHandler):
    def set_edit_baseline(self, edit_baseline):
        self._edit_baseline = edit_baseline

    def set_command_handlers(self, command_handlers):
        self._command_handlers = command_handlers

    def notify(self, _args):
        global _reopen_timer, _pending_close_snapshot
        global _failed_apply_may_have_mutated
        try:
            if _failed_apply_may_have_mutated:
                _failed_apply_may_have_mutated = False
                _pending_close_snapshot = None
                _debug_log(
                    'Command destroyed after a failed Apply that may have '
                    'mutated the model; stale input restoration was skipped.')
                return
            if not _reopen_after_execute:
                inputs = _args.command.commandInputs
                if not _has_unapplied_changes(inputs, self._edit_baseline):
                    return
                _pending_close_snapshot = _snapshot_command_inputs(inputs)
            if _reopen_timer:
                _reopen_timer.cancel()
            _reopen_timer = threading.Timer(
                0.1, _fire_reopen_event, args=(_app,))
            _reopen_timer.daemon = True
            _reopen_timer.start()
        finally:
            removed = 0
            for handler in self._command_handlers:
                if handler in _handlers:
                    _handlers.remove(handler)
                    removed += 1
            self._command_handlers.clear()
            _debug_log(
                'Command destroyed; handlers released={}, remaining={}'
                .format(removed, len(_handlers)))


class ReopenCommandHandler(adsk.core.CustomEventHandler):
    def notify(self, _args):
        global _reopen_after_execute, _next_selection
        global _pending_close_snapshot, _restore_input_snapshot
        global _pending_reopen_error
        if _reopen_after_execute:
            _reopen_after_execute = False
            try:
                cmd_def = _ui.commandDefinitions.itemById(_CMD_ID)
                if cmd_def and cmd_def.execute():
                    return
                _pending_reopen_error = 'apply'
                _ui.messageBox(
                    _tr('Changes were applied, but Parameter Manager could not reopen. Reopen it manually; the previous selection will be restored.'))
            except:
                _pending_reopen_error = 'apply'
                _ui.messageBox(
                    _tr('Changes were applied, but Parameter Manager could not reopen. Reopen it manually; the previous selection will be restored.\n{}')
                    .format(traceback.format_exc()))
            return

        snapshot = _pending_close_snapshot
        if snapshot is None:
            return
        _pending_close_snapshot = None
        try:
            result = _ui.messageBox(
                _tr('Close without applying your changes?\nSelect No to return to editing.'),
                _tr('Parameter Manager'),
                adsk.core.MessageBoxButtonTypes.YesNoButtonType)
            if result == adsk.core.DialogResults.DialogYes:
                return

            _restore_input_snapshot = snapshot
            cmd_def = _ui.commandDefinitions.itemById(_CMD_ID)
            if cmd_def and cmd_def.execute():
                return
            _restore_input_snapshot = None
            _pending_close_snapshot = snapshot
            _pending_reopen_error = 'close'
            _ui.messageBox(
                _tr('Parameter Manager could not return to editing. Your unapplied edits are preserved; reopen it manually to restore them.'))
        except:
            _restore_input_snapshot = None
            _pending_close_snapshot = snapshot
            _pending_reopen_error = 'close'
            _ui.messageBox(
                _tr('Parameter Manager could not return to editing. Your unapplied edits are preserved; reopen it manually to restore them.\n{}')
                .format(traceback.format_exc()))


def run(context):
    global _app, _ui, _reopen_after_execute, _next_selection, _reopen_timer
    global _pending_close_snapshot, _restore_input_snapshot
    global _pending_reopen_error, _failed_apply_may_have_mutated
    global _language
    try:
        if _reopen_timer:
            _reopen_timer.cancel()
            _reopen_timer = None
        _reopen_after_execute = False
        _next_selection = None
        _pending_close_snapshot = None
        _restore_input_snapshot = None
        _pending_reopen_error = None
        _failed_apply_may_have_mutated = False
        _app = adsk.core.Application.get()
        _ui = _app.userInterface
        with open(_DEBUG_LOG_PATH, 'w', encoding='utf-8') as log_file:
            log_file.write('Parameter Manager debug log\n')
        _debug_log('Add-in run() started')
        _language = _detect_language()
        _debug_log('Detected Fusion UI language: {}'.format(_language))

        _app.unregisterCustomEvent(_REOPEN_EVENT_ID)
        reopen_event = _app.registerCustomEvent(_REOPEN_EVENT_ID)
        if not reopen_event:
            raise RuntimeError('Could not register the Parameter Manager reopen event.')
        _add_handlers(reopen_event, ReopenCommandHandler())

        cmd_defs = _ui.commandDefinitions
        existing = cmd_defs.itemById(_CMD_ID)
        if existing:
            existing.deleteMe()

        cmd_def = cmd_defs.addButtonDefinition(
            _CMD_ID, _tr(_CMD_NAME),
            _tr('Manage user parameters in named groups.'),
            '')
        on_created = CommandCreatedHandler()
        _add_handlers(cmd_def.commandCreated, on_created)

        workspace = _ui.workspaces.itemById(_WORKSPACE_ID)
        panel = _toolbar_panel_by_name(workspace, _PANEL_NAME)
        if not panel:
            panel_names = [
                '{} ({})'.format(
                    workspace.toolbarPanels.item(index).name,
                    workspace.toolbarPanels.item(index).id)
                for index in range(workspace.toolbarPanels.count)]
            raise RuntimeError(
                'Could not find the "{}" toolbar panel. Available panels '
                '(name and ID): {}'
                .format(_tr(_PANEL_NAME), ', '.join(panel_names)))
        control = panel.controls.itemById(_CMD_ID)
        if not control:
            panel.controls.addCommand(cmd_def)
    except:
        if _ui:
            _ui.messageBox(_tr('Failed to start Parameter Manager:\n{}').format(
                traceback.format_exc()))


def stop(context):
    global _reopen_after_execute, _next_selection, _reopen_timer
    global _pending_close_snapshot, _restore_input_snapshot
    global _pending_reopen_error, _failed_apply_may_have_mutated
    try:
        if _reopen_timer:
            _reopen_timer.cancel()
            _reopen_timer = None
        _reopen_after_execute = False
        _next_selection = None
        _pending_close_snapshot = None
        _restore_input_snapshot = None
        _pending_reopen_error = None
        _failed_apply_may_have_mutated = False
        if _ui:
            workspace = _ui.workspaces.itemById(_WORKSPACE_ID)
            panel = _toolbar_panel_by_name(workspace, _PANEL_NAME)
            if panel:
                control = panel.controls.itemById(_CMD_ID)
                if control:
                    control.deleteMe()
            cmd_def = _ui.commandDefinitions.itemById(_CMD_ID)
            if cmd_def:
                cmd_def.deleteMe()
            _app.unregisterCustomEvent(_REOPEN_EVENT_ID)
        _handlers.clear()
        _debug_log('Add-in stopped; handlers remaining={}'.format(len(_handlers)))
    except:
        if _ui:
            _ui.messageBox(_tr('Failed to stop Parameter Manager:\n{}').format(
                traceback.format_exc()))