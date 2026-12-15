
from enum import Enum


class PostureType(str, Enum):
    TEGAK = "tegak"
    MEMBUNGKUK_KE_DEPAN = "membungkuk_ke_depan"
    CONDONG_KE_KIRI = "condong_ke_kiri"
    CONDONG_KE_KANAN = "condong_ke_kanan"


class BadPostureType(str, Enum):
    MEMBUNGKUK_KE_DEPAN = "membungkuk_ke_depan"
    CONDONG_KE_KIRI = "condong_ke_kiri"
    CONDONG_KE_KANAN = "condong_ke_kanan"
