"use client";

export function DateField({
  label,
  value,
  onChange,
  required,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  required?: boolean;
}) {
  return (
    <label style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
      <span>{label}{required ? " *" : ""}</span>
      <input type="date" dir="ltr" value={value} required={required} onChange={(e) => onChange(e.target.value)} />
    </label>
  );
}
