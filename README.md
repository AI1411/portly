# portly

開発サーバーの起動時に「ポートが使用中」と表示されたら、そのポートで待ち受けているローカルプロセスを調べます。

## インストール

Apple Silicon 搭載の macOS 15 以降に対応しています。ビルドには Xcode Command Line Tools が必要です。

```sh
brew install ai1411/tap/portly
brew test ai1411/tap/portly
```

Homebrew が Python 3.13 を管理し、Blood 0.0.26 はビルド時だけ使用します。標準の `lsof` と `ps` を使用します。表示できるのは実行ユーザーから見える待受だけです。

<details>
<summary>ソースから開発する場合</summary>

Blood 0.0.26 と Python 3.13 を用意し、リポジトリ直下で実行します。

```sh
make check
```

</details>

## 拡張機能

`./portly watch` は1秒ごとに変化を表示します。`./portly kill 3000` は所有者が一意の自プロセスに限り、端末で PID を再入力して再照合後に SIGTERM を送ります。

## 3000 番ポートを使っているプロセスを調べる

```sh
portly who 3000
```

```text
PROTO  LISTEN ADDRESS  PID    PROCESS  UPTIME
TCP    127.0.0.1:3000  12432  node     2h 14m
```

この例では、PID `12432` の Node.js プロセスがローカルで待ち受けています。既存のサーバーを動かしたままにしたい場合は、別の空きポートを探せます。

## コマンド

| コマンド | 用途 |
| --- | --- |
| `portly` | ローカルの待ち受けポートを一覧表示する |
| `portly free` | 現時点で使えるポートの候補を表示する |
| `portly watch` | サーバーの起動や終了に合わせて一覧を更新する |
| `portly kill 3000` | 対象プロセスを表示し、確認後に終了を要求する |

空きポートの表示からサーバーの起動までに、別のプロセスが同じポートを取得する可能性があります。

## 開発計画

- [x] 待ち受けアドレス、ポート、PID、プロセス名を対応付ける
- [x] 同じポートを複数のプロセスが使う場合や、権限不足で詳細を取得できない場合を区別する
- [x] 終了操作の直前に対象を再確認し、プロセスが入れ替わっていたら中止する

## 設計と実装タスク

[要件定義](docs/requirements.md) · [詳細設計](docs/design.md) · [Issue 一覧](https://github.com/AI1411/portly/issues)

P0 は初版、P1 は追加機能です。

<a name="tasks"></a>

| 優先度 | 要件 | タスク | 先行要件 |
| --- | --- | --- | --- |
| P0 | [R01](docs/requirements.md#r01) | [#1 macOS の TCP 待受情報を収集する](https://github.com/AI1411/portly/issues/1) | なし |
| P0 | [R02](docs/requirements.md#r02) | [#2 ソケットと PID を照合して一覧と who を実装する](https://github.com/AI1411/portly/issues/2) | R01 |
| P0 | [R03](docs/requirements.md#r03) | [#3 free で空きポートの候補を返す](https://github.com/AI1411/portly/issues/3) | R01 |
| P1 | [R04](docs/requirements.md#r04) | [#4 watch で待受状態の変化を表示する](https://github.com/AI1411/portly/issues/4) | R02 |
| P1 | [R05](docs/requirements.md#r05) | [#5 kill の確認と対象の再検証を実装する](https://github.com/AI1411/portly/issues/5) | R02 |

## 操作例

### プロセス名から待受ポートを検索する

```sh
portly --name node
```

表示名の大文字小文字を区別せず部分一致で絞り、同名の複数PIDを区別する。

### ポート未使用と情報取得失敗を見分けられるようにする

```sh
portly who 3000
```

未検出時は指定番号と観測範囲を明示し、取得失敗とは別の終了コードで返す。

### watch の監視対象を特定のポートに限定する

```sh
portly watch --port 5173
```

指定したポートの初期状態と開始・終了・所有者変更だけを時刻付きで表示する。

### 停止を拒否した理由と次の確認手順を表示する

```sh
portly kill 3000
```

未検出・複数PID・所有者不明・別ユーザー・確認中の対象変更を区別し、who での再確認を案内する。

### 希望範囲内で空きポート候補を探す

```sh
portly free --range 3000-3010
```

ループバックで両端を含む指定範囲から利用可能な候補を1件返し、ソケットを解放する。
