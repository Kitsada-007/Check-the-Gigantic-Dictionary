import axios, { AxiosInstance } from "axios";

const HIBP_RANGE_URL = "https://api.pwnedpasswords.com/range/";
const REQUEST_TIMEOUT_MS = 10_000;
const SHA1_SUFFIX = /^[0-9A-F]{35}$/i;

export class HibpError extends Error {
  constructor(message: string = "ไม่สามารถตรวจสอบกับ HIBP ได้") {
    super(message);
    this.name = "HibpError";
  }
}

export async function sha1Hex(value: string): Promise<string> {
  const bytes = new TextEncoder().encode(value);

  const digest = await globalThis.crypto.subtle.digest("SHA-1", bytes);

  return Array.from(new Uint8Array(digest), (byte) =>
    byte.toString(16).padStart(2, "0")
  )
    .join("")
    .toUpperCase();
}

export function parseRangeResponse(
  body: string,
  targetSuffix: string
): number {
  if (!SHA1_SUFFIX.test(targetSuffix)) {
    throw new HibpError("รูปแบบ hash ไม่ถูกต้อง");
  }

  const lines = body.split(/\r?\n/).filter(Boolean);

  if (lines.length === 0) {
    throw new HibpError("HIBP ส่งข้อมูลว่างกลับมา");
  }

  const wanted = targetSuffix.toUpperCase();

  for (const line of lines) {
    const [suffix, countText, ...extra] = line.split(":");

    if (
      extra.length > 0 ||
      !suffix ||
      !countText ||
      !SHA1_SUFFIX.test(suffix) ||
      !/^\d{1,20}$/.test(countText)
    ) {
      throw new HibpError("รูปแบบข้อมูลจาก HIBP ไม่ถูกต้อง");
    }

    if (suffix.toUpperCase() === wanted) {
      return Number(countText);
    }
  }

  return 0;
}

export async function checkPassword(
  password: string,
  axiosClient: AxiosInstance = axios
): Promise<number> {
  const fullHash = await sha1Hex(password);

  const prefix = fullHash.slice(0, 5);
  const suffix = fullHash.slice(5);

  try {
    const response = await axiosClient.get<string>(
      `${HIBP_RANGE_URL}${prefix}`,
      {
        headers: {
          "Add-Padding": "true",
        },
        responseType: "text",
        timeout: REQUEST_TIMEOUT_MS,
      }
    );

    return parseRangeResponse(response.data, suffix);
  } catch (error: unknown) {
    if (error instanceof HibpError) {
      throw error;
    }

    const err = error as { code?: string };

    const timedOut =
      err.code === "ECONNABORTED" ||
      err.code === "ETIMEDOUT";

    throw new HibpError(
      timedOut
        ? "การเชื่อมต่อ HIBP ใช้เวลานานเกินไป"
        : "การเชื่อมต่อ HIBP ล้มเหลว"
    );
  }
}