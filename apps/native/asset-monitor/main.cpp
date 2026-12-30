#include <QApplication>
#include <QByteArray>
#include <QCheckBox>
#include <QDebug>
#include <QDir>
#include <QFormLayout>
#include <QHBoxLayout>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLabel>
#include <QLineEdit>
#include <QListWidget>
#include <QListWidgetItem>
#include <QMainWindow>
#include <QMessageBox>
#include <QPushButton>
#include <QLocalSocket>
#include <QSet>
#include <QStringList>
#include <QTimer>
#include <QVBoxLayout>
#include <QWidget>
#include <functional>
#include <memory>

class MonitorWindow final : public QMainWindow {
    Q_OBJECT
public:
    explicit MonitorWindow(bool ipcSmokeTest = false) : ipcSmokeTest_(ipcSmokeTest) {
        setWindowTitle(QStringLiteral("EL gaze · Authorized Asset Monitor"));
        resize(760, 560);

        auto *central = new QWidget(this);
        auto *layout = new QVBoxLayout(central);
        auto *intro = new QLabel(
            QStringLiteral("Manage only exact assets you own or are authorized to monitor. "
                           "Checks use only the ports you select; no subnet discovery or all-port scans."),
            central);
        intro->setWordWrap(true);
        layout->addWidget(intro);

        status_ = new QLabel(QStringLiteral("Connecting to EL gaze local service…"), central);
        layout->addWidget(status_);

        auto *form = new QFormLayout;
        target_ = new QLineEdit(central);
        target_->setPlaceholderText(QStringLiteral("example.com or an exact IP address"));
        ports_ = new QLineEdit(QStringLiteral("443"), central);
        ports_->setPlaceholderText(QStringLiteral("Comma-separated ports, e.g. 443,8443"));
        authorized_ = new QCheckBox(
            QStringLiteral("I own this exact asset or have explicit authorization to monitor it"), central);
        form->addRow(QStringLiteral("Exact hostname/IP:"), target_);
        form->addRow(QStringLiteral("Selected TCP ports:"), ports_);
        form->addRow(QString(), authorized_);
        layout->addLayout(form);

        auto *buttons = new QHBoxLayout;
        add_ = new QPushButton(QStringLiteral("Add authorized asset"), central);
        refresh_ = new QPushButton(QStringLiteral("Refresh list"), central);
        check_ = new QPushButton(QStringLiteral("Check selected"), central);
        checkAll_ = new QPushButton(QStringLiteral("Check all"), central);
        remove_ = new QPushButton(QStringLiteral("Remove selected"), central);
        for (auto *button : {add_, refresh_, check_, checkAll_, remove_})
            buttons->addWidget(button);
        layout->addLayout(buttons);

        assets_ = new QListWidget(central);
        assets_->setAccessibleName(
            QStringLiteral("Saved authorized assets and latest check results"));
        layout->addWidget(assets_, 1);
        setCentralWidget(central);

        connect(add_, &QPushButton::clicked, this, &MonitorWindow::addAsset);
        connect(refresh_, &QPushButton::clicked, this, &MonitorWindow::refreshAssets);
        connect(check_, &QPushButton::clicked, this, &MonitorWindow::checkSelected);
        connect(checkAll_, &QPushButton::clicked, this, &MonitorWindow::checkAll);
        connect(remove_, &QPushButton::clicked, this, &MonitorWindow::removeSelected);
        connect(assets_, &QListWidget::itemSelectionChanged, this,
                &MonitorWindow::updateActions);
        refreshAssets();
    }

private slots:
    void refreshAssets() {
        sendRequest(QJsonObject{{QStringLiteral("action"), QStringLiteral("list")}},
                    [this](const QJsonObject &result) {
            assets_->clear();
            const auto entries = result.value(QStringLiteral("assets")).toArray();

            for (const auto &value : entries) {
                if (!value.isObject())
                    continue;

                const QJsonObject asset = value.toObject();
                const QString target = asset.value(QStringLiteral("target")).toString();
                const QString id = asset.value(QStringLiteral("id")).toString();
                QStringList portStrings;
                for (const auto &port : asset.value(QStringLiteral("ports")).toArray())
                    portStrings << QString::number(port.toInt());

                QString line = target + QStringLiteral("  ·  TCP ")
                             + portStrings.join(QStringLiteral(", "));
                const QJsonObject last =
                    asset.value(QStringLiteral("lastCheck")).toObject();

                if (!last.isEmpty()) {
                    line += QStringLiteral("  ·  ")
                          + last.value(QStringLiteral("status"))
                                .toString(QStringLiteral("checked"));

                    QStringList details;
                    const auto results =
                        last.value(QStringLiteral("ports")).toArray();
                    for (const auto &entry : results) {
                        const auto check = entry.toObject();
                        QString detail =
                            QStringLiteral("%1: %2")
                                .arg(check.value(QStringLiteral("port")).toInt())
                                .arg(check.value(QStringLiteral("state")).toString());
                        if (check.contains(QStringLiteral("certificateDaysRemaining")))
                            detail += QStringLiteral(", TLS %1d")
                                          .arg(check.value(QStringLiteral(
                                              "certificateDaysRemaining")).toInt());
                        details << detail;
                    }
                    if (!details.isEmpty())
                        line += QStringLiteral("  [")
                              + details.join(QStringLiteral("; "))
                              + QStringLiteral("]");
                    if (last.contains(QStringLiteral("error")))
                        line += QStringLiteral("  ·  ")
                              + last.value(QStringLiteral("error")).toString();
                } else {
                    line += QStringLiteral("  ·  not checked yet");
                }

                auto *item = new QListWidgetItem(line, assets_);
                item->setData(Qt::UserRole, id);
                item->setData(Qt::UserRole + 1, target);
                item->setData(Qt::UserRole + 2,
                              portStrings.join(QStringLiteral(", ")));
            }

            status_->setText(QStringLiteral(
                "Connected · local checks run hourly while the EL gaze service is active."));
            updateActions();
            if (ipcSmokeTest_)
                QTimer::singleShot(0, qApp, [] { QApplication::exit(0); });
        });
    }

    void addAsset() {
        const QString target = target_->text().trimmed();
        if (target.isEmpty()) {
            QMessageBox::warning(this, QStringLiteral("Asset required"),
                                 QStringLiteral("Enter one exact hostname or IP address."));
            return;
        }
        if (!authorized_->isChecked()) {
            QMessageBox::warning(this, QStringLiteral("Authorization required"),
                                 QStringLiteral("Confirm that you own or are authorized "
                                                "to monitor this exact asset."));
            return;
        }

        QJsonArray ports;
        QSet<int> unique;
        const auto rawPorts = ports_->text().split(QLatin1Char(','), Qt::SkipEmptyParts);
        if (rawPorts.isEmpty() || rawPorts.size() > 8) {
            QMessageBox::warning(this, QStringLiteral("Invalid ports"),
                                 QStringLiteral("Choose 1–8 individual TCP ports; "
                                                "ranges are not accepted."));
            return;
        }

        for (const QString &raw : rawPorts) {
            bool ok = false;
            const int port = raw.trimmed().toInt(&ok);
            if (!ok || port < 1 || port > 65535 || unique.contains(port)) {
                QMessageBox::warning(this, QStringLiteral("Invalid ports"),
                                     QStringLiteral("Enter unique TCP ports from 1 to 65535, "
                                                    "separated by commas."));
                return;
            }
            unique.insert(port);
            ports.append(port);
        }

        QStringList listed;
        for (int port : unique)
            listed << QString::number(port);
        listed.sort();

        const QString disclosure =
            QStringLiteral("Add %1 with only TCP ports %2 to this device's private "
                           "monitor list? This does not scan the network.")
                .arg(target, listed.join(QStringLiteral(", ")));
        if (QMessageBox::question(this, QStringLiteral("Confirm authorized asset"),
                                  disclosure, QMessageBox::Yes | QMessageBox::No,
                                  QMessageBox::No) != QMessageBox::Yes)
            return;

        const QJsonObject request{
            {QStringLiteral("action"), QStringLiteral("add")},
            {QStringLiteral("target"), target},
            {QStringLiteral("ports"), ports},
            {QStringLiteral("authorized"), true},
            {QStringLiteral("confirmed"), true}
        };
        sendRequest(request, [this](const QJsonObject &) {
            target_->clear();
            authorized_->setChecked(false);
            refreshAssets();
        });
    }

    void checkSelected() {
        auto *item = assets_->currentItem();
        if (!item)
            return;

        const QString target = item->data(Qt::UserRole + 1).toString();
        const QString ports = item->data(Qt::UserRole + 2).toString();
        if (QMessageBox::question(
                this, QStringLiteral("Confirm local check"),
                QStringLiteral("Check only %1 on TCP ports %2 now?").arg(target, ports),
                QMessageBox::Yes | QMessageBox::No, QMessageBox::No) != QMessageBox::Yes)
            return;

        const QJsonObject request{
            {QStringLiteral("action"), QStringLiteral("check")},
            {QStringLiteral("assetId"), item->data(Qt::UserRole).toString()},
            {QStringLiteral("confirmed"), true}
        };
        sendRequest(request, [this](const QJsonObject &) { refreshAssets(); });
    }

    void checkAll() {
        if (assets_->count() == 0)
            return;
        if (QMessageBox::question(
                this, QStringLiteral("Confirm local checks"),
                QStringLiteral("Run the saved selected-port checks for all %1 "
                               "individually added assets now?").arg(assets_->count()),
                QMessageBox::Yes | QMessageBox::No, QMessageBox::No) != QMessageBox::Yes)
            return;

        const QJsonObject request{
            {QStringLiteral("action"), QStringLiteral("check-all")},
            {QStringLiteral("confirmed"), true}
        };
        sendRequest(request, [this](const QJsonObject &) { refreshAssets(); });
    }

    void removeSelected() {
        auto *item = assets_->currentItem();
        if (!item)
            return;
        const QString target = item->data(Qt::UserRole + 1).toString();
        if (QMessageBox::question(
                this, QStringLiteral("Remove asset"),
                QStringLiteral("Remove %1 and its saved results from this device?").arg(target),
                QMessageBox::Yes | QMessageBox::No, QMessageBox::No) != QMessageBox::Yes)
            return;

        const QJsonObject request{
            {QStringLiteral("action"), QStringLiteral("remove")},
            {QStringLiteral("assetId"), item->data(Qt::UserRole).toString()},
            {QStringLiteral("confirmed"), true}
        };
        sendRequest(request, [this](const QJsonObject &) { refreshAssets(); });
    }

private:
    using Success = std::function<void(const QJsonObject &)>;

    QString socketName() const {
        const QString runtime = qEnvironmentVariable("XDG_RUNTIME_DIR");
        if (!runtime.isEmpty())
            return QDir(runtime).filePath(QStringLiteral("el-gaze-monitor.sock"));
        return QDir::home().filePath(
            QStringLiteral(".local/share/el-gaze/run/el-gaze-monitor.sock"));
    }

    void sendRequest(const QJsonObject &request, Success success) {
        if (requestPending_) {
            status_->setText(QStringLiteral("A local request is already in progress."));
            return;
        }

        requestPending_ = true;
        setBusy(true);
        status_->setText(QStringLiteral("Contacting the per-user EL gaze service…"));

        auto *socket = new QLocalSocket(this);
        auto buffer = std::make_shared<QByteArray>();
        auto done = std::make_shared<bool>(false);

        auto finish = [this, socket, done](const QString &message) {
            if (*done)
                return;
            *done = true;
            requestPending_ = false;
            setBusy(false);
            if (!message.isEmpty())
                status_->setText(message);
            socket->deleteLater();
        };

        connect(socket, &QLocalSocket::connected, this, [socket, request]() {
            socket->write(QJsonDocument(request).toJson(QJsonDocument::Compact) + '\n');
            socket->flush();
        });

        connect(socket, &QLocalSocket::readyRead, this,
                [this, socket, buffer, done, finish, success]() {
            if (*done)
                return;
            buffer->append(socket->readAll());
            const qsizetype newline = buffer->indexOf('\n');
            if (newline < 0) {
                if (buffer->size() > 8192)
                    finish(QStringLiteral("Native service returned an oversized response."));
                return;
            }

            const QJsonDocument document = QJsonDocument::fromJson(buffer->left(newline));
            if (!document.isObject()) {
                finish(QStringLiteral("Native service returned invalid JSON."));
                if (ipcSmokeTest_)
                    QTimer::singleShot(0, qApp, [] { QApplication::exit(42); });
                return;
            }

            const QJsonObject response = document.object();
            if (!response.value(QStringLiteral("ok")).toBool()) {
                const QString error =
                    response.value(QStringLiteral("error"))
                        .toString(QStringLiteral("Local request failed."));
                finish(error);
                QMessageBox::warning(this, QStringLiteral("EL gaze local service"), error);
                return;
            }

            const QJsonObject result =
                response.value(QStringLiteral("result")).toObject();
            finish(QString());
            success(result);
        });

        connect(socket, &QLocalSocket::errorOccurred, this,
                [this, finish, socket, done](QLocalSocket::LocalSocketError) {
            if (!*done && socket->state() == QLocalSocket::UnconnectedState) {
                finish(QStringLiteral("EL gaze service unavailable. Launch the EL gaze "
                                      "desktop once, then retry."));
                if (ipcSmokeTest_)
                    QTimer::singleShot(0, qApp, [] { QApplication::exit(43); });
            }
        });

        const int timeoutMs =
            request.value(QStringLiteral("action")).toString()
                    == QStringLiteral("check-all")
                ? 600000 : 45000;
        QTimer::singleShot(timeoutMs, socket, [finish, socket]() {
            finish(QStringLiteral("Local request timed out."));
            socket->abort();
        });
        socket->connectToServer(socketName(), QIODevice::ReadWrite);
    }

    void setBusy(bool busy) {
        refresh_->setEnabled(!busy);
        add_->setEnabled(!busy);
        checkAll_->setEnabled(!busy);
        updateActions();
    }

    void updateActions() {
        const bool available = !requestPending_ && assets_ && assets_->currentItem();
        if (check_)
            check_->setEnabled(available);
        if (remove_)
            remove_->setEnabled(available);
    }

    QLabel *status_ = nullptr;
    QLineEdit *target_ = nullptr;
    QLineEdit *ports_ = nullptr;
    QCheckBox *authorized_ = nullptr;
    QListWidget *assets_ = nullptr;
    QPushButton *add_ = nullptr;
    QPushButton *refresh_ = nullptr;
    QPushButton *check_ = nullptr;
    QPushButton *checkAll_ = nullptr;
    QPushButton *remove_ = nullptr;
    bool requestPending_ = false;
    bool ipcSmokeTest_ = false;
};

int main(int argc, char *argv[]) {
    if (argc > 1 && QString::fromLocal8Bit(argv[1]) == QStringLiteral("--version")) {
        qInfo("EL gaze native asset monitor 0.1.0");
        return 0;
    }

    QApplication app(argc, argv);
    QApplication::setApplicationName(QStringLiteral("EL gaze Native Asset Monitor"));
    QApplication::setOrganizationName(QStringLiteral("EL gaze"));

    const bool ipcSmokeTest = argc > 1 &&
        QString::fromLocal8Bit(argv[1]) == QStringLiteral("--ipc-smoke-test");
    MonitorWindow window(ipcSmokeTest);
    window.show();
    return app.exec();
}

#include "main.moc"
