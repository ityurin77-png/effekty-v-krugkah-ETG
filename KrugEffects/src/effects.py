# Модель эффектов плагина «Эффекты в кружках».
#
# Эффект — это JSON-словарь:
#   {
#     "id":     "my_glitch",   # уникальный идентификатор
#     "name":   "Мой глитч",   # отображаемое имя в списках
#     "kind":   "filter",      # "filter"  — процедурный эффект (рендерит плагин)
#                              # "overlay" — наложение поверх кадра (asset из res/)
#     "params": {}             # параметры для рендерера (наполняется позже)
#   }
#
# ВАЖНО: файлы эффектов CapCut импортировать нельзя — это закрытый формат
# без публичного API. Пользовательские эффекты добавляются пресетами НАШЕГО
# формата (этот JSON + опциональный overlay-ассет).

import json

import plugin_settings

SETTINGS_KEY_EFFECTS = "user_effects"
SETTINGS_KEY_ACTIVE = "active_effect_id"
SETTINGS_KEY_ENABLED = "effects_enabled"

# Встроенные эффекты-заготовки: повторяют популярные «look'и» CapCut.
# параметры и рендер появятся на этапе, когда станут известны хук-точки
# записи/отправки кружков в exteraGram.
BUILTIN_EFFECTS = [
    {"id": "none", "name": "Без эффекта", "kind": "none", "params": {}},
    {"id": "glitch", "name": "Глитч", "kind": "filter", "params": {}},
    {"id": "rgb_split", "name": "RGB-расщепление", "kind": "filter", "params": {}},
    {"id": "zoom_pulse", "name": "Пульс зума", "kind": "filter", "params": {}},
    {"id": "flash", "name": "Вспышки", "kind": "filter", "params": {}},
    {"id": "retro_vhs", "name": "Ретро VHS", "kind": "filter", "params": {}},
    {"id": "soft_glow", "name": "Мягкое свечение", "kind": "filter", "params": {}},
]


def builtin_effects():
    return list(BUILTIN_EFFECTS)


def load_user_effects(plugin_id: str) -> list:
    """Читает пользовательские эффекты из настроек плагина."""
    raw = plugin_settings.get_setting(plugin_id, SETTINGS_KEY_EFFECTS, [])
    if not isinstance(raw, list):
        return []
    effects = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        if not item.get("id") or not item.get("name"):
            continue
        item.setdefault("kind", "filter")
        item.setdefault("params", {})
        effects.append(item)
    return effects


def save_user_effects(plugin_id: str, effects: list) -> bool:
    return plugin_settings.set_setting(plugin_id, SETTINGS_KEY_EFFECTS, effects)


def add_user_effect(plugin_id: str, effect: dict) -> bool:
    effects = load_user_effects(plugin_id)
    if any(e["id"] == effect.get("id") for e in effects):
        return False
    effects.append(effect)
    return save_user_effects(plugin_id, effects)


def remove_user_effect(plugin_id: str, effect_id: str) -> bool:
    effects = load_user_effects(plugin_id)
    new_effects = [e for e in effects if e["id"] != effect_id]
    if len(new_effects) == len(effects):
        return False
    return save_user_effects(plugin_id, new_effects)


def all_effects(plugin_id: str) -> list:
    """Встроенные + пользовательские, в том порядке, что показываются в UI."""
    return builtin_effects() + load_user_effects(plugin_id)


def get_active_id(plugin_id: str) -> str:
    return plugin_settings.get_setting(plugin_id, SETTINGS_KEY_ACTIVE, "none") or "none"


def set_active_id(plugin_id: str, effect_id: str) -> bool:
    return plugin_settings.set_setting(plugin_id, SETTINGS_KEY_ACTIVE, effect_id)


def is_enabled(plugin_id: str) -> bool:
    return bool(plugin_settings.get_setting(plugin_id, SETTINGS_KEY_ENABLED, True))


def find_effect(plugin_id: str, effect_id: str):
    for effect in all_effects(plugin_id):
        if effect["id"] == effect_id:
            return effect
    return None


def effect_output_path(plugin_id: str, effect_id: str, ext: str = "mp4") -> str:
    """Путь к обработанному файлу в каталоге кэша плагина (уникальный на каждый прогон)."""
    import os
    import time

    import file_utils

    cache_dir = file_utils.get_cache_dir()
    os.makedirs(cache_dir, exist_ok=True)
    stamp = int(time.time() * 1000)
    return os.path.join(cache_dir, f"krugfx_{effect_id}_{stamp}.{ext}")


def apply_effect(plugin_id: str, effect: dict, input_path: str, output_path: str):
    """Накладывает эффект на файл кружка.

    Возвращает (True, output_path), если эффект применён и output_path содержит
    обработанное видео; иначе (False, None) — отправляется исходный файл.

    Сейчас заглушка: всегда (False, None), процессинг видео ещё не реализован.

    План реализации (этап 2, см. README):
      1. Декодирование кадров через Android MediaExtractor + MediaCodec
         (доступны из Python в Chaquopy как android.media.*);
      2. Обработка пикселей numpy — формат плагина позволяет класть wheel-пакеты
         (metainfo: `requirements` / `wheel_names`), т.е. numpy бандлится в .eaf;
      3. Обратная перекодировка MediaCodec + склейка MediaMuxer (H.264+AAC,
         квадратный кроп 360×360, как ожидает Telegram от кружка).

    ВАЖНО (архитектура клиента): exteraGram/AyuGram грузят файл кружка на сервер
    ЕЩЁ ВО ВРЕМЯ записи (потоковая загрузка TelegramRoundVideoUpload). Поэтому
    мало подменить файл в момент отправки — нужно ещё аннулировать потоковую
    загрузку исходника и отправить обработанный файл как новую загрузку
    (getUploadInfo возвращает inputFile=null, если generation аннулирована).
    """
    return False, None