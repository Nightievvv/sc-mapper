import QtQuick
import "."

// Clickable Xbox pad (470x290). In ring mode only the stick rings can be picked.
Item {
    id: pk
    width: 470; height: 290
    property var selected: []
    property bool ringMode: false
    property string hover: ""
    signal picked(string tag)
    function pick(tag) { picked(tag) }
    function s(tag) {
        var isRing = tag.indexOf("ring:") === 0
        var ok = isRing === ringMode
        if (selected.indexOf(tag) >= 0) return "on"
        if (!ok) return "off"
        return hover === tag ? "hover" : "idle"
    }
    readonly property var me: pk

    Part { schema: pk.ringMode ? null : pk; tag: "x:LT"; label: "LT"; fontSize: 10; x: 47; y: 13; width: 66; height: 22; radius: 11; st: pk.s(tag) }
    Part { schema: pk.ringMode ? null : pk; tag: "x:RT"; label: "RT"; fontSize: 10; x: 357; y: 13; width: 66; height: 22; radius: 11; st: pk.s(tag) }
    Part { schema: pk.ringMode ? null : pk; tag: "x:LB"; label: "LB"; fontSize: 10; x: 41; y: 44; width: 78; height: 20; radius: 10; st: pk.s(tag) }
    Part { schema: pk.ringMode ? null : pk; tag: "x:RB"; label: "RB"; fontSize: 10; x: 351; y: 44; width: 78; height: 20; radius: 10; st: pk.s(tag) }
    Repeater {
        model: [["l", 110, 134, 34], ["r", 300, 222, 30]]
        Item {
            required property var modelData
            readonly property string side: modelData[0]
            readonly property real cx: modelData[1]
            readonly property real cy: modelData[2]
            readonly property real rr: modelData[3]
            readonly property string rtag: "ring:" + side + "stick"
            readonly property string sid: side.toUpperCase() + "S"
            anchors.fill: parent
            Part { schema: pk.ringMode ? pk : null; kind: "circle"; tag: parent.rtag
                   x: parent.cx - parent.rr; y: parent.cy - parent.rr; width: 2 * parent.rr; height: width
                   st: pk.s(tag)
                   fillOverride: st === "on" ? Theme.edgeOn : (pk.ringMode ? Theme.edge : Theme.arm) }
            Part { schema: pk.ringMode ? null : pk; kind: "circle"; tag: "x:" + parent.sid; label: parent.sid; fontSize: 9
                   x: parent.cx - 13; y: parent.cy - 13; width: 26; height: 26; st: pk.s(tag)
                   fillOverride: st === "on" ? Theme.hot : Theme.black }
            Repeater {
                model: [["UP", 0, -1], ["DOWN", 0, 1], ["LEFT", -1, 0], ["RIGHT", 1, 0]]
                Part { required property var modelData
                       schema: pk.ringMode ? null : pk; kind: "tri"; dir: modelData[0]
                       tag: "x:" + parent.sid + "_" + modelData[0]; width: 14; height: 14
                       x: parent.cx + modelData[1] * (parent.rr + 12) - 7
                       y: parent.cy + modelData[2] * (parent.rr + 12) - 7
                       st: pk.s(tag) }
            }
        }
    }
    Rectangle { x: 158; y: 212; width: 24; height: 24; radius: 2; color: Theme.arm; border.color: Theme.dim }
    Repeater {
        model: [["DUP", 158, 188, 24, 24], ["DDOWN", 158, 236, 24, 24], ["DLEFT", 134, 212, 24, 24], ["DRIGHT", 182, 212, 24, 24]]
        Part { required property var modelData
               schema: pk.ringMode ? null : pk; tag: "x:" + modelData[0]; radius: 3
               x: modelData[1]; y: modelData[2]; width: modelData[3]; height: modelData[4]; st: pk.s(tag) }
    }
    Repeater {
        model: [["Y", 0, -1], ["X", -1, 0], ["B", 1, 0], ["A", 0, 1]]
        Part { required property var modelData
               schema: pk.ringMode ? null : pk; kind: "circle"; tag: "x:" + modelData[0]; label: modelData[0]
               fontSize: 12; bold: true; x: 368 + modelData[1] * 28 - 15; y: 134 + modelData[2] * 28 - 15
               width: 30; height: 30; st: pk.s(tag) }
    }
    Part { schema: pk.ringMode ? null : pk; tag: "x:BACK"; label: "Back"; fontSize: 9; x: 170; y: 113; width: 48; height: 18; radius: 9; st: pk.s(tag) }
    Part { schema: pk.ringMode ? null : pk; kind: "circle"; tag: "x:GUIDE"; label: "Guide"; fontSize: 8; x: 217; y: 72; width: 36; height: 36; st: pk.s(tag) }
    Part { schema: pk.ringMode ? null : pk; tag: "x:START"; label: "Start"; fontSize: 9; x: 252; y: 113; width: 48; height: 18; radius: 9; st: pk.s(tag) }
    Text { renderType: Text.CurveRendering; visible: pk.ringMode; anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
           text: S.xbox_ring_hint; color: Theme.muted; font { family: Theme.font; pixelSize: 10 } }
}
