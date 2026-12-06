import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

PageView {
    id: page
    twoColumns: false
    property var combos: backend.getCombos()
    readonly property var inputs: backend.buttonInputs().map(function(i) { return {value: i, label: S["in_" + i]} })
    readonly property var specials: backend.specialTargets().map(function(s) { return {value: s, label: S["sp_" + s]} })
    function store(c) { combos = c; backend.setCombos(c) }
    function edit(i, ch) { var c = combos.slice(); c[i] = Object.assign({}, c[i], ch); store(c) }
    Connections { target: backend; function onProfilesChanged() { page.combos = backend.getCombos() } }

    Card {
        title: S.combos_card; note: S.combos_note
        Text { visible: page.combos.length === 0; text: S.no_combos; color: Theme.muted
               font { family: Theme.font; pixelSize: 13 } }
        Repeater {
            model: page.combos
            RowLayout {
                required property var modelData
                required property int index
                spacing: 8
                Text { text: S.hold; color: Theme.text; font { family: Theme.font; pixelSize: 13 } }
                ComboRow { Layout.fillWidth: false; boxWidth: 200; model: page.inputs; current: modelData.mod
                           onPicked: function(v) { page.edit(index, {mod: v}) } }
                Text { text: "+"; color: Theme.text; font { family: Theme.font; pixelSize: 15 } }
                ComboRow { Layout.fillWidth: false; boxWidth: 200; model: page.inputs; current: modelData.btn
                           onPicked: function(v) { page.edit(index, {btn: v}) } }
                Text { text: "→"; color: Theme.text; font { family: Theme.font; pixelSize: 15 } }
                ComboRow { Layout.fillWidth: false; boxWidth: 250; model: page.specials; current: modelData.action
                           onPicked: function(v) { page.edit(index, {action: v}) } }
                AppButton { primary: false; text: "✕"; pad: 10
                            onClicked: { var c = page.combos.slice(); c.splice(index, 1); page.store(c) } }
            }
        }
        AppButton { text: "+ " + S.add_combo
                    onClicked: { var c = page.combos.slice(); c.push({mod: "STEAM", btn: "X", action: "gyro_toggle"}); page.store(c) } }
    }
}
