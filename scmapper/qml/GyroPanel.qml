import QtQuick
import QtQuick.Layouts
import "."

ColumnLayout {
    spacing: 10
    Text { text: S.gyro_card; color: Theme.text; font { family: Theme.font; pixelSize: 20; bold: true } }
    Card {
        inner: true
        ComboRow { map: prof; key: "gyro_out"; label: S.gyro_out
                   model: [{value: "off", label: S.t_off}, {value: "rstick", label: S.t_rstick},
                           {value: "lstick", label: S.t_lstick}, {value: "mouse", label: S.t_mouse}] }
    }
    Card {
        id: actCard
        inner: true; title: S.ga_card
        readonly property var picks: prof.gyro_act || []
        function name(t) {
            var k = {"LT": "ga_lt", "RT": "ga_rt", "RPAD:ring": "ga_rpad", "LPAD:ring": "ga_lpad",
                     "STICK:ring": "ga_stick", "RPAD:click": "in_RPAD_CLICK",
                     "LPAD:click": "in_LPAD_CLICK", "STICK:click": "in_STICK_CLICK"}[t] || ("in_" + t)
            return S[k] || t
        }
        function toggle(t) {
            var a = picks.slice()
            var i = a.indexOf(t)
            if (i >= 0) a.splice(i, 1); else a.push(t)
            prof.gyro_act = a
        }
        Scaled {
            designWidth: 760; designHeight: 440
            Item {
                width: 760; height: 440
                Rectangle { anchors.fill: parent; color: Theme.black; radius: 10 }
                SteamSchema { pickMode: true; picks: actCard.picks
                              onChosen: function(t) { actCard.toggle(t) } }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            Text {
                Layout.fillWidth: true; wrapMode: Text.WordWrap
                font { family: Theme.font; pixelSize: 12 }
                color: actCard.picks.length ? Theme.text : Theme.muted
                text: actCard.picks.length
                      ? S.ga_selected + " " + actCard.picks.map(function(t) { return actCard.name(t) }).join(", ")
                      : S.ga_none
            }
            AppButton { visible: actCard.picks.length > 0; primary: false; text: S.ga_clear
                        onClicked: prof.gyro_act = [] }
        }
    }
    Card {
        inner: true
        SliderRow { map: prof; key: "gyro_sens"; label: S.gyro_sens; from: 1; to: 100 }
        SliderRow { map: prof; key: "gyro_vratio"; label: S.gyro_vratio; from: 10; to: 200 }
        SliderRow { map: prof; key: "gyro_accel"; label: S.gyro_accel; from: 0; to: 100 }
    }
    Card {
        inner: true; title: S.gyro_filter_card
        SliderRow { map: prof; key: "gyro_deadzone"; label: S.gyro_deadzone; from: 0; to: 20 }
        SliderRow { map: prof; key: "gyro_smooth_ms"; label: S.gyro_smooth; from: 0; to: 100 }
        SwitchRow { map: prof; key: "gyro_invert_y"; label: S.gyro_invert }
    }
    Text { text: S.gyro_note; color: Theme.muted; wrapMode: Text.WordWrap
           font { family: Theme.font; pixelSize: 12 }
                 Layout.fillWidth: true }
}
