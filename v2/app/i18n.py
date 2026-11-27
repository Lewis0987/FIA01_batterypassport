"""UI text for English and Traditional Chinese (V1 Demo)."""

DEFAULT_LANG = "en"
SUPPORTED_LANGS = ("en", "zh-TW")

STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "brand": "ETICA",
        "subtitle": "Digital Product Label",
        "footer": "Digital Product Label System",
        "demo_notice": "V1 Demo — sample data only, not actual product information.",
        "product_type": "Product Type",
        "product_sn": "Product S/N",
        "label_date": "Label Date",
        "voltage": "Voltage",
        "ul_information": "UL Information",
        "ul_not_provided": "UL Information not yet available",
        "lang_switch": "Language",
        "error_404_title": "Product not found",
        "error_404_body": "No label data was found for this product.",
        "error_503_title": "Label data temporarily unavailable",
        "error_503_body": "Please try again later.",
        "error_500_title": "An unexpected error occurred",
        "error_500_body": "Please try again later.",
        "error_other_title": "Request not supported",
        "error_other_body": "This request cannot be processed.",
        "error_code": "Error",
    },
    "zh-TW": {
        "brand": "ETICA",
        "subtitle": "電子產品標籤",
        "footer": "電子產品標籤系統",
        "demo_notice": "V1 Demo — 僅為示範資料，非正式產品資訊。",
        "product_type": "產品類別",
        "product_sn": "產品序號",
        "label_date": "標籤日期",
        "voltage": "電壓",
        "ul_information": "UL 資訊",
        "ul_not_provided": "UL 資訊尚未提供",
        "lang_switch": "語言",
        "error_404_title": "查無產品資料",
        "error_404_body": "找不到此產品的標籤資料。",
        "error_503_title": "標籤資料暫時無法使用",
        "error_503_body": "請稍後再試。",
        "error_500_title": "系統發生錯誤",
        "error_500_body": "請稍後再試。",
        "error_other_title": "不支援的請求",
        "error_other_body": "無法處理此請求。",
        "error_code": "錯誤代碼",
    },
}


def resolve_lang(value: str | None) -> str:
    """Return a supported language code; anything else falls back to English."""
    return value if value in SUPPORTED_LANGS else DEFAULT_LANG


def strings(lang: str) -> dict[str, str]:
    return STRINGS[resolve_lang(lang)]
