import QtQuick
import "."

// "What the game sees": the virtual Xbox pad (760x250 design space).
Item {
    id: out
    width: 760; height: 250
    property var live: backend.live
    readonly property var on: live && live.xbox ? live.xbox : []
    function s(n) { return on.indexOf(n) >= 0 ? "on" : "idle" }
    readonly property var trig: live && live.trig ? live.trig : [0, 0]

    Repeater {
        model: [[34, 0, "LT"], [706, 1, "RT"]]
        Item {
            required property var modelData
            anchors.fill: parent
            Rectangle { id: bar; x: modelData[0]; y: 30; width: 20; height: 170; radius: 7
                        color: Theme.arm; border.color: Theme.line; border.width: 1.5 }
            Rectangle { anchors { bottom: bar.bottom; bottomMargin: 2; horizontalCenter: bar.horizontalCenter }
                        width: 16; radius: 5; color: Theme.hot
                        height: (bar.height - 4) * out.trig[modelData[1]] / 255 }
            Text { renderType: Text.CurveRendering; x: modelData[0] + 10 - width / 2; y: 206; text: modelData[2]; color: Theme.text
                   font { family: Theme.font; pixelSize: 11; weight: Font.DemiBold } }
        }
    }
    Part { tag: "LB"; label: "LB"; x: 128; y: 14; width: 84; height: 24; radius: 12; st: out.s("LB") }
    Part { tag: "RB"; label: "RB"; x: 548; y: 14; width: 84; height: 24; radius: 12; st: out.s("RB") }
    Part { label: "Back"; fontSize: 10; x: 304; y: 93; width: 52; height: 22; radius: 11; st: out.s("BACK") }
    Part { kind: "circle"; label: "Guide"; fontSize: 9; x: 361; y: 55; width: 38; height: 38; st: out.s("GUIDE") }
    Part { label: "Start"; fontSize: 10; x: 404; y: 93; width: 52; height: 22; radius: 11; st: out.s("START") }
    Repeater {
        model: [["LS", 232, 104, 40, "lout"], ["RS", 462, 186, 36, "rout"]]
        Item {
            required property var modelData
            readonly property bool click: out.on.indexOf(modelData[0]) >= 0
            readonly property var pos: out.live && out.live[modelData[4]] ? out.live[modelData[4]] : [0, 0]
            anchors.fill: parent
            Rectangle { x: modelData[1] - modelData[3]; y: modelData[2] - modelData[3]; width: 2 * modelData[3]
                        height: width; radius: modelData[3]; color: Theme.black
                        border.color: click ? Theme.hot : Theme.line; border.width: click ? 3 : 1.8 }
            Rectangle { x: modelData[1] - modelData[3] * 0.42; y: modelData[2] - modelData[3] * 0.42
                        width: modelData[3] * 0.84; height: width; radius: width / 2; color: "transparent"
                        border.color: Theme.dim; border.width: 1.2 }
            Rectangle { width: 13; height: 13; radius: 6.5
                        color: pos[0] !== 0 || pos[1] !== 0 ? Theme.hot : Theme.line
                        x: modelData[1] + pos[0] / 32767 * modelData[3] - 6.5
                        y: modelData[2] - pos[1] / 32767 * modelData[3] - 6.5 }
            Text { renderType: Text.CurveRendering; x: modelData[1] - width / 2; y: modelData[2] + modelData[3] + 4; text: modelData[0]
                   color: Theme.muted; font { family: Theme.font; pixelSize: 10; weight: Font.DemiBold } }
        }
    }
    Rectangle { x: 287; y: 175; width: 26; height: 26; radius: 2; color: Theme.arm; border.color: Theme.dim }
    Repeater {
        model: [["DUP", 287, 148, 26, 27], ["DDOWN", 287, 201, 26, 27], ["DLEFT", 260, 175, 27, 26], ["DRIGHT", 313, 175, 27, 26]]
        Part { required property var modelData
               x: modelData[1]; y: modelData[2]; width: modelData[3]; height: modelData[4]; radius: 3
               st: out.s(modelData[0]) }
    }
    Repeater {
        model: [["Y", 0, -1], ["X", -1, 0], ["B", 1, 0], ["A", 0, 1]]
        Part { required property var modelData
               kind: "circle"; label: modelData[0]; fontSize: 12; bold: true
               x: 530 + modelData[1] * 29 - 15; y: 104 + modelData[2] * 29 - 15; width: 30; height: 30
               st: out.s(modelData[0]) }
    }
}
