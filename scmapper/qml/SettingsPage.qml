import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

PageView {
    Card {
        title: S.language
        ComboRow { model: backend.languages; boxWidth: 240; current: appcfg.language
                   onPicked: function(v) { appcfg.language = v } }
    }
    Card {
        title: S.steam_card; note: S.steam_note
        Segmented { model: [{value: "auto", label: S.steam_auto}, {value: "always", label: S.steam_always}]
                    current: appcfg.steam_mode; onPicked: function(v) { appcfg.steam_mode = v } }
    }
    Card {
        title: S.idle_card; note: S.idle_note
        SliderRow { map: appcfg; key: "idle_off_min"; label: S.idle_off; from: 0; to: 60; step: 5 }
        Rectangle { Layout.fillWidth: true; Layout.topMargin: 6; height: 1; color: Theme.border }
        RowLayout {
            Layout.fillWidth: true; Layout.topMargin: 4
            spacing: 10
            AppButton {
                readonly property bool waiting: backend.pairState === "waiting"
                text: waiting ? S.cancel : S.pair_btn
                primary: !waiting
                enabled: waiting || backend.canPair
                onClicked: waiting ? backend.cancelPairing() : backend.startPairing()
            }
            Item { Layout.fillWidth: true }
        }
        Text {
            Layout.fillWidth: true; wrapMode: Text.WordWrap
            font { family: Theme.font; pixelSize: 12 }
            readonly property string st: backend.pairState
            color: st === "paired" ? "#3ddc4a" : (st === "timeout" || st === "failed" || st === "no_dongle")
                   ? "#e5a43f" : (st === "waiting" ? Theme.text : Theme.muted)
            text: !backend.canPair && st !== "waiting" ? (backend.paused ? S.pair_paused : S.pair_steam)
                : st === "waiting" ? S.pair_wait.replace("{}", backend.pairLeft)
                                     + (backend.pairNormal ? "\n" + S.pair_normal : "")
                : st === "paired" ? S.pair_ok
                : st === "timeout" ? S.pair_timeout
                : st === "failed" ? S.pair_failed
                : st === "no_dongle" ? S.pair_no_dongle
                : S.pair_about
        }
    }
    sideColumn: [
        Card {
            title: S.startup_card
            SwitchRow { map: appcfg; key: "autostart"; label: S.autostart }
            SwitchRow { map: appcfg; key: "start_minimized"; label: S.start_min }
            SwitchRow { map: appcfg; key: "close_to_tray"; label: S.close_tray }
            Text { text: S.economy_note; color: Theme.muted; wrapMode: Text.WordWrap
                   font { family: Theme.font; pixelSize: 12 }
                 Layout.fillWidth: true }
        },
        Card {
            id: about
            title: S.about
            readonly property string st: backend.updState
            Text { text: "SC Mapper " + backend.version; color: Theme.text; font { family: Theme.font; pixelSize: 14 } }
            Text { text: S.about_note; color: Theme.muted; wrapMode: Text.WordWrap
                   font { family: Theme.font; pixelSize: 12 }
                   Layout.fillWidth: true }
            Flow {
                Layout.fillWidth: true; spacing: 8
                AppButton { text: S.upd_check; primary: about.st !== "available"
                            enabled: about.st !== "checking" && about.st !== "downloading" && about.st !== "ready"
                            onClicked: backend.checkUpdates() }
                AppButton { text: S.upd_github; primary: false; onClicked: backend.openUrl(backend.links.repo) }
                AppButton { text: S.open_folder; primary: false; onClicked: backend.openConfigFolder() }
            }
            SwitchRow { map: appcfg; key: "check_updates"; label: S.upd_auto }
            Text {
                visible: about.st !== "idle"
                Layout.fillWidth: true; wrapMode: Text.WordWrap
                font { family: Theme.font; pixelSize: 12 }
                color: about.st === "available" ? "#3ddc4a" : about.st === "error" ? "#e5a43f" : Theme.text
                text: about.st === "checking" ? S.upd_checking
                    : about.st === "latest" ? S.upd_latest
                    : about.st === "available" ? S.upd_available.replace("{}", backend.updLatest)
                                                 + (backend.canSelfUpdate ? "" : "\n" + S.upd_source)
                    : about.st === "downloading" ? S.upd_downloading.replace("{}", backend.updProgress)
                    : about.st === "ready" ? S.upd_ready
                    : about.st === "error" ? S.upd_error.replace("{}", backend.updError) : ""
            }
            Rectangle {
                visible: about.st === "downloading"
                Layout.fillWidth: true; height: 4; radius: 2; color: Theme.card2
                Rectangle { width: parent.width * backend.updProgress / 100; height: parent.height
                            radius: 2; color: Theme.btn }
            }
            Flow {
                visible: about.st === "available"
                Layout.fillWidth: true; spacing: 8
                AppButton { visible: backend.canSelfUpdate; text: S.upd_install
                            onClicked: backend.installUpdate() }
                AppButton { text: S.upd_page; primary: !backend.canSelfUpdate
                            onClicked: backend.openReleasePage() }
            }
            Card {
                inner: true; title: S.vigem_card; note: S.vigem_note
                Text { text: backend.vigemInstalled ? S.vigem_ok : S.vigem_missing
                       color: backend.vigemInstalled ? "#3ddc4a" : "#e5a43f"
                       font { family: Theme.font; pixelSize: 12 } }
                Flow {
                    Layout.fillWidth: true; spacing: 8
                    AppButton { text: S.vigem_download; primary: !backend.vigemInstalled
                                onClicked: backend.openUrl(backend.links.vigemDownload) }
                    AppButton { text: S.vigem_github; primary: false
                                onClicked: backend.openUrl(backend.links.vigem) }
                }
            }
            Card {
                inner: true; title: S.changelog
                Repeater {
                    model: backend.changelog
                    ColumnLayout {
                        required property var modelData
                        required property int index
                        Layout.fillWidth: true; Layout.topMargin: index > 0 ? 6 : 0
                        spacing: 3
                        Text { text: modelData.version + (modelData.date ? "  ·  " + modelData.date : "")
                               color: Theme.text; font { family: Theme.font; pixelSize: 13; bold: true } }
                        Repeater {
                            model: modelData.items
                            Text { required property string modelData
                                   text: "•  " + modelData; color: Theme.muted; wrapMode: Text.WordWrap
                                   font { family: Theme.font; pixelSize: 12 }
                                   Layout.fillWidth: true; leftPadding: 4 }
                        }
                    }
                }
            }
        }
    ]
}
