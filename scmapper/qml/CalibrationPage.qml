import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

PageView {
    id: page
    function run(kind) {
        var steps = {
            lpad: [[S.step_swipe.replace("{}", S.left_pad), 5]],
            rpad: [[S.step_swipe.replace("{}", S.right_pad), 5]],
            stick: [[S.step_stick_rest, 2], [S.step_stick_roll, 5]],
            jitter: [[S.step_hold_still, 3]],
            gyro: [[S.step_gyro_rest, 3], [S.step_gyro_turn, 3], [S.step_gyro_tilt, 3]]
        }[kind]
        wizard.start(kind, steps)
    }

    Card {
        title: S.cal_pads; note: S.cal_pads_note
        SliderRow { map: appcfg; key: "lpad_rot"; label: S.rot_lpad; from: -30; to: 30; suffix: "°" }
        AppButton { text: S.auto; primary: false; onClicked: page.run("lpad") }
        SliderRow { map: appcfg; key: "rpad_rot"; label: S.rot_rpad; from: -30; to: 30; suffix: "°" }
        AppButton { text: S.auto; primary: false; onClicked: page.run("rpad") }
    }
    Card {
        title: S.cal_stick
        SliderRow { map: appcfg; key: "stick_rot"; label: S.rot_stick; from: -30; to: 30; suffix: "°" }
        Text { text: S.stick_info.replace("{}", appcfg.stick_cx).replace("{}", appcfg.stick_cy).replace("{}", appcfg.stick_range)
               color: Theme.muted; font { family: Theme.font; pixelSize: 12 } }
        RowLayout {
            AppButton { text: S.cal_stick_btn; onClicked: page.run("stick") }
            Item { Layout.fillWidth: true }
            AppButton { text: S.reset; primary: false
                        onClicked: { appcfg.stick_cx = 0; appcfg.stick_cy = 0; appcfg.stick_range = 100 } }
        }
    }
    sideColumn: [
        Card {
            title: S.filter_card; note: S.filter_note
            SliderRow { map: appcfg; key: "pad_smoothing_ms"; label: S.smoothing; from: 0; to: 80 }
            SliderRow { map: appcfg; key: "pad_jitter"; label: S.jitter; from: 0; to: 2000; step: 10 }
            AppButton { text: S.auto_jitter; primary: false; onClicked: page.run("jitter") }
        },
        Card {
            title: S.cal_gyro; note: S.cal_gyro_note
            Text {
                readonly property var ax: ["X", "Y", "Z"]
                text: S.gyro_info.replace("{}", ax[appcfg.gyro_yaw_axis] + (appcfg.gyro_yaw_sign > 0 ? "+" : "−"))
                                 .replace("{}", ax[appcfg.gyro_pitch_axis] + (appcfg.gyro_pitch_sign > 0 ? "+" : "−"))
                                 .replace("{}", appcfg.gyro_bias_x).replace("{}", appcfg.gyro_bias_y)
                                 .replace("{}", appcfg.gyro_bias_z)
                color: Theme.muted; font { family: Theme.font; pixelSize: 12 }
            }
            AppButton { text: S.cal_gyro_btn; onClicked: page.run("gyro") }
        }
    ]

    Popup {
        id: wizard
        parent: Overlay.overlay
        anchors.centerIn: parent
        width: 460; modal: true; closePolicy: Popup.NoAutoClose
        padding: 22
        property string kind: ""
        property var steps: []
        property int i: 0
        property int left: 0
        property bool running: false
        function start(k, s) {
            kind = k; steps = s; i = 0; running = false; left = s[0][1]
            backend.captureReset(); open()
        }
        function go() {
            if (!backend.captureBegin()) { close(); ApplicationWindow.window.showMessage(S.need_controller); return }
            running = true; left = steps[i][1]; tick.start()
        }
        Timer {
            id: tick; interval: 1000; repeat: true
            onTriggered: {
                if (--wizard.left > 0) return
                stop(); backend.captureEnd(); wizard.running = false
                if (++wizard.i < wizard.steps.length) { wizard.left = wizard.steps[wizard.i][1]; return }
                wizard.close()
                var msg = backend.calibrate(wizard.kind)
                ApplicationWindow.window.showMessage(msg.charAt(0) === "!" ? msg.substring(1) : msg)
            }
        }
        background: Rectangle { color: Theme.card2; radius: 14; border.color: Theme.border }
        contentItem: ColumnLayout {
            spacing: 12
            Text { text: S.step_of.replace("{}", wizard.i + 1).replace("{}", wizard.steps.length)
                   color: Theme.muted; font { family: Theme.font; pixelSize: 12 } }
            Text { text: wizard.steps.length ? wizard.steps[Math.min(wizard.i, wizard.steps.length - 1)][0] : ""
                   color: Theme.text; wrapMode: Text.WordWrap; Layout.fillWidth: true
                   font { family: Theme.font; pixelSize: 14 } }
            Text { text: wizard.left + (wizard.running ? "" : " s"); color: Theme.accent
                   font { family: Theme.font; pixelSize: 34; bold: true }
                 Layout.alignment: Qt.AlignHCenter }
            RowLayout {
                AppButton { text: S.start; enabled: !wizard.running; opacity: enabled ? 1 : 0.5
                            onClicked: wizard.go() }
                Item { Layout.fillWidth: true }
                AppButton { text: S.cancel; primary: false
                            onClicked: { tick.stop(); backend.captureReset(); wizard.close() } }
            }
        }
    }
}
