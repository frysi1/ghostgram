# Ghostgram 13.5 с функциями версии 13.0

Ветка `port/13.0-on-13.5` основана на `build/xcode-26-compat` (`adaaa510`).
Эталон настроек и функций — `ichmagmaus111/ghostgram@df95ba56`, последняя
опубликованная версия 13.0 перед 13.1.1. Официальные теги Telegram —
`release-13.0.0` (`f1dd7a2d`) и `release-13.5` (`4334a025`).
Отдельные точки отсчёта для раннего запуска приложения и исходной ветки
стабилизации — `247c94b9` и `3d21282c`.

## Сборка с iPhone

1. Для входа в Telegram в Safari откройте [my.telegram.org](https://my.telegram.org/),
   войдите в свой аккаунт и откройте **API development tools**. Если приложение
   ещё не зарегистрировано, укажите название, короткое имя и платформу iOS.
   Сохраните App api_id и App api_hash в менеджере паролей. Код подтверждения
   входа вводите только на сайте Telegram.
2. В форке откройте [Settings → Secrets and variables → Actions](https://github.com/frysi1/ghostgram/settings/secrets/actions).
   Через **New repository secret** сохраните по отдельности `TELEGRAM_API_ID`
   (число), `TELEGRAM_API_HASH` (32 шестнадцатеричных знака), `GG_IPA_PASSWORD`
   (новый случайный пароль для архива из 20–128 печатных ASCII-символов без пробелов).
   При необходимости в меню Safari выберите версию сайта для компьютера.
   Эти значения нельзя помещать в Variables, параметры запуска, issue или логи.
   Не давайте право записи в форк лицам, которым нельзя доверять секреты.
3. Откройте [Actions → Ghostgram iOS](https://github.com/frysi1/ghostgram/actions/workflows/build.yml),
   **Run workflow**, выберите `port/13.0-on-13.5` и Xcode 27.1. Проверьте код
   ветки, особенно файлы workflow. Оставьте поля повторных запусков пустыми.
   Для личного IPA включите `personal_api`. Если этого поля нет, не запускайте
   личную сборку с другой ветки. Подготовку и запуск можно выполнить из Codex.
4. Дождитесь успешных заданий contracts, sdk, simulator и device. В разделе
   **Artifacts** личный выпуск называется `Ghostgram-private.zip`.
   Полученный IPA содержит параметры приложения Telegram. Не распространяйте
   ни его, ни пароль. Публичный репозиторий допускает скачивание артефактов
   другими пользователями. Шифрование архива AES-256 ограничивает доступ
   к его содержимому. На iPhone откройте ZIP в приложении с поддержкой
   WinZip AES-256 и извлеките `Ghostgram-unsigned.ipa`. При наличии внешнего
   ZIP GitHub сначала распакуйте его через «Файлы». В сводке device указаны
   размер и SHA-256 именно IPA. Архив доступен семь суток.
5. Импортируйте IPA в Feather, выберите собственную подпись и согласованный
   профиль. По возможности сохраните прежние Bundle ID и команду разработчика.
   Подпишите приложение, вложенные фреймворки и расширения. Сверьте права
   профиля, включая группы и связку ключей. Не добавляйте права, не выданные
   профилем. Сохраните предыдущую установку и данные до проверки обновления.
   Сертификаты и закрытые ключи остаются на iPhone.

## Что именно проверяется

Штатный образ [xcode-27](https://github.com/actions/runner-images/blob/main/images/macos/xcode-27-arm64-Readme.md)
использует Xcode 27.1, macOS 27 и закреплённый Bazel 9.2.0. Экспериментальный
путь `macos-26` с Xcode 26.6 использует существующую адаптацию SDK 26.
Публичная конфигурация собирает `Ghostgram-diagnostic.ipa` с нулевыми API-параметрами.
Она проверяет запуск и отображение экрана входа. Для авторизации необходима
личная сборка. Секреты не передаются в процесс симулятора или в PR.

Симулятор создаётся заново. Проверяются обработка недоступного хранилища,
запуск без App Group, сохранение и сброс настроек в двух процессах,
обычный запуск, активность главного потока, системные события и текст
на скриншотах. Запись экрана, снимки и OSLog находятся в
`diagnostics-simulator-*`. Имена снимков обозначают плановые секунды,
фактическая длительность команд приведена в `smoke.txt`.
Проверка текстов на экране не доказывает успешный вход или отправку сообщений.

Флаг `tests_only` запускает переносимые тесты и два цикла локального обмена
между экземплярами Xray без выделения macOS. Наличие секретов проверяется
отдельным заданием без вывода значений. В сочетании с `tests_only` поле
`simulator_run` дополнительно проверяет сохранённую запись первого запуска
симулятора, включая этапы OSLog по процессам и надписи на снимках. Этот анализ
не создаёт IPA и не заменяет запуск при сборке для устройства.

Если задать `simulator_run` для
публичной диагностики, задание verified последовательно выполняет все проверки,
установку в новый симулятор, тесты хоста и сборку для устройства на одной
машине. Для личного IPA сборка устройства всегда выполняется на другой машине.

Для повторного выпуска публичной диагностики есть вариант `package_recorded`.
Укажите в `simulator_run` номер запуска GitHub (число из URL), в котором
первая попытка собрала приложение и записала четыре старта. Сборка требует
совпадения SDK и исходников приложения, проверки исходных системных логов,
двух ответов главного потока, изменения и сброса настроек, пяти кадров и видео.
При отсутствии любого подтверждения выпуск блокируется. В этом режиме
нового запуска симулятора нет. Все тесты хоста на macOS выполняются перед
сборкой. Для личных API-параметров эта оптимизация не используется.

Параметр `simulator_run` позволяет повторить полный набор проверок на уже
скомпилированном артефакте первой попытки выбранного запуска. Используйте
только ручной запуск той же ветки, с тем же SDK и идентичными исходниками
приложения. Отличия допускаются только в сценариях проверок, упаковки и
документации. Параметр `replay_simulator` служит для отдельного исследования
старого запуска без выпуска IPA. Флаг `inventory_only` проверяет наличие
секретов и инструментов. При нехватке машин GitHub можно повторить только
неудачные задания. Неудачный smoke test блокирует выпуск.

При отсутствии `group.<Bundle ID>` основное приложение использует изолированное
хранилище в Application Support. Это отдельное пространство данных.
При смене подписи, группы, Team ID или Bundle ID предыдущая сессия может стать
недоступной. Без совместимых профилей функции расширений, фоновых уведомлений
и общей связки ключей требуют отдельной проверки. Действительность параметров
API устанавливается только при соединении с Telegram.

## Pull request announcements

The default is a preview. Automatic posting requires a same-repository PR,
`TELEGRAM_PR_NOTIFICATIONS=true`, a `TELEGRAM_CHAT_ID` repository variable
and a `TELEGRAM_BOT_TOKEN` secret. Maintainers can preview a PR by number
using the notification workflow with **dry_run** enabled. A change to this
branch alone cannot replace the default branch's event trigger.

## Optional signed builds on a private runner

1. Enable Actions on your fork. Use a disposable Apple Silicon Mac (for example
   a dedicated MacStadium Mac running an isolated macOS VM) with macOS 27,
   Xcode 27.1 selected via xcode-select, matching SDKs, Metal tools, Python 3,
   Git and adequate free disk. Confirm versions with the provider before renting.
   For simulator tests install the iPhone 17 / iOS 26.5 runtime required by
   ProfileModel and ChatHistoryListViewBackend. Go comes from the VLESS go.mod.
2. Register a current ephemeral self-hosted GitHub Actions runner with default
   labels and a unique custom label. Store the custom label in the **repository**
   variable `GG_MACOS_RUNNER`. Do not set this to a hosted image name.
   Protect the `ghostgram-ios` environment with trusted reviewers and branch
   restrictions. Only allow reviewed workflows and commits to run on this Mac.
   Prefer a runner group restricted to the trusted workflow. Never expose a
   persistent signing host or mounted keys to public PR jobs. Provision signing
   inputs only for an approved job and destroy the VM after every job.
3. Set environment secret `GG_CONFIG_JSON` to a filled copy of
   `build-system/ghostgram-configuration.example.json` with your own Telegram
   API credentials and Apple identifiers. Mount a private directory outside the
   checkout and set the runner environment variable `GG_SIGNING_DIR` to its
   absolute path. Its `profiles/` folder must include matching .mobileprovision
   files for the app and enabled extensions, with Push and App Group entitlements
   as applicable. Even simulator builds require a matching app profile with APS.
   For release also mount `distribution.p12` in that directory and set the
   environment secret `GG_P12_PASSWORD` if protected. Use an Apple Distribution
   identity and matching App Store profiles. Do not mix development and release
   profiles for the same identifier. No key belongs in Git or a workflow artifact.
4. Set repository variable `GG_BUILD_MODE` to `simulator` for GGBuild.sh and
   Bazel tests, or `release` (default) for GGBuildRelease.sh. Both include Xray.
   Optional decimal `GG_BUILD_OFFSET` is added to the workflow run number.
   A rerun reuses the number. Start a new run for a new build.

## Start a signed build from an iPhone

In Safari open the fork's Actions tab, select the build workflow, tap **Run
workflow**, select **stabilization/13.5** and review the commit before approving
the environment. GitHub requires workflow_dispatch on the default branch. The
upstream snapshot already declares it in build.yml under the old name **CI**.
Do not select main while it still has the old workflow.

A successful release uploads only Ghostgram.ipa for three days. Anyone with
read access to the repository may be able to download it. Use private
infrastructure for non-public distributions. The workflow never publishes a
release or submits to Apple. A distribution IPA requires an appropriate
distribution channel (for example TestFlight after an App Store Connect upload).
GGUploadTestFlight.sh still checks the original bundle ID. Review it and the
communication notification entitlements in Telegram/BUILD before changing IDs.
