import type { ComponentProps } from "react";
import FindingContent from "./finding-content";
import { requireUser } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function Page(
  props: ComponentProps<typeof FindingContent>
) {
  await requireUser();

  return <FindingContent {...props} />;
}
