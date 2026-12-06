import QtQuick
import QtQuick.Shapes
import QtQuick.Effects
import "."

// Live Steam Controller schema in a 760x440 design space (the parent scales it).
Item {
    id: sch
    width: 760; height: 440
    property var live: backend.live
    property string hover: ""
    property string selected: ""
    // pickMode: multi-select of activation inputs (gyro). Trigger travel and trigger click
    // are separate there, pad arrows count as the pad, and `picks` holds the chosen tags.
    property bool pickMode: false
    property var picks: []
    signal chosen(string sel)
    function isSel(t) { return pickMode ? picks.indexOf(t) >= 0 : selected === t }

    readonly property var pressed: live && live.pressed ? live.pressed : []
    function isOn(x) { return pressed.indexOf(x) >= 0 }
    function dirOn(src, d) { return !!(live && live.dirs && live.dirs[src] && live.dirs[src].indexOf(d) >= 0) }
    function st(hit, on, sel, selw, enabled) {
        if (on) return "on"
        if (sel) return "sel"
        if (hover === hit) return "hover"
        if (selw) return "selw"
        return enabled === false ? "off" : "idle"
    }
    function btnSt(name) { return st(name, isOn(name), isSel(name)) }
    function pick(tag) {
        var p = tag.split(":")
        if (pickMode) {
            if (tag === "GYRO") return
            if (p.length === 2 && ["UP", "DOWN", "LEFT", "RIGHT"].indexOf(p[1]) >= 0) tag = p[0] + ":ring"
            chosen(tag)
            return
        }
        if (p.length === 2 && ["UP", "DOWN", "LEFT", "RIGHT"].indexOf(p[1]) >= 0)
            tag = p[0] + ":dpad:" + p[1]
        chosen(tag)
    }
    function outlineOf(hit, el, clicked) {      // [colour, width, glow] for pad / stick rims
        if (clicked) return [Theme.hot, 4, true]
        if (isSel(hit)) return [Theme.sel, 2.5, true]
        if (hover === hit) return [Theme.hover, 2, false]
        if (!pickMode && selected.indexOf(el + ":") === 0) return [Theme.sel, 1.5, false]
        return [Theme.line, 2, false]
    }

    // soft glow drawn behind `target` (the target itself stays crisp on top)
    component GlowBehind: MultiEffect {
        property Item target
        source: target
        anchors.fill: target
        shadowEnabled: true; shadowOpacity: 0.55; shadowBlur: 0.45; shadowScale: 1.0; blurMax: 12
        shadowHorizontalOffset: 0; shadowVerticalOffset: 0; autoPaddingEnabled: true
    }
    component CircleArea: MouseArea {
        id: area
        property string tag
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        // radius of this area itself: `parent` here is the area's parent item, which for the
        // gyro is the whole 760 px schema, so its circle never contained a click
        containmentMask: QtObject {
            function contains(p: point): bool { var r = area.width / 2
                                   return (p.x - r) * (p.x - r) + (p.y - r) * (p.y - r) <= r * r }
        }
        onEntered: sch.hover = tag
        onExited: if (sch.hover === tag) sch.hover = ""
        onClicked: sch.pick(tag)
    }
    component Dashed: Shape {
        property real r: 10
        property color c: Theme.muted
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: c; strokeWidth: 1.2; fillColor: "transparent"
            strokeStyle: ShapePath.DashLine; dashPattern: [3, 3]
            PathAngleArc { centerX: 0; centerY: 0; radiusX: r; radiusY: r; startAngle: 0; sweepAngle: 360 }
        }
    }

    // ------------------------------------------------------------ sides
    Repeater {
        model: [{cx: 48, b: "LB", t: "LT_CLICK", g: "LGRIP", ang: -10, dx: 6, gl: "grip_l", tl: "LT", tv: "lt"},
                {cx: 712, b: "RB", t: "RT_CLICK", g: "RGRIP", ang: 10, dx: -6, gl: "grip_r", tl: "RT", tv: "rt"}]
        delegate: Item {
            required property var modelData
            readonly property real cx: modelData.cx
            anchors.fill: parent
            Part { schema: sch; tag: modelData.b; label: modelData.b; x: cx - 33; y: 27; width: 66; height: 26
                   radius: 13; st: sch.btnSt(modelData.b) }
            Part { schema: sch; kind: "circle"; tag: modelData.t; x: cx - 10; y: 72; width: 20; height: 20
                   st: sch.btnSt(modelData.t) }
            Part { schema: sch; tag: sch.pickMode ? modelData.tl : modelData.t
                   x: cx - 10; y: 104; width: 20; height: 148; radius: 7
                   st: sch.st(tag, false, sch.isSel(tag))
                   Rectangle { anchors { bottom: parent.bottom; bottomMargin: 2; horizontalCenter: parent.horizontalCenter }
                               width: 16; radius: 5; color: Theme.hot
                               height: (parent.height - 4) * ((sch.live && sch.live[modelData.tv]) || 0) / 255 }
                   Rectangle {   // where the output reaches 100%
                       readonly property real f: prof[modelData.tv + "_full"] / 100
                       visible: f < 1
                       x: -5; width: parent.width + 10; height: 2; radius: 1
                       y: 2 + (parent.height - 4) * (1 - f) - 1
                       color: Theme.sel
                   } }
            Text { renderType: Text.CurveRendering; x: cx - width / 2; y: 260; text: modelData.tl; color: Theme.text
                   font { family: Theme.font; pixelSize: 11; weight: Font.DemiBold } }
            Part { schema: sch; tag: modelData.g; label: S[modelData.gl]; x: cx + modelData.dx - 29; y: 302
                   width: 58; height: 100; radius: 22; rotation: modelData.ang; st: sch.btnSt(modelData.g) }
        }
    }

    // ------------------------------------------------------------ trackpads
    Repeater {
        model: [{n: "LPAD", pre: "l", cx: 218, cy: 160, dot: "lpad", edge: "lEdge"},
                {n: "RPAD", pre: "r", cx: 542, cy: 160, dot: "rpad", edge: "rEdge"}]
        delegate: Item {
            id: pad
            required property var modelData
            readonly property string n: modelData.n
            readonly property string pre: modelData.pre
            readonly property real cx: modelData.cx
            readonly property real cy: modelData.cy
            readonly property real r: 98
            readonly property bool clicked: sch.isOn(n + "_CLICK")
            readonly property var rim: sch.outlineOf(n + ":ring", n, clicked)
            readonly property bool arrowsOn: !!prof[pre + "_arrows_on"]
            anchors.fill: parent

            Rectangle { id: base; x: pad.cx - pad.r; y: pad.cy - pad.r; width: 2 * pad.r; height: width
                        radius: pad.r; color: Theme.black }
            Rectangle {   // edge ring
                anchors.fill: base; radius: pad.r; color: "transparent"
                visible: (prof[pad.pre + "_mode"] === "trackball" || prof[pad.pre + "_mode"] === "hybrid") && !!prof[pad.pre + "_edge_on"]
                border.width: pad.r * prof[pad.pre + "_edge_zone"] / 100
                border.color: sch.live && sch.live[modelData.edge] ? Theme.edgeOn : Theme.edge
            }
            Dashed { x: pad.cx; y: pad.cy; r: pad.r * prof[pad.pre + "_arrows_threshold"] / 100
                     visible: pad.arrowsOn && prof[pad.pre + "_arrows_act"] === "touch" }
            GlowBehind { target: rimRect; visible: pad.rim[2]; shadowColor: pad.rim[0] }
            Rectangle {   // rim
                id: rimRect
                anchors.fill: base; radius: pad.r; color: "transparent"
                border.color: pad.rim[0]; border.width: pad.rim[1]
            }
            CircleArea { anchors.fill: base; tag: pad.n + ":ring" }

            Repeater {   // d-pad cross on the left pad
                model: pad.n === "LPAD" ? [["UP", -18, -62, 36, 44], ["DOWN", -18, 18, 36, 44],
                                           ["LEFT", -62, -18, 44, 36], ["RIGHT", 18, -18, 44, 36]] : []
                Part { required property var modelData
                       schema: sch; tag: pad.n + ":" + modelData[0]; radius: 3
                       x: pad.cx + modelData[1]; y: pad.cy + modelData[2]; width: modelData[3]; height: modelData[4]
                       st: sch.st(tag, sch.dirOn(pad.n, modelData[0]), sch.selected === pad.n + ":dpad:" + modelData[0],
                                  sch.selected.indexOf(pad.n + ":dpad") === 0, pad.arrowsOn) }
            }
            Part { visible: pad.n === "LPAD"; schema: sch; tag: pad.n + ":click"; radius: 2
                   x: pad.cx - 18; y: pad.cy - 18; width: 36; height: 36
                   st: sch.st(tag, pad.clicked, sch.isSel(tag)) }
            Repeater {   // arrows on the right pad
                model: pad.n === "RPAD" ? [["UP", 0, -1], ["DOWN", 0, 1], ["LEFT", -1, 0], ["RIGHT", 1, 0]] : []
                Part { required property var modelData
                       schema: sch; kind: "tri"; dir: modelData[0]; tag: pad.n + ":" + modelData[0]
                       width: 18; height: 18
                       x: pad.cx + modelData[1] * pad.r * 0.8 - 9; y: pad.cy + modelData[2] * pad.r * 0.8 - 9
                       st: sch.st(tag, sch.dirOn(pad.n, modelData[0]), sch.selected === pad.n + ":dpad:" + modelData[0],
                                  sch.selected.indexOf(pad.n + ":dpad") === 0, pad.arrowsOn) }
            }
            Part { visible: pad.n === "RPAD"; schema: sch; kind: "circle"; tag: pad.n + ":click"
                   x: pad.cx - 16; y: pad.cy - 16; width: 32; height: 32
                   st: sch.st(tag, pad.clicked, sch.isSel(tag)) }
            GlowBehind { target: fingerDot; visible: fingerDot.visible; shadowColor: Theme.hot }
            Rectangle {   // finger
                id: fingerDot
                readonly property var pos: sch.live ? sch.live[modelData.dot] : null
                visible: !!pos
                width: 18; height: 18; radius: 9; color: Theme.hot; border.color: Theme.black; border.width: 2
                x: pos ? pad.cx + pos[0] / 32767 * pad.r - 9 : 0
                y: pos ? pad.cy - pos[1] / 32767 * pad.r - 9 : 0
            }
        }
    }

    // ------------------------------------------------------------ centre
    Part {
        id: steam
        schema: sch; kind: "circle"; tag: "STEAM"; x: 355; y: 67; width: 50; height: 50
        st: sch.btnSt("STEAM")
        readonly property color mark: Theme.textColor(st)
        readonly property color hole: st === "on" ? Theme.hot : Theme.arm
        // Steam mark: big ring with a dot (upper right), a rod down to a small
        // ring (lower left), and the rod's tail running out to the badge's edge
        Shape {
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            ShapePath {   // rod from the small ring to the big ring, tapering
                fillColor: steam.mark; strokeColor: "transparent"; strokeWidth: 0
                PathPolyline { path: [Qt.point(14.2, 30.0), Qt.point(26.0, 21.6), Qt.point(28.6, 26.4),
                                      Qt.point(18.6, 35.6), Qt.point(14.2, 30.0)] }
            }
            ShapePath {   // tail from the small ring to the lower-left edge
                fillColor: steam.mark; strokeColor: "transparent"; strokeWidth: 0
                PathPolyline { path: [Qt.point(4.2, 33.8), Qt.point(12.8, 30.4), Qt.point(15.4, 37.0),
                                      Qt.point(7.0, 39.4), Qt.point(4.2, 33.8)] }
            }
        }
        Rectangle { x: 22.0; y: 9.0; width: 19; height: 19; radius: 9.5; color: steam.hole
                    border.color: steam.mark; border.width: 3.2 }                       // big ring
        Rectangle { x: 27.2; y: 14.2; width: 8.6; height: 8.6; radius: 4.3; color: steam.mark }  // its dot
        Rectangle { x: 10.4; y: 27.6; width: 11; height: 11; radius: 5.5; color: steam.mark }    // small ring
        Rectangle { x: 13.4; y: 30.6; width: 5; height: 5; radius: 2.5; color: steam.hole }
    }
    Repeater {
        model: [["BACK", 322, "LEFT"], ["START", 438, "RIGHT"]]
        Part { id: bs
               required property var modelData
               schema: sch; tag: modelData[0]; x: modelData[1] - 20; y: 81; width: 40; height: 22; radius: 11
               st: sch.btnSt(modelData[0])
               Part { kind: "tri"; dir: bs.modelData[2]; interactive: false; anchors.centerIn: parent
                      width: 11; height: 11; fillOverride: Theme.textColor(bs.st); layer.enabled: false } }
    }

    // ------------------------------------------------------------ stick
    Item {
        id: stick
        readonly property real cx: 280
        readonly property real cy: 340
        readonly property real r: 46
        readonly property var rim: sch.outlineOf("STICK:ring", "STICK", false)
        anchors.fill: parent
        GlowBehind { target: sbase; visible: stick.rim[2]; shadowColor: stick.rim[0] }
        Rectangle { id: sbase; x: stick.cx - stick.r; y: stick.cy - stick.r; width: 2 * stick.r; height: width
                    radius: stick.r; color: Theme.black; border.color: stick.rim[0]; border.width: stick.rim[1] }
        Dashed { x: stick.cx; y: stick.cy; r: stick.r * prof.stick_deadzone / 100; visible: prof.stick_deadzone > 0 }
        CircleArea { anchors.fill: sbase; tag: "STICK:ring" }
        Part { schema: sch; kind: "circle"; tag: "STICK:click"; x: stick.cx - 15; y: stick.cy - 15; width: 30; height: 30
               st: sch.st(tag, sch.isOn("STICK_CLICK"), sch.isSel(tag)) }
        Repeater {
            model: [["UP", 0, -1], ["DOWN", 0, 1], ["LEFT", -1, 0], ["RIGHT", 1, 0]]
            Part { required property var modelData
                   schema: sch; kind: "tri"; dir: modelData[0]; tag: "STICK:" + modelData[0]; width: 14; height: 14
                   x: stick.cx + modelData[1] * (stick.r + 13) - 7; y: stick.cy + modelData[2] * (stick.r + 13) - 7
                   st: sch.st(tag, sch.dirOn("STICK", modelData[0]), sch.selected === "STICK:dpad:" + modelData[0],
                              sch.selected.indexOf("STICK:dpad") === 0) }
        }
        Rectangle {
            readonly property var pos: sch.live && sch.live.stick ? sch.live.stick : [0, 0]
            readonly property bool outside: Math.sqrt(pos[0] * pos[0] + pos[1] * pos[1]) / 32767 > prof.stick_deadzone / 100
            visible: pos[0] !== 0 || pos[1] !== 0
            width: 14; height: 14; radius: 7; color: outside ? Theme.hot : Theme.muted
            x: stick.cx + pos[0] / 32767 * stick.r - 7; y: stick.cy - pos[1] / 32767 * stick.r - 7
        }
    }

    // ------------------------------------------------------------ gyro
    Item {
        id: gyro
        readonly property real cx: 383
        readonly property real cy: 340
        readonly property real r: 30
        readonly property bool active: !!(sch.live && sch.live.gyroActive)
        readonly property string style: sch.st("GYRO", false, sch.selected === "GYRO", false, prof.gyro_out !== "off")
        readonly property color col: active && style !== "sel" ? Theme.hot : Theme.lineColor(style)
        anchors.fill: parent
        GlowBehind { target: gface; visible: gyro.active || gyro.style === "sel"; shadowColor: gyro.col }
        Item {
            id: gface
            x: gyro.cx - gyro.r; y: gyro.cy - gyro.r; width: 2 * gyro.r; height: width
            Rectangle { anchors.fill: parent; radius: gyro.r; color: Theme.arm; border.color: gyro.col
                        border.width: Theme.lineWidth(gyro.style) }
            Shape {
                anchors.fill: parent
                preferredRendererType: Shape.CurveRenderer
                ShapePath { strokeColor: gyro.col; strokeWidth: 1.6; fillColor: "transparent"
                            PathAngleArc { centerX: gyro.r; centerY: gyro.r; radiusX: gyro.r - 8; radiusY: gyro.r - 8
                                           startAngle: 200; sweepAngle: 120 } }
                ShapePath { strokeColor: gyro.col; strokeWidth: 1.6; fillColor: "transparent"
                            PathAngleArc { centerX: gyro.r; centerY: gyro.r; radiusX: gyro.r - 8; radiusY: gyro.r - 8
                                           startAngle: 20; sweepAngle: 120 } }
            }
            Rectangle { x: gyro.r - 0.5; y: 6; width: 1; height: 2 * gyro.r - 12; color: Theme.dim }
            Rectangle { y: gyro.r - 0.5; x: 6; height: 1; width: 2 * gyro.r - 12; color: Theme.dim }
        }
        CircleArea { anchors.fill: gface; tag: "GYRO" }
        Rectangle {
            readonly property var g: sch.live && sch.live.gyro ? sch.live.gyro : [0, 0]
            readonly property real lim: gyro.r - 6
            width: 10; height: 10; radius: 5; color: gyro.active ? Theme.hot : Theme.muted
            x: gyro.cx + Math.max(-lim, Math.min(lim, g[0] * lim / 200)) - 5
            y: gyro.cy - Math.max(-lim, Math.min(lim, g[1] * lim / 200)) - 5
        }
        Text { renderType: Text.CurveRendering; x: gyro.cx - width / 2; y: gyro.cy + gyro.r + 4; text: S.gyro_short; color: Theme.muted
               font { family: Theme.font; pixelSize: 10 } }
    }

    // ------------------------------------------------------------ face buttons
    Repeater {
        model: [["Y", 0, -1], ["X", -1, 0], ["B", 1, 0], ["A", 0, 1]]
        Part { required property var modelData
               schema: sch; kind: "circle"; tag: modelData[0]; label: modelData[0]; fontSize: 13; bold: true
               x: 486 + modelData[1] * 34 - 18; y: 340 + modelData[2] * 34 - 18; width: 36; height: 36
               st: sch.btnSt(modelData[0]) }
    }

    Text { renderType: Text.CurveRendering; anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 4 }
           text: sch.pickMode ? S.ga_hint : S.schema_hint; color: Theme.muted; font { family: Theme.font; pixelSize: 11 } }
}
