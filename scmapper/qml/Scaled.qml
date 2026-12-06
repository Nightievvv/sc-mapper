import QtQuick
import QtQuick.Layouts

// Scales its single child (a fixed design-size schema) to the available width.
Item {
    id: s
    property real designWidth: 100
    property real designHeight: 100
    property real maxScale: 2.4
    default property alias content: holder.data
    readonly property real k: Math.max(0.1, Math.min(width / designWidth, maxScale))
    Layout.fillWidth: true
    implicitHeight: designHeight * k
    Item {
        id: holder
        width: s.designWidth; height: s.designHeight
        x: (s.width - s.designWidth * s.k) / 2
        scale: s.k
        transformOrigin: Item.TopLeft
    }
}
