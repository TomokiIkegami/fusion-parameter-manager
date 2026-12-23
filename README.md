# Parameter Manager for Autodesk Fusion
　Fusionで、パラメータをグループ化して管理できるアドインです。

## 機能

- Fusionの既存ユーザーパラメータを取得
- 名前の最初の `_` より前をグループ名として自動分類
- `_` を含まないパラメータは `Unclassified` として表示
- グループ割り当てをFusionデザイン内のAttributesに保存
- 選択したユーザーパラメータの名前・式・コメント・グループを編集
- `グループ名_パラメータ名` 形式で新しいユーザーパラメータを追加

## インストール方法

1. このGitHubレポジトリを「Download zip」します。
2. ZIPを展開し、`ParameterManager` フォルダをFusionアドイン用フォルダに配置します。
3. Fusionで **ユーティリティ > アドイン > スクリプトとアドイン** を開きます。（「Shift + S」でスクリプトのウィンドウを起動しても大丈夫です）
4. **アドイン** タブで `+`（追加）を押し、展開した `ParameterManager` フォルダを選択します。
5. `ParameterManager` を選択し、「起動時に実行」 **実行** します。
6. 

## 使い方

1. デザインを開きます。
2. **ユーティリティ > アドイン** パネルに追加される `Parameter Manager` を起動します。
3. 既存パラメータをドロップダウンから選び、名前・Expression・Comment・Assigned groupを編集します。
4. 新しいパラメータを作る場合は、`New parameter group`、`Parameter suffix`、`Initial expression`、`Unit` を入力します。
5. OKを押すと変更が適用されます。

### 命名例

- `lowerArm_xLength`
- `lowerArm_yPosition`
- `suspensionStroke_maxStroke`

既存パラメータ `tireWidth` は自動的に `Unclassified` に入ります。既存パラメータのグループを `tire` に変更すると、グループ割り当て情報を保存します。既存名自体は、名前欄を変更しない限り変更しません。

## 初版の制限・注意

- Fusionの標準パラメータ画面にフォルダを作るものではありません。独自のコマンドダイアログで管理します。
- グループ情報はFusionデザインのAttributesに保存されます。
- グループ割り当てとパラメータ名は別管理です。グループを変更しても既存パラメータ名は自動変更しません。名前欄も同時に編集すれば名前を変更できます。
- 既存パラメータの名前変更は、他の式から参照されている場合に影響する可能性があります。重要なデザインのコピーで先にテストしてください。
- 削除・グループ名変更・複数選択・表形式の一覧編集は次版の候補です。
- Fusion APIのUI挙動はFusionのバージョンにより差が出る場合があります。まずコピーしたデザインで動作確認してください。

## 開発情報

- Python
- Autodesk Fusion API (`adsk.core`, `adsk.fusion`)
- Version: 0.1.0
