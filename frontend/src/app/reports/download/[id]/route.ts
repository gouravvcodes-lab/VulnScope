import { relayPdf } from "@/lib/report-download";

export async function GET(
  request: Request,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id } = await params;

  if (!/^[1-9]\d{0,9}$/.test(id)) {
    return new Response("Invalid report ID", { status: 400 });
  }

  return relayPdf(request, `/reports/${id}/pdf`, "GET");
}
