pragma Singleton
import QtQuick

QtObject {
    // window
    readonly property color bg: "#09090a"
    readonly property color sidebar: "#111113"
    readonly property color panel: "#141416"
    readonly property color card2: "#1a1a1d"
    readonly property color card: "#232326"
    readonly property color border: "#28282c"
    readonly property color text: "#e6edf3"
    readonly property color muted: "#8b949e"
    readonly property color accent: "#38bdf8"
    readonly property color btn: "#0369a1"
    readonly property color btnHover: "#075985"
    readonly property color control: "#2c2c30"
    // schema
    readonly property color black: "#000000"
    readonly property color arm: "#111113"
    readonly property color line: "#626268"
    readonly property color dim: "#303034"
    readonly property color hot: "#38bdf8"
    readonly property color sel: "#a78bfa"
    readonly property color hover: "#c9d1d9"
    readonly property color edge: "#0f2a36"
    readonly property color edgeOn: "#1c7fb0"
    readonly property string font: "Segoe UI Variable Text"
    readonly property int radius: 14

    function lineColor(st) {
        return ({on: hot, sel: sel, selw: sel, hover: hover, idle: line, off: dim})[st] || line
    }
    function lineWidth(st) {
        return ({on: 1.5, sel: 2.5, selw: 1.5, hover: 1.8, idle: 1.5, off: 1.2})[st] || 1.5
    }
    function textColor(st) {
        return st === "on" ? black : (st === "off" ? dim : text)
    }
}
