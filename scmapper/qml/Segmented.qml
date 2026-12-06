import QtQuick
import QtQuick.Layouts
import "."

// Segmented choice. model: [{value, label}], current: selected value.
Rectangle {
    id: root
    property var model: []
    property var current
    signal picked(var value)
    implicitHeight: 32
    Layout.fillWidth: true
    radius: 8
    color: "#1f1f22"
    RowLayout {
        anchors.fill: parent
        anchors.margins: 3
        spacing: 3
        Repeater {
            model: root.model
            Rectangle {
                required property var modelData
                readonly property bool on: modelData.value === root.current
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: 6
                color: on ? Theme.btn : (ma.containsMouse ? "#2d2d32" : "transparent")
                Behavior on color { ColorAnimation { duration: 90 } }
                Text {
                    anchors.centerIn: parent
                    text: modelData.label
                    color: Theme.text
                    elide: Text.ElideRight
                    width: Math.min(implicitWidth, parent.width - 8)
                    horizontalAlignment: Text.AlignHCenter
                    font { family: Theme.font; pixelSize: 13 }
                }
                MouseArea {
                    id: ma
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.picked(modelData.value)
                }
            }
        }
    }
}
