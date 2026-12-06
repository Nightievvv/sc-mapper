import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

PageView {
    id: page
    twoColumns: false
    property string chosen: backend.activeProfile

    Card {
        title: S.profiles_card; note: S.profiles_note
        Repeater {
            model: backend.profiles
            Rectangle {
                required property string modelData
                readonly property bool isActive: modelData === backend.activeProfile
                Layout.fillWidth: true
                implicitHeight: 40; radius: 8
                color: page.chosen === modelData ? Theme.card : (ma.containsMouse ? "#1f1f22" : "transparent")
                border.width: page.chosen === modelData ? 1 : 0; border.color: Theme.accent
                RowLayout {
                    anchors { fill: parent; leftMargin: 12; rightMargin: 12 }
                    Text { text: modelData; color: Theme.text; font { family: Theme.font; pixelSize: 14 }
                           Layout.fillWidth: true }
                    Text { visible: isActive; text: S.active_mark; color: Theme.accent
                           font { family: Theme.font; pixelSize: 12 } }
                }
                MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: page.chosen = modelData
                            onDoubleClicked: backend.activateProfile(modelData) }
            }
        }
        RowLayout {
            spacing: 8
            AppButton { text: S.activate; onClicked: backend.activateProfile(page.chosen) }
            AppButton { text: S.new; primary: false; onClicked: nameBox.ask("new") }
            AppButton { text: S.duplicate; primary: false; onClicked: nameBox.ask("duplicate") }
            AppButton { text: S.rename; primary: false; onClicked: nameBox.ask("rename") }
            AppButton { text: S.delete; primary: false; onClicked: confirmDel.open() }
        }
    }

    Popup {
        id: nameBox
        parent: Overlay.overlay; anchors.centerIn: parent; width: 380; modal: true; padding: 20
        property string mode: ""
        function ask(m) { mode = m; field.text = m === "rename" ? page.chosen : ""; open(); field.forceActiveFocus() }
        function accept() {
            var n = field.text.trim()
            if (!n) return
            var ok = mode === "new" ? backend.newProfile(n)
                   : mode === "duplicate" ? backend.duplicateProfile(page.chosen, n)
                   : backend.renameProfile(page.chosen, n)
            if (ok) { page.chosen = mode === "rename" && page.chosen !== backend.activeProfile ? n : backend.activeProfile; close() }
        }
        background: Rectangle { color: Theme.card2; radius: 14; border.color: Theme.border }
        contentItem: ColumnLayout {
            spacing: 10
            Text { text: S.profile_name; color: Theme.text; font { family: Theme.font; pixelSize: 14 } }
            TextField { id: field; Layout.fillWidth: true; color: Theme.text
                        font { family: Theme.font; pixelSize: 14 }
                        background: Rectangle { radius: 6; color: "#0f0f11"; border.color: Theme.accent }
                        onAccepted: nameBox.accept() }
            RowLayout { AppButton { text: "OK"; onClicked: nameBox.accept() }
                        Item { Layout.fillWidth: true }
                        AppButton { text: S.cancel; primary: false; onClicked: nameBox.close() } }
        }
    }
    Popup {
        id: confirmDel
        parent: Overlay.overlay; anchors.centerIn: parent; width: 400; modal: true; padding: 20
        background: Rectangle { color: Theme.card2; radius: 14; border.color: Theme.border }
        contentItem: ColumnLayout {
            spacing: 12
            Text { text: S.delete_q.replace("{}", page.chosen); color: Theme.text; wrapMode: Text.WordWrap
                   Layout.fillWidth: true; font { family: Theme.font; pixelSize: 14 } }
            RowLayout {
                AppButton { text: S.yes
                            onClicked: { if (!backend.deleteProfile(page.chosen))
                                             ApplicationWindow.window.showMessage(S.last_profile)
                                         page.chosen = backend.activeProfile; confirmDel.close() } }
                Item { Layout.fillWidth: true }
                AppButton { text: S.no; primary: false; onClicked: confirmDel.close() }
            }
        }
    }
}
