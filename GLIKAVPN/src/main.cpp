#include <QGuiApplication>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include "app/AppController.h"

int main(int argc, char *argv[])
{
    QGuiApplication app(argc, argv);
    app.setApplicationName(QStringLiteral("GLIKAVPN"));
    app.setOrganizationName(QStringLiteral("GLIKA"));

    AppController controller;
    QQmlApplicationEngine engine;
    engine.rootContext()->setContextProperty(QStringLiteral("appController"), &controller);
    engine.loadFromModule("GlikaVPN", "Main");
    if (engine.rootObjects().isEmpty())
        return -1;
    return app.exec();
}
