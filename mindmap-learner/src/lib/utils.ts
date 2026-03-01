import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/**
 * Extract error message from API response data.
 * Handles various formats including:
 * - Direct string messages
 * - Object with message/detail string
 * - Pydantic validation errors (array of {type, loc, msg, input, ctx})
 */
export function extractErrorMessage(data: unknown, fallback: string): string {
  if (!data) return fallback;

  // Handle direct string message
  if (typeof data === "string") return data;

  // Handle object with message property
  if (typeof data === "object" && data !== null) {
    const obj = data as Record<string, unknown>;

    // Check for simple message/detail string
    if (typeof obj.message === "string") return obj.message;
    if (typeof obj.detail === "string") return obj.detail;

    // Handle Pydantic validation errors (array of {type, loc, msg, input, ctx})
    if (Array.isArray(obj.detail)) {
      const messages = obj.detail
        .map((err: unknown) => {
          if (typeof err === "string") return err;
          if (typeof err === "object" && err !== null) {
            const errObj = err as Record<string, unknown>;
            if (typeof errObj.msg === "string") return errObj.msg;
          }
          return null;
        })
        .filter(Boolean);
      if (messages.length > 0) return messages.join(", ");
    }

    // Handle single error object with msg property
    if (typeof obj.msg === "string") return obj.msg;
  }

  return fallback;
}

