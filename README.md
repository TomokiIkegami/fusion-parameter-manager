# Parameter Manager for Autodesk Fusion
　Fusionで、パラメータをグループ化して管理できるアドインです。


<img width="2402" height="1358" alt="fusion_parameter_manager_add_new_group" src="https://github.com/user-attachments/assets/7517cf11-6050-4331-b435-b3bd82b27000" />


<img width="2402" height="1358" alt="fusion_parameter_manager_execute_command_from_configure_tab" src="https://github.com/user-attachments/assets/13ff37b5-8db8-45dd-8dbf-96216cdf66f6" />



## インストール方法
1. このGitHubレポジトリを「Download zip」します。
2. ZIPを展開し、`ParameterManager` フォルダをFusionアドイン用フォルダに配置します。
3. Fusionで **ユーティリティ > アドイン > スクリプトとアドイン** を開きます。（「Shift + S」でスクリプトのウィンドウを起動しても大丈夫です）
4. **アドイン** タブで `+`（追加）を押し、展開した `ParameterManager` フォルダを選択します。
5. `ParameterManager` を選択し、「起動時に実行」をチェックを入れてから **実行** します。
6. 起動後は、**SOLID / SURFACE / MESH / SHEET METAL / PLASTIC** 各タブで共有される **CONFIGURE** パネルから Parameter Manager を開きます。


## 開発情報
- Python
- Autodesk Fusion API (`adsk.core`, `adsk.fusion`)
- Version: 0.3.3

## LICENSE
　This project is licensed under MIT License. See the LICENSE file for details.
