import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

// Scrollable page with two card columns.
Flickable {
    id: pg
    default property alias mainColumn: lcol.data
    property alias sideColumn: rcol.data
    property bool twoColumns: true
    contentWidth: width
    contentHeight: Math.max(lcol.implicitHeight, rcol.implicitHeight) + 8
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar {
        policy: pg.contentHeight > pg.height ? ScrollBar.AsNeeded : ScrollBar.AlwaysOff
        contentItem: Rectangle { implicitWidth: 6; radius: 3; color: "#2c2c30" }
    }
    RowLayout {
        width: pg.width - 12
        spacing: 14
        ColumnLayout { id: lcol; Layout.fillWidth: true; Layout.preferredWidth: 1
                       Layout.alignment: Qt.AlignTop; spacing: 14 }
        ColumnLayout { id: rcol; visible: pg.twoColumns; Layout.fillWidth: true; Layout.preferredWidth: 1
                       Layout.alignment: Qt.AlignTop; spacing: 14 }
    }
}
