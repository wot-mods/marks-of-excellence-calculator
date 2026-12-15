# Marks of Excellence Calculator

![Marks of Excellence Calculator](screenshots/mod-publication/cover-image.png)

<details open>
<summary>Deutsch</summary>

## Installation

1. Schließ World of Tanks.
2. Lade die neueste `marks-of-excellence-calculator.<Version>.wotmod` von der [Releases-Seite](https://github.com/wot-mods/marks-of-excellence-calculator/releases) herunter und kopier sie nach `World_of_Tanks\mods\<Spielversion>\`. Das ist der Ordner mit der Nummer deiner Spielversion.
3. Starte das Spiel. In der Garage meldet sich der Mod kurz, dann weißt du, dass er läuft. Passt deine Spielversion nicht, bleibt er aus.

Update: Ersetz die alte `.wotmod` durch die neue. Soll er wieder weg? Lösch einfach die `.wotmod`. Deine Positionen und Einstellungen liegen in `World_of_Tanks\mods\configs\marks-of-excellence-calculator\`, den Ordner kannst du mitlöschen.

## Beschreibung

Deine Marken am Rohr auf einen Blick: in der Garage für den gewählten Panzer und im Gefecht live.

Zum Mod gibt es ein [kurzes Video auf YouTube](https://youtu.be/yVzD3Kl6E_U).

**In der Garage** (ab Stufe V)

- Marken am Rohr, aktueller Prozentwert und dein gleitender Schadensschnitt
- Fortschrittsbalken mit den Marken bei 65 %, 85 % und 95 %
- Nächstes Ziel: der Prozentwert, der nötige Schnitt und was dir noch fehlt
- Schadensgrenzen für 65 %, 85 %, 95 % und 100 %
- Die Card startet zugeklappt, ein Klick klappt sie auf und wieder zu.

**Im Gefecht** (Zufallsgefecht und Mapbox, ab Stufe V)

- Live-Prognose deines Prozentwerts nach dem Gefecht, mit der Änderung und einem Balken für das laufende Prozent
- Zählt deinen Schaden und rechnet deinen höchsten Assist dazu (Aufklärung, Ketten oder Betäubung)
- Aktualisiert sich höchstens einmal pro Sekunde
- Steht neben der Minimap und folgt ihrer Größe

**Einstellungen** (Zahnrad in der Garagen-Card)

- Transparenz von 0 bis 70 %
- Immer offen oder zugeklappt
- Theme „Klassik“ mit Schriften und Farben des Spiels oder „Modern“
- Alles zurücksetzen, mit Rückfrage

Der Info-Knopf zeigt dir die Hilfe und den Ordner, in dem deine Einstellungen liegen.

**Bedienung**

- Linke Strg-Taste halten und die Card mit der linken Maustaste ziehen, in der Garage und im Gefecht.
- Nummernblock 3 blendet die Cards aus und wieder ein.

**Deine Daten**

Positionen und Einstellungen speichert der Mod in `mods\configs\marks-of-excellence-calculator\display.json`. Sonst schreibt er nichts.

**Woher die Grenzwerte kommen**

Der Mod holt die Grenzwerte aus der Wargaming.net Public API (wot/tanks/mastery) und hält sie nur im Speicher. Er fragt beim Öffnen der Garage: nach einem erfolgreichen Abruf höchstens einmal pro Stunde, nach einem Fehlschlag beim nächsten Öffnen der Garage wieder, höchstens einmal pro Minute. Scheitert ein späterer Abruf, bleiben die schon geladenen Grenzwerte. In der Anfrage steckt nur deine Region (EU, NA oder ASIA), keine Kontodaten. Bis zum ersten erfolgreichen Abruf zeigt dir die Garagen-Card deine Werte ohne Schadensgrenzen, und die Gefechts-Card zeigt statt des Prozentwerts die Prognose deines Schadensschnitts.

- Grenzwerte aus der Wargaming.net Public API. © Wargaming.net. All rights reserved.
- Offizielle Seite: https://worldoftanks.eu
- Kundensupport: https://eu.wargaming.net/support/
- Dieser Mod steht in keiner Verbindung zu Wargaming und wird von Wargaming nicht unterstützt.

Die Card spricht Deutsch oder Englisch, je nach Sprache deines Spiels. Schrift des Themes „Modern“: Inter (SIL Open Font License 1.1).

## Screenshots

| Klassik | Modern |
|:---:|:---:|
| **Zugeklappt**<br>![Garagen-Card in „Klassik“, zugeklappt](screenshots/mod-publication/classic-theme_compact.png) | **Zugeklappt**<br>![Garagen-Card in „Modern“, zugeklappt](screenshots/mod-publication/modern-theme_compact.png) |
| **Aufgeklappt**<br>![Garagen-Card in „Klassik“, aufgeklappt](screenshots/mod-publication/classic-theme_expanded.png) | **Aufgeklappt**<br>![Garagen-Card in „Modern“, aufgeklappt](screenshots/mod-publication/modern-theme_expanded.png) |
| **Einstellungen**<br>![Einstellungen der Garagen-Card in „Klassik“](screenshots/mod-publication/classic-theme_settings.png) | **Einstellungen**<br>![Einstellungen der Garagen-Card in „Modern“](screenshots/mod-publication/modern-theme_settings.png) |

</details>

<details>
<summary>English</summary>

## Installation

1. Close World of Tanks.
2. Download the newest `marks-of-excellence-calculator.<version>.wotmod` from the [releases page](https://github.com/wot-mods/marks-of-excellence-calculator/releases) and copy it into `World_of_Tanks\mods\<game version>\`. That's the folder named after your game version.
3. Start the game. The mod says hi with a short message in the garage, so you know it's running. If your game version doesn't match, it stays off.

Update: swap the old `.wotmod` for the new one. Want it gone? Just delete the `.wotmod`. Your positions and settings live in `World_of_Tanks\mods\configs\marks-of-excellence-calculator\`, you can delete that folder too.

## Description

Your marks of excellence at a glance: in the garage for the vehicle you picked, and live in battle.

There's a [short video on YouTube](https://youtu.be/yVzD3Kl6E_U) about the mod.

**In the garage** (tier V and up)

- Marks on the gun, your current percentage and your moving average damage
- Progress bar with the 65 %, 85 % and 95 % marks
- Next target: the percentage, the average damage it takes and how much you're still missing
- Damage thresholds for 65 %, 85 %, 95 % and 100 %
- The card starts folded, a click opens it and folds it again.

**In battle** (Random Battles and Mapbox, tier V and up)

- Live forecast of your percentage after the battle, with the change and a bar for the current percent
- Counts your damage and adds your highest assist (spotting, tracking or stun)
- Updates at most once per second
- Sits beside the minimap and follows its size

**Settings** (gear in the garage card)

- Transparency from 0 to 70 %
- Always open or folded
- Theme "Classic" with the game's fonts and colours, or "Modern"
- Reset all, it asks first

The info button shows you the help and the folder where your settings live.

**Controls**

- Hold left Ctrl and drag the card with the left mouse button, in the garage and in battle.
- Numpad 3 hides the cards and brings them back.

**Your data**

The mod saves positions and settings in `mods\configs\marks-of-excellence-calculator\display.json`. It writes nothing else.

**Where the thresholds come from**

The mod gets the thresholds from the Wargaming.net Public API (wot/tanks/mastery) and keeps them in memory only. It asks when the garage opens: after a successful load at most once per hour, after a failed one again at the next garage opening, at most once per minute. If a later refresh fails, the thresholds you already have stay. The request only carries your region (EU, NA or ASIA), no account data. Until the first successful load, the garage card shows your values without damage thresholds, and the battle card shows the forecast of your average damage instead of the percentage.

- Thresholds from the Wargaming.net Public API. © Wargaming.net. All rights reserved.
- Official site: https://worldoftanks.eu
- Player Support: https://eu.wargaming.net/support/
- This mod is not affiliated with or endorsed by Wargaming.

The card speaks English or German, depending on your game's language. Font of the theme "Modern": Inter (SIL Open Font License 1.1).

## Screenshots

| Classic | Modern |
|:---:|:---:|
| **Folded**<br>![Garage card in "Classic", folded](screenshots/mod-publication/classic-theme_compact.png) | **Folded**<br>![Garage card in "Modern", folded](screenshots/mod-publication/modern-theme_compact.png) |
| **Open**<br>![Garage card in "Classic", open](screenshots/mod-publication/classic-theme_expanded.png) | **Open**<br>![Garage card in "Modern", open](screenshots/mod-publication/modern-theme_expanded.png) |
| **Settings**<br>![Settings of the garage card in "Classic"](screenshots/mod-publication/classic-theme_settings.png) | **Settings**<br>![Settings of the garage card in "Modern"](screenshots/mod-publication/modern-theme_settings.png) |

</details>

<details>
<summary>Русский</summary>

## Установка

1. Закрой World of Tanks.
2. Скачай самый новый файл `marks-of-excellence-calculator.<версия>.wotmod` со [страницы релизов](https://github.com/wot-mods/marks-of-excellence-calculator/releases) и скопируй его в папку `World_of_Tanks\mods\<версия игры>\`. Это папка с номером твоей версии игры.
3. Запусти игру. В ангаре появится короткое сообщение от мода: значит, он работает. Если версия игры не подходит, мод не включится.

Обновление: замени старый файл `.wotmod` новым. Хочешь убрать мод? Просто удали файл `.wotmod`. Твои позиции и настройки лежат в папке `World_of_Tanks\mods\configs\marks-of-excellence-calculator\`, её тоже можешь удалить.

## Описание

Все твои отметки на стволе с первого взгляда: в ангаре для выбранной техники и в бою в реальном времени.

О моде есть [короткое видео на YouTube](https://youtu.be/yVzD3Kl6E_U).

**В ангаре** (техника V уровня и выше)

- Отметки на стволе, текущий процент и твой скользящий средний урон
- Полоса прогресса с отметками 65 %, 85 % и 95 %
- Следующая цель: процент, нужный средний урон и сколько тебе ещё не хватает
- Пороги урона для 65 %, 85 %, 95 % и 100 %
- Карточка сначала свёрнута, щелчок разворачивает и снова сворачивает её.

**В бою** (случайные бои и Mapbox, техника V уровня и выше)

- Прогноз твоего процента после боя в реальном времени, с изменением и полосой текущего процента
- Считает твой урон и добавляет твою наибольшую помощь (разведка, сбитие гусениц или оглушение)
- Обновляется не чаще раза в секунду
- Стоит рядом с миникартой и подстраивается под её размер

**Настройки** (шестерёнка в карточке ангара)

- Прозрачность от 0 до 70 %
- Всегда открыта или свёрнута
- Тема «Классика» со шрифтами и цветами игры или «Модерн»
- Сбросить всё, с подтверждением

Кнопка «i» покажет тебе справку и папку, где лежат твои настройки.

**Управление**

- Удерживай левый Ctrl и тащи карточку левой кнопкой мыши, в ангаре и в бою.
- Num 3 скрывает карточки и снова показывает их.

**Твои данные**

Позиции и настройки мод сохраняет в `mods\configs\marks-of-excellence-calculator\display.json`. Больше он ничего не записывает.

**Откуда берутся пороги**

Мод берёт пороги из Wargaming.net Public API (wot/tanks/mastery) и хранит их только в памяти. Он запрашивает их при открытии ангара: после успешной загрузки не чаще раза в час, после неудачи снова при следующем открытии ангара, но не чаще раза в минуту. Если более поздняя загрузка не удалась, уже загруженные пороги остаются. В запросе есть только твой регион (EU, NA или ASIA), никаких данных аккаунта. До первой успешной загрузки карточка ангара показывает твои значения без порогов урона, а карточка боя вместо процента показывает прогноз твоего среднего урона.

- Thresholds from the Wargaming.net Public API. © Wargaming.net. All rights reserved.
- Официальный сайт: https://worldoftanks.eu
- Центр поддержки: https://eu.wargaming.net/support/
- Мод не связан с Wargaming и не одобрен ею.

Карточка говорит по-английски или по-немецки, в зависимости от языка игры. Шрифт темы «Модерн»: Inter (SIL Open Font License 1.1).

## Скриншоты

| Классика | Модерн |
|:---:|:---:|
| **Свёрнута**<br>![Карточка ангара в теме «Классика», свёрнута](screenshots/mod-publication/classic-theme_compact.png) | **Свёрнута**<br>![Карточка ангара в теме «Модерн», свёрнута](screenshots/mod-publication/modern-theme_compact.png) |
| **Развёрнута**<br>![Карточка ангара в теме «Классика», развёрнута](screenshots/mod-publication/classic-theme_expanded.png) | **Развёрнута**<br>![Карточка ангара в теме «Модерн», развёрнута](screenshots/mod-publication/modern-theme_expanded.png) |
| **Настройки**<br>![Настройки карточки ангара в теме «Классика»](screenshots/mod-publication/classic-theme_settings.png) | **Настройки**<br>![Настройки карточки ангара в теме «Модерн»](screenshots/mod-publication/modern-theme_settings.png) |

</details>
