# XIAO ESP32-C3 Pmodアダプタ

Tang Primer 25KのPmodとSeeed Studio XIAO ESP32-C3を接続する、UART用途のアダプタ基板です。
Digilent標準の2列×6ピン、2.54 mmピッチを使用します。

**状態：A2試作基板をJLCPCBへ発注済み。実機での動作確認は未実施。**

![部品配置](xiao-pmod-adapter/output/jlcpcb/assembly-top.png)

## 設計

- 35.00 × 18.12 mm、2層、FR-4 1.6 mm。
- 左側にPmod用直角オスヘッダ。Pin 1は角パッドとシルクで表示。
- XIAOは1×7メスソケット2本で着脱可能。USB-Cは右側の基板外側へ向ける。
- Pmod 3.3 Vからの給電はJP1で切断可能。初期状態は開放。
- C1/C2はXIAO側の3.3 V–GND間に配置。両面にGNDゾーン。
- 信号線0.25 mm、電源線0.50 mm、ビア外径0.70 mm／穴0.30 mm。

## 接続

TX/RXはTang Primer（Host）側の呼称です。

| Pmod | 用途 | XIAO接続 |
|---|---|---|
| 1 | CTS/GPIO | D1 / GPIO3 |
| 2 | Host TX → XIAO RX | D7 / GPIO20 |
| 3 | Host RX ← XIAO TX | D6 / GPIO21 |
| 4 | RTS/GPIO | D2 / GPIO4 |
| 5 | GND | GND |
| 6 | 3.3 V | JP1経由で3.3 V |
| 7 | INT/GPIO | D3 / GPIO5 |
| 8 | RESET/GPIO | D4 / GPIO6 |
| 9 | GPIO | D5 / GPIO7 |
| 10 | GPIO | D10 / GPIO10 |
| 11 | GND | GND |
| 12 | 3.3 V | JP1経由で3.3 V |

6番と12番は共通にして1個のJP1へ接続します。8番はGPIO6への接続で、XIAOのハードウェアリセット端子には接続しません。FPGA側の信号割り当てとXIAO側の機能設定が別途必要です。

## ファイル

- [KiCadプロジェクト](xiao-pmod-adapter/xiao-pmod-adapter.kicad_pro)（KiCad 10.0.6で作成）
- [回路図PDF](xiao-pmod-adapter/output/schematic.pdf)
- [配線PDF](xiao-pmod-adapter/output/routing.pdf)
- [JLCPCB製造データ](xiao-pmod-adapter/output/jlcpcb/)
- [設計レビュー](xiao-pmod-adapter/DESIGN_REVIEW.txt)
- [発注設定・未確認事項](xiao-pmod-adapter/output/jlcpcb/ORDER_NOTES.txt)

KiCadプロジェクトを開く際は、同梱のAdapter.pretty、Adapter.kicad_sym、ライブラリテーブルを同じ場所に保持してください。

## 実装

JLCPCBの工場実装はTop側のC1/C2だけです。J1/J2/J3/JP1は手はんだ、XIAO本体は別途用意します。

| 部品 | 仕様 | 型番 | JLCPCB番号 |
|---|---|---|---|
| C1 | 10 µF / 16 V / X7R / 0805 | CCTC TCC0805X7R106K160FT | C380347（Extended） |
| C2 | 100 nF / 50 V / X7R / 0603 | YAGEO CC0603KRX7R9BB104 | C14663（Basic） |

再発注にはGerber.zip、BOM.csv、CPL.csvを使用します。単板の左下を原点とし、CPLのXは右、Yは上です。在庫・料金・工場の実装プレビューは注文ごとに確認してください。

## 検証と未確認事項

保存済みの検査結果はERC違反0、DRC違反0、未接続0。回路図とPCBのパッド接続、製造データとCPLの座標も照合済みです。

実機のDock基板版は不明で、PMOD2を使用する想定です。Pmod-LCDやUSBケーブルとの干渉、ヘッダ寸法、XIAO裏面とコンデンサの隙間は実機で確認が必要です。

XIAOの3.3 V端子への外部給電条件とPrimerの電流容量は未確認です。確認まではJP1を開放し、USB給電で試験します。USB／電池給電時もJP1は開放します。

## スクリプト

スクリプトはWindows上のKiCad Python環境を前提とし、一部にローカルの実行ファイルパスを含みます。別環境では調整が必要です。

- `verify_design.py`：書き出したネットリストとPCBの接続・配置を検査。
- `verify_jlcpcb.py`：BOM/CPL、ペースト層中心、ドリル座標、外形を検査。
- `prepare_jlcpcb.py`：C1/C2の型番を反映して製造データを再出力。回路図・PCB・出力ファイルを更新します。
- `route_board.py`：保存した配線前基板から配線を再生成。現在の手編集を上書きするため、確認なしに再実行しないでください。
- `build_design.py`：初期設計の生成用。配線済み設計の上書き防止ガードがあります。

発注済みデータを変更する場合は、まずGitで履歴を保存してから作業してください。

## 参照・帰属

- [Digilent Pmod仕様](https://digilent.com/reference/_media/reference/pmod/pmod-interface-specification-1_3_0.pdf)
- [Seeed XIAO ESP32-C3](https://wiki.seeedstudio.com/XIAO_ESP32C3_Getting_Started/)
- [Tang Primer 25K資料](https://dl.sipeed.com/shareURL/TANG/Primer_25K/02_Schematic)
- [KiCadライブラリのライセンス](https://www.kicad.org/libraries/license/)

フットプリントはKiCad標準ライブラリを利用・一部改変しています。Pmodヘッダは標準2×6直角ヘッダを基にパッド番号等を変更しています。第三者の資料・ライブラリにはそれぞれのライセンスが適用されます。
