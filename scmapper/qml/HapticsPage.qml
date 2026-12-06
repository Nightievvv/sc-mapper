import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

PageView {
    Card {
        title: S.haptics_card; note: S.haptics_note
        SwitchRow { map: prof; key: "haptic_on"; label: S.enabled }
        SliderRow { map: prof; key: "haptic_touch"; label: S.h_touch; from: 0; to: 100 }
        SliderRow { map: prof; key: "haptic_move"; label: S.h_move; from: 0; to: 100 }
        SliderRow { map: prof; key: "haptic_step"; label: S.h_step; from: 3; to: 30 }
        SliderRow { map: prof; key: "haptic_edge"; label: S.h_edge; from: 0; to: 100 }
        AppButton { text: S.test
                    onClicked: if (!backend.testHaptics()) ApplicationWindow.window.showMessage(S.need_controller) }
    }
}
