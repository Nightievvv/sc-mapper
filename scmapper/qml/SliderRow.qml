import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

// Label + value + slider bound to map[key] (prof / appcfg).
ColumnLayout {
    id: root
    property var map
    property string key
    property string label
    property real from: 0
    property real to: 100
    property real step: 1
    property string suffix: ""
    readonly property real value: map ? map[key] : 0
    spacing: 2
    Layout.fillWidth: true

    RowLayout {
        Layout.fillWidth: true
        Text { text: root.label; color: Theme.text; font { family: Theme.font; pixelSize: 13 }
               Layout.fillWidth: true; elide: Text.ElideRight }
        Text { text: Math.round(slider.value) + root.suffix; color: Theme.accent
               font { family: Theme.font; pixelSize: 13 } }
    }
    Slider {
        id: slider
        Layout.fillWidth: true
        from: root.from; to: root.to; stepSize: root.step
        value: root.value
        onMoved: root.map[root.key] = Math.round(value / root.step) * root.step
        background: Rectangle {
            x: slider.leftPadding; y: slider.topPadding + slider.availableHeight / 2 - 2
            width: slider.availableWidth; height: 4; radius: 2; color: Theme.control
            Rectangle { width: slider.visualPosition * parent.width; height: 4; radius: 2
                        color: Theme.accent }
        }
        handle: Rectangle {
            x: slider.leftPadding + slider.visualPosition * (slider.availableWidth - width)
            y: slider.topPadding + slider.availableHeight / 2 - height / 2
            width: 16; height: 16; radius: 8
            color: slider.pressed || slider.hovered ? "#7dd3fc" : Theme.accent
        }
    }
}
