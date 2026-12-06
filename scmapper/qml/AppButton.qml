import QtQuick
import "."

Rectangle {
    id: root
    property string text: ""
    property bool primary: true
    property bool checked: false
    property int pad: 14
    signal clicked()
    implicitWidth: label.implicitWidth + pad * 2
    implicitHeight: 32
    radius: 8
    opacity: enabled ? 1.0 : 0.4
    color: checked ? Theme.btn
                   : (primary ? (ma.containsMouse ? Theme.btnHover : Theme.btn)
                              : (ma.containsMouse ? "#2c2c30" : Theme.card))
    border.width: primary || checked ? 0 : 1
    border.color: "#3d3d43"
    Behavior on color { ColorAnimation { duration: 90 } }
    Text {
        id: label
        anchors.centerIn: parent
        text: root.text
        color: "#ffffff"
        font { family: Theme.font; pixelSize: 13 }
    }
    MouseArea {
        id: ma
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: root.enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: root.clicked()
    }
}
