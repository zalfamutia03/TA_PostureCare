export const RIGHT_EAR = 8
export const RIGHT_SHOULDER = 12
export const RIGHT_HIP = 24

export const FEATURE_NAMES = [
  'offset',
  'neck_inclination',
  'torso_inclination',
] as const

const EPSILON = 1e-12

export type WorldLandmark = {
  x: number
  y: number
  z: number
  visibility?: number
}

export type PostureFeatures = {
  offset: number
  neck_inclination: number
  torso_inclination: number
}

function validateLandmark(
  point: WorldLandmark | undefined,
  name: string
): asserts point is WorldLandmark {
  if (!point) {
    throw new Error(
      `Landmark ${name} tidak ditemukan`
    )
  }

  if (
    ![point.x, point.y, point.z]
      .every(Number.isFinite)
  ) {
    throw new Error(
      `Landmark ${name} tidak valid`
    )
  }
}

export function verticalAngle(
  start: WorldLandmark,
  end: WorldLandmark
): number {
  const dx = end.x - start.x
  const dy = end.y - start.y

  const norm = Math.hypot(dx, dy)

  if (
    !Number.isFinite(norm) ||
    norm <= EPSILON
  ) {
    throw new Error(
      'Panjang vektor terlalu kecil atau tidak valid'
    )
  }

  const cosine = Math.max(
    -1,
    Math.min(1, -dy / norm)
  )

  return Math.acos(cosine) * (180 / Math.PI)
}

export function extractThreeFeatures(
  worldLandmarks: readonly WorldLandmark[]
): PostureFeatures {
  if (
    !Array.isArray(worldLandmarks) ||
    worldLandmarks.length !== 33
  ) {
    throw new Error(
      'World landmarks harus berjumlah 33'
    )
  }

  const ear = worldLandmarks[RIGHT_EAR]
  const shoulder = worldLandmarks[RIGHT_SHOULDER]
  const hip = worldLandmarks[RIGHT_HIP]

  validateLandmark(ear, 'right ear')
  validateLandmark(shoulder, 'right shoulder')
  validateLandmark(hip, 'right hip')

  const features: PostureFeatures = {
    offset: Math.abs(ear.x - hip.x),

    neck_inclination: verticalAngle(
      shoulder,
      ear
    ),

    torso_inclination: verticalAngle(
      hip,
      shoulder
    ),
  }

  if (
    !Object.values(features)
      .every(Number.isFinite)
  ) {
    throw new Error(
      'Hasil ekstraksi fitur tidak valid'
    )
  }

  return features
}