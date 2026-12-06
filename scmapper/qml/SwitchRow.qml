import QtQuick
import QtQuick.Layouts
import "."

// Toggle bound to map[key]; with map null it shows `value` and emits toggled().
RowLayout {
    id: root
    property var map: null
    property string key
    property string label
    property bool value: false
    readonly property bool on: map ? !!map[key] : value
    signal toggled(bool v)
    function flip() {
        var v = !on
        if (map) map[key] = v
        toggled(v)
    }
    spacing: 10
    Layout.fillWidth: true

    Rectangle {
        width: 38; height: 20; radius: 10
        color: root.on ? Theme.btn : Theme.control
        Behavior on color { ColorAnimation { duration: 120 } }
        Rectangle {
            width: 16; height: 16; radius: 8; y: 2
            x: root.on ? parent.width - width - 2 : 2
            color: Theme.text
            Behavior on x { NumberAnimation { duration: 120; easing.type: Easing.OutCubic } }
        }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.flip() }
    }
    Text {
        text: root.label; color: Theme.text; wrapMode: Text.WordWrap
        font { family: Theme.font; pixelSize: 13 }
        Layout.fillWidth: true
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.flip() }
    }
}
