import type { StatusTone } from "@/lib/types";

const TONES: Record<string, StatusTone> = {
  ok: "ok", approved: "ok", posted: "ok", paid: "ok", verified: "ok", filed: "ok",
  warn: "warn", pending: "warn", draft: "warn", partial: "warn",
  danger: "danger", failed: "danger", overdue: "danger", rejected: "danger",
  info: "info", in_house: "info", confirmed: "info",
};

export function toneForStatus(status: string): StatusTone {
  return TONES[status] || "neutral";
}

export function StatusBadge({ status, label }: { status: string; label?: string }) {
  const tone = toneForStatus(status);
  const cls = tone === "neutral" ? "badge" : `badge badge-${tone}`;
  return <span className={cls}>{label || status}</span>;
}
