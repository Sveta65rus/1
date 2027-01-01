#include "AppController.h"
AppController::AppController(QObject *parent) : QObject(parent) {}
QString AppController::vpnStatus() const { return m_vpnStatus; }
