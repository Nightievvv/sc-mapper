import QtQuick
import "."

// Keyboard (nav cluster on the right) with a mouse below it (560x390).
Item {
    id: kb
    width: 560; height: 390
    property var selected: []
    property string hover: ""
    signal picked(string tag)
    function pick(tag) { picked(tag) }
    function s(tag) { return selected.indexOf(tag) >= 0 ? "on" : (hover === tag ? "hover" : "idle") }
    readonly property var keys: backend.keyboardLayout()
    readonly property real mtop: 224
    readonly property real mx: 110
    readonly property real bw: 50

    Repeater {
        model: kb.keys
        Part {
            required property var modelData
            readonly property string kid: modelData.id
            readonly property string txt: backend.keyLabel(kid)
            schema: kb; tag: "k:" + kid; radius: 5
            x: modelData.x; y: modelData.y; width: modelData.w; height: modelData.h
            label: txt; fontSize: txt.length <= 3 || modelData.w > 40 ? 11 : 9
            dir: kid; st: kb.s(tag)
            Part { visible: ["UP", "DOWN", "LEFT", "RIGHT"].indexOf(parent.kid) >= 0
                   kind: "tri"; dir: parent.kid; interactive: false
                   width: 11; height: 11; anchors.centerIn: parent
                   fillOverride: parent.st === "on" ? Theme.black : Theme.text
                   layer.enabled: false }
        }
    }
    // mouse body
    Rectangle { x: kb.mx - kb.bw - 2; y: kb.mtop; width: 2 * kb.bw + 4; height: 152; radius: 48
                color: Theme.arm; border.color: Theme.line; border.width: 1.5 }
    Repeater {
        model: [["m:LEFT", kb.mx - kb.bw + 2, kb.bw - 4, 44, 3], ["m:RIGHT", kb.mx + 2, kb.bw - 4, 3, 44]]
        Rectangle {
            required property var modelData
            readonly property string st: kb.s(modelData[0])
            x: modelData[1]; y: kb.mtop + 4; width: modelData[2]; height: 62
            topLeftRadius: modelData[3]; topRightRadius: modelData[4]; bottomLeftRadius: 3; bottomRightRadius: 3
            color: st === "on" ? Theme.hot : Theme.arm
            border.color: Theme.lineColor(st); border.width: Theme.lineWidth(st)
            MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onEntered: kb.hover = modelData[0]
                        onExited: if (kb.hover === modelData[0]) kb.hover = ""
                        onClicked: kb.pick(modelData[0]) }
        }
    }
    Part { schema: kb; tag: "m:MIDDLE"; radius: 9; x: kb.mx - 9; y: kb.mtop + 12; width: 18; height: 44
           st: kb.s(tag); fillOverride: st === "on" ? Theme.hot : Theme.black }
    Part { schema: kb; kind: "tri"; dir: "UP"; tag: "m:WHEEL_UP"; x: kb.mx - 5; y: kb.mtop + 17; width: 10; height: 10; st: kb.s(tag) }
    Part { schema: kb; kind: "tri"; dir: "DOWN"; tag: "m:WHEEL_DOWN"; x: kb.mx - 5; y: kb.mtop + 41; width: 10; height: 10; st: kb.s(tag) }
    Part { schema: kb; tag: "m:X2"; radius: 5; x: kb.mx - kb.bw - 20; y: kb.mtop + 82; width: 15; height: 24; st: kb.s(tag) }
    Part { schema: kb; tag: "m:X1"; radius: 5; x: kb.mx - kb.bw - 20; y: kb.mtop + 112; width: 15; height: 24; st: kb.s(tag) }
    Repeater {
        model: ["LEFT", "RIGHT", "MIDDLE", "WHEEL_UP", "WHEEL_DOWN", "X1", "X2"]
        Part { required property var modelData
               required property int index
               schema: kb; tag: "m:" + modelData; label: S["mouse_" + modelData]; radius: 13; fontSize: 11
               x: 200 + (index >= 4 ? 170 : 0); y: kb.mtop + 4 + (index - (index >= 4 ? 4 : 0)) * 34
               width: 160; height: 26; st: kb.s(tag) }
    }
}
