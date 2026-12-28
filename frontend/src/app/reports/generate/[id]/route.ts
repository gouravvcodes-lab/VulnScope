import { relayPdf } from "@/lib/report-download";

export async function POST(
  request: Request,
  { params }: { params: Promise<{ id: string }> }
) {
  if (request.headers.get("origin") !== new URL(request.url).origin) {
    return new Response("Forbidden", { status: 403 });
  }

  const { id } = await params;

  if (!/^[1-9]\d{0,9}$/.test(id)) {
    return new Response("Invalid assessment ID", { status: 400 });
  }

  return relayPdf(request, `/reports/scans/${id}/pdf`, "POST");
}
