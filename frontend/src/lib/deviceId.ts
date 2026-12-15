
const DEVICE_ID_KEY = "posturecare_device_id";

const UUID_V4_PATTERN =
  /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

export function isValidDeviceId(value: string): boolean {
  return UUID_V4_PATTERN.test(value);
}

export function getDeviceId(): string {
  const storedDeviceId = localStorage.getItem(DEVICE_ID_KEY);

  if (storedDeviceId && isValidDeviceId(storedDeviceId)) {
    return storedDeviceId;
  }

  const newDeviceId = crypto.randomUUID();

  localStorage.setItem(DEVICE_ID_KEY, newDeviceId);

  return newDeviceId;
}
