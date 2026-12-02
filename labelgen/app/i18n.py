"""Label text for English and Traditional Chinese.

Brand, subtitle, field names, N/A and NONE come from the V2 product page (v2/app/i18n.py),
so the label and the page use the same words. Only the label-specific texts are defined here.
The DEMO line is the same English text in both languages (it must always be readable as-is).
"""

from v2.app import i18n as v2_i18n

from .errors import InvalidRequestError

SUPPORTED_LANGS = v2_i18n.SUPPORTED_LANGS
DEMO_TEXT = "DEMO — NOT FOR PRODUCTION"
LABEL_STRINGS = {
    "en": {"mock": "Mock Data"},
    "zh-TW": {"mock": "模擬資料"},
}
BAND_SEPARATOR = " · "


def check_lang(lang: object) -> str:
    # Unlike the product page (which falls back to English), a generator request must name
    # a supported language explicitly.
    if lang not in SUPPORTED_LANGS:
        raise InvalidRequestError(f"language must be one of {SUPPORTED_LANGS}")
    return lang


def strings(lang: str) -> dict[str, str]:
    lang = check_lang(lang)
    return {**v2_i18n.STRINGS[lang], **LABEL_STRINGS[lang]}


def band_text(lang: str, is_mock_data: bool) -> str:
    return DEMO_TEXT + (BAND_SEPARATOR + strings(lang)["mock"] if is_mock_data else "")
