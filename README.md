<div align="center">
  <img src="docs/icon.png" width="96" alt="充满了吗 icon">
  <h1>充满了吗 · ChongManLeMa</h1>
  <p><strong>Windows 11 蓝牙设备电量任务栏显示与低电量提醒工具</strong><br>
  Bluetooth device battery indicator &amp; low-battery alerts for the Windows 11 taskbar</p>
  <p>
    <a href="https://github.com/UbearILie/chongmanlema/releases/latest"><img src="https://img.shields.io/github/v/release/UbearILie/chongmanlema" alt="Latest release"></a>
    <a href="LICENSE"><img src="https://img.shields.io/github/license/UbearILie/chongmanlema" alt="License: MIT"></a>
    <img src="https://img.shields.io/badge/platform-Windows%2011%20x64-0078D6" alt="Platform: Windows 11 x64">
  </p>
  <p>
    <strong>语言 / Languages:</strong>
    <a href="#中文">中文</a> ·
    <a href="#english">English</a> ·
    <a href="#español">Español</a> ·
    <a href="#日本語">日本語</a> ·
    <a href="#한국어">한국어</a> ·
    <a href="#français">Français</a>
  </p>
</div>

---

## 中文

**充满了吗** 是一个轻量的 Windows 11 蓝牙设备电量监控小工具：在任务栏右侧常驻一条极简电量条，直接显示当前已连接蓝牙鼠标、键盘、耳机的设备图标和电量数字，并用颜色区分电量高低；电量过低时弹出提醒卡片，提醒你及时充电，不用再打开 Windows「设置 → 蓝牙和其他设备」逐个查看。

### 功能特性
- **实时电量**：每 30 秒自动刷新，电量条显示已连接设备的图标 + 数字（如 `55%`），无连接时显示「未连接蓝牙外设」。
- **颜色分级**：≥50% 绿色、20–49% 橙色、<20% 红色（阈值可在配置中调整）。
- **设备图标**：自动区分鼠标、键盘、耳机，未知设备使用通用蓝牙图标。
- **自动发现**：设备连上/断开自动出现/消失；只读取已连接设备，不会主动连接未连接的设备。
- **低电量提醒**：每台设备可自定义多个警戒值（如 `40,25,10`）；未设置的设备默认在低于 20%、10%、5% 时提醒；同一档只提醒一次，电量回升后重新生效；程序启动时若已低电会补发一次。
- **充电状态**：支持罗技 HID++ 的蓝牙设备（如 MX Master 3S）在**正在充电**时，百分比前显示 ⚡ 标记，悬停/托盘提示显示「充电中」（连续两次刷新确认后显示，拔线立即消失；充满后不再显示）；没有硬件充电标志的键鼠（如 Kzzi K98 V2）按电量上升推断——电量比上一轮上升时显示 ⚡ 与「充电中（推断）」，保持 15 分钟，电量下降立即取消。
- **提醒卡片**：右下角弹出，置顶不抢焦点，12 秒自动消失，点击关闭；不依赖 Windows 系统通知开关，勿扰模式下也能看到。
- **托盘菜单**：立即刷新、电量提醒设置、显示/隐藏电量条、显示位置（多显示器）、开机自启动、恢复默认位置、打开日志文件夹、退出。
- **外观与交互**：自动适配深色/浅色任务栏；鼠标悬停显示完整设备名与电量；电量条可拖动并记住位置；双击立即刷新。
- **纯本地运行**：不联网、不收集、不上传任何数据。

### 下载与安装
1. 前往 [Releases](https://github.com/UbearILie/chongmanlema/releases/latest) 下载最新版本的 `ChongManLeMa-v1.2.0.exe`（GitHub 附件只支持 ASCII 文件名，下载后可改名为 `充满了吗.exe`，不影响使用）。
2. 双击即可运行，无需安装、无需管理员权限。
3. 首次运行默认开启「开机自启动」，可在托盘右键菜单随时关闭。

> **提示**：exe 未做代码签名，Windows SmartScreen 可能提示「Windows 已保护你的电脑」，点击「更多信息 → 仍要运行」即可。
> **系统要求**：Windows 11（64 位），已在 Windows 11 24H2（Build 26100）实测。

### 使用方法
- 悬浮电量条默认位于主显示器任务栏通知区域正上方，按住左键可拖动。
- 多显示器：托盘图标右键 →「显示位置」切换；若托盘图标被收进「^」折叠区，可在「设置 → 个性化 → 任务栏 → 其他系统托盘图标」中开启，或直接把电量条拖到目标屏幕。
- 设置警戒值：托盘菜单或电量条右键 →「电量提醒设置…」→ 按设备填写（多个值用逗号分隔，留空 = 默认 20/10/5）→ 保存；可点「发送测试通知」预览提醒卡片。
- 配置文件：`%LOCALAPPDATA%\BtBatteryTray\config.json`；日志：`%LOCALAPPDATA%\BtBatteryTray\logs\app.log`。

### 支持范围与常见问题
- 电量来自 Windows 蓝牙设备属性（BLE 键鼠与经典蓝牙 HFP 耳机均可读取）；个别设备不上报电量时显示 `--`。
- 若某类设备未被正确识别，可在 `config.json` 的 `device_type_overrides` 中按名称关键词指定 `mouse`、`keyboard` 或 `headphone`。

### 从源码运行与打包
```powershell
pip install -r requirements.txt
python app.py          # 直接运行（开发模式不会改开机自启动注册表）
.\build.ps1            # 打包 dist\充满了吗.exe
```
发布新版本时同步修改 `version.py` 与 `version_info.txt`（exe 文件属性中的版本号），在 GitHub 打新 tag 并创建 Release 上传 exe。

### 许可证
[MIT License](LICENSE) © 2026 UbearILie

---

## English

**ChongManLeMa (充满了吗)** is a lightweight Windows 11 utility that keeps Bluetooth device battery levels visible right on the taskbar. A minimal floating bar next to the notification area shows each connected Bluetooth mouse, keyboard and headset with its device icon, numeric percentage and a color-coded battery level. When a device gets low, a pop-up card reminds you to charge it — no more digging through *Settings → Bluetooth & devices*.

### Features
- **Live battery levels**: refreshes every 30 seconds; shows device icon + percentage (e.g. `55%`), or “No Bluetooth devices connected”.
- **Color-coded levels**: green ≥50%, orange 20–49%, red <20% (thresholds configurable).
- **Device icons**: mouse, keyboard and headphones are detected automatically; unknown devices use a generic Bluetooth icon.
- **Automatic detection**: devices appear/disappear as they connect/disconnect; only connected devices are read, disconnected ones are never woken up.
- **Low-battery alerts**: set multiple custom thresholds per device (e.g. `40,25,10`); devices without custom thresholds use 20% / 10% / 5% by default. Each threshold fires once and re-arms after charging; if the app starts while a battery is already low, it notifies once.
- **Charging status**: Logitech HID++ Bluetooth devices (e.g. MX Master 3S) show a ⚡ bolt before the percentage while charging, with “Charging” in the tooltip and tray tooltip (confirmed on two consecutive refreshes; cleared immediately when unplugged; not shown once fully charged); for mice/keyboards without a hardware charging flag (e.g. Kzzi K98 V2), a battery increase compared with the previous refresh is treated as “Charging (inferred)” for 15 minutes and cleared immediately when the battery drops.
- **Alert card**: pops up above the taskbar, always on top without stealing focus, auto-dismisses after 12 seconds, click to close; works even if Windows system notifications are turned off or Do Not Disturb is on.
- **Tray menu**: refresh now, alert settings, show/hide the bar, choose monitor (multi-display), start with Windows, reset position, open log folder, quit.
- **Look & feel**: adapts to dark/light taskbars; hover for full device names and levels; drag the bar and its position is remembered; double-click to refresh.
- **Private by design**: runs entirely locally — no network requests, no telemetry, no data collected or uploaded.

### Download & Install
1. Open [Releases](https://github.com/UbearILie/chongmanlema/releases/latest) and download the latest `ChongManLeMa-v1.2.0.exe` (GitHub release assets only allow ASCII names; you can rename it to `充满了吗.exe` after downloading — it works the same).
2. Double-click to run. No installation and no administrator rights required.
3. “Start with Windows” is enabled on first run by default; toggle it off from the tray menu at any time.

> **Note**: the exe is not code-signed, so Windows SmartScreen may warn you; click “More info → Run anyway”.
> **Requirements**: Windows 11 (64-bit); tested on Windows 11 24H2 (Build 26100).

### Usage
- The floating bar sits just above the notification area of the primary monitor by default; drag it with the left mouse button to move it.
- Multiple monitors: right-click the tray icon → “显示位置” (Display position) to switch monitors. If the tray icon is hidden in the “^” overflow, enable it under *Settings → Personalization → Taskbar → Other system tray icons*, or simply drag the bar to the monitor you want.
- Alert thresholds: tray menu or bar right-click → “电量提醒设置…” (Alert settings) → type thresholds per device (comma-separated; leave empty for the default 20/10/5) → Save. Use “发送测试通知” (Send test notification) to preview the pop-up.
- Config: `%LOCALAPPDATA%\BtBatteryTray\config.json`; logs: `%LOCALAPPDATA%\BtBatteryTray\logs\app.log`.

### Compatibility & FAQ
- Battery data comes from Windows Bluetooth device properties (works for BLE mice/keyboards and classic Bluetooth HFP headsets). Devices that do not report a level show `--`.
- If a device type is not recognized, map a name keyword to `mouse`, `keyboard` or `headphone` in `device_type_overrides` inside `config.json`.

### Build from Source
```powershell
pip install -r requirements.txt
python app.py          # run from source (dev mode leaves the autostart registry untouched)
.\build.ps1            # build dist\充满了吗.exe
```
For a new release, bump `version.py` and `version_info.txt` (the version shown in the exe file properties), then create a new tag and GitHub Release with the rebuilt exe.

### License
[MIT License](LICENSE) © 2026 UbearILie

---

## Español

**ChongManLeMa (充满了吗)** es una utilidad ligera para Windows 11 que mantiene visibles los niveles de batería de tus dispositivos Bluetooth directamente en la barra de tareas. Una barra flotante minimalista junto al área de notificación muestra cada ratón, teclado y auricular Bluetooth conectado con su icono, porcentaje numérico y color según el nivel. Cuando un dispositivo tiene poca batería, aparece una tarjeta de aviso para recordarte que lo cargues, sin tener que abrir *Configuración → Bluetooth y dispositivos*.

### Características
- **Nivel en tiempo real**: se actualiza cada 30 segundos; muestra icono + porcentaje (p. ej. `55%`), o «No hay dispositivos Bluetooth conectados».
- **Colores por nivel**: verde ≥50 %, naranja 20–49 %, rojo <20 % (umbrales configurables).
- **Iconos de dispositivo**: detecta ratón, teclado y auriculares automáticamente; los desconocidos usan un icono Bluetooth genérico.
- **Detección automática**: los dispositivos aparecen o desaparecen al conectarse o desconectarse; solo se leen los dispositivos conectados, nunca se reactivan los desconectados.
- **Avisos de batería baja**: define varios umbrales por dispositivo (p. ej. `40,25,10`); los dispositivos sin umbral usan 20 % / 10 % / 5 % por defecto. Cada umbral avisa una sola vez y se rearma al cargar; si la aplicación arranca con la batería ya baja, avisa una vez.
- **Estado de carga**: los dispositivos Bluetooth Logitech HID++ (p. ej. MX Master 3S) muestran un rayo ⚡ antes del porcentaje mientras se están cargando, con «Cargando» en la información emergente y en la bandeja (se confirma en dos actualizaciones consecutivas; desaparece al desenchufar; no se muestra al completarse la carga); para ratones/teclados sin indicador de carga por hardware (p. ej. Kzzi K98 V2), un aumento de batería respecto a la lectura anterior se muestra como «Cargando (inferido)» durante 15 minutos y se borra al bajar la batería.
- **Tarjeta de aviso**: aparece sobre la barra de tareas, siempre visible sin robar el foco, se cierra sola a los 12 segundos o con un clic; funciona aunque las notificaciones de Windows estén desactivadas o en modo No molestar.
- **Menú de la bandeja**: actualizar ahora, ajustes de avisos, mostrar/ocultar la barra, elegir monitor (varias pantallas), inicio con Windows, restablecer posición, abrir carpeta de registros y salir.
- **Interfaz**: se adapta a barras de tareas claras u oscuras; al pasar el ratón muestra los nombres completos; la barra se puede arrastrar y recuerda su posición; doble clic para actualizar.
- **Privacidad**: funciona totalmente en local; sin conexiones de red, sin telemetría y sin recopilar ni subir datos.

### Descarga e instalación
1. Abre [Releases](https://github.com/UbearILie/chongmanlema/releases/latest) y descarga la última versión `ChongManLeMa-v1.2.0.exe` (los adjuntos de GitHub solo admiten nombres ASCII; puedes renombrarlo como `充满了吗.exe` tras descargarlo, funciona igual).
2. Haz doble clic para ejecutarlo. No requiere instalación ni permisos de administrador.
3. En el primer inicio se activa «Iniciar con Windows» por defecto; puedes desactivarlo desde el menú de la bandeja.

> **Nota**: el ejecutable no está firmado digitalmente; SmartScreen puede mostrar una advertencia: pulsa «Más información → Ejecutar de todas formas».
> **Requisitos**: Windows 11 (64 bits); probado en Windows 11 24H2 (Build 26100).

### Uso
- La barra flotante se sitúa por defecto sobre el área de notificación del monitor principal; arrástrala con el botón izquierdo para moverla.
- Varios monitores: clic derecho en el icono de la bandeja → «显示位置» (posición de visualización) para cambiar de monitor. Si el icono está oculto en el desplegable «^», actívalo en *Configuración → Personalización → Barra de tareas → Otros iconos de la bandeja del sistema*, o arrastra la barra al monitor deseado.
- Umbrales de aviso: menú de la bandeja o clic derecho en la barra → «电量提醒设置…» (ajustes de avisos) → escribe los umbrales por dispositivo (separados por comas; vacío = 20/10/5 por defecto) → Guardar. Usa «Enviar notificación de prueba» para previsualizar la tarjeta.
- Configuración: `%LOCALAPPDATA%\BtBatteryTray\config.json`; registros: `%LOCALAPPDATA%\BtBatteryTray\logs\app.log`.

### Compatibilidad y preguntas frecuentes
- La batería se lee de las propiedades de dispositivos Bluetooth de Windows (funciona con ratones/teclados BLE y auriculares Bluetooth clásicos con HFP). Si un dispositivo no informa su nivel, se muestra `--`.
- Si un tipo de dispositivo no se reconoce, asigna una palabra clave de su nombre a `mouse`, `keyboard` o `headphone` en `device_type_overrides` dentro de `config.json`.

### Compilar desde el código fuente
```powershell
pip install -r requirements.txt
python app.py          # ejecutar desde el código (no modifica el registro de inicio automático)
.\build.ps1            # generar dist\充满了吗.exe
```
Para publicar una nueva versión, actualiza `version.py` y `version_info.txt` (la versión que aparece en las propiedades del exe) y crea una nueva etiqueta y Release en GitHub con el exe recién compilado.

### Licencia
[Licencia MIT](LICENSE) © 2026 UbearILie

---

## 日本語

**充满了吗（チョンマンラマ）** は、Windows 11 向けの軽量な Bluetooth デバイス残量モニターです。タスクバー右側に置いたシンプルなフローティングバーに、接続中の Bluetooth マウス・キーボード・ヘッドホンのアイコンと残量（％）を常時表示し、残量に応じて色分けします。残量が少なくなるとポップアップカードで充電を促すので、Windows の「設定 → Bluetooth とデバイス」を開いて一台ずつ確認する必要がなくなります。

### 主な機能
- **残量のリアルタイム表示**：30 秒ごとに自動更新。デバイスのアイコンと％（例：`55%`）を表示し、未接続時は「未连接蓝牙外设」（Bluetooth デバイス未接続）と表示します。
- **色分け表示**：50％以上は緑、20〜49％はオレンジ、20％未満は赤（しきい値は設定で変更可能）。
- **デバイスアイコン**：マウス・キーボード・ヘッドホンを自動判別し、判別できない機器には汎用 Bluetooth アイコンを表示します。
- **自動検出**：接続・切断に合わせて自動で表示／非表示。接続済みのデバイスのみ読み取り、未接続のデバイスには接続しに行きません。
- **低残量リマインダー**：デバイスごとに複数のしきい値を設定可能（例：`40,25,10`）。未設定のデバイスはデフォルトで 20％／10％／5％ を下回った際に通知します。同じしきい値は一度だけ通知し、充電で残量が戻ると再度有効になります。起動時にすでにしきい値を下回っていれば一度通知します。
- **充電状態**：Logitech HID++ 対応の Bluetooth デバイス（MX Master 3S など）は充電中に残量の前に ⚡ マークを表示し、ツールチップとトレイのヒントに「充電中」と表示します（2 回連続の更新で確認後に表示、ケーブルを抜くと即消去、充電完了後は表示しません）。ハードウェアの充電フラグがないマウス／キーボード（Kzzi K98 V2 など）は残量の上昇から「充電中（推定）」と判定し、15 分間表示・残量が下がると即消去します。
- **通知カード**：タスクバー上部に表示され、フォーカスを奪わず、12 秒で自動的に消え、クリックでも閉じられます。Windows の通知がオフでも表示されます。
- **トレイメニュー**：今すぐ更新、残量リマインダー設定、バーの表示／非表示、表示モニターの選択（マルチディスプレイ）、Windows 起動時に自動起動、位置のリセット、ログフォルダーを開く、終了。
- **外観と操作**：ダーク／ライトのタスクバーに自動対応。マウスを乗せるとデバイス名と残量を表示。バーはドラッグで移動でき、位置を記憶します。ダブルクリックで即時更新。
- **完全ローカル動作**：通信・データ収集・アップロードは一切行いません。

### ダウンロードとインストール
1. [Releases](https://github.com/UbearILie/chongmanlema/releases/latest) ページで最新の `ChongManLeMa-v1.2.0.exe` をダウンロードします（GitHub のリリース添付は ASCII ファイル名のみ対応のため、ダウンロード後に `充满了吗.exe` へ名前を変更しても同じように動作します）。
2. ダブルクリックで実行するだけ。インストール不要、管理者権限も不要です。
3. 初回起動時に「Windows 起動時に自動起動」が有効になります。トレイメニューからいつでもオフにできます。

> **注意**：exe はコード署名されていないため、SmartScreen が警告を出す場合があります。その場合は「詳細情報 → 実行」を選んでください。
> **動作環境**：Windows 11（64 ビット）、Windows 11 24H2（Build 26100）で動作確認済み。

### 使い方
- フローティングバーは既定でプライマリモニターの通知領域のすぐ上に表示されます。左ボタンでドラッグして移動できます。
- マルチディスプレイ：トレイアイコンを右クリック →「显示位置」（表示位置）でモニターを切り替えられます。トレイアイコンが「^」に隠れている場合は、「設定 → 個人用設定 → タスクバー → その他のシステム トレイ アイコン」で表示するか、バーを直接目的の画面へドラッグしてください。
- しきい値の設定：トレイメニューまたはバーの右クリック →「电量提醒设置…」（残量リマインダー設定）→ デバイスごとに入力（複数はカンマ区切り、空欄なら既定の 20/10/5）→ 保存。「テスト通知を送信」でカードの表示を確認できます。
- 設定ファイル：`%LOCALAPPDATA%\BtBatteryTray\config.json`／ログ：`%LOCALAPPDATA%\BtBatteryTray\logs\app.log`

### 対応範囲とよくある質問
- 残量は Windows の Bluetooth デバイス プロパティから取得します（BLE のマウス・キーボード、Bluetooth クラシックの HFP ヘッドホンに対応）。残量を報告しない機器は `--` と表示されます。
- デバイスの種類が正しく判別されない場合は、`config.json` の `device_type_overrides` にデバイス名の一部と `mouse` / `keyboard` / `headphone` を対応付けてください。

### ソースから実行・ビルド
```powershell
pip install -r requirements.txt
python app.py          # ソースから実行（開発モードでは自動起動のレジストリを変更しません）
.\build.ps1            # dist\充满了吗.exe をビルド
```
新しいバージョンを公開するときは `version.py` と `version_info.txt`（exe のプロパティに表示されるバージョン）を更新し、GitHub で新しいタグと Release を作成して exe をアップロードしてください。

### ライセンス
[MIT License](LICENSE) © 2026 UbearILie

---

## 한국어

**充满了吗(충만라마)** 는 Windows 11용 경량 Bluetooth 기기 배터리 모니터입니다. 작업 표시줄 오른쪽에 떠 있는 미니멀한 플로팅 바가 연결된 Bluetooth 마우스·키보드·헤드폰의 아이콘과 배터리 잔량(%)을 항상 표시하고, 잔량에 따라 색상으로 구분해 줍니다. 배터리가 부족해지면 팝업 카드로 충전을 알려 주므로, Windows의 *설정 → Bluetooth 및 장치*를 열어 하나씩 확인할 필요가 없습니다.

### 주요 기능
- **실시간 배터리 표시**: 30초마다 자동 새로고침. 기기 아이콘과 잔량(예: `55%`)을 표시하며, 연결된 기기가 없으면 "未连接蓝牙外设"(Bluetooth 기기 연결 없음)를 표시합니다.
- **색상 구분**: 50% 이상 초록, 20~49% 주황, 20% 미만 빨강(기준값은 설정에서 변경 가능).
- **기기 아이콘**: 마우스·키보드·헤드폰을 자동으로 구분하고, 알 수 없는 기기는 일반 Bluetooth 아이콘을 사용합니다.
- **자동 감지**: 기기가 연결/해제되면 자동으로 나타나고 사라집니다. 연결된 기기만 읽으며, 연결되지 않은 기기에 접속을 시도하지 않습니다.
- **저전압 알림**: 기기별로 여러 기준값을 설정할 수 있습니다(예: `40,25,10`). 설정하지 않은 기기는 기본값으로 20% / 10% / 5% 미만일 때 알림을 보냅니다. 같은 기준값은 한 번만 알리고, 충전으로 잔량이 회복되면 다시 동작합니다. 실행 시 이미 잔량이 낮으면 한 번 알려 줍니다.
- **충전 상태**: Logitech HID++를 지원하는 Bluetooth 기기(MX Master 3S 등)는 충전 중일 때 잔량 앞에 ⚡ 표시가 붙고, 툴팁과 트레이 툴팁에 "충전 중"이 표시됩니다(연속 2회 새로고침에서 확인 후 표시, 케이블을 뽑으면 즉시 사라지고 완충 후에는 표시되지 않음). 하드웨어 충전 플래그가 없는 마우스/키보드(Kzzi K98 V2 등)는 잔량이 이전보다 오르면 "충전 중(추정)"으로 15분간 표시하고, 잔량이 내려가면 즉시 사라집니다.
- **알림 카드**: 작업 표시줄 위에 표시되며 포커스를 빼앗지 않고, 12초 후 자동으로 사라지며 클릭해도 닫힙니다. Windows 시스템 알림이 꺼져 있어도 표시됩니다.
- **트레이 메뉴**: 지금 새로고침, 배터리 알림 설정, 바 표시/숨기기, 표시 위치(다중 모니터), Windows 시작 시 자동 실행, 위치 초기화, 로그 폴더 열기, 종료.
- **외관 및 조작**: 어두운/밝은 작업 표시줄에 자동 적응. 마우스를 올리면 전체 기기 이름과 잔량을 표시. 바를 드래그해 이동할 수 있고 위치를 기억합니다. 더블클릭하면 즉시 새로고침.
- **완전 로컬 실행**: 네트워크 연결, 수집, 업로드가 전혀 없습니다.

### 다운로드 및 설치
1. [Releases](https://github.com/UbearILie/chongmanlema/releases/latest) 페이지에서 최신 `ChongManLeMa-v1.2.0.exe`를 다운로드합니다(GitHub 릴리스 첨부는 ASCII 파일 이름만 지원하므로, 다운로드 후 `充满了吗.exe`로 이름을 바꿔도 동일하게 동작합니다).
2. 더블클릭하면 바로 실행됩니다. 설치나 관리자 권한이 필요 없습니다.
3. 첫 실행 시 "Windows 시작 시 자동 실행"이 기본으로 켜지며, 트레이 메뉴에서 언제든 끌 수 있습니다.

> **참고**: exe에 코드 서명이 없어 SmartScreen이 경고할 수 있습니다. 이 경우 "추가 정보 → 실행"을 선택하세요.
> **시스템 요구 사항**: Windows 11(64비트), Windows 11 24H2(Build 26100)에서 테스트 완료.

### 사용 방법
- 플로팅 바는 기본적으로 주 모니터의 알림 영역 바로 위에 표시되며, 마우스 왼쪽 버튼으로 드래그해 옮길 수 있습니다.
- 다중 모니터: 트레이 아이콘 우클릭 → "显示位置"(표시 위치)에서 모니터를 전환합니다. 트레이 아이콘이 "^" 안에 숨어 있다면 *설정 → 개인 설정 → 작업 표시줄 → 기타 시스템 트레이 아이콘*에서 켜거나, 바를 원하는 화면으로 직접 드래그하세요.
- 기준값 설정: 트레이 메뉴 또는 바 우클릭 → "电量提醒设置…"(배터리 알림 설정) → 기기별로 입력(여러 값은 쉼표로 구분, 비워 두면 기본 20/10/5) → 저장. "테스트 알림 보내기"로 카드를 미리 볼 수 있습니다.
- 설정 파일: `%LOCALAPPDATA%\BtBatteryTray\config.json` / 로그: `%LOCALAPPDATA%\BtBatteryTray\logs\app.log`

### 지원 범위 및 FAQ
- 배터리 잔량은 Windows Bluetooth 기기 속성에서 읽습니다(BLE 마우스/키보드 및 클래식 Bluetooth HFP 헤드폰 지원). 잔량을 보고하지 않는 기기는 `--`로 표시됩니다.
- 기기 종류가 잘못 인식되면 `config.json`의 `device_type_overrides`에 기기 이름 키워드와 `mouse` / `keyboard` / `headphone`을 매핑하세요.

### 소스에서 실행 및 빌드
```powershell
pip install -r requirements.txt
python app.py          # 소스에서 실행 (개발 모드에서는 자동 실행 레지스트리를 건드리지 않음)
.\build.ps1            # dist\充满了吗.exe 빌드
```
새 버전을 배포할 때는 `version.py`와 `version_info.txt`(exe 속성에 표시되는 버전)를 함께 수정한 뒤, GitHub에 새 태그와 Release를 만들고 exe를 업로드하세요.

### 라이선스
[MIT License](LICENSE) © 2026 UbearILie

---

## Français

**ChongManLeMa (充满了吗)** est un utilitaire léger pour Windows 11 qui garde le niveau de batterie de vos appareils Bluetooth visible directement dans la barre des tâches. Une barre flottante minimaliste, placée près de la zone de notification, affiche chaque souris, clavier et casque Bluetooth connecté avec son icône, son pourcentage et une couleur selon le niveau. Lorsque la batterie faiblit, une carte d'alerte vous rappelle de recharger l'appareil — sans avoir à ouvrir *Paramètres → Bluetooth et appareils*.

### Fonctionnalités
- **Niveau en temps réel** : actualisation toutes les 30 secondes ; affiche l'icône + le pourcentage (ex. `55%`), ou « Aucun appareil Bluetooth connecté ».
- **Codes couleur** : vert ≥50 %, orange 20–49 %, rouge <20 % (seuils configurables).
- **Icônes d'appareil** : souris, clavier et casque reconnus automatiquement ; les appareils inconnus utilisent une icône Bluetooth générique.
- **Détection automatique** : les appareils apparaissent/disparaissent à la connexion/déconnexion ; seuls les appareils connectés sont lus, les appareils déconnectés ne sont jamais réveillés.
- **Alertes de batterie faible** : définissez plusieurs seuils par appareil (ex. `40,25,10`) ; les appareils sans seuil utilisent 20 % / 10 % / 5 % par défaut. Chaque seuil ne déclenche qu'une alerte et se réarme après recharge ; si l'application démarre avec une batterie déjà faible, elle alerte une fois.
- **État de charge** : les appareils Bluetooth Logitech HID++ (ex. MX Master 3S) affichent un éclair ⚡ avant le pourcentage pendant la charge, avec « En charge » dans l'infobulle et celle de la zone de notification (confirmé sur deux actualisations consécutives ; effacé dès le débranchement ; masqué une fois chargé) ; pour les souris/claviers sans indicateur matériel (ex. Kzzi K98 V2), une hausse du pourcentage par rapport au relevé précédent est affichée comme « En charge (estimé) » pendant 15 minutes et effacée dès que le niveau baisse.
- **Carte d'alerte** : s'affiche au-dessus de la barre des tâches, reste au premier plan sans voler le focus, se ferme après 12 secondes ou d'un clic ; fonctionne même si les notifications Windows sont désactivées ou en mode Ne pas déranger.
- **Menu de la zone de notification** : actualiser, paramètres d'alerte, afficher/masquer la barre, choisir l'écran (multi-moniteurs), démarrer avec Windows, réinitialiser la position, ouvrir le dossier des journaux, quitter.
- **Interface** : s'adapte aux barres des tâches claires/sombres ; survolez pour voir le nom complet des appareils ; la barre se déplace par glisser-déposer et mémorise sa position ; double-clic pour actualiser.
- **Confidentialité** : fonctionne entièrement en local — aucune requête réseau, aucune télémétrie, aucune donnée collectée ni envoyée.

### Téléchargement et installation
1. Ouvrez [Releases](https://github.com/UbearILie/chongmanlema/releases/latest) et téléchargez le dernier `ChongManLeMa-v1.2.0.exe` (les pièces jointes GitHub n'acceptent que des noms ASCII ; vous pouvez le renommer en `充满了吗.exe` après téléchargement, cela fonctionne à l'identique).
2. Double-cliquez pour l'exécuter. Aucune installation ni droit administrateur requis.
3. « Démarrer avec Windows » est activé par défaut au premier lancement ; désactivez-le à tout moment depuis le menu de la zone de notification.

> **Remarque** : l'exe n'est pas signé numériquement ; SmartScreen peut afficher un avertissement : cliquez sur « Plus d'informations → Exécuter quand même ».
> **Configuration requise** : Windows 11 (64 bits) ; testé sur Windows 11 24H2 (Build 26100).

### Utilisation
- La barre flottante se place par défaut juste au-dessus de la zone de notification de l'écran principal ; maintenez le bouton gauche pour la déplacer.
- Multi-écrans : clic droit sur l'icône de notification → « 显示位置 » (position d'affichage) pour changer d'écran. Si l'icône est masquée dans le chevron « ^ », activez-la dans *Paramètres → Personnalisation → Barre des tâches → Autres icônes de la zone de notification*, ou faites glisser la barre vers l'écran souhaité.
- Seuils d'alerte : menu de la zone de notification ou clic droit sur la barre → « 电量提醒设置… » (paramètres d'alerte) → saisissez les seuils par appareil (séparés par des virgules ; vide = 20/10/5 par défaut) → Enregistrer. Utilisez « Envoyer une notification de test » pour prévisualiser la carte.
- Configuration : `%LOCALAPPDATA%\BtBatteryTray\config.json` ; journaux : `%LOCALAPPDATA%\BtBatteryTray\logs\app.log`.

### Compatibilité et FAQ
- Le niveau de batterie provient des propriétés Bluetooth de Windows (fonctionne pour les souris/claviers BLE et les casques Bluetooth classiques HFP). Un appareil qui ne communique pas son niveau affiche `--`.
- Si un type d'appareil n'est pas reconnu, associez un mot-clé de son nom à `mouse`, `keyboard` ou `headphone` dans `device_type_overrides` du fichier `config.json`.

### Compiler depuis les sources
```powershell
pip install -r requirements.txt
python app.py          # exécuter depuis les sources (ne modifie pas le registre de démarrage automatique)
.\build.ps1            # générer dist\充满了吗.exe
```
Pour publier une nouvelle version, mettez à jour `version.py` et `version_info.txt` (la version affichée dans les propriétés de l'exe), puis créez un nouveau tag et une Release GitHub avec l'exe recompilé.

### Licence
[Licence MIT](LICENSE) © 2026 UbearILie
