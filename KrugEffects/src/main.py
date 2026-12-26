from base_plugin import BasePlugin
from android_utils import log
from ui.settings import Header, Switch, Selector, Text, Divider
from hook_utils import java_class, get_private_field

import effects

# Новый пайплайн кружков (exteraGram 13.x / AyuGram): запись ведёт
# InstantCameraView2 + RoundVideoSession, а готовый файл отправляется из
# completeSend(Result). Это единственная точка, где файл кружка ещё можно
# перехватить до отправки. В старых сборках (exteraGram 12.x) этих классов нет.
INSTANT_CAMERA_VIEW2 = "org.telegram.ui.Components.InstantCameraView2"


class KrugEffectsMain(BasePlugin):
    """Эффекты в кружках: список эффектов в настройках плагина,
    выбранный эффект накладывается на видеосообщение-кружок."""

    def on_plugin_load(self):
        log(f"KrugEffects {self.version} загружен, "
            f"пользовательских эффектов: {len(effects.load_user_effects(self.id))}")
        self._install_complete_send_hook()

    def on_plugin_unload(self):
        log("KrugEffects выгружен")

    # --------------------------------------------------------------- hooks

    def _install_complete_send_hook(self):
        """Хукот completeSend(Result) — точка передачи готового кружка на отправку."""
        cls = java_class(INSTANT_CAMERA_VIEW2)
        if cls is None:
            log("KrugEffects: InstantCameraView2 не найден — в этой версии клиента нет "
                "нового пайплайна кружков (RoundVideoSession). Хук не установлен; "
                "нужен exteraGram 13.x или AyuGram.")
            return
        unhooks = self.hook_all_methods(cls, "completeSend", before=self._on_complete_send)
        if unhooks:
            log(f"KrugEffects: хук completeSend установлен ({len(unhooks)} шт.)")
        else:
            log("KrugEffects: не удалось повесить хук на completeSend")

    def _on_complete_send(self, param):
        """before completeSend: ловим файл кружка и (этап 2) подменяем его обработанным.

        Вызывается SDK в try/except, поэтому падение здесь не ломает отправку.
        """
        try:
            if not effects.is_enabled(self.id):
                return
            effect = effects.find_effect(self.id, effects.get_active_id(self.id))
            if not effect or effect.get("kind") == "none":
                return

            result = None
            try:
                result = param.args[0]
            except Exception:
                return
            if result is None:
                return

            original_path = None
            try:
                original_path = result.getFile().getAbsolutePath()
            except Exception:
                java_file = get_private_field(result, "file")
                if java_file is not None:
                    original_path = java_file.getAbsolutePath()
            if not original_path:
                return

            log(f"KrugEffects: запись кружка {original_path}, выбран эффект "
                f"'{effect['name']}'. Применение эффекта — этап 2 (в разработке), "
                f"пока уходит исходный файл.")

            # Точка подключения этапа 2:
            #   out_path = effects.effect_output_path(self.id, effect["id"])
            #   ok, out_path = effects.apply_effect(self.id, effect, original_path, out_path)
            #   if ok:
            #       1) аннулировать потоковую загрузку исходника (upload/generation),
            #       2) set_private_field(result, "file", java.io.File(out_path)),
            #       3) completeSend отправит обработанный файл новой загрузкой.
        except Exception as e:
            log(f"KrugEffects: ошибка в хуке completeSend (отправлен исходный файл): {e}")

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
    # 1. [готово, каркас] Хук completeSend — перехват файла кружка + лог.
    # 2. [этап 2] Процессинг видео: numpy + MediaCodec/MediaExtractor/MediaMuxer
    #    (wheel-пакеты бандлятся в .eaf). Реализовать effects.apply_effect.
    # 3. [этап 2] Обход потоковой загрузки: аннулировать загрузку исходника и
    #    отправить обработанный файл новой загрузкой (см. комментарии в хуке).
    # 4. Кнопка «Эффекты» прямо на экране записи кружка (UI InstantCameraView2).
    # 5. [этап 3, сложно] Реальное время — хук GL-пайплайна кадров камеры
    #    (RoundVideoGlProcessor), обработка кадра до кодирования.