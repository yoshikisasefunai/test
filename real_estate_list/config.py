# -*- coding: utf-8 -*-
"""
設定値（都道府県マスタ / 取得元URL / 業務種別キーワード）
"""

from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"

# 国土交通省 宅地建物取引業者検索（建設業者・宅建業者等企業情報検索システム）
MLIT_SEARCH_FORM_URL = "https://etsuran2.mlit.go.jp/TAKKEN/takkenKensaku.do?outPutKbn=1"
MLIT_BASE_URL = "https://etsuran2.mlit.go.jp"

# 都道府県コード（JIS X 0401）
PREFECTURES = {
    "01": "北海道", "02": "青森県", "03": "岩手県", "04": "宮城県", "05": "秋田県",
    "06": "山形県", "07": "福島県", "08": "茨城県", "09": "栃木県", "10": "群馬県",
    "11": "埼玉県", "12": "千葉県", "13": "東京都", "14": "神奈川県", "15": "新潟県",
    "16": "富山県", "17": "石川県", "18": "福井県", "19": "山梨県", "20": "長野県",
    "21": "岐阜県", "22": "静岡県", "23": "愛知県", "24": "三重県", "25": "滋賀県",
    "26": "京都府", "27": "大阪府", "28": "兵庫県", "29": "奈良県", "30": "和歌山県",
    "31": "鳥取県", "32": "島根県", "33": "岡山県", "34": "広島県", "35": "山口県",
    "36": "徳島県", "37": "香川県", "38": "愛媛県", "39": "高知県", "40": "福岡県",
    "41": "佐賀県", "42": "長崎県", "43": "熊本県", "44": "大分県", "45": "宮崎県",
    "46": "鹿児島県", "47": "沖縄県",
}

PREF_CODE_BY_NAME = {name: code for code, name in PREFECTURES.items()}


def resolve_pref(value: str) -> tuple[str, str]:
    """'28' でも '兵庫県' でも '兵庫' でも (コード, 名称) を返す。"""
    v = str(value).strip()
    if v in PREFECTURES:
        return v, PREFECTURES[v]
    if v.zfill(2) in PREFECTURES:
        return v.zfill(2), PREFECTURES[v.zfill(2)]
    if v in PREF_CODE_BY_NAME:
        return PREF_CODE_BY_NAME[v], v
    for name, code in PREF_CODE_BY_NAME.items():
        if name.startswith(v):          # 「兵庫」→「兵庫県」
            return code, name
    raise ValueError(f"都道府県として解釈できません: {value}")


def infer_pref(*texts: str) -> str:
    """免許番号（例: 兵庫県知事(3)第01234号）や所在地から都道府県名を推定する。"""
    for text in texts:
        for name in PREF_CODE_BY_NAME:
            if name and name in str(text):
                return name
        # 「北海道」以外は県名の後ろに「県/府/都」が付くので、短縮形も見る
        for name in PREF_CODE_BY_NAME:
            short = name[:-1] if name != "北海道" else name
            if short and short in str(text):
                return name
    return ""


# ---------------------------------------------------------------------------
# 業務種別の判定キーワード
#   ページ本文（会社HP・協会ページ）に現れる語から取扱業務を推定する
# ---------------------------------------------------------------------------
SERVICE_KEYWORDS: dict[str, list[str]] = {
    "新築": [
        "新築", "分譲住宅", "建売", "注文住宅", "宅地分譲", "新築戸建",
        "新築マンション", "デベロッパー", "ディベロッパー", "自社分譲",
    ],
    "売買仲介": [
        "売買仲介", "売買の仲介", "不動産売買", "売買物件", "中古戸建",
        "中古マンション", "土地売買", "購入相談", "売却相談", "査定",
    ],
    "賃貸仲介": [
        "賃貸仲介", "賃貸の仲介", "賃貸物件", "お部屋探し", "部屋探し",
        "賃貸情報", "入居者募集", "賃貸マンション", "賃貸アパート",
    ],
    "賃貸管理": [
        "賃貸管理", "建物管理", "管理業務", "オーナー様", "オーナー向け",
        "空室対策", "サブリース", "一括借上", "管理戸数", "PM業務",
    ],
}

# 業務種別カラムの並び（出力列と一致させる）
SERVICE_COLUMNS = ["新築", "売買仲介", "賃貸仲介", "賃貸管理"]

# 企業HPとみなさないドメイン（ポータル・SNS・電話帳など）
NON_CORPORATE_DOMAINS = [
    "suumo.jp", "homes.co.jp", "athome.co.jp", "at-home.co.jp", "chintai.net",
    "homemate.co.jp", "apamanshop.com", "eheya.net", "rakumachi.jp",
    "facebook.com", "twitter.com", "x.com", "instagram.com", "youtube.com",
    "ameblo.jp", "jimdo", "wixsite.com", "goo.ne.jp", "mapion.co.jp",
    "navitime.co.jp", "itp.ne.jp", "ekiten.jp", "mapfan.com", "its-mo.com",
    "townpage.ne.jp", "baseconnect.in", "houjin.jp", "alarmbox.jp",
    "etsuran2.mlit.go.jp", "wikipedia.org", "indeed.com", "mynavi.jp",
    "rikunabi.com", "en-japan.com", "job", "hellowork",
]
