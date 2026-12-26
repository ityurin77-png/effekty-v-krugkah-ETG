from base_plugin import BasePlugin
from android_utils import log
from ui.settings import Header, Switch, Selector, Text, Divider

import effects


class KrugEffectsMain(BasePlugin):
    """Эффекты в кружках: список эффектов в настройках плагина,
    выбранный эффект накладывается на видеосообщение-кружок."""

    def on_plugin_load(self):
        log(f"KrugEffects {self.version} загружен, "
            f"пользовательских эффектов: {len(effects.load_user_effects(self.id))}")

    def on_plugin_unload(self):
        log("KrugEffects выгружен")

    # ------------------------------------------------------------------ UI

    def create_settings(self):
        all_effects = effects.all_effects(self.id)
        names = [e["name"] for e in all_effects]

        active_id = effects.get_active_id(self.id)
        active_index = next((i for i, e in enumerate(all_effects) if e["id"] == active_id), 0)

        return [
            Header("Эффекты в кружках"),
            Switch(
                key=effects.SETTINGS_KEY_ENABLED,
                text="Включить эффекты",
                default=effects.is_enabled(self.id),
                subtext="Выбранный эффект применяется к записанным кружкам",
            ),
            Selector(
                key="active_effect_ui",
                text="Эффект",
                default=active_index,
                items=names,
                on_change=self._on_effect_selected,
            ),
            Divider(),
            Text(
                text="Добавить свой эффект",
                subtext="Импорт пресета нашего формата (.krugfx). "
                        "Файлы эффектов CapCut напрямую не поддерживаются — см. ниже.",
                on_click=self._on_add_effect,
            ),
            Text(
                text="Почему нельзя взять эффект из CapCut",
                red=True,
                subtext="CapCut не отдаёт свои эффекты наружу: формат закрытый, "
                        "публичного API нет. Поэтому плагин использует встроенные "
                        "эффекты в духе CapCut и пресеты собственного формата.",
            ),
        ]

    # -------------------------------------------------------------- actions

    def _on_add_effect(self, view):
        # TODO: выбор файла пресета (.krugfx) через системный файловый пикер,
        # валидация JSON, effects.add_user_effect(self.id, ...), обновление экрана.
        log("Добавление своего эффекта — пока в разработке")

    def _on_effect_selected(self, index: int):
        all_effects = effects.all_effects(self.id)
        if 0 <= index < len(all_effects):
            effects.set_active_id(self.id, all_effects[index]["id"])

    # TODO (следующие этапы):
    # 1. Хук экрана записи кружка — кнопка «Эффекты» рядом со встроенными.
    # 2. Применение выбранного эффекта к видео до отправки (хук отправки
    #    видеосообщения / файла кружка).
    # 3. Режим реального времени — обработка кадров камеры поверх превью
    #    (требует анализа классов камеры exteraGram).