#pragma once
#include <QObject>
#include <QString>

class AppController final : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QString vpnStatus READ vpnStatus NOTIFY vpnStatusChanged)
public:
    explicit AppController(QObject *parent = nullptr);
    QString vpnStatus() const;
signals:
    void vpnStatusChanged();
private:
    // Real initial state only. No simulated VPN connection or traffic.
    QString m_vpnStatus = QStringLiteral("Disconnected");
};
