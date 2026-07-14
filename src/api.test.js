import { describe, expect, it, vi } from "vitest";
import { checkPassword, HibpError, parseRangeResponse, sha1Hex } from "./api";

const PASSWORD_HASH = "5BAA61E4C9B93F3F0682250B6CF8331B7EE68FD8";
const PASSWORD_SUFFIX = PASSWORD_HASH.slice(5);

describe("HIBP range API client", () => {
  it("hashes UTF-8 text into the HIBP SHA-1 format", async () => {
    await expect(sha1Hex("password")).resolves.toBe(PASSWORD_HASH);
  });

  it("returns the matching prevalence count", () => {
    expect(parseRangeResponse(`00000000000000000000000000000000000:2\n${PASSWORD_SUFFIX}:42`, PASSWORD_SUFFIX)).toBe(42);
  });

  it("returns zero when the suffix is absent", () => {
    expect(parseRangeResponse("00000000000000000000000000000000000:2", PASSWORD_SUFFIX)).toBe(0);
  });

  it("rejects malformed responses", () => {
    expect(() => parseRangeResponse("not-valid", PASSWORD_SUFFIX)).toThrow(HibpError);
  });

  it("uses Axios with only a five-character hash prefix, padding, and timeout", async () => {
    const axiosClient = {
      get: vi.fn().mockResolvedValue({ data: `${PASSWORD_SUFFIX}:42` }),
    };

    await expect(checkPassword("password", axiosClient)).resolves.toBe(42);
    expect(axiosClient.get).toHaveBeenCalledWith(
      "https://api.pwnedpasswords.com/range/5BAA6",
      {
        headers: { "Add-Padding": "true" },
        responseType: "text",
        timeout: 10_000,
      },
    );
  });
});
