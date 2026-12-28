"use server";
import { authenticatedFetch } from "@/lib/api";

import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";

const API = "http://127.0.0.1:8000";

async function send<T>(
  path: string,
  method: string,
  body?: object
): Promise<{ ok: true; data: T } | { ok: false; error: string }> {
  try {
    const response = await authenticatedFetch(`${API}${path}`, {
      method,
      headers: { "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined,
      cache: "no-store",
    });

    const data = await response.json();

    if (!response.ok) {
      return {
        ok: false,
        error:
          typeof data.detail === "string"
            ? data.detail
            : "Invalid request. Check the supplied information.",
      };
    }

    return { ok: true, data };
  } catch {
    return { ok: false, error: "Backend unavailable." };
  }
}

function finish(
  message: string,
  success: boolean,
  section: string,
  scan?: string
): never {
  const params = new URLSearchParams();

  params.set(success ? "notice" : "error", message);

  if (scan && /^\d+$/.test(scan)) {
    params.set("scan", scan);
  }

  if (success) revalidatePath("/");

  redirect(`/?${params.toString()}#${section}`);
}

export async function registerTarget(form: FormData) {
  const result = await send("/targets/", "POST", {
    name: String(form.get("name") || "").trim(),
    url: String(form.get("url") || "").trim(),
    scope: String(form.get("scope") || "/"),
    authorisation_confirmed:
      form.get("authorisation_confirmed") === "on",
  });

  finish(
    result.ok ? "Target registered successfully." : result.error,
    result.ok,
    "targets"
  );
}

export async function runAssessment(form: FormData) {
  const result = await send<{ id: number }>("/scans/", "POST", {
    target_id: Number(form.get("target_id")),
    profile: String(form.get("profile")),
  });

  finish(
    result.ok ? "Assessment completed successfully." : result.error,
    result.ok,
    "findings",
    result.ok ? String(result.data.id) : undefined
  );
}

export async function updateFinding(form: FormData) {
  const id = String(form.get("finding_id"));
  const scanId = String(form.get("scan_id"));

  if (!/^\d+$/.test(id)) {
    finish("Invalid finding ID.", false, "findings", scanId);
  }

  const result = await send(`/findings/${id}/status`, "PATCH", {
    status: String(form.get("status")),
    notes: String(form.get("notes") || ""),
  });

  finish(
    result.ok ? "Remediation status saved." : result.error,
    result.ok,
    "findings",
    scanId
  );
}

export async function archiveTarget(form: FormData) {
  const id = String(form.get("target_id"));

  if (!/^\d+$/.test(id)) {
    finish("Invalid target ID.", false, "targets");
  }

  const result = await send(`/targets/${id}`, "DELETE");

  finish(
    result.ok ? "Target archived." : result.error,
    result.ok,
    "targets"
  );
}

