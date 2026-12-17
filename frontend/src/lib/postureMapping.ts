import type {
  ClassificationPosture,
  PostureType,
} from "../services/api";

// ==============================
// CLASSIFICATION TO DATABASE
// ==============================

const POSTURE_MAPPING: Record<
  ClassificationPosture,
  PostureType
> = {
  tegak: "tegak",
  membungkuk: "membungkuk_ke_depan",
  condong_kiri: "condong_ke_kiri",
  condong_kanan: "condong_ke_kanan",
};

// ==============================
// POSTURE INFORMATION
// ==============================

export const POSTURE_INFO: Record<
  PostureType,
  {
    label: string;
    isGood: boolean;
    color: string;
  }
> = {
  tegak: {
    label: "Tegak",
    isGood: true,
    color: "#177D68",
  },

  membungkuk_ke_depan: {
    label: "Membungkuk ke Depan",
    isGood: false,
    color: "#D19A9A",
  },

  condong_ke_kiri: {
    label: "Condong ke Kiri",
    isGood: false,
    color: "#D19A9A",
  },

  condong_ke_kanan: {
    label: "Condong ke Kanan",
    isGood: false,
    color: "#D19A9A",
  },
};

// ==============================
// MAPPING FUNCTION
// ==============================

export function mapClassificationPosture(
  posture: ClassificationPosture,
): PostureType {
  return POSTURE_MAPPING[posture];
}