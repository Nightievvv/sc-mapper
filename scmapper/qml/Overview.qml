import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

SplitView {
    id: ov
    orientation: Qt.Horizontal
    property string selected: ""

    function select(s) {
        flick.contentY = 0
        if (s === "GYRO") { selected = s; return }
        inspector.setSelection(s)
        selected = inspector.selString()
    }

    handle: Item {
        implicitWidth: 14
        Rectangle { anchors.centerIn: parent; width: 3; height: 56; radius: 2
                    color: SplitHandle.pressed || SplitHandle.hovered ? Theme.accent : Theme.border }
    }

    Rectangle {
        SplitView.fillWidth: true
        SplitView.minimumWidth: 520
        color: Theme.panel; radius: Theme.radius; border.color: Theme.border
        ColumnLayout {
            anchors { fill: parent; margins: 16 }
            spacing: 8
            Scaled {
                designWidth: 760; designHeight: 440; maxScale: 1.8
                Item {
                    width: 760; height: 440
                    Rectangle { anchors.fill: parent; color: Theme.black; radius: 10 }
                    SteamSchema { selected: ov.selected; onChosen: function(s) { ov.select(s) } }
                }
            }
            Text { text: S.game_sees; color: Theme.muted; font { family: Theme.font; pixelSize: 13 }
                   Layout.topMargin: 4 }
            Scaled {
                designWidth: 760; designHeight: 250; maxScale: 1.8
                Item {
                    width: 760; height: 250
                    Rectangle { anchors.fill: parent; color: Theme.black; radius: 10 }
                    XboxOut {}
                }
            }
            Item { Layout.fillHeight: true }
        }
    }

    Rectangle {
        id: right
        SplitView.preferredWidth: Math.max(440, appcfg.inspector_w)
        SplitView.minimumWidth: 440
        color: Theme.panel; radius: Theme.radius; border.color: Theme.border
        onWidthChanged: saveWidth.restart()
        Timer { id: saveWidth; interval: 400; onTriggered: backend.saveInspectorWidth(Math.round(right.width)) }

        Flickable {
            id: flick
            anchors { fill: parent; margins: 4 }
            contentWidth: width
            contentHeight: panelCol.implicitHeight + 28
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar {
                policy: flick.contentHeight > flick.height ? ScrollBar.AsNeeded : ScrollBar.AlwaysOff
                contentItem: Rectangle { implicitWidth: 6; radius: 3; color: "#2c2c30" }
            }
            ColumnLayout {
                id: panelCol
                x: 14; y: 14
                width: flick.width - 34
                spacing: 10
                ColumnLayout {
                    visible: ov.selected === ""
                    Layout.fillWidth: true
                    Text { text: S.pick_control; color: Theme.text; font { family: Theme.font; pixelSize: 20; bold: true } }
                    Text { text: S.pick_control_note; color: Theme.muted; wrapMode: Text.WordWrap
                           font { family: Theme.font; pixelSize: 13 }
                 Layout.fillWidth: true }
                }
                GyroPanel { visible: ov.selected === "GYRO"; Layout.fillWidth: true }
                Inspector {
                    id: inspector
                    objectName: "inspector"
                    visible: ov.selected !== "" && ov.selected !== "GYRO"
                    Layout.fillWidth: true
                    onSelectionMoved: function(s) { ov.selected = s }
                }
            }
        }
    }
}
