"""16 fictional AI players.

HONESTY NOTE (shown in docs and video metadata): every player is the same engine
(Stockfish 19, same NNUE). Players differ ONLY by (1) opening repertoire and (2) search
budget per move (nodes). Any strength difference is a measured consequence of the budget,
reported in tournament standings — not an invented personality or Elo.
"""
from __future__ import annotations

TIERS = {  # nodes per move
    "S": 2_000_000,
    "A": 800_000,
    "B": 300_000,
    "C": 100_000,
}

PLAYERS = [
    # id, name (vi), name (en), emblem, colors, tier, white repertoire, black repertoire
    ("P01", "Hoàng Đế Bất Bại", "The Undefeated Emperor", "đại bàng vàng", ["#d4af37", "#8b0000"], "S",
     ["ruy_lopez_closed", "qgd_orthodox", "catalan_open"], ["ruy_lopez_closed", "nimzo_rubinstein", "qgd_orthodox"]),
    ("P02", "Nữ Vương Bóng Tối", "The Shadow Queen", "vương miện tím", ["#4b0082", "#1a1a1a"], "S",
     ["sicilian_najdorf", "kings_indian_classical"], ["sicilian_najdorf", "kings_indian_classical", "grunfeld_exchange"]),
    ("P03", "Kỵ Sĩ Bão Táp", "The Storm Knight", "chiến mã sấm sét", ["#1e90ff", "#c0c0c0"], "A",
     ["kings_gambit_kieseritzky", "evans_gambit", "sicilian_dragon_yugoslav"], ["sicilian_dragon_yugoslav", "albin_countergambit"]),
    ("P04", "Đại Tướng Thiết Giáp", "The Iron General", "khiên thép", ["#708090", "#2f4f4f"], "A",
     ["london_system", "english_four_knights"], ["caro_kann_advance", "qgd_orthodox"]),
    ("P05", "Chiến Thần La Mã", "The Roman War God", "giáo và khiên đỏ", ["#b22222", "#daa520"], "S",
     ["italian_giuoco_pianissimo", "ruy_lopez_closed", "evans_gambit"], ["italian_giuoco_pianissimo", "french_winawer"]),
    ("P06", "Pháp Sư Hắc Ám", "The Dark Mage", "quyền trượng đen", ["#2e0854", "#9370db"], "A",
     ["catalan_open", "grunfeld_exchange"], ["grunfeld_exchange", "budapest_gambit", "kings_indian_classical"]),
    ("P07", "Tể Tướng Trầm Mặc", "The Silent Chancellor", "cuộn giấy ấn triện", ["#556b2f", "#f5deb3"], "B",
     ["qgd_orthodox", "london_system"], ["qgd_orthodox", "caro_kann_advance"]),
    ("P08", "Nữ Kiếm Sĩ Sa Mạc", "The Desert Swordswoman", "đôi kiếm cong", ["#c19a6b", "#8b4513"], "B",
     ["scandinavian_main", "italian_giuoco_pianissimo"], ["scandinavian_main", "sicilian_najdorf"]),
    ("P09", "Lão Tướng Băng Giá", "The Frost Veteran", "bông tuyết bạc", ["#add8e6", "#4682b4"], "A",
     ["english_four_knights", "nimzo_rubinstein"], ["nimzo_rubinstein", "french_winawer"]),
    ("P10", "Hiệp Sĩ Hoàng Hôn", "The Twilight Paladin", "mặt trời lặn", ["#ff8c00", "#4b0082"], "B",
     ["ruy_lopez_closed", "italian_giuoco_pianissimo"], ["ruy_lopez_closed", "caro_kann_advance"]),
    ("P11", "Thợ Săn Vua", "The King Hunter", "mũi tên đỏ", ["#dc143c", "#000000"], "S",
     ["kings_gambit_kieseritzky", "sicilian_dragon_yugoslav", "evans_gambit"], ["sicilian_dragon_yugoslav", "kings_indian_classical"]),
    ("P12", "Pháo Đài Đá", "The Stone Fortress", "tháp đá", ["#808080", "#a0522d"], "C",
     ["london_system", "qgd_orthodox"], ["caro_kann_advance", "french_winawer"]),
    ("P13", "Thủ Lĩnh Quân Đoàn", "The Legion Commander", "đại bàng quân đoàn", ["#b8860b", "#800000"], "B",
     ["catalan_open", "english_four_knights"], ["qgd_orthodox", "nimzo_rubinstein"]),
    ("P14", "Bóng Ma Hành Lang", "The Corridor Phantom", "mặt nạ trắng", ["#f8f8ff", "#36454f"], "C",
     ["scandinavian_main", "albin_countergambit"], ["scandinavian_main", "albin_countergambit"]),
    ("P15", "Đấu Sĩ Tân Binh", "The Rookie Gladiator", "mũ giáp đồng", ["#cd7f32", "#696969"], "C",
     ["italian_giuoco_pianissimo", "london_system"], ["italian_giuoco_pianissimo", "budapest_gambit"]),
    ("P16", "Nhà Tiên Tri Sao", "The Star Oracle", "chòm sao", ["#191970", "#ffd700"], "C",
     ["english_four_knights", "grunfeld_exchange"], ["grunfeld_exchange", "sicilian_najdorf"]),
]


def all_players() -> list[dict]:
    out = []
    for pid, vi, en, emblem, colors, tier, wrep, brep in PLAYERS:
        out.append({"id": pid, "name": vi, "name_en": en, "emblem": emblem, "colors": colors, "tier": tier,
                    "nodes": TIERS[tier], "engine": "Stockfish 19 (shared engine; differs by budget/repertoire)",
                    "white_repertoire": wrep, "black_repertoire": brep})
    return out


def get(pid: str) -> dict:
    for p in all_players():
        if p["id"] == pid or p["name"] == pid:
            return p
    raise KeyError(pid)
