# Parameter Manager for Autodesk Fusion
　Fusionで、パラメータをグループ化して管理できるアドインです。


**↓新規グループとパラメータの追加の様子↓**
<img width="2402" height="1358" alt="fusion_parameter_manager_add_new_group" src="https://github.com/user-attachments/assets/7517cf11-6050-4331-b435-b3bd82b27000" />

**↓パラメータの選択と値の更新の様子↓**
<img width="2402" height="1358" alt="fusion_parameter_manager_execute_command_from_configure_tab" src="https://github.com/user-attachments/assets/13ff37b5-8db8-45dd-8dbf-96216cdf66f6" />


## インストール方法
1. このGitHubレポジトリを「[Download zip](https://github.com/TomokiIkegami/fusion-parameter-manager/archive/refs/heads/main.zip)」します。
3. ダウンロードしたZIPを展開します（インストール後は削除しても問題ないので、展開先はダウンロードフォルダなど、どこでも大丈夫です) 。
4. Fusionで 「ユーティリティ > アドイン > スクリプトとアドイン」 を開きます。（「Shift + S」でスクリプトのウィンドウを起動しても大丈夫です）
5. 「アドイン」 タブで `+`（追加）を押し、展開した `ParameterManager` フォルダを選択します。
6. `ParameterManager` を選択し、「起動時に実行」をチェックを入れてから 「実行」 します。
7. 起動後は、「ソリッド / サーフェス / メッシュ / シートメタル / プラスチック」 の各タブで共有される 「コンフィギュレーション」 パネルから Parameter Manager を開きます。

## 表示言語
　Parameter ManagerはFusionの言語設定に合わせて、表示言語を切り替えます。Fusionが日本語の場合は日本語で表示し、それ以外の言語では英語で表示します。


## 開発情報
- Python
- Autodesk Fusion API (`adsk.core`, `adsk.fusion`)
- Version: 0.3.5

## LICENSE
　This project is licensed under MIT License. See the LICENSE file for details.
