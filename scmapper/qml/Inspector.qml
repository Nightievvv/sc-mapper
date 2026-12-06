import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

// Settings and actions of the control selected on the schema.
ColumnLayout {
    id: ins
    property string element: ""
    property string zone: ""           // click | ring | dpad ("" for plain buttons)
    property string sub: "UP"
    property int sel: 0
    property var acts: []
    property string tab: "xbox"
    readonly property bool analog: ["STICK", "LPAD", "RPAD"].indexOf(element) >= 0
    readonly property bool isPad: element === "LPAD" || element === "RPAD"
    readonly property string pre: element === "LPAD" ? "l" : "r"
    readonly property string padMode: prof[pre + "_mode"]
    readonly property string inputId: !analog ? element
                                    : (zone === "click" ? element + "_CLICK"
                                    : (zone === "dpad" ? element + "_" + sub : ""))
    readonly property string curTarget: acts.length > 0 && sel < acts.length ? acts[sel].target : ""
    readonly property var arrows: ({UP: "↑", DOWN: "↓", LEFT: "←", RIGHT: "→"})
    signal selectionMoved(string s)
    spacing: 10

    // pad edge settings: last card of every pad tab, right before the target schema
    component EdgeCard: Card {
        inner: true; title: S.edges_card; note: S.outer_dz_note
        SliderRow { map: prof; key: ins.pre + "_outer_dz"; label: S.outer_dz; from: 0; to: 40 }
        SwitchRow { map: prof; key: ins.pre + "_graze_on"; label: S.graze_on }
        SliderRow { visible: !!prof[ins.pre + "_graze_on"]; map: prof; key: ins.pre + "_graze_r"
                    label: S.graze_r; from: 50; to: 98 }
        SliderRow { visible: !!prof[ins.pre + "_graze_on"]; map: prof; key: ins.pre + "_graze_move"
                    label: S.graze_move; from: 1; to: 20 }
    }

    function setSelection(s) {
        var p = s.split(":")
        element = p[0]
        var an = ["STICK", "LPAD", "RPAD"].indexOf(element) >= 0
        zone = p.length > 1 ? p[1] : (an ? "ring" : "")
        if (zone === "dpad" && p.length > 2) sub = p[2]
        sel = 0
        reload()
    }
    function selString() {
        if (!analog) return element
        return zone === "dpad" ? element + ":dpad:" + sub : element + ":" + zone
    }
    function reload() {
        acts = inputId !== "" ? backend.getActions(inputId) : []
        if (sel >= acts.length) sel = Math.max(0, acts.length - 1)
        var k = curTarget.split(":")[0]
        if (k === "k" || k === "m") tab = "kbm"
        else if (k === "s") tab = "special"
        else if (k === "x") tab = "xbox"
    }
    function store(a) { acts = a; backend.setActions(inputId, a) }
    function newAction(t) { return {mode: "press", target: t, turbo_dbl: false, dbl_ms: 250, turbo_ms: 80} }
    function edit(i, changes) {
        var a = acts.slice()
        a[i] = Object.assign({}, a[i], changes)
        sel = i
        store(a)
    }
    function pick(tag) {
        if (inputId === "") return
        var a = acts.slice()
        if (a.length === 0) { a.push(newAction(tag)); sel = 0 }
        else a[sel] = Object.assign({}, a[sel], {target: tag})
        store(a)
    }
    function setZone(z) { zone = z; sel = 0; reload(); selectionMoved(selString()) }

    Text { text: S["in_" + ins.element] || ""; color: Theme.text
           font { family: Theme.font; pixelSize: 20; bold: true }
                 Layout.fillWidth: true }

    Segmented {
        visible: ins.analog
        model: [{value: "click", label: S.zone_click}, {value: "ring", label: S.zone_ring},
                {value: "dpad", label: S.zone_dpad}]
        current: ins.zone
        onPicked: function(v) { ins.setZone(v) }
    }

    // ================================================================ trigger
    Card {
        id: trigCard
        readonly property string tp: ins.element === "LT_CLICK" ? "lt" : "rt"
        inner: true; title: ins.element === "LT_CLICK" ? S.trig_left : S.trig_right; note: S.trig_note
        visible: ins.element === "LT_CLICK" || ins.element === "RT_CLICK"
        SliderRow { map: prof; key: trigCard.tp + "_full"; label: S.trig_full; from: 50; to: 100; suffix: "%" }
        SliderRow { map: prof; key: trigCard.tp + "_deadzone"; label: S.trig_deadzone; from: 0; to: 30; suffix: "%" }
        SwitchRow { map: prof; key: trigCard.tp + "_smooth_on"; label: S.trig_smooth_on }
        SliderRow { visible: !!prof[trigCard.tp + "_smooth_on"]; map: prof; key: trigCard.tp + "_smooth_ms"
                    label: S.trig_smooth_ms; from: 0; to: 100 }
        SliderRow { visible: !!prof[trigCard.tp + "_smooth_on"]; map: prof; key: trigCard.tp + "_jitter"
                    label: S.trig_jitter; from: 0; to: 10; suffix: "%" }
        RowLayout {
            Layout.fillWidth: true
            AppButton {
                text: S.trig_capture
                onClicked: {
                    var raw = backend.live && backend.live[trigCard.tp] ? backend.live[trigCard.tp] : 0
                    if (raw < 64) { ApplicationWindow.window.showMessage(S.trig_capture_hint); return }
                    prof[trigCard.tp + "_full"] = Math.max(50, Math.min(100, Math.floor(raw / 255 * 100)))
                }
            }
            Text { text: S.trig_now.replace("{}", Math.round(((backend.live && backend.live[trigCard.tp]) || 0) / 255 * 100))
                   color: Theme.muted; font { family: Theme.font; pixelSize: 12 }
                   Layout.fillWidth: true; horizontalAlignment: Text.AlignRight }
        }
    }

    // ================================================================ ring
    Card {
        inner: true; title: S.stick_output
        visible: ins.zone === "ring" && ins.element === "STICK"
        Segmented { model: [{value: "lstick", label: S.t_lstick}, {value: "rstick", label: S.t_rstick},
                            {value: "mouse", label: S.t_mouse}, {value: "none", label: S.t_none}]
                    current: prof.stick_mode; onPicked: function(v) { prof.stick_mode = v } }
        SliderRow { map: prof; key: "stick_deadzone"; label: S.deadzone_pct; from: 0; to: 50 }
        SliderRow { visible: prof.stick_mode === "mouse"; map: prof; key: "stick_mouse_sens"
                    label: S.mouse_speed; from: 1; to: 100 }
    }
    Card {
        inner: true; title: S.pad_mode
        visible: ins.zone === "ring" && ins.isPad
        Segmented { model: [{value: "none", label: S.m_none}, {value: "stick", label: S.m_stick},
                            {value: "trackball", label: S.m_trackball}, {value: "hybrid", label: S.m_hybrid},
                            {value: "mouse", label: S.m_mouse}]
                    current: ins.padMode; onPicked: function(v) { prof[ins.pre + "_mode"] = v } }
        Text { text: S["m_" + ins.padMode + "_note"] || ""; color: Theme.muted; wrapMode: Text.WordWrap
               font { family: Theme.font; pixelSize: 12 }
               Layout.fillWidth: true }
        Text { visible: ["stick", "trackball", "hybrid"].indexOf(ins.padMode) >= 0; text: S.pad_target
               color: Theme.text; font { family: Theme.font; pixelSize: 13 } }
        Segmented { visible: ["stick", "trackball", "hybrid"].indexOf(ins.padMode) >= 0
                    model: [{value: "lstick", label: S.t_lstick}, {value: "rstick", label: S.t_rstick}]
                    current: prof[ins.pre + "_target"]; onPicked: function(v) { prof[ins.pre + "_target"] = v } }
    }
    Card {
        inner: true; title: S.pos_card
        visible: ins.zone === "ring" && ins.isPad && (ins.padMode === "stick" || ins.padMode === "hybrid")
        SliderRow { map: prof; key: ins.pre + "_gain"; label: S.gain_pct; from: 100; to: 300 }
        SliderRow { map: prof; key: ins.pre + "_deadzone"; label: S.deadzone_pct; from: 0; to: 40 }
        SwitchRow { visible: ins.padMode === "hybrid"; map: prof; key: ins.pre + "_pos_soft"; label: S.pos_soft }
        SliderRow { visible: ins.padMode === "hybrid" && !!prof[ins.pre + "_pos_soft"]
                    map: prof; key: ins.pre + "_pos_catch"; label: S.pos_catch; from: 10; to: 90; step: 5 }
        SliderRow { visible: ins.padMode === "hybrid" && !!prof[ins.pre + "_pos_soft"]
                    map: prof; key: ins.pre + "_pos_settle"; label: S.pos_settle; from: 0; to: 2000; step: 50 }
        Text { visible: ins.padMode === "hybrid"; text: S.pos_soft_note; color: Theme.muted
               wrapMode: Text.WordWrap; font { family: Theme.font; pixelSize: 12 }
               Layout.fillWidth: true }
    }
    Card {
        inner: true; title: S.tb_card
        visible: ins.zone === "ring" && ins.isPad && (ins.padMode === "trackball" || ins.padMode === "hybrid")
        SliderRow { map: prof; key: ins.pre + "_tb_sens"; label: S.tb_sens; from: 1; to: 100 }
        SwitchRow { map: prof; key: ins.pre + "_tb_inertia"; label: S.tb_inertia }
        SliderRow { map: prof; key: ins.pre + "_tb_friction"; label: S.tb_friction; from: 50; to: 2000; step: 10 }
    }
    Card {
        inner: true; title: S.edge_card; note: S.edge_note
        visible: ins.zone === "ring" && ins.isPad && (ins.padMode === "trackball" || ins.padMode === "hybrid")
        SwitchRow { map: prof; key: ins.pre + "_edge_on"; label: S.edge_on }
        SliderRow { map: prof; key: ins.pre + "_edge_zone"; label: S.edge_zone; from: 5; to: 60 }
        SliderRow { map: prof; key: ins.pre + "_edge_speed"; label: S.edge_speed; from: 5; to: 100 }
        SliderRow { map: prof; key: ins.pre + "_edge_delay"; label: S.edge_delay; from: 0; to: 500; step: 10 }
        SwitchRow { map: prof; key: ins.pre + "_edge_block"; label: S.edge_block }
    }
    Card {
        inner: true; title: S.stay_card; note: S.stay_note
        visible: ins.zone === "ring" && ins.isPad && (ins.padMode === "trackball" || ins.padMode === "hybrid")
        SwitchRow { map: prof; key: ins.pre + "_stay_on"; label: S.stay_on }
        SliderRow { visible: !!prof[ins.pre + "_stay_on"]; map: prof; key: ins.pre + "_stay_delay"
                    label: S.stay_delay; from: 50; to: 600; step: 10 }
        SliderRow { visible: !!prof[ins.pre + "_stay_on"]; map: prof; key: ins.pre + "_stay_speed"
                    label: S.stay_speed; from: 5; to: 100 }
        SliderRow { visible: !!prof[ins.pre + "_stay_on"]; map: prof; key: ins.pre + "_stay_deadzone"
                    label: S.stay_deadzone; from: 0; to: 60 }
        Text { visible: !!prof[ins.pre + "_stay_on"]; text: S.stay_dir
               color: Theme.text; font { family: Theme.font; pixelSize: 13 } }
        Segmented { visible: !!prof[ins.pre + "_stay_on"]
                    model: [{value: "pos", label: S.stay_dir_pos}, {value: "swipe", label: S.stay_dir_swipe}]
                    current: prof[ins.pre + "_stay_dir"]; onPicked: function(v) { prof[ins.pre + "_stay_dir"] = v } }
    }
    Card {
        inner: true; title: S.mouse_card
        visible: ins.zone === "ring" && ins.isPad && ins.padMode === "mouse"
        SliderRow { map: prof; key: ins.pre + "_mouse_sens"; label: S.mouse_speed; from: 2; to: 100 }
    }
    EdgeCard { visible: ins.zone === "ring" && ins.isPad }
    Card {
        inner: true; note: S.ring_pick
        visible: ins.zone === "ring" && (ins.element === "STICK" ? prof.stick_mode !== "mouse"
                                         : ["stick", "trackball", "hybrid"].indexOf(ins.padMode) >= 0)
        Scaled {
            designWidth: 470; designHeight: 290
            XboxPicker {
                ringMode: true
                selected: {
                    var t = ins.element === "STICK" ? prof.stick_mode : prof[ins.pre + "_target"]
                    return t === "lstick" || t === "rstick" ? ["ring:" + t] : []
                }
                onPicked: function(tag) {
                    var t = tag.substring(5)
                    if (ins.element === "STICK") prof.stick_mode = t
                    else prof[ins.pre + "_target"] = t
                }
            }
        }
    }

    // ================================================================ d-pad
    Card {
        inner: true; title: S.dpad_card; note: S.dpad_note
        visible: ins.zone === "dpad"
        SliderRow { visible: ins.element === "STICK"; map: prof; key: "stick_arrows_threshold"
                    label: S.dir_threshold; from: 10; to: 95 }
        SwitchRow { visible: ins.element === "STICK"; map: prof; key: "stick_diagonals"; label: S.diagonals }
        SwitchRow { visible: ins.isPad; map: prof; key: ins.pre + "_arrows_on"; label: S.arrows_on }
        ComboRow { visible: ins.isPad; map: prof; key: ins.pre + "_arrows_act"; label: S.arrows_act
                   model: [{value: "click", label: S.act_click}, {value: "touch", label: S.act_touch}] }
        SliderRow { visible: ins.isPad; map: prof; key: ins.pre + "_arrows_threshold"; label: S.dir_threshold
                    from: 5; to: 90 }
        SwitchRow { visible: ins.isPad; map: prof; key: ins.pre + "_diagonals"; label: S.diagonals }
        Text { text: S.presets; color: Theme.text; font { family: Theme.font; pixelSize: 13 } }
        RowLayout {
            spacing: 6
            Repeater {
                model: ["xbox", "wasd", "arrows", "clear"]
                AppButton { required property string modelData
                            primary: false; text: S["preset_" + modelData]; Layout.fillWidth: true
                            onClicked: { backend.applyPreset(ins.element, modelData); ins.reload() } }
            }
        }
        Text { text: S.dpad_dir; color: Theme.text; font { family: Theme.font; pixelSize: 13 } }
        Segmented { model: [{value: "UP", label: "↑"}, {value: "DOWN", label: "↓"},
                            {value: "LEFT", label: "←"}, {value: "RIGHT", label: "→"}]
                    current: ins.sub
                    onPicked: function(v) { ins.sub = v; ins.sel = 0; ins.reload(); ins.selectionMoved(ins.selString()) } }
    }

    // ================================================================ actions
    Card {
        inner: true
        visible: ins.zone !== "ring"
        RowLayout {
            Layout.fillWidth: true
            Text { text: S.actions + (ins.zone === "dpad" ? "  " + ins.arrows[ins.sub] : "")
                   color: Theme.text; font { family: Theme.font; pixelSize: 14; bold: true }
                   Layout.fillWidth: true }
            AppButton { text: "+ " + S.add_action
                        onClicked: { var a = ins.acts.slice(); a.push(ins.newAction("")); ins.sel = a.length - 1; ins.store(a) } }
        }
        Text { visible: ins.acts.length === 0; text: S.no_actions; color: Theme.muted
               font { family: Theme.font; pixelSize: 13 }
                 Layout.alignment: Qt.AlignHCenter
               topPadding: 6; bottomPadding: 6 }
        Repeater {
            model: ins.acts
            Rectangle {
                id: row
                required property var modelData
                required property int index
                readonly property bool chosen: index === ins.sel
                readonly property bool dbl: modelData.mode === "press" && !!modelData.turbo_dbl
                Layout.fillWidth: true
                implicitHeight: rcol.implicitHeight + 16
                radius: 10; color: Theme.card
                border.width: 2; border.color: chosen ? Theme.accent : Theme.card
                ColumnLayout {
                    id: rcol
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 8 }
                    spacing: 6
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        AppButton { id: modeBtn; primary: false; Layout.preferredWidth: 130
                                    text: S["mode_" + row.modelData.mode] + "  ▾"
                                    onClicked: modeMenu.popup(modeBtn, 0, modeBtn.height) }
                        Rectangle {
                            Layout.fillWidth: true; implicitHeight: 32; radius: 8; color: "transparent"
                            border.width: 1; border.color: row.chosen ? Theme.accent : "#3d3d43"
                            Text { anchors.fill: parent; anchors.leftMargin: 10; verticalAlignment: Text.AlignVCenter
                                   text: backend.targetLabel(row.modelData.target); color: Theme.text
                                   elide: Text.ElideRight; font { family: Theme.font; pixelSize: 13 } }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                        onClicked: { ins.sel = row.index; ins.reload() } }
                        }
                        AppButton { primary: false; text: "✕"; pad: 10
                                    onClicked: { var a = ins.acts.slice(); a.splice(row.index, 1)
                                                 ins.sel = Math.max(0, row.index - 1); ins.store(a) } }
                    }
                    SwitchRow { visible: row.modelData.mode === "press"; Layout.fillWidth: true
                                value: !!row.modelData.turbo_dbl; label: S.turbo_dbl
                                onToggled: function(v) { ins.edit(row.index, {turbo_dbl: v}) } }
                    RowLayout {
                        visible: row.dbl || row.modelData.mode === "turbo"
                        spacing: 8
                        Text { visible: row.dbl; text: S.dbl_window; color: Theme.text
                               font { family: Theme.font; pixelSize: 13 } }
                        MsField { visible: row.dbl; value: row.modelData.dbl_ms
                                  onCommitted: function(v) { ins.edit(row.index, {dbl_ms: v}) } }
                        Text { text: row.dbl ? S.turbo_every : S.every_ms
                               color: Theme.text; font { family: Theme.font; pixelSize: 13 } }
                        MsField { value: row.modelData.turbo_ms
                                  onCommitted: function(v) { ins.edit(row.index, {turbo_ms: v}) } }
                    }
                }
                Menu {
                    id: modeMenu
                    background: Rectangle { implicitWidth: 170; color: Theme.card2; radius: 8
                                            border.color: "#3d3d43" }
                    Repeater {
                        model: ["press", "release", "turbo"]
                        MenuItem {
                            required property string modelData
                            text: S["mode_" + modelData]
                            onTriggered: ins.edit(row.index, {mode: modelData})
                            contentItem: Text { text: parent.text; color: Theme.text; leftPadding: 8
                                                font { family: Theme.font; pixelSize: 13 } }
                            background: Rectangle { color: parent.highlighted ? Theme.btn : "transparent"
                                                    radius: 6 }
                        }
                    }
                }
            }
        }
        Text { text: S.actions_hint; color: Theme.muted; wrapMode: Text.WordWrap
               font { family: Theme.font; pixelSize: 12 }
                 Layout.fillWidth: true }
    }

    EdgeCard { visible: ins.zone !== "ring" && ins.isPad }

    // ================================================================ picker
    Card {
        inner: true
        visible: ins.zone !== "ring"
        Segmented { model: [{value: "xbox", label: S.tab_xbox}, {value: "kbm", label: S.tab_kbm},
                            {value: "special", label: S.tab_special}]
                    current: ins.tab; onPicked: function(v) { ins.tab = v } }
        Scaled {
            visible: ins.tab === "xbox"
            designWidth: 470; designHeight: 290
            XboxPicker { selected: [ins.curTarget]; onPicked: function(tag) { ins.pick(tag) } }
        }
        Scaled {
            visible: ins.tab === "kbm"
            designWidth: 560; designHeight: 390
            KbmPicker { selected: [ins.curTarget]; onPicked: function(tag) { ins.pick(tag) } }
        }
        ColumnLayout {
            visible: ins.tab === "special"
            spacing: 6
            Repeater {
                model: backend.specialTargets()
                AppButton { required property string modelData
                            primary: false; checked: ins.curTarget === "s:" + modelData
                            text: S["sp_" + modelData]; Layout.preferredWidth: 300
                            onClicked: ins.pick("s:" + modelData) }
            }
            Text { text: S.special_hint; color: Theme.muted; wrapMode: Text.WordWrap
                   font { family: Theme.font; pixelSize: 12 }
                 Layout.fillWidth: true }
        }
    }
}
