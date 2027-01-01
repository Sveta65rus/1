import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    visible: true
    width: 420
    height: 860
    title: "GLIKAVPN"
    color: "#080d0b"

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 28
        spacing: 20

        Item { Layout.fillHeight: true }
        Text {
            text: "GLIKA"
            color: "#b8ffcf"
            font.pixelSize: 38
            font.bold: true
            font.letterSpacing: 7
            Layout.alignment: Qt.AlignHCenter
        }
        Text {
            text: "VPN"
            color: "#7cff9b"
            font.pixelSize: 14
            font.letterSpacing: 9
            Layout.alignment: Qt.AlignHCenter
        }
        Item { Layout.preferredHeight: 28 }

        Rectangle {
            Layout.alignment: Qt.AlignHCenter
            width: 224
            height: 224
            radius: 112
            color: "#101d16"
            border.color: "#35f477"
            border.width: 2
            Column {
                anchors.centerIn: parent
                spacing: 8
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: "GLIKA"
                    color: "#a9ffc0"
                    font.pixelSize: 28
                    font.bold: true
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: "VPN"
                    color: "#45ed7c"
                    font.pixelSize: 13
                    font.letterSpacing: 4
                }
            }
        }

        Text {
            text: appController.vpnStatus
            color: "#c5d8ca"
            font.pixelSize: 18
            Layout.alignment: Qt.AlignHCenter
        }
        Text {
            text: "VPN engine is not connected yet"
            color: "#718078"
            font.pixelSize: 12
            Layout.alignment: Qt.AlignHCenter
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 58
            radius: 14
            color: "#14251a"
            border.color: "#2b6f40"
            Text {
                anchors.centerIn: parent
                text: "CONNECT"
                color: "#9affb4"
                font.pixelSize: 16
                font.bold: true
                font.letterSpacing: 2
            }
            // Intentionally non-interactive until a real VPN engine is integrated.
        }

        Item { Layout.fillHeight: true }
        Text {
            text: "SERVERS     •     STATISTICS     •     SETTINGS"
            color: "#70877a"
            font.pixelSize: 10
            font.letterSpacing: 1
            Layout.alignment: Qt.AlignHCenter
        }
    }
}
