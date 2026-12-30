import "server-only";

import { API_BASE, authenticatedFetch } from "@/lib/api";

export async function relayPdf(
  request: Request,
  path: string,
  method: "GET" | "POST"
) {
  const response = await authenticatedFetch(`${API_BASE}${path}`, {
    method,
  });

  if (response.status === 401) {
    return Response.redirect(new URL("/login", request.url), 303);
  }

  if (!response.ok || !response.headers.get("content-type")?.includes("application/pdf")) {
    return new Response("Unable to download the requested report.", {
      status: response.ok ? 502 : response.status,
    });
  }

  return new Response(response.body, {
    status: 200,
    headers: {
      "Content-Type": "application/pdf",
      "Content-Disposition":
        response.headers.get("Content-Disposition") ??
        'attachment; filename="vulnscope-report.pdf"',
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff",
    },
  });
}
