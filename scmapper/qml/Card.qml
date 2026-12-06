import QtQuick
import QtQuick.Layouts
import "."

// Rounded section with an optional title and note; children go into the column.
Rectangle {
    id: root
    property string title: ""
    property string note: ""
    property bool inner: false          // lighter inner section instead of a page card
    default property alias content: col.data
    color: inner ? Theme.card2 : Theme.panel
    radius: inner ? 12 : Theme.radius
    border.width: inner ? 0 : 1
    border.color: Theme.border
    implicitHeight: col.implicitHeight + (inner ? 24 : 32)
    Layout.fillWidth: true

    ColumnLayout {
        id: col
        anchors { left: parent.left; right: parent.right; top: parent.top
                  margins: root.inner ? 14 : 18 }
        spacing: 8
        Text {
            visible: root.title !== ""
            text: root.title
            color: Theme.text
            font { family: Theme.font; pixelSize: root.inner ? 14 : 16; bold: true }
            Layout.fillWidth: true
        }
        Text {
            visible: root.note !== ""
            text: root.note
            color: Theme.muted
            wrapMode: Text.WordWrap
            font { family: Theme.font; pixelSize: 12 }
            Layout.fillWidth: true
        }
    }
}
