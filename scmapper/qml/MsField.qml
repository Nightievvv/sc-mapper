import QtQuick
import QtQuick.Controls.Basic
import "."

TextField {
    id: f
    property int value: 0
    signal committed(int v)
    implicitWidth: 64
    text: String(value)
    color: Theme.text
    font { family: Theme.font; pixelSize: 13 }
    horizontalAlignment: Text.AlignHCenter
    validator: IntValidator { bottom: 10; top: 5000 }
    background: Rectangle { radius: 6; color: "#0f0f11"; border.color: f.activeFocus ? Theme.accent : "#2c2c30" }
    function commit() {
        var v = parseInt(text)
        if (isNaN(v)) v = value
        v = Math.max(10, Math.min(5000, v))
        text = String(v)
        if (v !== value) committed(v)
    }
    onEditingFinished: commit()
}
