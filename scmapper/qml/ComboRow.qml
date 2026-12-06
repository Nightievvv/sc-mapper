import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

// Label + dropdown. model: [{value, label}]; bound to map[key] unless map is null
// (then use `current` and the picked() signal).
RowLayout {
    id: root
    property var map: null
    property string key
    property string label: ""
    property var model: []
    property var current: map ? map[key] : undefined
    property int boxWidth: 220
    signal picked(var value)
    spacing: 10
    Layout.fillWidth: true

    Text { visible: root.label !== ""; text: root.label; color: Theme.text
           font { family: Theme.font; pixelSize: 13 }
                 Layout.fillWidth: true }
    ComboBox {
        id: box
        Layout.preferredWidth: root.boxWidth
        implicitHeight: 32
        Layout.fillWidth: root.label === ""
        model: root.model
        textRole: "label"
        valueRole: "value"
        currentIndex: {
            for (var i = 0; i < root.model.length; i++)
                if (root.model[i].value === root.current) return i
            return -1
        }
        onActivated: function(i) {
            var v = root.model[i].value
            if (root.map) root.map[root.key] = v
            root.picked(v)
        }
        font { family: Theme.font; pixelSize: 13 }
        background: Rectangle { radius: 8; color: box.hovered ? "#2d2d32" : Theme.card
                                border.color: "#3d3d43"; border.width: 1 }
        contentItem: Text { leftPadding: 10; rightPadding: 24; text: box.displayText
                            color: Theme.text; verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideRight; font: box.font }
        indicator: Text { x: box.width - width - 10; y: (box.height - height) / 2; text: "▾"
                          color: Theme.muted; font.pixelSize: 12 }
        delegate: ItemDelegate {
            required property var modelData
            required property int index
            width: box.width
            highlighted: box.highlightedIndex === index
            contentItem: Text { text: modelData.label; color: Theme.text; font: box.font
                                elide: Text.ElideRight; verticalAlignment: Text.AlignVCenter }
            background: Rectangle { color: highlighted ? Theme.btn : "transparent"; radius: 6 }
        }
        popup: Popup {
            y: box.height + 2; width: box.width; padding: 4
            implicitHeight: Math.min(contentItem.implicitHeight + 8, 360)
            contentItem: ListView { clip: true; implicitHeight: contentHeight
                                    model: box.popup.visible ? box.delegateModel : null
                                    currentIndex: box.highlightedIndex }
            background: Rectangle { color: Theme.card2; radius: 8; border.color: "#3d3d43" }
        }
    }
}
