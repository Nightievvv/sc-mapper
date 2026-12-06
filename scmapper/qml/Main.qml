import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

ApplicationWindow {
    id: win
    width: 1680; height: 960
    minimumWidth: 1320; minimumHeight: 760
    visible: false
    title: "SC Mapper"
    color: Theme.bg
    font.family: Theme.font
    property int page: 0
    readonly property var pages: [["overview", S.nav_overview], ["haptics", S.nav_haptics],
                                  ["combos", S.nav_combos], ["calib", S.nav_calib],
                                  ["profiles", S.nav_profiles], ["settings", S.nav_settings]]
    function showMessage(t) { msgText.text = t; msg.open() }
    function snapshot(path) { appBg.grabToImage(function(r) { r.saveToFile(path) }) }
    onClosing: function(close) { close.accepted = false; backend.closeWindow() }

    Rectangle {
    id: appBg
    anchors.fill: parent
    color: Theme.bg
    RowLayout {
        id: rootLayout
        anchors.fill: parent
        spacing: 0

        // ------------------------------------------------------------ sidebar
        Rectangle {
            Layout.fillHeight: true
            Layout.preferredWidth: 220
            color: Theme.sidebar
            ColumnLayout {
                anchors { fill: parent; topMargin: 20; bottomMargin: 12; leftMargin: 12; rightMargin: 12 }
                spacing: 4
                RowLayout {
                    Layout.leftMargin: 6; Layout.bottomMargin: 18
                    spacing: 10
                    Image { source: backend.assetUrl("tray_blue.png"); sourceSize: Qt.size(68, 68)
                            Layout.preferredWidth: 34; Layout.preferredHeight: 34; smooth: true; mipmap: true }
                    Text { text: "SC Mapper"; color: Theme.text; font { family: Theme.font; pixelSize: 19; bold: true } }
                }
                Repeater {
                    model: win.pages
                    Rectangle {
                        required property var modelData
                        required property int index
                        readonly property bool on: win.page === index
                        Layout.fillWidth: true
                        implicitHeight: 40; radius: 10
                        color: on ? "#202024" : (ma.containsMouse ? "#1a1a1d" : "transparent")
                        Behavior on color { ColorAnimation { duration: 90 } }
                        RowLayout {
                            anchors { fill: parent; leftMargin: 12 }
                            spacing: 12
                            Image { source: backend.assetUrl("icons/" + modelData[0] + (on ? "_on" : "") + ".png")
                                    sourceSize: Qt.size(40, 40); Layout.preferredWidth: 20; Layout.preferredHeight: 20
                                    smooth: true; mipmap: true }
                            Text { text: modelData[1]; color: on ? Theme.accent : "#c9d1d9"
                                   font { family: Theme.font; pixelSize: 14 }
                 Layout.fillWidth: true }
                        }
                        MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor; onClicked: win.page = index }
                    }
                }
                Item { Layout.fillHeight: true }
                Text { text: "v" + backend.version; color: "#4b5563"; Layout.alignment: Qt.AlignHCenter
                       font { family: Theme.font; pixelSize: 12 } }
            }
        }

        // ------------------------------------------------------------ main
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.margins: 16
            spacing: 14

            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                Rectangle {
                    implicitHeight: 36; implicitWidth: statusRow.implicitWidth + 32; radius: 18
                    color: Theme.card2; border.color: Theme.border
                    RowLayout {
                        id: statusRow
                        anchors.centerIn: parent
                        spacing: 8
                        Rectangle { width: 10; height: 10; radius: 5
                                    color: ({green: "#3ddc4a", blue: "#3b8eea", red: "#e5483f"})[backend.statusColor] || "#e5483f" }
                        Text { text: backend.status; color: Theme.text; font { family: Theme.font; pixelSize: 13 } }
                    }
                }
                Item { Layout.fillWidth: true }
                Text { text: S.profile; color: Theme.muted; font { family: Theme.font; pixelSize: 13 } }
                ComboRow {
                    Layout.fillWidth: false; boxWidth: 200
                    model: backend.profiles.map(function(n) { return {value: n, label: n} })
                    current: backend.activeProfile
                    onPicked: function(v) { backend.activateProfile(v) }
                }
                AppButton { text: backend.paused ? S.resume : S.pause; Layout.preferredWidth: 120
                            onClicked: backend.togglePause() }
                AppButton { text: S.power_off; primary: false; onClicked: backend.powerOff() }
            }

            StackLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                currentIndex: win.page
                Overview { objectName: "overview" }
                HapticsPage {}
                CombosPage {}
                CalibrationPage {}
                ProfilesPage {}
                SettingsPage {}
            }
        }
    }
    }

    Popup {
        id: msg
        parent: Overlay.overlay; anchors.centerIn: parent; width: 420; modal: true; padding: 20
        background: Rectangle { color: Theme.card2; radius: 14; border.color: Theme.border }
        contentItem: ColumnLayout {
            spacing: 14
            Text { id: msgText; color: Theme.text; wrapMode: Text.WordWrap; Layout.fillWidth: true
                   font { family: Theme.font; pixelSize: 14 } }
            AppButton { text: "OK"; Layout.alignment: Qt.AlignRight; onClicked: msg.close() }
        }
    }
}
