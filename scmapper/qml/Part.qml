import QtQuick
import QtQuick.Shapes
import QtQuick.Effects
import "."

// One schema control. kind: circle | rect | tri. st: idle hover sel selw on off.
// Positioned in design units by its parent schema.
Item {
    id: root
    property string tag: ""
    property string kind: "rect"
    property string st: "idle"
    property real radius: 0
    property string dir: "UP"
    property string label: ""
    property real fontSize: 11
    property bool bold: false
    property color fillOverride: "transparent"
    property bool interactive: true
    property var schema: null           // object with hover property and pick(tag)
    readonly property color lineC: Theme.lineColor(st)
    readonly property bool glow: st === "on" || st === "sel"

    // Glow sits behind the control as its own effect; the control and its text are
    // drawn on top untouched, so nothing gets rasterised into a blurry layer.
    MultiEffect {
        visible: root.glow
        source: root.kind === "tri" ? tri : body
        anchors.fill: root.kind === "tri" ? tri : body
        shadowEnabled: true
        shadowColor: root.lineC
        shadowOpacity: 0.55
        shadowBlur: 0.45
        shadowScale: 1.0
        shadowHorizontalOffset: 0
        shadowVerticalOffset: 0
        blurMax: 12
        autoPaddingEnabled: true
    }
    Rectangle {
        id: body
        visible: root.kind !== "tri"
        anchors.fill: parent
        radius: root.kind === "circle" ? width / 2 : root.radius
        color: root.fillOverride.a > 0 ? root.fillOverride : (root.st === "on" ? Theme.hot : Theme.arm)
        border.color: root.lineC
        border.width: Theme.lineWidth(root.st)
        antialiasing: true
    }
    Shape {
        id: tri
        visible: root.kind === "tri"
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeWidth: 0
            strokeColor: "transparent"
            fillColor: root.fillOverride.a > 0 ? root.fillOverride : (root.st === "on" ? Theme.hot : root.lineC)
            PathPolyline {
                path: {
                    var w = root.width, h = root.height
                    if (root.dir === "UP") return [Qt.point(w / 2, 0), Qt.point(w, h * 0.8), Qt.point(0, h * 0.8), Qt.point(w / 2, 0)]
                    if (root.dir === "DOWN") return [Qt.point(w / 2, h), Qt.point(w, h * 0.2), Qt.point(0, h * 0.2), Qt.point(w / 2, h)]
                    if (root.dir === "LEFT") return [Qt.point(0, h / 2), Qt.point(w * 0.8, 0), Qt.point(w * 0.8, h), Qt.point(0, h / 2)]
                    return [Qt.point(w, h / 2), Qt.point(w * 0.2, 0), Qt.point(w * 0.2, h), Qt.point(w, h / 2)]
                }
            }
        }
    }
    Text {
        visible: root.label !== ""
        anchors.centerIn: parent
        text: root.label
        rotation: -root.rotation
        color: Theme.textColor(root.st)
        renderType: Text.CurveRendering     // vector text: sharp at any scale and weight
        font { family: Theme.font; pixelSize: root.fontSize; weight: root.bold ? Font.Bold : Font.DemiBold }
    }

    MouseArea {
        anchors.fill: parent
        enabled: root.interactive && root.schema !== null
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        containmentMask: root.kind === "circle" ? circleMask : null
        onEntered: if (root.schema) root.schema.hover = root.tag
        onExited: if (root.schema && root.schema.hover === root.tag) root.schema.hover = ""
        onClicked: if (root.schema) root.schema.pick(root.tag)
    }
    QtObject {
        id: circleMask
        function contains(p: point): bool {
            var r = root.width / 2
            return (p.x - r) * (p.x - r) + (p.y - r) * (p.y - r) <= r * r
        }
    }
}
